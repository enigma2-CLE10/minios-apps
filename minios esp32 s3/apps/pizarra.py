from ui import *
import time, os

NOMBRE = "Pizarra"
ICONO_RAW = "/iconos/pizarra.raw"
COLOR = INDIGO

COLORES_PINCEL = [BLANCO, CIAN, ESMERALDA, AMARILLO, NARANJA, ROJO]

def run(lcd, touch, sd_ok):
    color_act = BLANCO
    grosor = 4
    borrador = False

    def dibujar_interfaz(limpiar_lienzo=True):
        if limpiar_lienzo:
            lcd.fill_rect(0, 50, 172, 242, NEGRO)

        barra_estado(lcd, sd_ok)
        # Barra superior: 6 colores + botón GOMA
        lcd.fill_rect(0, 22, 172, 28, TARJETA)
        for i, col in enumerate(COLORES_PINCEL):
            x = 3 + i * 23
            lcd.fill_rect(x, 25, 20, 22, col)
            if not borrador and color_act == col:
                lcd.rect(x - 1, 24, 22, 24, BLANCO)

        # Botón Goma de borrar
        lcd.fill_rect(142, 25, 27, 22, ROJO if borrador else BORDE)
        lcd.text("GOM", 144, 32, BLANCO)

        # Barra inferior de herramientas encima del botón Home: [1x] [2x] [3x] [LIMPIAR] [GUARDAR]
        lcd.fill_rect(0, 264, 172, 28, TARJETA)
        for idx, g in enumerate((2, 4, 8)):
            gx = 4 + idx * 24
            lcd.fill_rect(gx, 267, 21, 22, AZUL if (not borrador and grosor == g) else BORDE)
            lcd.text(f"{idx+1}", gx + 7, 274, BLANCO)

        lcd.fill_rect(78, 267, 44, 22, ROJO)
        lcd.text("LIMP", 84, 274, BLANCO)

        lcd.fill_rect(125, 267, 44, 22, ESMERALDA)
        lcd.text("SAVE", 131, 274, NEGRO)

        barra_android(lcd)
        lcd.show()

    dibujar_interfaz(True)
    prev_x, prev_y = None, None
    tocando_ui = False

    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if prev_x is None:
                # Comprobar toque en botones superiores o inferiores
                if toque_home(x, y):
                    return
                elif 22 <= y <= 50:
                    tocando_ui = True
                    if x >= 140:
                        borrador = True
                    else:
                        idx = min(5, max(0, (x - 3) // 23))
                        color_act = COLORES_PINCEL[idx]
                        borrador = False
                    dibujar_interfaz(False)
                elif 264 <= y <= 290:
                    tocando_ui = True
                    if x < 76:
                        idx = min(2, max(0, (x - 4) // 24))
                        grosor = (2, 4, 8)[idx]
                        borrador = False
                        dibujar_interfaz(False)
                    elif x < 123:
                        dibujar_interfaz(True)
                    else:
                        # Guardar dibujo en /sd/fotos/
                        try:
                            carpeta = "/sd/fotos" if sd_ok else "/"
                            nom = f"{carpeta}/dibujo_{int(time.time())}.raw"
                            with open(nom, "wb") as f:
                                f.write(lcd.buffer)
                            lcd.fill_rect(26, 140, 120, 28, ESMERALDA)
                            lcd.text("GUARDADO EN SD", 30, 150, NEGRO)
                            lcd.show()
                            time.sleep_ms(600)
                        except Exception:
                            pass
                        dibujar_interfaz(False)
                else:
                    tocando_ui = False

            # Dibujar en el lienzo central (y=52 a y=262)
            if not tocando_ui and 52 <= y <= 262:
                col_dib = NEGRO if borrador else color_act
                rad = 8 if borrador else grosor
                if prev_x is not None and 52 <= prev_y <= 262:
                    # Trazar línea continua entre el punto anterior y el actual
                    pasos = max(abs(x - prev_x), abs(y - prev_y), 1)
                    for s in range(pasos + 1):
                        px = int(prev_x + (x - prev_x) * s / pasos)
                        py = int(prev_y + (y - prev_y) * s / pasos)
                        lcd.fill_rect(px - rad // 2, py - rad // 2, rad, rad, col_dib)
                else:
                    lcd.fill_rect(x - rad // 2, y - rad // 2, rad, rad, col_dib)
                lcd.show()

            prev_x, prev_y = x, y
        else:
            prev_x, prev_y = None, None
            tocando_ui = False
        time.sleep_ms(8)
