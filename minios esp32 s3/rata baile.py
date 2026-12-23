import framebuf
import math
import micropython
import struct
import time
from machine import SPI, Pin, SoftI2C, SoftSPI

time.sleep(1)

# Pines oficiales Waveshare ESP32-S3-Touch-LCD-1.47 (JD9853)
PIN_SCK = 38
PIN_MOSI = 39
PIN_CS = 21
PIN_DC = 45
PIN_RST = 40
PIN_BL = 46
PIN_MISO_DUMMY = 13

# Pines oficiales del táctil AXS5106L
TP_SDA = 42
TP_SCL = 41
TP_RST = 47
TP_INT = 48
INVERTIR_X_TACTIL = True  # Derecha acelera hasta x100, izquierda baja a x1

ANCHO = 172
ALTO = 320
OFFSET_X = 34
OFFSET_Y = 0

SLIDER_ZONA_Y = 230
ALTO_ESCENA = SLIDER_ZONA_Y
RW = ANCHO // 2        # 86 px de render interno
RH = ALTO_ESCENA // 2  # 115 px de render interno

SLIDER_X = 16
SLIDER_W = ANCHO - 32
SLIDER_Y = 276
SLIDER_ALTO = 12

TOTAL_FOTOGRAMAS = 64
VEL_MIN = 1.0
VEL_MAX = 100.0


def rgb565_u16(r, g, b):
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((c & 0xFF) << 8) | (c >> 8)


def rgb565_be(r, g, b):
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return struct.pack(">H", c)


class JD9853:
    def __init__(self, spi, cs, dc, rst, bl=None):
        self.spi = spi
        self.cs = Pin(cs, Pin.OUT, value=1)
        self.dc = Pin(dc, Pin.OUT, value=0)
        self.rst = Pin(rst, Pin.OUT, value=1)
        self._iniciar()
        if bl is not None:
            Pin(bl, Pin.OUT, value=1)

    def _cmd(self, cmd, datos=b""):
        self.cs(0)
        self.dc(0)
        self.spi.write(bytes([cmd]))
        if datos:
            self.dc(1)
            self.spi.write(datos)
        self.cs(1)

    def _iniciar(self):
        self.rst(0)
        time.sleep_ms(50)
        self.rst(1)
        time.sleep_ms(120)

        self._cmd(0x11)
        time.sleep_ms(120)

        self._cmd(0xDF, b"\x98\x53")
        self._cmd(0xDE, b"\x00")
        self._cmd(0xB2, b"\x23")
        self._cmd(0xB7, b"\x00\x47\x00\x6F")
        self._cmd(0xBB, b"\x1C\x1A\x55\x73\x63\xF0")
        self._cmd(0xC0, b"\x44\xA4")
        self._cmd(0xC1, b"\x16")
        self._cmd(0xC3, b"\x7D\x07\x14\x06\xCF\x71\x72\x77")
        self._cmd(0xC4, b"\x00\x00\xA0\x79\x0B\x0A\x16\x79\x0B\x0A\x16\x82")
        self._cmd(
            0xC8,
            b"\x3F\x32\x29\x29\x27\x2B\x27\x28\x28\x26\x25\x17\x12\x0D\x04\x00"
            b"\x3F\x32\x29\x29\x27\x2B\x27\x28\x28\x26\x25\x17\x12\x0D\x04\x00",
        )
        self._cmd(0xD0, b"\x04\x06\x6B\x0F\x00")
        self._cmd(0xD7, b"\x00\x30")
        self._cmd(0xE6, b"\x14")
        self._cmd(0xDE, b"\x01")
        self._cmd(0xB7, b"\x03\x13\xEF\x35\x35")
        self._cmd(0xC1, b"\x14\x15\xC0")
        self._cmd(0xC2, b"\x06\x3A")
        self._cmd(0xC4, b"\x72\x12")
        self._cmd(0xBE, b"\x00")
        self._cmd(0xDE, b"\x00")

        self._cmd(0x3A, b"\x05")
        self._cmd(0x36, b"\x00")
        self._cmd(0x21)
        self._cmd(0x29)
        time.sleep_ms(50)

    def _ventana(self, x, y, w, h):
        x0 = x + OFFSET_X
        y0 = y + OFFSET_Y
        self._cmd(0x2A, struct.pack(">HH", x0, x0 + w - 1))
        self._cmd(0x2B, struct.pack(">HH", y0, y0 + h - 1))
        self._cmd(0x2C)

    def volcar(self, x, y, w, h, buf):
        self._ventana(x, y, w, h)
        self.cs(0)
        self.dc(1)
        self.spi.write(buf)
        self.cs(1)

    def rect(self, x, y, w, h, color_be):
        if w <= 0 or h <= 0 or x >= ANCHO or y >= ALTO:
            return
        if x < 0:
            w += x
            x = 0
        if y < 0:
            h += y
            y = 0
        if x + w > ANCHO:
            w = ANCHO - x
        if y + h > ALTO:
            h = ALTO - y
        if w <= 0 or h <= 0:
            return
        self._ventana(x, y, w, h)
        total = w * h
        bloque = color_be * min(total, 256)
        self.cs(0)
        self.dc(1)
        while total > 0:
            n = min(total, 256)
            self.spi.write(bloque[: n * 2])
            total -= n
        self.cs(1)


class AXS5106L:
    def __init__(self, sda, scl, rst, irq):
        self.irq = Pin(irq, Pin.IN, Pin.PULL_UP)
        p_rst = Pin(rst, Pin.OUT, value=1)
        p_rst(0)
        time.sleep_ms(200)
        p_rst(1)
        time.sleep_ms(300)

        self.i2c = SoftI2C(sda=Pin(sda), scl=Pin(scl), freq=400_000, timeout=15_000)
        encontrados = self.i2c.scan()
        self.addr = encontrados[0] if encontrados else 0x63

    def leer(self):
        try:
            self.i2c.writeto(self.addr, b"\x01")
            datos = self.i2c.readfrom(self.addr, 14)
        except OSError:
            return None
        puntos = datos[1] & 0x0F
        if puntos == 0 or puntos > 5:
            return None
        x = ((datos[2] & 0x0F) << 8) | datos[3]
        y = ((datos[4] & 0x0F) << 8) | datos[5]
        if INVERTIR_X_TACTIL:
            x = ANCHO - 1 - x
        return (x, y)


COLOR_PANEL = rgb565_be(18, 20, 28)
COLOR_CARRIL = rgb565_be(65, 70, 88)
COLOR_ACTIVO = rgb565_be(255, 110, 175)
COLOR_TIRADOR = rgb565_be(255, 255, 255)

PANEL_U16 = rgb565_u16(18, 20, 28)
TEXTO_U16 = rgb565_u16(255, 255, 255)

MAT_GRIS = (rgb565_u16(82, 86, 100), rgb565_u16(175, 182, 196))
MAT_BARRIGA = (rgb565_u16(150, 140, 144), rgb565_u16(232, 224, 228))
MAT_ROSA = (rgb565_u16(182, 78, 118), rgb565_u16(255, 162, 198))
MAT_OJO = (rgb565_u16(14, 14, 20), rgb565_u16(255, 255, 255))
SOMBRA_U16 = rgb565_u16(8, 6, 16)

FONDOS_U16 = (
    rgb565_u16(20, 10, 46),
    rgb565_u16(10, 34, 58),
    rgb565_u16(48, 12, 42),
    rgb565_u16(14, 44, 32),
)

fb_low = bytearray(RW * RH * 2)
fb_out = bytearray(ANCHO * ALTO_ESCENA * 2)

# Mini buffer para mostrar el texto "VEL: x1" .. "VEL: x100"
TXT_W = 120
TXT_H = 14
txt_buf = bytearray(TXT_W * TXT_H * 2)
txt_fb = framebuf.FrameBuffer(txt_buf, TXT_W, TXT_H, framebuf.RGB565)
@micropython.viper
def limpiar_low(buf, color: int):
    p = ptr16(buf)
    n = int(86 * 115)
    for i in range(n):
        p[i] = color


@micropython.viper
def disco_low(buf, cx: int, cy: int, r: int, color: int):
    if r < 1:
        r = 1
    p = ptr16(buf)
    y0 = cy - r
    if y0 < 0:
        y0 = 0
    y1 = cy + r
    if y1 >= 115:
        y1 = 114
    r2 = r * r
    for y in range(y0, y1 + 1):
        dy = y - cy
        rem = r2 - dy * dy
        dx = 0
        while (dx + 1) * (dx + 1) <= rem:
            dx += 1
        x0 = cx - dx
        if x0 < 0:
            x0 = 0
        x1 = cx + dx
        if x1 >= 86:
            x1 = 85
        base = y * 86
        for x in range(x0, x1 + 1):
            p[base + x] = color


@micropython.viper
def escalar_x2(src, dst):
    s = ptr16(src)
    d = ptr32(dst)
    for y in range(115):
        s_row = y * 86
        d_row0 = (y * 2) * 86
        d_row1 = d_row0 + 86
        for x in range(86):
            c = int(s[s_row + x])
            par = c | (c << 16)
            d[d_row0 + x] = par
            d[d_row1 + x] = par


def construir_rata_3d(fase):
    s2 = math.sin(fase * 2.0)
    salto = abs(s2) * 0.24
    vaiven = s2 * 0.14
    v1 = vaiven * 1.15
    brazo_izq = s2 * 0.42
    brazo_der = -brazo_izq
    pie_izq = s2 * 0.22 if s2 > 0.0 else 0.0
    pie_der = -s2 * 0.22 if s2 < 0.0 else 0.0

    esferas = [
        (vaiven, -0.05 + salto, 0.0, 0.56, MAT_GRIS),
        (vaiven, -0.34 + salto, 0.0, 0.48, MAT_GRIS),
        (vaiven, -0.18 + salto, 0.26, 0.38, MAT_BARRIGA),
        (v1, 0.56 + salto, 0.06, 0.43, MAT_GRIS),
        (v1, 0.49 + salto, 0.36, 0.27, MAT_GRIS),
        (v1, 0.46 + salto, 0.57, 0.16, MAT_BARRIGA),
        (v1, 0.47 + salto, 0.72, 0.09, MAT_ROSA),
        (v1 - 0.36, 0.94 + salto, -0.04, 0.24, MAT_GRIS),
        (v1 - 0.35, 0.94 + salto, 0.05, 0.15, MAT_ROSA),
        (v1 + 0.36, 0.94 + salto, -0.04, 0.24, MAT_GRIS),
        (v1 + 0.35, 0.94 + salto, 0.05, 0.15, MAT_ROSA),
        (v1 - 0.18, 0.66 + salto, 0.41, 0.075, MAT_OJO),
        (v1 + 0.18, 0.66 + salto, 0.41, 0.075, MAT_OJO),
        (vaiven - 0.55, 0.14 + salto + brazo_izq * 0.4, 0.08, 0.16, MAT_GRIS),
        (vaiven - 0.72, 0.22 + salto + brazo_izq, 0.22, 0.13, MAT_ROSA),
        (vaiven + 0.55, 0.14 + salto + brazo_der * 0.4, 0.08, 0.16, MAT_GRIS),
        (vaiven + 0.72, 0.22 + salto + brazo_der, 0.22, 0.13, MAT_ROSA),
        (vaiven - 0.26, -0.78 + salto + pie_izq, 0.08, 0.16, MAT_GRIS),
        (vaiven - 0.26, -0.92 + salto + pie_izq, 0.22, 0.12, MAT_ROSA),
        (vaiven + 0.26, -0.78 + salto + pie_der, 0.08, 0.16, MAT_GRIS),
        (vaiven + 0.26, -0.92 + salto + pie_der, 0.22, 0.12, MAT_ROSA),
    ]

    for i in range(1, 6):
        t = i / 5.0
        cx = vaiven + math.sin(fase * 3.0 - t * 3.4) * (0.28 + t * 0.28)
        cy = -0.52 + salto - t * 0.24 + math.cos(fase * 2.0 - t * 2.6) * 0.12
        cz = -0.34 - t * 0.78
        esferas.append((cx, cy, cz, 0.11 - t * 0.04, MAT_ROSA))

    return esferas


def renderizar_rata_3d(indice_frame):
    fase = (indice_frame / TOTAL_FOTOGRAMAS) * 6.2831853
    limpiar_low(fb_low, FONDOS_U16[(indice_frame >> 3) & 3])
    disco_low(fb_low, 43, 99, 18, SOMBRA_U16)

    cy, sy = math.cos(fase), math.sin(fase)
    pitch = math.sin(fase * 2.0) * 0.16
    cp, sp = math.cos(pitch), math.sin(pitch)

    proyectadas = []
    for x, y, z, r, mat in construir_rata_3d(fase):
        rx = x * cy + z * sy
        rz = -x * sy + z * cy
        ry = y * cp - rz * sp
        rz2 = y * sp + rz * cp
        dist = 3.55 - rz2
        if dist < 0.8:
            continue
        esc = 76.0 / dist
        proyectadas.append((
            rz2,
            int(43.0 + rx * esc),
            int(58.0 - ry * esc),
            max(1, int(r * esc)),
            mat,
        ))

    proyectadas.sort(key=lambda item: item[0])

    for rz2, sx, sy_p, sr, mat in proyectadas:
        disco_low(fb_low, sx, sy_p, sr, mat[0])
        if sr >= 2:
            off = max(1, sr // 4)
            disco_low(fb_low, sx - off, sy_p - off, (sr * 3) // 4, mat[1])

    escalar_x2(fb_low, fb_out)


def dibujar_slider(tft, valor, ultimo_relleno):
    relleno = int(SLIDER_W * valor)
    if relleno == ultimo_relleno:
        return ultimo_relleno
    mult = int(round(VEL_MIN + valor * (VEL_MAX - VEL_MIN)))
    txt_fb.fill(PANEL_U16)
    txt_fb.text("VEL: x" + str(mult), 16, 3, TEXTO_U16)
    tft.volcar((ANCHO - TXT_W) // 2, 244, TXT_W, TXT_H, txt_buf)

    tft.rect(SLIDER_X - 10, SLIDER_Y - 8, SLIDER_W + 20, SLIDER_ALTO + 16, COLOR_PANEL)
    tft.rect(SLIDER_X, SLIDER_Y, SLIDER_W, SLIDER_ALTO, COLOR_CARRIL)
    if relleno > 0:
        tft.rect(SLIDER_X, SLIDER_Y, relleno, SLIDER_ALTO, COLOR_ACTIVO)
    knob_x = SLIDER_X + relleno - 8
    tft.rect(knob_x, SLIDER_Y - 6, 16, SLIDER_ALTO + 12, COLOR_TIRADOR)
    return relleno


try:
    spi = SPI(
        1,
        baudrate=60_000_000,
        polarity=0,
        phase=0,
        sck=Pin(PIN_SCK),
        mosi=Pin(PIN_MOSI),
        miso=Pin(PIN_MISO_DUMMY),
    )
    print("SPI HW 60 MHz activo")
except Exception as e:
    print("Fallback SoftSPI:", e)
    spi = SoftSPI(
        baudrate=16_000_000,
        polarity=0,
        phase=0,
        sck=Pin(PIN_SCK),
        mosi=Pin(PIN_MOSI),
        miso=Pin(PIN_MISO_DUMMY),
    )

tft = JD9853(spi, PIN_CS, PIN_DC, PIN_RST, PIN_BL)
touch = AXS5106L(TP_SDA, TP_SCL, TP_RST, TP_INT)

tft.rect(0, SLIDER_ZONA_Y, ANCHO, ALTO - SLIDER_ZONA_Y, COLOR_PANEL)

velocidad = 0.0  # Arranca en x1; deslizando a la derecha llega hasta x100
ultimo_relleno = dibujar_slider(tft, velocidad, -1)

frame_f = 0.0
ultimo_t = time.ticks_ms()

while True:
    toque = touch.leer()
    if toque is not None:
        tx, ty = toque
        if ty >= SLIDER_ZONA_Y:
            nuevo = (tx - SLIDER_X) / SLIDER_W
            if nuevo < 0.0:
                nuevo = 0.0
            elif nuevo > 1.0:
                nuevo = 1.0
            velocidad = nuevo
            ultimo_relleno = dibujar_slider(tft, velocidad, ultimo_relleno)

    ahora = time.ticks_ms()
    dt = time.ticks_diff(ahora, ultimo_t) / 1000.0
    if dt > 0.2:
        dt = 0.2
    ultimo_t = ahora

    mult = VEL_MIN + velocidad * (VEL_MAX - VEL_MIN)
    # En x1 avanza 10 fotogramas/s; en x100 avanza 1000 fotogramas/s
    frame_f = (frame_f + dt * 10.0 * mult) % TOTAL_FOTOGRAMAS
    renderizar_rata_3d(int(frame_f))
    tft.volcar(0, 0, ANCHO, ALTO_ESCENA, fb_out)
