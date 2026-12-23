from machine import Pin, PWM
import machine, gc, os, time, esp32

_bl = PWM(Pin(46), freq=1000)
_bl.duty_u16(0)

from jd9853 import JD9853

lcd = JD9853()
lcd.fill(0)
lcd.show()
_bl.duty_u16(65535)

_lineas = []

def _log(texto, color=0xFFFF):
    _lineas.append((texto[:20], color))
    lcd.fill(0)
    lcd.text("MiniOS v2.4", 4, 6, 0xFFFF)
    lcd.text("ESP32-S3 // 240MHz", 4, 18, 0xFFFF)
    lcd.hline(0, 30, 172, 0xFFFF)
    for idx, (lin, col) in enumerate(_lineas[-15:]):
        lcd.text(lin, 4, 38 + idx * 17, col)
    lcd.show()
    time.sleep_ms(95)

gc.collect()
_log("C:\\> BOOT.SYS")
_log(f"CPU : {machine.freq() // 1000000} MHz OK")
_log(f"RAM : {gc.mem_free() // 1024} KB libre")
_log(f"TEMP: {esp32.mcu_temperature()} C")

try:
    raiz = os.listdir("/")
    _log(f"FS  : {len(raiz)} entradas")
except Exception:
    _log("FS  : error lectura")

try:
    apps = [a for a in os.listdir("/apps") if a.endswith(".py")]
    _log(f"APPS: {len(apps)} en /apps")
except Exception:
    _log("APPS: sin carpeta")

_log("EXEC MAIN.PY...")
time.sleep_ms(300)
