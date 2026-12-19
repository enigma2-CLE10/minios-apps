from ui import *
import time, math

NOMBRE = "Reloj"
ICONO_RAW = "/iconos/reloj.raw"
COLOR = CIAN

SEG_MAP = {
    0: (1,1,1,1,1,1,0), 1: (0,1,1,0,0,0,0), 2: (1,1,0,1,1,0,1),
    3: (1,1,1,1,0,0,1), 4: (0,1,1,0,0,1,1), 5: (1,0,1,1,0,1,1),
    6: (1,0,1,1,1,1,1), 7: (1,1,1,0,0,0,0), 8: (1,1,1,1,1,1,1),
    9: (1,1,1,1,0,1,1)
}

def dibujar_digito_7seg(lcd, num, x, y, w, h, grosor, color_on, color_off):
    segs = SEG_MAP[num]
    mitad = h // 2
    coords = [
        (x + grosor, y, w - 2*grosor, grosor),
        (x + w - grosor, y + grosor, grosor, mitad - grosor),
        (x + w - grosor, y + mitad + 1, grosor, mitad - grosor - 1),
        (x + grosor, y + h - grosor, w - 2*grosor, grosor),
        (x, y + mitad + 1, grosor, mitad - grosor - 1),
        (x, y + grosor, grosor, mitad - grosor),
        (x + grosor, y + mitad - grosor//2, w - 2*grosor, grosor)
    ]
    for i, (sx, sy, sw, sh) in enumerate(coords):
        lcd.fill_rect(sx, sy, sw, sh, color_on if segs[i] else color_off)

# ESTILO 1: Digital Moderno
def reloj_1_digital_moderno(lcd, h, m, s):
    lcd.fill(rgb(8, 10, 15))
    for idx, ch in enumerate(f"{h:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 24 + idx * 66, 36, 56, 96, 8, BLANCO, rgb(18, 22, 30))
    for idx, ch in enumerate(f"{m:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 24 + idx * 66, 152, 56, 96, 8, CIAN, rgb(18, 22, 30))
    ancho_s = int((140 * s) / 59)
    lcd.fill_rect(16, 266, 140, 4, rgb(25, 30, 40))
    if ancho_s > 0:
        lcd.fill_rect(16, 266, ancho_s, 4, AZUL)

# ESTILO 2: Digital Retro LED Rojo
def reloj_2_digital_rojo(lcd, h, m, s):
    lcd.fill(rgb(5, 5, 5))
    off_col = rgb(28, 8, 8)
    on_col = rgb(255, 45, 35)
    for idx, ch in enumerate(f"{h:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 22 + idx * 68, 40, 58, 92, 9, on_col, off_col)
    if s % 2 == 0:
        lcd.fill_rect(72, 142, 8, 8, on_col)
        lcd.fill_rect(92, 142, 8, 8, on_col)
    for idx, ch in enumerate(f"{m:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 22 + idx * 68, 160, 58, 92, 9, on_col, off_col)

# ESTILO 3: Digital Fósforo Verde (Matrix)
def reloj_3_digital_verde(lcd, h, m, s):
    lcd.fill(rgb(2, 12, 4))
    off_col = rgb(8, 32, 12)
    on_col = rgb(30, 255, 90)
    for idx, ch in enumerate(f"{h:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 24 + idx * 66, 36, 56, 94, 7, on_col, off_col)
    for idx, ch in enumerate(f"{m:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 24 + idx * 66, 152, 56, 94, 7, on_col, off_col)
    # Segundos en pequeño abajo
    for idx, ch in enumerate(f"{s:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 66 + idx * 22, 256, 18, 28, 3, on_col, off_col)

# ESTILO 4: Digital Minimalista Apaisado (HH:MM centrado + anillo de puntos)
def reloj_4_minimal_horizontal(lcd, h, m, s):
    lcd.fill(rgb(14, 16, 22))
    # Marco de 60 puntos que se iluminan según los segundos
    for i in range(60):
        ang = (i * 6) * math.pi / 180
        px = int(86 + math.sin(ang) * 76)
        py = int(148 - math.cos(ang) * 118)
        col = AMARILLO if i <= s else rgb(35, 40, 52)
        lcd.fill_rect(px - 1, py - 1, 3, 3, col)
    # HH:MM centrado en horizontal
    for idx, ch in enumerate(f"{h:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 24 + idx * 30, 122, 24, 52, 4, BLANCO, rgb(22, 25, 34))
    if s % 2 == 0:
        lcd.fill_rect(84, 136, 4, 4, AMARILLO)
        lcd.fill_rect(84, 156, 4, 4, AMARILLO)
    for idx, ch in enumerate(f"{m:02d}"):
        dibujar_digito_7seg(lcd, int(ch), 94 + idx * 30, 122, 24, 52, 4, AMARILLO, rgb(22, 25, 34))
def dibujar_aguja(lcd, cx, cy, angulo_rad, largo, grosor, color):
    ex = int(cx + math.sin(angulo_rad) * largo)
    ey = int(cy - math.cos(angulo_rad) * largo)
    lcd.line(cx, cy, ex, ey, color)
    if grosor > 1:
        lcd.line(cx + 1, cy, ex + 1, ey, color)
        lcd.line(cx, cy + 1, ex, ey + 1, color)

# ESTILO 5: Analógico Moderno Oscuro
def reloj_5_analogico_moderno(lcd, h, m, s):
    lcd.fill(rgb(12, 14, 20))
    cx, cy, r = 86, 148, 76
    lcd.ellipse(cx, cy, r, r, BORDE, False)
    for i in range(12):
        ang = (i * 30) * math.pi / 180
        r_in = r - (12 if i % 3 == 0 else 6)
        lcd.line(int(cx + math.sin(ang) * r_in), int(cy - math.cos(ang) * r_in),
                 int(cx + math.sin(ang) * (r - 2)), int(cy - math.cos(ang) * (r - 2)),
                 BLANCO if i % 3 == 0 else GRIS)

    ang_h = (((h % 12) + m / 60.0) * 30) * math.pi / 180
    ang_m = ((m + s / 60.0) * 6) * math.pi / 180
    ang_s = (s * 6) * math.pi / 180

    dibujar_aguja(lcd, cx, cy, ang_h, 42, 3, BLANCO)
    dibujar_aguja(lcd, cx, cy, ang_m, 62, 2, CIAN)
    dibujar_aguja(lcd, cx, cy, ang_s, 68, 1, ROJO)
    lcd.ellipse(cx, cy, 4, 4, BLANCO, True)

# ESTILO 6: Analógico Clásico Vintage Crema/Oro
def reloj_6_analogico_vintage(lcd, h, m, s):
    crema = rgb(235, 225, 200)
    oro = rgb(180, 140, 60)
    tinta = rgb(25, 22, 18)
    lcd.fill(rgb(18, 15, 12))
    cx, cy, r = 86, 148, 78
    lcd.ellipse(cx, cy, r, r, crema, True)
    lcd.ellipse(cx, cy, r, r, oro, False)
    lcd.ellipse(cx, cy, r - 3, r - 3, tinta, False)

    for i in range(60):
        ang = (i * 6) * math.pi / 180
        if i % 5 == 0:
            px = int(cx + math.sin(ang) * (r - 10))
            py = int(cy - math.cos(ang) * (r - 10))
            lcd.ellipse(px, py, 3 if i % 15 == 0 else 2, 3 if i % 15 == 0 else 2, tinta, True)
        else:
            lcd.line(int(cx + math.sin(ang) * (r - 6)), int(cy - math.cos(ang) * (r - 6)),
                     int(cx + math.sin(ang) * (r - 4)), int(cy - math.cos(ang) * (r - 4)), tinta)

    ang_h = (((h % 12) + m / 60.0) * 30) * math.pi / 180
    ang_m = ((m + s / 60.0) * 6) * math.pi / 180
    ang_s = (s * 6) * math.pi / 180

    dibujar_aguja(lcd, cx, cy, ang_h, 40, 3, tinta)
    dibujar_aguja(lcd, cx, cy, ang_m, 60, 2, tinta)
    dibujar_aguja(lcd, cx, cy, ang_s, 65, 1, oro)
    lcd.ellipse(cx, cy, 5, 5, oro, True)

# ESTILO 7: Analógico Estación Suizo (Blanco puro + segundero rojo con círculo)
def reloj_7_analogico_suizo(lcd, h, m, s):
    blanco_puro = rgb(248, 248, 250)
    negro_puro = rgb(15, 15, 18)
    rojo_suizo = rgb(225, 25, 25)
    lcd.fill(rgb(25, 28, 34))
    cx, cy, r = 86, 148, 78
    lcd.ellipse(cx, cy, r, r, blanco_puro, True)
    lcd.ellipse(cx, cy, r, r, GRIS, False)

    for i in range(60):
        ang = (i * 6) * math.pi / 180
        largo_m = 13 if i % 5 == 0 else 5
        x1 = int(cx + math.sin(ang) * (r - largo_m))
        y1 = int(cy - math.cos(ang) * (r - largo_m))
        x2 = int(cx + math.sin(ang) * (r - 3))
        y2 = int(cy - math.cos(ang) * (r - 3))
        lcd.line(x1, y1, x2, y2, negro_puro)
        if i % 5 == 0:
            lcd.line(x1 + 1, y1, x2 + 1, y2, negro_puro)

    ang_h = (((h % 12) + m / 60.0) * 30) * math.pi / 180
    ang_m = ((m + s / 60.0) * 6) * math.pi / 180
    ang_s = (s * 6) * math.pi / 180

    dibujar_aguja(lcd, cx, cy, ang_h, 44, 3, negro_puro)
    dibujar_aguja(lcd, cx, cy, ang_m, 64, 2, negro_puro)
    dibujar_aguja(lcd, cx, cy, ang_s, 56, 1, rojo_suizo)
    px_s = int(cx + math.sin(ang_s) * 56)
    py_s = int(cy - math.cos(ang_s) * 56)
    lcd.ellipse(px_s, py_s, 4, 4, rojo_suizo, True)
    lcd.ellipse(cx, cy, 4, 4, rojo_suizo, True)

# ESTILO 8: Reloj Binario LED (6 columnas: H1 H2 M1 M2 S1 S2)
def reloj_8_binario(lcd, h, m, s):
    lcd.fill(rgb(10, 12, 18))
    digitos = [h // 10, h % 10, m // 10, m % 10, s // 10, s % 10]
    colores_col = [AZUL, AZUL, CIAN, CIAN, ESMERALDA, ESMERALDA]
    for col, val in enumerate(digitos):
        x = 12 + col * 26
        for bit in range(4):
            y = 205 - bit * 42
            encendido = (val >> bit) & 1
            col_led = colores_col[col] if encendido else rgb(24, 28, 38)
            lcd.fill_rect(x, y, 20, 32, col_led)
            lcd.rect(x, y, 20, 32, BORDE)

def run(lcd, touch, sd_ok):
    estilos = [
        reloj_1_digital_moderno,
        reloj_2_digital_rojo,
        reloj_3_digital_verde,
        reloj_4_minimal_horizontal,
        reloj_5_analogico_moderno,
        reloj_6_analogico_vintage,
        reloj_7_analogico_suizo,
        reloj_8_binario
    ]
    estilo_idx = 0
    ultimo_seg = -1
    inicio_x, inicio_y, last_x = None, None, None

    while True:
        t = time.localtime()
        h, m, s = t[3], t[4], t[5]

        if s != ultimo_seg:
            estilos[estilo_idx](lcd, h, m, s)
            barra_android(lcd)
            lcd.show()
            ultimo_seg = s

        pos = touch.get_touch()
        if pos:
            x, y = pos
            if inicio_x is None:
                inicio_x, inicio_y = x, y
            last_x = x
        else:
            if inicio_x is not None and last_x is not None:
                dx = last_x - inicio_x
                if abs(dx) > 28:
                    if dx < 0:
                        estilo_idx = (estilo_idx + 1) % len(estilos)
                    else:
                        estilo_idx = (estilo_idx - 1) % len(estilos)
                    ultimo_seg = -1
                elif toque_home(inicio_x, inicio_y):
                    return
            inicio_x, inicio_y, last_x = None, None, None
        time.sleep_ms(15)
