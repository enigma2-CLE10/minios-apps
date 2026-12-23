from ui import *
import time, math, gc, os, machine

NOMBRE = "Benchmark"
ICONO_RAW = "/iconos/benchmark.raw"
COLOR = ROJO

def test_pantalla_pixeles(lcd, touch):
    colores = [ROJO, ESMERALDA, AZUL, BLANCO, NEGRO]
    idx = 0
    lcd.fill(colores[idx])
    lcd.show()
    tocando = True

    while True:
        pos = touch.get_touch()
        if pos and not tocando:
            idx += 1
            if idx >= len(colores):
                return
            lcd.fill(colores[idx])
            lcd.show()
            tocando = True
        elif not pos:
            tocando = False
        time.sleep_ms(15)

def test_matriz_tactil(lcd, touch, sd_ok):
    # Cuadrícula de 4x6 celdas para comprobar todo el panel táctil
    celdas = [[False] * 4 for _ in range(6)]

    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.text("Toca todas las cajas", 6, 26, CIAN)
        for f in range(6):
            for c in range(4):
                x = 6 + c * 41
                y = 44 + f * 40
                col = ESMERALDA if celdas[f][c] else TARJETA
                lcd.fill_rect(x, y, 37, 36, col)
                lcd.rect(x, y, 37, 36, BORDE)
        barra_android(lcd)
        lcd.show()

    dibujar()
    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if toque_home(x, y):
                return
            if 44 <= y <= 284 and 6 <= x <= 170:
                f = min(5, (y - 44) // 40)
                c = min(3, (x - 6) // 41)
                if not celdas[f][c]:
                    celdas[f][c] = True
                    dibujar()
        time.sleep_ms(10)
def ejecutar_benchmark(lcd, touch, sd_ok):
    def progreso(paso, titulo):
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.text("EJECUTANDO TEST", 24, 42, AMARILLO)
        lcd.text(titulo, 16, 85, CIAN)
        barra_progreso(lcd, 14, 110, 144, 16, paso / 4.0, AZUL)
        lcd.show()

    # 1. TEST CPU (Cálculo matemático y primos)
    progreso(0.5, "1/4 CPU (Primos)...")
    t0 = time.ticks_ms()
    primos = 0
    for n in range(2, 2500):
        es_p = True
        lim = int(math.sqrt(n)) + 1
        for d in range(2, lim):
            if n % d == 0:
                es_p = False
                break
        if es_p:
            primos += 1
    ms_cpu = max(1, time.ticks_diff(time.ticks_ms(), t0))
    pts_cpu = int(150000 / ms_cpu)

    # 2. TEST PSRAM (Reserva y transferencia en los 8 MB)
    progreso(1.5, "2/4 PSRAM (2 MB)...")
    gc.collect()
    t0 = time.ticks_ms()
    bloque = bytearray(1024 * 1024)  # 1 MB en PSRAM
    for i in range(0, len(bloque), 64):
        bloque[i] = 0xAA
    copia = bytearray(bloque)
    del bloque, copia
    gc.collect()
    ms_ram = max(1, time.ticks_diff(time.ticks_ms(), t0))
    pts_ram = int(80000 / ms_ram)

    # 3. TEST GPU / PANTALLA SPI (40 fotogramas de estrés gráfico)
    progreso(2.5, "3/4 Pantalla SPI...")
    t0 = time.ticks_ms()
    for f in range(40):
        lcd.fill(NEGRO)
        lcd.fill_rect((f * 3) % 120, 40, 50, 50, AZUL)
        lcd.line(0, 20, 171, 280 - f * 4, CIAN)
        lcd.ellipse(86, 160, 20 + (f % 40), 20 + (f % 40), ESMERALDA, False)
        lcd.show()
    ms_gpu = max(1, time.ticks_diff(time.ticks_ms(), t0))
    fps_gpu = int((40 * 1000) / ms_gpu)
    pts_gpu = fps_gpu * 25

    # 4. TEST TARJETA MICROSD (Escritura y lectura de 256 KB)
    progreso(3.5, "4/4 MicroSD I/O...")
    if sd_ok:
        try:
            datos_sd = bytearray(32768)  # 32 KB
            t0 = time.ticks_ms()
            with open("/sd/_bench.tmp", "wb") as f:
                for _ in range(8):  # 256 KB
                    f.write(datos_sd)
            with open("/sd/_bench.tmp", "rb") as f:
                while f.read(32768):
                    pass
            os.remove("/sd/_bench.tmp")
            ms_sd = max(1, time.ticks_diff(time.ticks_ms(), t0))
            pts_sd = int(120000 / ms_sd)
        except Exception:
            pts_sd = 0
    else:
        pts_sd = 0

    total_pts = pts_cpu + pts_ram + pts_gpu + pts_sd
    freq = machine.freq() // 1_000_000

    # Mostrar pantalla de resultados finales
    lcd.fill(FONDO)
    barra_estado(lcd, sd_ok)
    lcd.fill_rect(8, 28, 156, 48, TARJETA)
    lcd.rect(8, 28, 156, 48, ESMERALDA)
    lcd.text(f"PUNTOS ({freq}MHz):", 16, 35, GRIS)
    dibujar_texto_ui(lcd, str(total_pts), 16, 52, ESMERALDA, nivel=3)

    lcd.text(f"CPU:   {pts_cpu} pts", 12, 92, AMARILLO)
    lcd.text(f"PSRAM: {pts_ram} pts", 12, 114, CIAN)
    lcd.text(f"GPU:   {pts_gpu} ({fps_gpu}fps)", 12, 136, AZUL)
    lcd.text(f"SD:    {pts_sd} pts" if sd_ok else "SD:    Sin tarjeta", 12, 158, INDIGO)

    lcd.fill_rect(12, 236, 148, 36, AZUL)
    lcd.text("REPETIR TEST", 38, 250, BLANCO)
    barra_android(lcd)
    lcd.show()

    tocando = True
    while True:
        pos = touch.get_touch()
        if pos and not tocando:
            x, y = pos
            if toque_home(x, y):
                return
            if 236 <= y <= 272:
                ejecutar_benchmark(lcd, touch, sd_ok)
                return
            tocando = True
        elif not pos:
            tocando = False
        time.sleep_ms(15)

def run(lcd, touch, sd_ok):
    def dibujar_menu():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.text("TESTS HARDWARE", 26, 32, AMARILLO)

        botones = [
            ("Benchmark Total", AZUL, "CPU, RAM, GPU y SD"),
            ("Test Pantalla", ESMERALDA, "Colores y pixeles"),
            ("Test Tactil", INDIGO, "Cuadricula 24 zonas")
        ]
        for i, (tit, col, sub) in enumerate(botones):
            y = 58 + i * 70
            lcd.fill_rect(8, y, 156, 58, TARJETA)
            lcd.rect(8, y, 156, 58, col)
            lcd.text(tit, 16, y + 12, col)
            lcd.text(sub, 16, y + 32, GRIS)

        barra_android(lcd)
        lcd.show()

    dibujar_menu()
    tocando = False

    while True:
        pos = touch.get_touch()
        if pos and not tocando:
            x, y = pos
            if toque_home(x, y):
                return
            if 58 <= y <= 116:
                ejecutar_benchmark(lcd, touch, sd_ok)
                dibujar_menu()
            elif 128 <= y <= 186:
                test_pantalla_pixeles(lcd, touch)
                dibujar_menu()
            elif 198 <= y <= 256:
                test_matriz_tactil(lcd, touch, sd_ok)
                dibujar_menu()
            tocando = True
        elif not pos:
            tocando = False
        time.sleep_ms(15)
