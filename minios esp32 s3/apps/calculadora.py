from ui import *
import time

NOMBRE = "Calc"
ICONO_RAW = "/iconos/calculadora.raw"
COLOR = NARANJA

TECLAS = [
    ["C", "<-", "/", "*"],
    ["7", "8",  "9", "-"],
    ["4", "5",  "6", "+"],
    ["1", "2",  "3", "="],
    ["0", ".",  "00", "="]
]

def run(lcd, touch, sd_ok):
    expresion = ""
    resultado = "0"

    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)

        # Pantalla de la calculadora
        lcd.fill_rect(6, 26, 160, 56, NEGRO)
        lcd.rect(6, 26, 160, 56, BORDE)
        lcd.text(expresion[-18:], 12, 34, GRIS)
        dibujar_texto_ui(lcd, str(resultado)[-10:], 12, 54, BLANCO, nivel=3)

        # Cuadrícula de botones grandes (4 columnas x 5 filas)
        for f in range(5):
            for c in range(4):
                # Fusionar visualmente el botón "=" en las dos filas inferiores de la derecha
                if f == 4 and c == 3:
                    continue
                x = 6 + c * 41
                y = 88 + f * 40
                alto = 76 if (f == 3 and c == 3) else 36
                etiqueta = TECLAS[f][c]

                if etiqueta == "=":
                    color_btn = ESMERALDA
                    color_txt = NEGRO
                elif etiqueta in ("C", "<-"):
                    color_btn = ROJO
                    color_txt = BLANCO
                elif etiqueta in ("/", "*", "-", "+"):
                    color_btn = AZUL
                    color_txt = BLANCO
                else:
                    color_btn = TARJETA
                    color_txt = BLANCO

                lcd.fill_rect(x, y, 37, alto, color_btn)
                lcd.rect(x, y, 37, alto, BORDE)
                off_x = 14 if len(etiqueta) == 1 else 10
                off_y = (alto // 2) - 4
                lcd.text(etiqueta, x + off_x, y + off_y, color_txt)

        barra_android(lcd)
        lcd.show()

    dibujar()
    tocando = False

    while True:
        pos = touch.get_touch()
        if pos and not tocando:
            x, y = pos
            if toque_home(x, y):
                return
            if 88 <= y <= 288 and 6 <= x <= 170:
                f = min(4, (y - 88) // 40)
                c = min(3, (x - 6) // 41)
                t = TECLAS[f][c]

                if t == "C":
                    expresion = ""
                    resultado = "0"
                elif t == "<-":
                    expresion = expresion[:-1]
                    resultado = expresion if expresion else "0"
                elif t == "=":
                    try:
                        # Evitar ceros a la izquierda que dan SyntaxError en Python
                        val = eval(expresion)
                        if isinstance(val, float) and val.is_integer():
                            val = int(val)
                        elif isinstance(val, float):
                            val = round(val, 5)
                        resultado = str(val)
                        expresion = resultado
                    except Exception:
                        resultado = "Error"
                        expresion = ""
                else:
                    if resultado == "Error":
                        expresion = ""
                    expresion += t
                    resultado = expresion
                dibujar()
            tocando = True
        elif not pos:
            tocando = False
        time.sleep_ms(12)
