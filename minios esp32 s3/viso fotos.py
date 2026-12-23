from jd9853 import JD9853
from axs5106l import AXS5106L
from sd_montar import montar_sd
import os, time

lcd = JD9853()
touch = AXS5106L()

NEGRO = 0x0000
BLANCO = 0xFFFF
VERDE = 0xE007
ROJO = 0x00F8
CIAN = 0xFF07

def mensaje(linea1, linea2="", color=BLANCO):
    lcd.fill(NEGRO)
    lcd.text(linea1, 12, 140, color)
    if linea2:
        lcd.text(linea2, 12, 160, CIAN)
    lcd.show()

ok, total, _ = montar_sd()
if not ok:
    mensaje("Error en SD", "Revisa tarjeta", ROJO)
    while True:
        time.sleep(1)

try:
    fotos = sorted(["/sd/fotos/" + f for f in os.listdir("/sd/fotos") if f.endswith(".raw")])
except Exception:
    fotos = []

if not fotos:
    mensaje("Sin fotos .raw", "Ponlas en /fotos", ROJO)
    while True:
        time.sleep(1)

def mostrar_foto(indice):
    with open(fotos[indice], "rb") as f:
        f.readinto(lcd.buffer)
    lcd.show()

indice = 0
auto_play = False
ultimo_cambio = time.ticks_ms()

inicio_toque = None
fin_toque = None

mostrar_foto(indice)

while True:
    pos = touch.get_touch()
    ahora = time.ticks_ms()
    
    if pos:
        if inicio_toque is None:
            inicio_toque = pos
        fin_toque = pos
    else:
        # Ejecutamos la acción SOLO cuando levantas el dedo de la pantalla
        if inicio_toque is not None and fin_toque is not None:
            dx = fin_toque[0] - inicio_toque[0]
            
            # 1. ¿Has deslizado el dedo más de 30 píxeles?
            if dx < -30:
                indice = (indice + 1) % len(fotos)
                mostrar_foto(indice)
                ultimo_cambio = ahora
            elif dx > 30:
                indice = (indice - 1) % len(fotos)
                mostrar_foto(indice)
                ultimo_cambio = ahora
            else:
                # 2. Si no has deslizado, ha sido un toque quieto (tap)
                x, y = inicio_toque
                if y < 45:
                    # Toque en la parte superior -> Activa/Desactiva pase automático
                    auto_play = not auto_play
                    lcd.fill_rect(36, 10, 100, 22, NEGRO)
                    lcd.text("AUTO: ON" if auto_play else "AUTO: OFF", 50, 17, VERDE if auto_play else ROJO)
                    lcd.show()
                    time.sleep_ms(700)
                    mostrar_foto(indice)
                    ultimo_cambio = time.ticks_ms()
                elif x > 110:
                    indice = (indice + 1) % len(fotos)
                    mostrar_foto(indice)
                    ultimo_cambio = ahora
                elif x < 62:
                    indice = (indice - 1) % len(fotos)
                    mostrar_foto(indice)
                    ultimo_cambio = ahora
                    
        inicio_toque = None
        fin_toque = None
        
    if auto_play and time.ticks_diff(ahora, ultimo_cambio) > 5000:
        indice = (indice + 1) % len(fotos)
        mostrar_foto(indice)
        ultimo_cambio = ahora
        
    time.sleep_ms(10)
