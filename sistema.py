from ui import *
import machine, gc, os, esp32, time

NOMBRE = "Sistema"
COLOR  = CIAN
ICONO  = "chip"

def run(lcd, touch, sd_ok):
    ultimo_refresco = 0
    tocando_antes = False

    while True:
        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, ultimo_refresco) > 1500:
            gc.collect()
            freq = machine.freq() // 1_000_000
            temp = esp32.mcu_temperature()

            ram_libre = gc.mem_free()
            ram_usada = gc.mem_alloc()
            ram_total = ram_libre + ram_usada

            st_flash = os.statvfs("/")
            flash_total = (st_flash[0] * st_flash[2]) / (1024 * 1024)
            flash_libre = (st_flash[0] * st_flash[3]) / (1024 * 1024)
            flash_usada = flash_total - flash_libre

            lcd.fill(FONDO)
            barra_estado(lcd, sd_ok)

            # 1. CPU y Temperatura
            lcd.text("CPU: ESP32-S3 240MHz", 8, 30, AMARILLO)
            lcd.text(f"Temp Chip: {temp} C", 8, 44, BLANCO)
            barra_progreso(lcd, 8, 56, 156, 10, temp / 85.0, NARANJA)

            # 2. RAM + PSRAM
            lcd.text(f"PSRAM: {ram_usada/1024:.0f}/{ram_total/1024:.0f} KB", 8, 76, CIAN)
            lcd.text(f"Libre: {ram_libre/(1024*1024):.2f} MB", 8, 90, GRIS)
            barra_progreso(lcd, 8, 102, 156, 12, ram_usada / ram_total, AZUL)

            # 3. Memoria Flash interna
            lcd.text(f"Flash: {flash_usada:.1f}/{flash_total:.1f} MB", 8, 124, ESMERALDA)
            lcd.text(f"Libre: {flash_libre:.1f} MB", 8, 138, GRIS)
            barra_progreso(lcd, 8, 150, 156, 12, flash_usada / flash_total, ESMERALDA)

            # 4. Tarjeta MicroSD
            if sd_ok:
                st_sd = os.statvfs("/sd")
                sd_tot = (st_sd[0] * st_sd[2]) / (1024**3)
                sd_lib = (st_sd[0] * st_sd[3]) / (1024**3)
                sd_usa = sd_tot - sd_lib
                lcd.text(f"MicroSD: {sd_usa:.2f}/{sd_tot:.2f}GB", 8, 172, INDIGO)
                lcd.text(f"Libre: {sd_lib:.2f} GB", 8, 186, GRIS)
                barra_progreso(lcd, 8, 198, 156, 12, sd_usa / sd_tot, INDIGO)
            else:
                lcd.text("MicroSD: No insertada", 8, 178, ROJO)

            # Pie técnico
            lcd.hline(8, 222, 156, BORDE)
            lcd.text(f"MPy {os.uname().release}", 8, 232, GRIS)
            lcd.text("LCD 172x320 IPS", 8, 246, GRIS)

            barra_android(lcd)
            lcd.show()
            ultimo_refresco = ahora

        pos = touch.get_touch()
        if pos and not tocando_antes and toque_home(*pos):
            return
        tocando_antes = bool(pos)
        time.sleep_ms(15)
