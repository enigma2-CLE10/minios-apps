from ui import *
import time

FILAS_LETRAS = [
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm./"
]

FILAS_NUMS = [
    "1234567890",
    "-_:;()$&@",
    "?!'\"+=*/\\"
]

def pedir_texto(lcd, touch, titulo="Escribir:", inicial=""):
    texto = inicial
    modo_num = False
    mayus = False
    tocando_antes = True  # Evita capturar el toque que abrió el teclado

    def dibujar():
        lcd.fill_rect(0, 110, 172, 210, NEGRO)
        lcd.hline(0, 110, 172, AZUL)
        lcd.text(titulo[:20], 6, 116, CIAN)
        
        # Caja de texto (muestra los últimos 19 caracteres si es largo)
        lcd.fill_rect(4, 130, 164, 24, TARJETA)
        lcd.rect(4, 130, 164, 24, BORDE)
        visible = texto[-19:] + "_"
        lcd.text(visible, 8, 138, BLANCO)

        filas = FILAS_NUMS if modo_num else FILAS_LETRAS
        for f_idx, fila in enumerate(filas):
            y = 162 + f_idx * 34
            ancho_tecla = 172 // len(fila)
            for c_idx, char in enumerate(fila):
                x = c_idx * ancho_tecla
                letra = char.upper() if (mayus and not modo_num) else char
                lcd.fill_rect(x + 1, y, ancho_tecla - 2, 30, TARJETA)
                lcd.text(letra, x + (ancho_tecla // 2) - 4, y + 11, BLANCO)

        # Fila inferior: [123/ABC] [MAY] [ESPACIO] [DEL] [OK]
        y_bot = 266
        lcd.fill_rect(2, y_bot, 32, 30, INDIGO)
        lcd.text("ABC" if modo_num else "123", 6, y_bot + 11, BLANCO)

        lcd.fill_rect(36, y_bot, 26, 30, AZUL if mayus else TARJETA)
        lcd.text("^", 45, y_bot + 11, BLANCO)

        lcd.fill_rect(64, y_bot, 44, 30, TARJETA)
        lcd.text("SPC", 74, y_bot + 11, GRIS)

        lcd.fill_rect(110, y_bot, 28, 30, ROJO)
        lcd.text("<-", 116, y_bot + 11, BLANCO)

        lcd.fill_rect(140, y_bot, 30, 30, ESMERALDA)
        lcd.text("OK", 147, y_bot + 11, NEGRO)
        lcd.show()

    dibujar()

    while True:
        pos = touch.get_touch()
        if pos and not tocando_antes:
            x, y = pos
            filas = FILAS_NUMS if modo_num else FILAS_LETRAS
            
            if 162 <= y < 264:
                f_idx = (y - 162) // 34
                if 0 <= f_idx < len(filas):
                    fila = filas[f_idx]
                    ancho_tecla = 172 // len(fila)
                    c_idx = min(len(fila) - 1, x // ancho_tecla)
                    char = fila[c_idx]
                    if mayus and not modo_num:
                        char = char.upper()
                    texto += char
                    dibujar()
            elif 264 <= y <= 300:
                if x < 35:
                    modo_num = not modo_num
                elif x < 63:
                    mayus = not mayus
                elif x < 109:
                    texto += " "
                elif x < 139:
                    texto = texto[:-1]
                else:
                    return texto
                dibujar()
            tocando_antes = True
        elif not pos:
            tocando_antes = False
        time.sleep_ms(10)
