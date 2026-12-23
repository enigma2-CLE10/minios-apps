from machine import Pin, PWM
import time, os, json, framebuf, machine

_bl_pwm = PWM(Pin(46), freq=1000)
_brillo_actual = 100

def cargar_config():
    try:
        with open("/config.json", "r") as f:
            data = json.load(f)
            if "fuente" not in data:
                data["fuente"] = 2
            if "fondo" not in data:
                data["fondo"] = "sys_oscuro1"
            return data
    except Exception:
        return {
            "wifi_ssid": "",
            "wifi_pwd": "",
            "bt_nombre": "",
            "bt_mac": "",
            "brillo": 100,
            "fuente": 2,
            "fondo": "sys_oscuro1"
        }

def guardar_config(cfg):
    try:
        with open("/config.json", "w") as f:
            json.dump(cfg, f)
    except Exception:
        pass

def set_brillo(porcentaje):
    global _brillo_actual
    _brillo_actual = max(5, min(100, int(porcentaje)))
    _bl_pwm.duty_u16(int(65535 * (_brillo_actual / 100)))

def get_brillo():
    return _brillo_actual

_cfg_ini = cargar_config()
set_brillo(_cfg_ini.get("brillo", 100))

_buf_fnt = bytearray(8 * 8 * 2)
_fb_fnt = framebuf.FrameBuffer(_buf_fnt, 8, 8, framebuf.RGB565)
_tam_fuente = _cfg_ini.get("fuente", 2)

def set_tam_fuente(nivel):
    global _tam_fuente
    _tam_fuente = max(1, min(3, int(nivel)))

def get_tam_fuente():
    return _tam_fuente

def dibujar_texto_ui(lcd, texto, x0, y0, color, nivel=None):
    if nivel is None:
        nivel = _tam_fuente
    if nivel == 1:
        lcd.text(texto, x0, y0, color)
        return
    
    paso = 12 if nivel == 2 else 16
    for idx, ch in enumerate(texto):
        if ch == " ":
            continue
        _fb_fnt.fill(0)
        _fb_fnt.text(ch, 0, 0, 0xFFFF)
        cx = x0 + idx * paso
        for y in range(8):
            for x in range(8):
                if _fb_fnt.pixel(x, y) != 0:
                    if nivel == 2:
                        px = cx + (x * 3) // 2
                        py = y0 + (y * 3) // 2
                        lcd.fill_rect(px, py, 2, 2, color)
                    else:
                        lcd.fill_rect(cx + x * 2, y0 + y * 2, 2, 2, color)

def rgb(r, g, b):
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((c & 0xFF) << 8) | (c >> 8)

NEGRO      = rgb(10, 12, 16)
FONDO      = rgb(18, 21, 28)
TARJETA    = rgb(30, 35, 46)
BORDE      = rgb(55, 62, 80)
BLANCO     = rgb(245, 247, 250)
GRIS       = rgb(135, 145, 165)
AZUL       = rgb(45, 135, 255)
CIAN       = rgb(0, 195, 225)
ESMERALDA  = rgb(16, 185, 129)
ROJO       = rgb(239, 68, 68)
NARANJA    = rgb(245, 158, 11)
AMARILLO   = rgb(234, 179, 8)
INDIGO     = rgb(99, 102, 241)
def dibujar_raw(lcd, ruta, x0, y0, ancho, alto):
    try:
        with open(ruta, "rb") as f:
            fila_bytes = ancho * 2
            for fila in range(alto):
                datos = f.read(fila_bytes)
                if not datos:
                    break
                pos_buf = ((y0 + fila) * 172 + x0) * 2
                lcd.buffer[pos_buf:pos_buf + fila_bytes] = datos
        return True
    except Exception:
        return False

def barra_estado(lcd, sd_ok=True, wifi_ok=False):
    lcd.fill_rect(0, 0, 172, 22, NEGRO)
    t = time.localtime()
    lcd.text(f"{t[3]:02d}:{t[4]:02d}", 8, 7, BLANCO)
    if wifi_ok:
        lcd.text("WiFi", 82, 7, CIAN)
    if sd_ok:
        lcd.text("SD", 122, 7, ESMERALDA)
    lcd.rect(144, 7, 20, 10, BLANCO)
    lcd.fill_rect(146, 9, 15, 6, ESMERALDA)
    lcd.fill_rect(164, 9, 2, 6, BLANCO)

def barra_android(lcd):
    lcd.fill_rect(0, 292, 172, 28, NEGRO)
    lcd.hline(0, 292, 172, BORDE)
    lcd.ellipse(86, 306, 9, 9, BLANCO, False)
    lcd.ellipse(86, 306, 6, 6, BLANCO, True)

def toque_home(x, y):
    return y >= 290

def barra_progreso(lcd, x, y, ancho, alto, porcentaje, color):
    porcentaje = max(0.0, min(1.0, porcentaje))
    lcd.fill_rect(x, y, ancho, alto, TARJETA)
    lcd.rect(x, y, ancho, alto, BORDE)
    relleno = int((ancho - 4) * porcentaje)
    if relleno > 0:
        lcd.fill_rect(x + 2, y + 2, relleno, alto - 4, color)

def dibujar_slider(lcd, x, y, ancho, porcentaje, color, activo=False):
    porcentaje = max(0.0, min(1.0, porcentaje))
    rail_y = y + 6
    lcd.fill_rect(x, rail_y, ancho, 6, NEGRO)
    lcd.rect(x, rail_y, ancho, 6, BORDE)
    relleno = int(ancho * porcentaje)
    if relleno > 0:
        lcd.fill_rect(x + 1, rail_y + 1, relleno, 4, color)
    cx = x + relleno
    cy = rail_y + 3
    lcd.ellipse(cx, cy, 8, 8, BLANCO, True)
    lcd.ellipse(cx, cy, 8, 8, CIAN if activo else color, False)
    lcd.ellipse(cx, cy, 4, 4, color, True)

def dibujar_scrollbar(lcd, y_top, alto_total, total_items, visibles, scroll_idx):
    if total_items <= visibles:
        return
    x_bar = 167
    lcd.fill_rect(x_bar, y_top, 4, alto_total, TARJETA)
    alto_pulgar = max(14, int(alto_total * (visibles / total_items)))
    max_scroll = max(1, total_items - visibles)
    pos_y = y_top + int((alto_total - alto_pulgar) * (scroll_idx / max_scroll))
    lcd.fill_rect(x_bar, pos_y, 4, alto_pulgar, CIAN)

_btn_boot = Pin(0, Pin.IN, Pin.PULL_UP)

def _hacer_captura(lcd, sd_ok):
    carpeta = "/sd/fotos" if sd_ok else "/fotos"
    try:
        os.mkdir(carpeta)
    except Exception:
        pass
    nombre = f"{carpeta}/captura_{time.ticks_ms() % 100000:05d}.raw"
    try:
        with open(nombre, "wb") as f:
            f.write(lcd.buffer)
        return True, nombre.split("/")[-1]
    except Exception:
        return False, ""

def _menu_energia(lcd, touch, sd_ok):
    fondo_previo = bytearray(lcd.buffer)

    def dibujar_popup(aviso=""):
        lcd.buffer[:] = fondo_previo
        lcd.fill_rect(14, 72, 144, 176, NEGRO)
        lcd.rect(14, 72, 144, 176, CIAN)
        lcd.text("ENERGIA", 58, 82, BLANCO)

        botones = [
            ("Reiniciar", AZUL),
            ("Apagar",    ROJO),
            ("Captura",   ESMERALDA),
            ("Cancelar",  GRIS)
        ]
        for i, (txt, col) in enumerate(botones):
            y = 100 + i * 32
            lcd.fill_rect(24, y, 124, 26, TARJETA)
            lcd.rect(24, y, 124, 26, col)
            lcd.text(txt, 50, y + 9, col)

        if aviso:
            lcd.fill_rect(18, 228, 136, 16, ESMERALDA)
            lcd.text(aviso[:16], 22, 232, NEGRO)
        lcd.show()

    dibujar_popup()
    while _btn_boot.value() == 0 or touch.get_touch() is not None:
        time.sleep_ms(15)

    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if 24 <= x <= 148 and 100 <= y <= 228:
                idx = (y - 100) // 32
                while touch.get_touch() is not None:
                    time.sleep_ms(10)
                if idx == 0:
                    lcd.fill(NEGRO)
                    lcd.text("Reiniciando...", 32, 150, CIAN)
                    lcd.show()
                    time.sleep_ms(400)
                    machine.reset()
                elif idx == 1:
                    lcd.fill(NEGRO)
                    lcd.text("Apagando...", 44, 150, ROJO)
                    lcd.show()
                    time.sleep_ms(600)
                    _bl_pwm.duty_u16(0)
                    import esp32
                    esp32.wake_on_ext0(pin=_btn_boot, level=esp32.WAKEUP_ALL_LOW)
                    machine.deepsleep()
                elif idx == 2:
                    lcd.buffer[:] = fondo_previo
                    ok, _ = _hacer_captura(lcd, sd_ok)
                    dibujar_popup("Guardada!" if ok else "Error SD")
                    time.sleep_ms(800)
                    lcd.buffer[:] = fondo_previo
                    lcd.show()
                    return
                else:
                    lcd.buffer[:] = fondo_previo
                    lcd.show()
                    return
        time.sleep_ms(15)

def revisar_boton_boot(lcd, touch, sd_ok=True):
    if _btn_boot.value() == 0:
        t0 = time.ticks_ms()
        menu_abierto = False
        while _btn_boot.value() == 0:
            if time.ticks_diff(time.ticks_ms(), t0) > 600:
                menu_abierto = True
                _menu_energia(lcd, touch, sd_ok)
                break
            time.sleep_ms(15)

        if not menu_abierto:
            _bl_pwm.duty_u16(0)
            while _btn_boot.value() == 1:
                time.sleep_ms(30)
            while _btn_boot.value() == 0:
                time.sleep_ms(15)
            set_brillo(_brillo_actual)
