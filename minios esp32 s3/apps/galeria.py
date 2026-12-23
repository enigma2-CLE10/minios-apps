from ui import *
import os, time, framebuf

NOMBRE = "Galeria"
ICONO_RAW = "/iconos/galeria.raw"
COLOR = AZUL

def crear_miniatura(ruta_raw):
    datos = bytearray(50 * 50 * 2)
    try:
        with open(ruta_raw, "rb") as f:
            pos_out = 0
            for y in range(50):
                fila_orig = int(y * (320 / 50))
                f.seek(fila_orig * 172 * 2)
                linea = f.read(172 * 2)
                for x in range(50):
                    col_orig = int(x * (172 / 50)) * 2
                    datos[pos_out] = linea[col_orig]
                    datos[pos_out + 1] = linea[col_orig + 1]
                    pos_out += 2
        return framebuf.FrameBuffer(datos, 50, 50, framebuf.RGB565)
    except Exception:
        return None

def confirmar_borrado(lcd, touch):
    lcd.fill_rect(20, 110, 132, 95, NEGRO)
    lcd.rect(20, 110, 132, 95, ROJO)
    lcd.text("Borrar foto?", 38, 124, BLANCO)
    lcd.fill_rect(28, 155, 54, 34, ROJO)
    lcd.text("SI", 47, 168, BLANCO)
    lcd.fill_rect(90, 155, 54, 34, TARJETA)
    lcd.text("NO", 109, 168, BLANCO)
    lcd.show()

    while touch.get_touch() is not None:
        time.sleep_ms(10)

    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if 155 <= y <= 189:
                while touch.get_touch() is not None:
                    time.sleep_ms(10)
                if 28 <= x <= 82:
                    return True
                elif 90 <= x <= 144:
                    return False
        time.sleep_ms(15)

def ver_pantalla_completa(lcd, touch, fotos, miniaturas, indice):
    def cargar(idx):
        ruta = fotos[idx]
        nombre_corto = ruta.split("/")[-1][:-4]
        try:
            with open(ruta, "rb") as f:
                f.readinto(lcd.buffer)
        except Exception:
            lcd.fill(NEGRO)
        # Botón rojo DEL arriba a la derecha para borrar la foto
        lcd.fill_rect(134, 6, 32, 22, ROJO)
        lcd.rect(134, 6, 32, 22, BLANCO)
        lcd.text("DEL", 138, 13, BLANCO)

        barra_android(lcd)
        lcd.text(nombre_corto[:14], 6, 302, CIAN)
        lcd.text(f"{idx+1}/{len(fotos)}", 130, 302, BLANCO)
        lcd.show()

    cargar(indice)
    inicio, fin = None, None

    while True:
        pos = touch.get_touch()
        if pos:
            if inicio is None:
                inicio = pos
            fin = pos
        else:
            if inicio and fin:
                dx = fin[0] - inicio[0]
                dy = fin[1] - inicio[1]
                # Deslizar hacia abajo o tocar Home -> Vuelve a la cuadrícula
                if dy > 45 or toque_home(*inicio):
                    return
                # Toque en botón rojo DEL (arriba a la derecha)
                if abs(dx) <= 15 and abs(dy) <= 15 and inicio[0] >= 130 and inicio[1] <= 32:
                    if confirmar_borrado(lcd, touch):
                        try:
                            os.remove(fotos[indice])
                        except Exception:
                            pass
                        fotos.pop(indice)
                        miniaturas.pop(indice)
                        if not fotos:
                            return
                        indice = indice % len(fotos)
                    cargar(indice)
                elif dx < -30 or (abs(dx) <= 30 and inicio[0] > 110):
                    indice = (indice + 1) % len(fotos)
                    cargar(indice)
                elif dx > 30 or (abs(dx) <= 30 and inicio[0] < 62):
                    indice = (indice - 1) % len(fotos)
                    cargar(indice)
            inicio, fin = None, None
        time.sleep_ms(10)

def run(lcd, touch, sd_ok):
    try:
        fotos = sorted(["/sd/fotos/" + f for f in os.listdir("/sd/fotos") if f.endswith(".raw")])
    except Exception:
        fotos = []

    if not fotos:
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.text("Sin fotos en SD", 24, 140, ROJO)
        barra_android(lcd)
        lcd.show()
        while True:
            pos = touch.get_touch()
            if pos and toque_home(*pos):
                return
            time.sleep_ms(20)

    lcd.fill(FONDO)
    barra_estado(lcd, sd_ok)
    lcd.text("Cargando galeria...", 10, 140, CIAN)
    lcd.show()

    miniaturas = [crear_miniatura(r) for r in fotos]
    scroll_px = 0

    def dibujar_grid():
        total_filas = (len(fotos) + 2) // 3
        alto_contenido = total_filas * 58
        alto_ventana = 244

        lcd.fill_rect(0, 22, 172, 270, FONDO)
        for fila in range(total_filas):
            y = 44 + fila * 58 - scroll_px
            if y + 50 < 40 or y > 290:
                continue
            for col in range(3):
                idx = fila * 3 + col
                if idx >= len(fotos):
                    break
                x = 4 + col * 54
                thumb = miniaturas[idx]
                if thumb:
                    lcd.blit(thumb, x, y)
                lcd.rect(x, y, 50, 50, BORDE)

        lcd.fill_rect(0, 22, 172, 20, FONDO)
        lcd.text(f"Galeria ({len(fotos)})", 8, 26, BLANCO)
        barra_estado(lcd, sd_ok)
        dibujar_scrollbar(lcd, 44, alto_ventana, alto_contenido, alto_ventana, scroll_px)
        barra_android(lcd)
        lcd.show()

    dibujar_grid()
    inicio, prev_y, movido = None, None, False

    while True:
        total_filas = (len(fotos) + 2) // 3
        max_scroll = max(0, total_filas * 58 - 244)
        pos = touch.get_touch()

        if pos:
            x, y = pos
            if inicio is None:
                inicio, prev_y, movido = (x, y), y, False
            else:
                dy = y - prev_y
                if abs(y - inicio[1]) > 8:
                    movido = True
                if movido and dy != 0 and max_scroll > 0:
                    scroll_px = max(0, min(max_scroll, scroll_px - dy))
                    dibujar_grid()
                prev_y = y
        else:
            if inicio is not None and not movido:
                x, y = inicio
                if toque_home(x, y):
                    return
                if 44 <= y <= 288:
                    fila = (y - 44 + scroll_px) // 58
                    col = min(2, max(0, (x - 4) // 54))
                    idx = fila * 3 + col
                    if 0 <= idx < len(fotos):
                        ver_pantalla_completa(lcd, touch, fotos, miniaturas, idx)
                        if not fotos:
                            return
                        scroll_px = min(scroll_px, max(0, ((len(fotos) + 2) // 3) * 58 - 244))
                        dibujar_grid()
            inicio, prev_y, movido = None, None, False
        time.sleep_ms(10)
