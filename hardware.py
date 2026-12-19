from jd9853 import JD9853
import machine, gc, os, esp32, time

lcd = JD9853()

# Colores RGB565 (bytes invertidos para SPI)
NEGRO = 0x0000
BLANCO = 0xFFFF
GRIS = 0x18C6
AZUL_OSC = 0x1000
CIAN = 0xFF07
VERDE = 0xE007
AMARILLO = 0xE0FF
NARANJA = 0x20FD

def dibujar_info():
    gc.collect()
    
    # 1. Datos de CPU y Temperatura (en Celsius directo)
    freq_mhz = machine.freq() // 1_000_000
    temp_c = esp32.mcu_temperature()
    
    # 2. Datos de RAM + PSRAM (en KB y MB)
    ram_libre = gc.mem_free()
    ram_usada = gc.mem_alloc()
    ram_total = ram_libre + ram_usada
    
    # 3. Datos de Almacenamiento Flash (en MB)
    stat = os.statvfs('/')
    flash_total = (stat[0] * stat[2]) / (1024 * 1024)
    flash_libre = (stat[0] * stat[3]) / (1024 * 1024)
    
    # --- DIBUJAR EN PANTALLA (172x320) ---
    lcd.fill(NEGRO)
    
    # Cabecera
    lcd.fill_rect(0, 0, 172, 32, AZUL_OSC)
    lcd.text("INFO SISTEMA", 38, 12, CIAN)
    
    # Bloque 1: Procesador
    lcd.text("CPU:", 10, 44, AMARILLO)
    lcd.text("ESP32-S3 Dual", 10, 58, BLANCO)
    lcd.text(f"Reloj: {freq_mhz} MHz", 10, 72, BLANCO)
    lcd.text(f"Temp:  {temp_c} C", 10, 86, NARANJA)
    lcd.hline(10, 102, 152, GRIS)
    
    # Bloque 2: RAM + PSRAM
    lcd.text("RAM + PSRAM:", 10, 112, VERDE)
    lcd.text(f"Total: {ram_total / 1024:.0f} KB", 10, 128, BLANCO)
    lcd.text(f"       ({ram_total / (1024*1024):.2f} MB)", 10, 140, CIAN)
    lcd.text(f"Libre: {ram_libre / 1024:.0f} KB", 10, 156, BLANCO)
    lcd.text(f"Usada: {ram_usada / 1024:.0f} KB", 10, 170, BLANCO)
    
    # Barra visual de uso de RAM
    porcentaje_ram = ram_usada / ram_total
    lcd.rect(10, 185, 152, 12, BLANCO)
    ancho_barra = max(2, int(148 * porcentaje_ram))
    lcd.fill_rect(12, 187, ancho_barra, 8, VERDE)
    lcd.hline(10, 206, 152, GRIS)
    
    # Bloque 3: Memoria Flash (Disco)
    lcd.text("FLASH (DISCO):", 10, 216, AMARILLO)
    lcd.text(f"Total: {flash_total:.1f} MB", 10, 232, BLANCO)
    lcd.text(f"Libre: {flash_libre:.1f} MB", 10, 246, BLANCO)
    lcd.hline(10, 262, 152, GRIS)
    
    # Pie: Pantalla y Versión
    lcd.text("LCD: 172x320 IPS", 10, 274, CIAN)
    lcd.text(f"MPy: {os.uname().release}", 10, 290, GRIS)
    
    lcd.show()

while True:
    dibujar_info()
    time.sleep(2)
