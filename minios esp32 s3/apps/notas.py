from ui import *
from teclado import pedir_texto
import os, time

NOMBRE = "Notas"
ICONO_RAW = "/iconos/notas.raw"
COLOR = ESMERALDA

def esperar_soltar(touch):
    for _ in range(25):
        if touch.get_touch() is None:
            break
        time.sleep_ms(15)

def limpiar_titulo(tit):
    permitidos = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
    limpio = "".join(c for c in tit.replace(" ", "_") if c in permitidos)
    return (limpio[:16] or "nota") + ".txt"

def run(lcd, touch, sd_ok):
    carpeta = "/sd/notas" if sd_ok else "/notas"
    try:
        os.mkdir(carpeta)
    except Exception:
        pass

    def listar_notas():
        try:
            return sorted([f for f in os.listdir(carpeta) if f.endswith(".txt")])
        except Exception:
            return []

    def editor_nota(nombre_arch, texto_inicial=""):
        esperar_soltar(touch)
        texto = texto_inicial
        scroll_px = 0

        def dibujar_ed():
            tam = get_tam_fuente()
            cols = 20 if tam == 1 else (13 if tam == 2 else 10)
            alto_l = 14 if tam == 1 else (18 if tam == 2 else 22)

            lineas = []
            for p in texto.split("\n"):
                if not p:
                    lineas.append("")
                for i in range(0, len(p), cols):
                    lineas.append(p[i:i+cols])

            lcd.fill_rect(0, 46, 172, 246, FONDO)
            if not texto:
                lcd.text("Pulsa + ESCRIBIR", 22, 130, GRIS)
            else:
                for i, l in enumerate(lineas):
                    y = 50 + i * alto_l - scroll_px
                    if 38 <= y <= 248:
                        dibujar_texto_ui(lcd, l, 6, y, BLANCO, tam)

            barra_estado(lcd, sd_ok)
            lcd.fill_rect(0, 22, 172, 24, TARJETA)
            lcd.text(nombre_arch[:12], 6, 30, CIAN)
            lcd.fill_rect(112, 24, 56, 20, ESMERALDA)
            lcd.text("GUARDAR", 114, 30, NEGRO)

            lcd.fill_rect(4, 256, 78, 30, AZUL)
            lcd.text("+ ESCRIBIR", 6, 267, BLANCO)
            lcd.fill_rect(86, 256, 40, 30, INDIGO)
            lcd.text("ENT", 94, 267, BLANCO)
            lcd.fill_rect(130, 256, 38, 30, ROJO)
            lcd.text("DEL", 137, 267, BLANCO)

            barra_android(lcd)
            lcd.show()

        dibujar_ed()
        inicio_x, inicio_y, prev_y, movido = None, None, None, False

        while True:
            pos = touch.get_touch()
            if pos:
                x, y = pos
                if inicio_y is None:
                    inicio_x, inicio_y, prev_y, movido = x, y, y, False
                else:
                    if abs(y - inicio_y) > 8:
                        movido = True
                    if movido and 48 <= inicio_y <= 252:
                        scroll_px = max(0, scroll_px - (y - prev_y))
                        dibujar_ed()
                    prev_y = y
            else:
                if inicio_y is not None and not movido:
                    if toque_home(inicio_x, inicio_y):
                        return
                    elif 22 <= inicio_y <= 46 and inicio_x >= 110:
                        try:
                            with open(carpeta + "/" + nombre_arch, "w") as f:
                                f.write(texto)
                            lcd.fill_rect(26, 130, 120, 32, ESMERALDA)
                            lcd.text("NOTA GUARDADA", 34, 142, NEGRO)
                        except Exception as e:
                            lcd.fill_rect(10, 130, 152, 32, ROJO)
                            lcd.text(str(e)[:18], 14, 142, BLANCO)
                        lcd.show()
                        time.sleep_ms(700)
                        dibujar_ed()
                    elif 256 <= inicio_y <= 286 and inicio_x <= 82:
                        nuevo = pedir_texto(lcd, touch, "Anadir texto:")
                        esperar_soltar(touch)
                        if nuevo:
                            if texto and not texto.endswith(("\n", " ")):
                                texto += " "
                            texto += nuevo
                        dibujar_ed()
                    elif 256 <= inicio_y <= 286 and inicio_x <= 126:
                        texto += "\n"
                        dibujar_ed()
                    elif 256 <= inicio_y <= 286:
                        texto = texto[:-1]
                        dibujar_ed()
                inicio_x, inicio_y, prev_y, movido = None, None, None, False
            time.sleep_ms(15)

    notas = listar_notas()
    scroll_px = 0

    def dibujar_lista():
        lcd.fill_rect(0, 46, 172, 246, FONDO)
        if not notas:
            lcd.text("Sin notas aun.", 28, 130, GRIS)
            lcd.text("Pulsa + NUEVA", 32, 150, CIAN)
        for i, n in enumerate(notas):
            y = 50 + i * 32 - scroll_px
            if 40 <= y <= 286:
                lcd.fill_rect(6, y, 160, 28, TARJETA)
                lcd.rect(6, y, 160, 28, BORDE)
                lcd.text(n[:-4][:18], 12, y + 10, BLANCO)

        barra_estado(lcd, sd_ok)
        lcd.fill_rect(0, 22, 172, 24, TARJETA)
        lcd.text("MIS NOTAS", 8, 30, AMARILLO)
        lcd.fill_rect(106, 24, 62, 20, ESMERALDA)
        lcd.text("+ NUEVA", 110, 30, NEGRO)
        dibujar_scrollbar(lcd, 48, 240, len(notas) * 32, 240, scroll_px)
        barra_android(lcd)
        lcd.show()

    dibujar_lista()
    inicio_x, inicio_y, prev_y, movido = None, None, None, False

    while True:
        pos = touch.get_touch()
        max_sc = max(0, len(notas) * 32 - 240)
        if pos:
            x, y = pos
            if inicio_y is None:
                inicio_x, inicio_y, prev_y, movido = x, y, y, False
            else:
                if abs(y - inicio_y) > 8:
                    movido = True
                if movido and max_sc > 0:
                    scroll_px = max(0, min(max_sc, scroll_px - (y - prev_y)))
                    dibujar_lista()
                prev_y = y
        else:
            if inicio_y is not None and not movido:
                if toque_home(inicio_x, inicio_y):
                    return
                elif 22 <= inicio_y <= 46 and inicio_x >= 104:
                    tit = pedir_texto(lcd, touch, "Titulo nota:")
                    esperar_soltar(touch)
                    if tit:
                        editor_nota(limpiar_titulo(tit), "")
                        notas = listar_notas()
                    dibujar_lista()
                elif 50 <= inicio_y <= 286:
                    idx = (inicio_y - 50 + scroll_px) // 32
                    if 0 <= idx < len(notas):
                        arch = notas[idx]
                        try:
                            with open(carpeta + "/" + arch, "r") as f:
                                cont = f.read()
                        except Exception:
                            cont = ""
                        editor_nota(arch, cont)
                        notas = listar_notas()
                        dibujar_lista()
            inicio_x, inicio_y, prev_y, movido = None, None, None, False
        time.sleep_ms(15)
