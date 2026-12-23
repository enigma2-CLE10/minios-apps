from ui import *
import framebuf, math

_cache_fondo = None
_id_actual = None

def _generar_apple_oscuro_1(fb):
    # Degradado profundo medianoche -> índigo con orbes luminosos estilo iOS
    for y in range(320):
        t = y / 320.0
        r = int(10 + 28 * t)
        g = int(14 + 22 * t)
        b = int(32 + 68 * t)
        fb.hline(0, y, 172, rgb(r, g, b))
    # Orbes suaves superpuestos
    for rad in range(75, 0, -3):
        f = 1.0 - (rad / 75.0)
        fb.ellipse(135, 95, rad, rad, rgb(int(35 + 65*f), int(40 + 70*f), int(110 + 110*f)), True)
    for rad in range(65, 0, -3):
        f = 1.0 - (rad / 65.0)
        fb.ellipse(30, 220, rad, rad, rgb(int(20 + 40*f), int(70 + 90*f), int(120 + 90*f)), True)

def _generar_apple_oscuro_2(fb):
    # Degradado volcánico oscuro (negro -> burdeos -> ámbar cálido)
    for y in range(320):
        t = y / 320.0
        r = int(14 + 85 * (t ** 1.4))
        g = int(10 + 28 * (t ** 1.6))
        b = int(22 + 35 * (1.0 - t))
        fb.hline(0, y, 172, rgb(r, g, b))
    for rad in range(80, 0, -4):
        f = 1.0 - (rad / 80.0)
        fb.ellipse(86, 175, rad, int(rad * 1.3), rgb(int(90 + 120*f), int(35 + 65*f), int(45 + 40*f)), True)

def _generar_apple_claro_1(fb):
    # Estilo macOS / iOS Claro: Cielo pastel -> lavanda -> melocotón suave
    for y in range(320):
        t = y / 320.0
        r = int(165 + 75 * t)
        g = int(205 - 15 * t)
        b = int(245 - 25 * t)
        fb.hline(0, y, 172, rgb(r, g, b))
    # Ondas curvas luminosas
    for rad in range(95, 0, -4):
        f = 1.0 - (rad / 95.0)
        fb.ellipse(140, 120, rad, int(rad * 1.4), rgb(int(210 + 40*f), int(225 + 25*f), 255), True)
    for rad in range(85, 0, -4):
        f = 1.0 - (rad / 85.0)
        fb.ellipse(25, 240, rad, rad, rgb(255, int(205 + 35*f), int(185 + 45*f)), True)

def _generar_apple_claro_2(fb):
    # Estilo Menta / Turquesa luminoso estilo iPhone
    for y in range(320):
        t = y / 320.0
        r = int(180 + 55 * (1.0 - t))
        g = int(235 - 20 * t)
        b = int(225 + 25 * t)
        fb.hline(0, y, 172, rgb(r, g, b))
    for rad in range(85, 0, -4):
        f = 1.0 - (rad / 85.0)
        fb.ellipse(86, 140, rad, rad, rgb(int(140 + 80*f), int(230 + 20*f), int(220 + 30*f)), True)

def obtener_fondo(fondo_id):
    global _cache_fondo, _id_actual
    if _cache_fondo is not None and _id_actual == fondo_id:
        return _cache_fondo

    datos = bytearray(172 * 320 * 2)
    fb = framebuf.FrameBuffer(datos, 172, 320, framebuf.RGB565)

    if fondo_id == "sys_oscuro1":
        _generar_apple_oscuro_1(fb)
    elif fondo_id == "sys_oscuro2":
        _generar_apple_oscuro_2(fb)
    elif fondo_id == "sys_claro1":
        _generar_apple_claro_1(fb)
    elif fondo_id == "sys_claro2":
        _generar_apple_claro_2(fb)
    elif fondo_id.startswith("/"):
        # Cargar foto personalizada .raw desde SD o Flash
        try:
            with open(fondo_id, "rb") as f:
                f.readinto(datos)
        except Exception:
            _generar_apple_oscuro_1(fb)
    else:
        _generar_apple_oscuro_1(fb)

    _cache_fondo = fb
    _id_actual = fondo_id
    return fb

def pintar_fondo_parcial(lcd, fondo_fb, y0, alto):
    # Copia solo una franja horizontal del fondo (ideal para animaciones a 60 FPS)
    inicio = y0 * 172 * 2
    fin = (y0 + alto) * 172 * 2
    lcd.buffer[inicio:fin] = memoryview(fondo_fb)[inicio:fin]
