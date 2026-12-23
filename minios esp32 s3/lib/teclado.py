from ui import *
import time, framebuf

PAGINAS = [
    ["abcd", "efgh", "ijkl", "mnop"],
    ["qrst", "uvwx", "yz01", "2345"],
    ["6789", ".-_/", "@:?!", "#$%&"]
]

_buf_char = bytearray(8 * 8 * 2)
_fb_char = framebuf.FrameBuffer(_buf_char, 8, 8, framebuf.RGB565)

def dibujar_char_escala(lcd, char, x0, y0, color, escala=2):
    _fb_char.fill(0)
    _fb_char.text(char, 0, 0, 0xFFFF)
    for y in range(8):
        for x in range(8):
            if _fb_char.pixel(x, y) != 0:
                if escala == 2:
                    lcd.fill_rect(x0 + x * 2, y0 + y * 2, 2, 2, color)
                else:
                    # Escala 1.5x (12x12 px) ideal para el cuadro de texto
                    px = x0 + (x * 3) // 2
                    py = y0 + (y * 3) // 2
                    lcd.fill_rect(px, py, 2, 2, color)

def pedir_texto(lcd, touch, titulo="Escribir:", inicial=""):
    texto = inicial
    pag = 0
    mayus = False
    tocando_antes = True

    def dibujar():
        lcd.fill_rect(0, 56, 172, 264, NEGRO)
        lcd.hline(0, 56, 172, AZUL)
        lcd.text(titulo[:20], 6, 62, CIAN)
        
        # Caja de texto con letras grandes (12x12 px, caben 13 visibles)
        lcd.fill_rect(4, 78, 164, 32, TARJETA)
        lcd.rect(4, 78, 164, 32, BORDE)
        visible = texto[-12:] + "_"
        for idx, ch in enumerate(visible):
            dibujar_char_escala(lcd, ch, 8 + idx * 12, 88, BLANCO, escala=1.5)

        filas = PAGINAS[pag]
        for f_idx, fila in enumerate(filas):
            y = 116 + f_idx * 40
            for c_idx, char in enumerate(fila):
                x = 4 + c_idx * 42
                letra = char.upper() if (mayus and pag < 2) else char
                lcd.fill_rect(x, y, 38, 36, TARJETA)
                lcd.rect(x, y, 38, 36, BORDE)
                dibujar_char_escala(lcd, letra, x + 11, y + 10, BLANCO, escala=2)

        y_bot = 280
        lcd.fill_rect(2, y_bot, 34, 36, INDIGO)
        lcd.text(f"{pag+1}/3", 6, y_bot + 14, BLANCO)

        lcd.fill_rect(38, y_bot, 28, 36, AZUL if mayus else TARJETA)
        lcd.text("MAY", 40, y_bot + 14, BLANCO)

        lcd.fill_rect(68, y_bot, 38, 36, TARJETA)
        lcd.text("SPC", 75, y_bot + 14, GRIS)

        lcd.fill_rect(108, y_bot, 30, 36, ROJO)
        lcd.text("<-", 115, y_bot + 14, BLANCO)

        lcd.fill_rect(140, y_bot, 30, 36, ESMERALDA)
        lcd.text("OK", 147, y_bot + 14, NEGRO)
        lcd.show()

    dibujar()

    while True:
        pos = touch.get_touch()
        if pos and not tocando_antes:
            x, y = pos
            if 116 <= y < 276:
                f_idx = (y - 116) // 40
                c_idx = min(3, max(0, (x - 4) // 42))
                if 0 <= f_idx < 4:
                    char = PAGINAS[pag][f_idx][c_idx]
                    if mayus and pag < 2:
                        char = char.upper()
                    texto += char
                    dibujar()
            elif y >= 278:
                if x < 37:
                    pag = (pag + 1) % 3
                elif x < 67:
                    mayus = not mayus
                elif x < 107:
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
