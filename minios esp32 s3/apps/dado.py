from ui import *
import random, time

NOMBRE = "Dado"
COLOR = ROJO

def run(lcd, touch, sd_ok):
    num = 6
    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.fill_rect(36, 95, 100, 100, BLANCO)
        lcd.rect(36, 95, 100, 100, AZUL)
        dibujar_texto_ui(lcd, str(num), 78, 136, NEGRO, nivel=3)
        lcd.text("Toca para tirar", 26, 215, CIAN)
        barra_android(lcd)
        lcd.show()

    dibujar()
    tocando = False
    while True:
        pos = touch.get_touch()
        if pos and not tocando:
            if toque_home(*pos):
                return
            for _ in range(8):
                num = random.randint(1, 6)
                dibujar()
                time.sleep_ms(45)
            tocando = True
        elif not pos:
            tocando = False
        time.sleep_ms(15)
