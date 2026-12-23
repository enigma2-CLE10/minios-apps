from ui import *
import network, time

NOMBRE = "Radar WiFi"
ICONO_RAW = "/iconos/radar_wifi.raw"
COLOR = CIAN

def run(lcd, touch, sd_ok):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    vista = 0  # 0 = Lista con barras de señal, 1 = Gráfico de canales (1-13)
    redes = []

    def escanear():
        nonlocal redes
        try:
            brutas = wlan.scan()
        except Exception:
            brutas = []

        limpias = []
        vistos = set()
        for r in sorted(brutas, key=lambda x: x[3], reverse=True):
            ssid = r[0].decode("utf-8", "ignore").strip() or "[Oculta]"
            canal = r[2]
            rssi = r[3]
            if ssid not in vistos:
                vistos.add(ssid)
                limpias.append((ssid, canal, rssi))
        redes = limpias

    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok, wlan.isconnected())

        # Pestañas superiores: [SENAL] y [CANALES]
        lcd.fill_rect(4, 24, 80, 22, AZUL if vista == 0 else TARJETA)
        lcd.text("SENAL", 24, 31, BLANCO)
        lcd.fill_rect(88, 24, 80, 22, AZUL if vista == 1 else TARJETA)
        lcd.text("CANALES", 100, 31, BLANCO)

        if vista == 0:
            if not redes:
                lcd.text("Escaneando...", 34, 140, CIAN)
            for i, (ssid, canal, rssi) in enumerate(redes[:6]):
                y = 52 + i * 39
                lcd.fill_rect(6, y, 160, 35, TARJETA)
                # Convertir RSSI (-95 dBm a -35 dBm) en porcentaje 0.0 - 1.0
                pct = max(0.05, min(1.0, (rssi + 95) / 60.0))
                col = ESMERALDA if rssi > -62 else (AMARILLO if rssi > -78 else ROJO)

                lcd.text(ssid[:13], 10, y + 5, BLANCO)
                lcd.text(f"CH{canal}", 126, y + 5, CIAN)
                lcd.text(f"{rssi}dBm", 10, y + 19, col)
                barra_progreso(lcd, 72, y + 18, 88, 10, pct, col)
        else:
            # Gráfico de espectro de canales Wi-Fi (1 al 13)
            lcd.text("Ocupacion Canales:", 8, 52, AMARILLO)
            base_y = 248
            lcd.hline(12, base_y, 152, BORDE)

            # Dibujar números de canales clave
            for ch in (1, 6, 11, 13):
                cx = 14 + (ch - 1) * 12
                lcd.text(str(ch), cx - 3, base_y + 6, GRIS)

            # Dibujar curvas triangulares por cada red detectada
            colores_red = [CIAN, ESMERALDA, AMARILLO, NARANJA, INDIGO, ROJO]
            for idx, (ssid, canal, rssi) in enumerate(redes[:8]):
                if 1 <= canal <= 13:
                    cx = 14 + (canal - 1) * 12
                    altura = int(max(15, min(175, ((rssi + 95) / 60.0) * 175)))
                    top_y = base_y - altura
                    col = colores_red[idx % len(colores_red)]
                    # Campana de ancho de canal (22 MHz -> +-2 canales)
                    lcd.line(max(12, cx - 22), base_y, cx, top_y, col)
                    lcd.line(cx, top_y, min(164, cx + 22), base_y, col)
                    lcd.text(ssid[:6], max(12, cx - 18), max(66, top_y - 10), col)

            lcd.text(f"Total redes: {len(redes)}", 10, 272, GRIS)

        barra_android(lcd)
        lcd.show()

    dibujar()
    escanear()
    dibujar()

    ultimo_scan = time.ticks_ms()
    inicio_x, inicio_y, last_x = None, None, None

    while True:
        ahora = time.ticks_ms()
        # Actualizar escaneo cada 3.5 segundos en vivo
        if time.ticks_diff(ahora, ultimo_scan) > 3500:
            escanear()
            dibujar()
            ultimo_scan = time.ticks_ms()

        pos = touch.get_touch()
        if pos:
            x, y = pos
            if inicio_x is None:
                inicio_x, inicio_y = x, y
            last_x = x
        else:
            if inicio_x is not None and last_x is not None:
                dx = last_x - inicio_x
                if abs(dx) > 30:
                    vista = 1 - vista
                    dibujar()
                elif toque_home(inicio_x, inicio_y):
                    return
                elif 22 <= inicio_y <= 48:
                    vista = 0 if inicio_x < 86 else 1
                    dibujar()
            inicio_x, inicio_y, last_x = None, None, None
        time.sleep_ms(15)
