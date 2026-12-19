from ui import *
import time

NOMBRE = "Linterna"
COLOR  = NARANJA
ICONO  = "luz"

def run(lcd, touch, sd_ok):
    lcd.fill(rgb(255, 255, 255))
    barra_android(lcd)
    lcd.show()
    tocando_antes = False
    while True:
        pos = touch.get_touch()
        if pos and not tocando_antes and toque_home(*pos):
            return
        tocando_antes = bool(pos)
        time.sleep_ms(20)
