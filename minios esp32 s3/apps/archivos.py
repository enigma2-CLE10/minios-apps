from ui import *
from teclado import pedir_texto
import os, time

NOMBRE = "Archivos"
ICONO_RAW = "/iconos/archivos.raw"
COLOR = AMARILLO

def copiar_archivo(origen, destino):
    with open(origen, "rb") as f_in, open(destino, "wb") as f_out:
        while True:
            bloque = f_in.read(2048)
            if not bloque:
                break
            f_out.write(bloque)

def abrir_archivo(lcd, touch, ruta, nombre, sd_ok):
    if nombre.lower().endswith(".raw"):
        try:
            tam = os.stat(ruta)[6]
            lcd.fill(FONDO)
            if tam == 56 * 56 * 2:
                barra_estado(lcd, sd_ok)
                lcd.text(nombre[:20], 10, 34, CIAN)
                dibujar_raw(lcd, ruta, 58, 120, 56, 56)
                lcd.rect(57, 119, 58, 58, BORDE)
            else:
                with open(ruta, "rb") as f:
                    f.readinto(lcd.buffer)
            barra_android(lcd)
            lcd.show()

            inicio, ultimo = None, None
            while True:
                pos = touch.get_touch()
                if pos:
                    if inicio is None:
                        inicio = pos
                    ultimo = pos
                else:
                    if inicio and ultimo:
                        if (ultimo[1] - inicio[1]) > 40 or toque_home(*inicio):
                            return
                    inicio, ultimo = None, None
                time.sleep_ms(15)
        except Exception:
            return
    else:
        try:
            with open(ruta, "r") as f:
                contenido = f.read(4000)
        except Exception as e:
            contenido = "No se puede leer:\n" + str(e)

        lineas = []
        for parrafo in contenido.split("\n"):
            if not parrafo:
                lineas.append("")
            for i in range(0, len(parrafo), 20):
                lineas.append(parrafo[i:i+20])

        alto_tot = len(lineas) * 15
        alto_ven = 240
        max_sc = max(0, alto_tot - alto_ven)
        scroll_px = 0

        def dibujar_visor():
            lcd.fill_rect(0, 44, 172, 248, FONDO)
            for i, l in enumerate(lineas):
                y = 46 + i * 15 - scroll_px
                if 32 <= y <= 288:
                    lcd.text(l, 4, y, BLANCO)
            barra_estado(lcd, sd_ok)
            lcd.fill_rect(0, 22, 172, 22, TARJETA)
            lcd.text(nombre[:20], 6, 28, CIAN)
            dibujar_scrollbar(lcd, 44, alto_ven, alto_tot, alto_ven, scroll_px)
            barra_android(lcd)
            lcd.show()

        dibujar_visor()
        inicio, prev_pos, movido = None, None, False
        while True:
            pos = touch.get_touch()
            if pos:
                x, y = pos
                if inicio is None:
                    inicio, prev_pos, movido = (x, y), (x, y), False
                else:
                    if abs(y - inicio[1]) > 8 or abs(x - inicio[0]) > 15:
                        movido = True
                    dy = y - prev_pos[1]
                    if movido and abs(dy) > abs(x - prev_pos[0]) and dy != 0 and max_sc > 0:
                        scroll_px = max(0, min(max_sc, scroll_px - dy))
                        dibujar_visor()
                    prev_pos = (x, y)
            else:
                if inicio and prev_pos:
                    dx = prev_pos[0] - inicio[0]
                    dy = prev_pos[1] - inicio[1]
                    if (movido and dx > 35 and abs(dx) > abs(dy)) or (not movido and toque_home(*inicio)):
                        return
                inicio, prev_pos, movido = None, None, False
            time.sleep_ms(10)
def menu_contextual(lcd, touch, nombre, es_dir):
    lcd.fill_rect(16, 75, 140, 152, NEGRO)
    lcd.rect(16, 75, 140, 152, CIAN)
    lcd.text(nombre[:15], 24, 84, AMARILLO)
    opciones = ["Copiar", "Cortar", "Renombrar", "Eliminar", "Cancelar"]
    colores = [AZUL, NARANJA, INDIGO, ROJO, GRIS]
    for i, (op, col) in enumerate(zip(opciones, colores)):
        y = 102 + i * 24
        lcd.fill_rect(24, y, 124, 21, TARJETA)
        lcd.text(op, 34, y + 7, col)
    lcd.show()

    while touch.get_touch() is not None:
        time.sleep_ms(10)

    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if 102 <= y <= 222 and 24 <= x <= 148:
                idx = (y - 102) // 24
                while touch.get_touch() is not None:
                    time.sleep_ms(10)
                return opciones[idx]
        time.sleep_ms(15)

def run(lcd, touch, sd_ok):
    ruta_actual = "/"
    portapapeles = None
    scroll_px = 0

    def listar():
        dirs, files = [], []
        try:
            for nombre in sorted(os.listdir(ruta_actual)):
                completa = ruta_actual.rstrip("/") + "/" + nombre
                st = os.stat(completa)
                if (st[0] & 0x4000) != 0:
                    dirs.append((nombre, True))
                else:
                    files.append((nombre, False))
        except Exception:
            pass
        return dirs + files

    def dibujar(items):
        alto_ven = 212 if portapapeles else 242
        alto_tot = len(items) * 30
        lcd.fill_rect(0, 46, 172, 246, FONDO)

        for i, (nombre, es_dir) in enumerate(items):
            y = 48 + i * 30 - scroll_px
            if y + 27 < 44 or y > (260 if portapapeles else 290):
                continue
            lcd.fill_rect(4, y, 160, 27, TARJETA)
            lcd.rect(4, y, 160, 27, BORDE)
            pref = "[D] " if es_dir else "    "
            lcd.text((pref + nombre)[:19], 8, y + 9, AMARILLO if es_dir else BLANCO)

        barra_estado(lcd, sd_ok)
        lcd.fill_rect(0, 22, 172, 24, TARJETA)
        lcd.text(ruta_actual[-16:], 6, 30, CIAN)
        lcd.fill_rect(146, 24, 22, 20, ESMERALDA)
        lcd.text("+", 153, 30, NEGRO)

        if portapapeles:
            lcd.fill_rect(4, 260, 132, 28, AZUL)
            lcd.text("PEGAR AQUI", 24, 270, BLANCO)
            lcd.fill_rect(140, 260, 28, 28, ROJO)
            lcd.text("X", 150, 270, BLANCO)

        dibujar_scrollbar(lcd, 48, alto_ven, alto_tot, alto_ven, scroll_px)
        barra_android(lcd)
        lcd.show()

    items = listar()
    dibujar(items)

    inicio = None
    prev_pos = None
    t_inicio = 0
    movido = False

    while True:
        pos = touch.get_touch()
        ahora = time.ticks_ms()
        alto_ven = 212 if portapapeles else 242
        max_sc = max(0, len(items) * 30 - alto_ven)

        if pos:
            x, y = pos
            if inicio is None:
                inicio = (x, y)
                prev_pos = (x, y)
                t_inicio = ahora
                movido = False
            else:
                dx_tot = x - inicio[0]
                dy_tot = y - inicio[1]
                if abs(dx_tot) > 8 or abs(dy_tot) > 8:
                    movido = True

                dy = y - prev_pos[1]
                if movido and abs(dy) > abs(x - prev_pos[0]) and dy != 0 and max_sc > 0:
                    scroll_px = max(0, min(max_sc, scroll_px - dy))
                    dibujar(items)

                elif not movido and 48 <= inicio[1] <= (258 if portapapeles else 288):
                    if time.ticks_diff(ahora, t_inicio) > 550:
                        idx = (inicio[1] - 48 + scroll_px) // 30
                        if 0 <= idx < len(items):
                            nombre, es_dir = items[idx]
                            full = ruta_actual.rstrip("/") + "/" + nombre
                            accion = menu_contextual(lcd, touch, nombre, es_dir)
                            if accion == "Copiar" and not es_dir:
                                portapapeles = ("copiar", full, nombre)
                            elif accion == "Cortar" and not es_dir:
                                portapapeles = ("cortar", full, nombre)
                            elif accion == "Renombrar":
                                nuevo = pedir_texto(lcd, touch, "Renombrar:", nombre)
                                if nuevo:
                                    try:
                                        os.rename(full, ruta_actual.rstrip("/") + "/" + nuevo)
                                    except Exception:
                                        pass
                            elif accion == "Eliminar":
                                try:
                                    if es_dir:
                                        os.rmdir(full)
                                    else:
                                        os.remove(full)
                                except Exception:
                                    pass
                            items = listar()
                            scroll_px = min(scroll_px, max(0, len(items) * 30 - alto_ven))
                            dibujar(items)
                        inicio = None
                prev_pos = (x, y)
        else:
            if inicio is not None and prev_pos is not None:
                dx_tot = prev_pos[0] - inicio[0]
                dy_tot = prev_pos[1] - inicio[1]

                if movido and dx_tot > 35 and abs(dx_tot) > abs(dy_tot):
                    if ruta_actual == "/":
                        return
                    ruta_actual = "/".join(ruta_actual.rstrip("/").split("/")[:-1]) or "/"
                    scroll_px = 0
                    items = listar()
                    dibujar(items)

                elif not movido:
                    x, y = inicio
                    if toque_home(x, y):
                        return
                    elif 22 <= y <= 46 and x >= 144:
                        nom = pedir_texto(lcd, touch, "Nueva carpeta:")
                        if nom:
                            try:
                                os.mkdir(ruta_actual.rstrip("/") + "/" + nom)
                            except Exception:
                                pass
                        items = listar()
                        dibujar(items)
                    elif portapapeles and 260 <= y <= 288:
                        if x <= 136:
                            modo, orig, nom = portapapeles
                            dest = ruta_actual.rstrip("/") + "/" + nom
                            try:
                                copiar_archivo(orig, dest)
                                if modo == "cortar":
                                    os.remove(orig)
                                    portapapeles = None
                            except Exception:
                                pass
                            items = listar()
                        else:
                            portapapeles = None
                        dibujar(items)
                    elif 48 <= y <= (258 if portapapeles else 288):
                        idx = (y - 48 + scroll_px) // 30
                        if 0 <= idx < len(items):
                            nombre, es_dir = items[idx]
                            if es_dir:
                                ruta_actual = ruta_actual.rstrip("/") + "/" + nombre
                                scroll_px = 0
                                items = listar()
                                dibujar(items)
                            else:
                                full = ruta_actual.rstrip("/") + "/" + nombre
                                abrir_archivo(lcd, touch, full, nombre, sd_ok)
                                dibujar(items)

            inicio = None
            prev_pos = None
            movido = False
        time.sleep_ms(10)
