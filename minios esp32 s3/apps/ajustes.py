from ui import *
from teclado import pedir_texto
from fondos import obtener_fondo
import network, ntptime, machine, bluetooth, os, time

NOMBRE = "Ajustes"
ICONO_RAW = "/iconos/ajustes.raw"
COLOR = INDIGO

def ajustar_hora_manual(lcd, touch, sd_ok):
    t = list(time.localtime())
    vals = [t[0], t[1], t[2], t[3], t[4]]
    etiquetas = ["Anio", "Mes", "Dia", "Hora", "Min"]
    limites = [(2024, 2040), (1, 12), (1, 31), (0, 23), (0, 59)]

    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.text("HORA MANUAL", 38, 28, CIAN)

        for i in range(5):
            y = 50 + i * 38
            lcd.fill_rect(8, y, 156, 32, TARJETA)
            lcd.rect(8, y, 156, 32, BORDE)
            lcd.text(etiquetas[i], 14, y + 12, GRIS)

            lcd.fill_rect(64, y + 4, 26, 24, ROJO)
            lcd.text("-", 73, y + 12, BLANCO)

            txt_v = f"{vals[i]:02d}" if i > 0 else str(vals[i])
            lcd.text(txt_v, 96 if i > 0 else 92, y + 12, BLANCO)

            lcd.fill_rect(132, y + 4, 26, 24, ESMERALDA)
            lcd.text("+", 141, y + 12, NEGRO)

        lcd.fill_rect(12, 246, 148, 36, AZUL)
        lcd.text("GUARDAR HORA", 36, 260, BLANCO)
        barra_android(lcd)
        lcd.show()

    dibujar()
    while touch.get_touch() is not None:
        time.sleep_ms(10)

    tocando = False
    while True:
        pos = touch.get_touch()
        if pos and not tocando:
            x, y = pos
            if toque_home(x, y):
                return
            if 50 <= y <= 236:
                idx = (y - 50) // 38
                if 0 <= idx < 5:
                    mn, mx = limites[idx]
                    if 62 <= x <= 92:
                        vals[idx] = mx if vals[idx] <= mn else vals[idx] - 1
                        dibujar()
                    elif 130 <= x <= 162:
                        vals[idx] = mn if vals[idx] >= mx else vals[idx] + 1
                        dibujar()
            elif 246 <= y <= 282:
                machine.RTC().datetime((vals[0], vals[1], vals[2], 0, vals[3], vals[4], 0, 0))
                lcd.fill_rect(26, 130, 120, 32, ESMERALDA)
                lcd.text("HORA GUARDADA", 34, 142, NEGRO)
                lcd.show()
                time.sleep_ms(650)
                return
            tocando = True
        elif not pos:
            tocando = False
        time.sleep_ms(15)

def menu_personalizacion(lcd, touch, cfg, sd_ok):
    opciones_sys = [
        ("Apple Indigo (Oscuro)", "sys_oscuro1", INDIGO),
        ("Apple Ambar (Oscuro)",  "sys_oscuro2", NARANJA),
        ("Apple Pastel (Claro)",  "sys_claro1",  CIAN),
        ("Apple Menta (Claro)",   "sys_claro2",  ESMERALDA),
    ]

    def elegir_foto_sd():
        try:
            fotos = sorted([f for f in os.listdir("/sd/fotos") if f.endswith(".raw")])
        except Exception:
            fotos = []
        scroll = 0

        def dibujar_fotos():
            lcd.fill(FONDO)
            barra_estado(lcd, sd_ok)
            lcd.text("Elige foto fondo:", 8, 28, AMARILLO)
            if not fotos:
                lcd.text("Sin fotos en SD", 24, 140, ROJO)
            for i, f in enumerate(fotos[scroll:scroll + 7]):
                y = 48 + i * 32
                lcd.fill_rect(6, y, 160, 28, TARJETA)
                lcd.rect(6, y, 160, 28, BORDE)
                lcd.text(f[:-4][:18], 12, y + 10, BLANCO)
            dibujar_scrollbar(lcd, 48, 224, len(fotos), 7, scroll)
            barra_android(lcd)
            lcd.show()

        dibujar_fotos()
        while touch.get_touch() is not None:
            time.sleep_ms(10)

        ini_y, last_y = None, None
        while True:
            pos = touch.get_touch()
            if pos:
                if ini_y is None:
                    ini_y = pos[1]
                last_y = pos[1]
            else:
                if ini_y is not None and last_y is not None:
                    dy = last_y - ini_y
                    if abs(dy) > 25:
                        if dy < 0 and scroll + 7 < len(fotos):
                            scroll += 1
                        elif dy > 0 and scroll > 0:
                            scroll -= 1
                        dibujar_fotos()
                    else:
                        if toque_home(80, ini_y):
                            return None
                        if 48 <= ini_y <= 272 and fotos:
                            idx = scroll + (ini_y - 48) // 32
                            if idx < len(fotos):
                                return "/sd/fotos/" + fotos[idx]
                ini_y, last_y = None, None
            time.sleep_ms(15)

    def dibujar():
        actual = cfg.get("fondo", "sys_oscuro1")
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.text("PERSONALIZACION", 18, 28, CIAN)
        lcd.text("Fondo de pantalla:", 8, 46, GRIS)

        for i, (nombre, fid, col) in enumerate(opciones_sys):
            y = 64 + i * 36
            activo = (actual == fid)
            lcd.fill_rect(6, y, 160, 31, TARJETA)
            lcd.rect(6, y, 160, 31, ESMERALDA if activo else BORDE)
            lcd.fill_rect(12, y + 7, 16, 17, col)
            lcd.text(nombre[:15], 34, y + 12, BLANCO)

        es_foto = actual.startswith("/")
        lcd.fill_rect(6, 214, 160, 38, AZUL if es_foto else TARJETA)
        lcd.rect(6, 214, 160, 38, ESMERALDA if es_foto else AZUL)
        lcd.text("Foto propia (SD)", 22, 229, BLANCO)

        barra_android(lcd)
        lcd.show()

    dibujar()
    while touch.get_touch() is not None:
        time.sleep_ms(10)

    tocando = False
    while True:
        pos = touch.get_touch()
        if pos and not tocando:
            x, y = pos
            if toque_home(x, y):
                return
            if 64 <= y <= 204:
                idx = (y - 64) // 36
                if idx < len(opciones_sys):
                    fid = opciones_sys[idx][1]
                    cfg["fondo"] = fid
                    guardar_config(cfg)
                    obtener_fondo(fid)
                    dibujar()
            elif 214 <= y <= 252:
                ruta_foto = elegir_foto_sd()
                if ruta_foto:
                    cfg["fondo"] = ruta_foto
                    guardar_config(cfg)
                    obtener_fondo(ruta_foto)
                dibujar()
            tocando = True
        elif not pos:
            tocando = False
        time.sleep_ms(15)
def escanear_wifi(lcd, touch, wlan, cfg, sd_ok):
    red_guardada = cfg.get("wifi_ssid", "")

    def hacer_escaneo():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok, wlan.isconnected())
        lcd.text("Escaneando Wi-Fi...", 10, 140, CIAN)
        lcd.show()
        try:
            wlan.active(False)
            time.sleep_ms(150)
            wlan.active(True)
            time.sleep_ms(200)
            redes = wlan.scan()
        except Exception:
            redes = []

        lista, vistos = [], set()
        if red_guardada:
            lista.append((red_guardada, 0, True))
            vistos.add(red_guardada)

        for r in sorted(redes, key=lambda x: x[3], reverse=True):
            ssid = r[0].decode("utf-8", "ignore").strip()
            if ssid and ssid not in vistos:
                vistos.add(ssid)
                lista.append((ssid, r[3], False))
        return lista

    lista = hacer_escaneo()
    scroll = 0

    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok, wlan.isconnected())
        lcd.text("Redes Wi-Fi:", 8, 28, AMARILLO)
        lcd.fill_rect(114, 24, 50, 20, AZUL)
        lcd.text("BUSCAR", 116, 30, BLANCO)

        visibles = lista[scroll:scroll + 7]
        for i, (ssid, rssi, es_guard) in enumerate(visibles):
            y = 48 + i * 32
            lcd.fill_rect(4, y, 160, 28, TARJETA)
            lcd.rect(4, y, 160, 28, ESMERALDA if es_guard else BORDE)
            if es_guard:
                lcd.text(("*" + ssid)[:18], 10, y + 10, ESMERALDA)
            else:
                lcd.text(ssid[:15], 10, y + 10, BLANCO)
                lcd.text(f"{rssi}", 134, y + 10, CIAN if rssi > -70 else NARANJA)

        dibujar_scrollbar(lcd, 48, 224, len(lista), 7, scroll)
        barra_android(lcd)
        lcd.show()

    dibujar()
    inicio_y, last_y = None, None

    while True:
        pos = touch.get_touch()
        if pos:
            if inicio_y is None:
                inicio_y = pos[1]
            last_y = pos[1]
        else:
            if inicio_y is not None and last_y is not None:
                dy = last_y - inicio_y
                if abs(dy) > 25:
                    if dy < 0 and scroll + 7 < len(lista):
                        scroll += 1
                    elif dy > 0 and scroll > 0:
                        scroll -= 1
                    dibujar()
                else:
                    y = inicio_y
                    if toque_home(80, y):
                        return None, False
                    elif 22 <= y <= 46:
                        lista = hacer_escaneo()
                        scroll = 0
                        dibujar()
                    elif 48 <= y <= 272 and lista:
                        idx = scroll + (y - 48) // 32
                        if idx < len(lista):
                            return lista[idx][0], lista[idx][2]
            inicio_y, last_y = None, None
        time.sleep_ms(15)

def escanear_bluetooth(lcd, touch, ble, sd_ok):
    ble.active(True)
    ble.gap_advertise(100000, b'\x02\x01\x06\x0c\x09MiniOS-ESP32')
    encontrados = {}

    def irq_ble(event, data):
        if event == 5:
            addr_type, addr, adv_type, rssi, adv_data = data
            mac = ":".join(f"{b:02X}" for b in addr)
            nombre = ""
            i = 0
            while i < len(adv_data):
                l = adv_data[i]
                if l == 0:
                    break
                if adv_data[i + 1] in (0x08, 0x09):
                    nombre = bytes(adv_data[i+2:i+1+l]).decode("utf-8", "ignore")
                i += l + 1
            if not nombre:
                nombre = "BT " + mac[-5:]
            encontrados[mac] = (nombre, rssi, bytes(addr), addr_type)

    ble.irq(irq_ble)
    ble.gap_scan(5000, 30000, 30000)
    scroll = 0

    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)
        lcd.text("Visible: MiniOS", 8, 26, CIAN)
        lista = list(encontrados.items())
        visibles = lista[scroll:scroll + 7]
        for i, (mac, (nom, rssi, _, _)) in enumerate(visibles):
            y = 48 + i * 32
            lcd.fill_rect(4, y, 160, 28, TARJETA)
            lcd.rect(4, y, 160, 28, BORDE)
            lcd.text(nom[:15], 10, y + 10, BLANCO)
            lcd.text(f"{rssi}", 134, y + 10, ESMERALDA)
        dibujar_scrollbar(lcd, 48, 224, len(lista), 7, scroll)
        barra_android(lcd)
        lcd.show()

    ultimo_ref = 0
    inicio_y, last_y = None, None

    while True:
        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, ultimo_ref) > 700:
            dibujar()
            ultimo_ref = ahora

        pos = touch.get_touch()
        if pos:
            if inicio_y is None:
                inicio_y = pos[1]
            last_y = pos[1]
        else:
            if inicio_y is not None and last_y is not None:
                dy = last_y - inicio_y
                lista = list(encontrados.items())
                if abs(dy) > 25:
                    if dy < 0 and scroll + 7 < len(lista):
                        scroll += 1
                    elif dy > 0 and scroll > 0:
                        scroll -= 1
                    dibujar()
                else:
                    if toque_home(80, inicio_y):
                        ble.gap_scan(None)
                        return None
                    if 48 <= inicio_y <= 272:
                        idx = scroll + (inicio_y - 48) // 32
                        if idx < len(lista):
                            ble.gap_scan(None)
                            mac, (nom, _, addr_bytes, addr_type) = lista[idx]
                            try:
                                ble.gap_connect(addr_type, addr_bytes)
                            except Exception:
                                pass
                            return (nom, mac)
            inicio_y, last_y = None, None
        time.sleep_ms(15)
def conectar_red(wlan, ssid, pwd):
    wlan.active(True)
    wlan.connect(ssid, pwd)
    for _ in range(15):
        if wlan.isconnected():
            ip, mask, gw, _ = wlan.ifconfig()
            wlan.ifconfig((ip, mask, gw, "8.8.8.8"))
            return True
        time.sleep(1)
    return False

def run(lcd, touch, sd_ok):
    cfg = cargar_config()
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    ble = bluetooth.BLE()
    arrastrando = None  # "brillo", "cpu" o "scroll"
    scroll_px = 0
    max_sc = 96
    aviso_hora = ""

    def dibujar():
        lcd.fill_rect(0, 22, 172, 270, FONDO)
        base_y = 26 - scroll_px
        w_card = 146  # Dejamos 18px libres a la derecha para la barra de scroll ancha

        # 1. Wi-Fi
        y1 = base_y
        if -45 < y1 < 292:
            lcd.fill_rect(4, y1, w_card, 42, TARJETA)
            lcd.text("Wi-Fi", 10, y1 + 5, CIAN)
            if wlan.isconnected():
                lcd.text(("Conect: " + cfg.get("wifi_ssid", ""))[:17], 10, y1 + 22, ESMERALDA)
            elif cfg.get("wifi_ssid"):
                lcd.text(("Guard: " + cfg["wifi_ssid"])[:17], 10, y1 + 22, AMARILLO)
            else:
                lcd.text("Toca para buscar", 10, y1 + 22, GRIS)

        # 2. Bluetooth
        y2 = base_y + 48
        if -45 < y2 < 292:
            lcd.fill_rect(4, y2, w_card, 42, TARJETA)
            lcd.text("Bluetooth", 10, y2 + 5, AZUL)
            bt_guard = cfg.get("bt_nombre", "")
            lcd.text(("Guard: " + bt_guard)[:17] if bt_guard else "Visible: MiniOS", 10, y2 + 22, ESMERALDA if bt_guard else GRIS)

        # 3. Personalización
        y3 = base_y + 96
        if -40 < y3 < 292:
            lcd.fill_rect(4, y3, w_card, 38, TARJETA)
            lcd.rect(4, y3, w_card, 38, INDIGO)
            lcd.text("Personalizacion >", 10, y3 + 15, BLANCO)

        # 4. Slider Brillo
        y4 = base_y + 140
        if -50 < y4 < 292:
            lcd.fill_rect(4, y4, w_card, 46, TARJETA)
            lcd.text(f"Brillo: {get_brillo()}%", 10, y4 + 6, AMARILLO)
            dibujar_slider(lcd, 14, y4 + 22, 124, get_brillo() / 100.0, AMARILLO, arrastrando == "brillo")

        # 5. Slider CPU
        y5 = base_y + 192
        if -50 < y5 < 292:
            freq = machine.freq() // 1_000_000
            lcd.fill_rect(4, y5, w_card, 46, TARJETA)
            lcd.text(f"CPU: {freq} MHz", 10, y5 + 6, NARANJA)
            dibujar_slider(lcd, 14, y5 + 22, 124, freq / 240.0, NARANJA, arrastrando == "cpu")

        # 6. Tamaño de Letra
        y6 = base_y + 244
        if -55 < y6 < 292:
            tam = get_tam_fuente()
            lcd.fill_rect(4, y6, w_card, 50, TARJETA)
            lcd.text("Tamano Letra:", 10, y6 + 6, BLANCO)
            lcd.fill_rect(10, y6 + 22, 42, 22, AZUL if tam == 1 else BORDE)
            lcd.text("PEQ", 19, y6 + 29, BLANCO)
            lcd.fill_rect(56, y6 + 22, 42, 22, AZUL if tam == 2 else BORDE)
            lcd.text("MED", 65, y6 + 29, BLANCO)
            lcd.fill_rect(102, y6 + 22, 42, 22, AZUL if tam == 3 else BORDE)
            lcd.text("GRA", 111, y6 + 29, BLANCO)

        # 7. Fecha y Hora abajo del todo: [WIFI] y [MANUAL]
        y7 = base_y + 300
        if -60 < y7 < 292:
            lcd.fill_rect(4, y7, w_card, 54, TARJETA)
            lcd.rect(4, y7, w_card, 54, CIAN)
            lcd.text(aviso_hora if aviso_hora else "Fecha y Hora:", 10, y7 + 6, ESMERALDA if aviso_hora else BLANCO)

            lcd.fill_rect(10, y7 + 22, 65, 24, AZUL)
            lcd.text("WIFI", 26, y7 + 30, BLANCO)

            lcd.fill_rect(79, y7 + 22, 65, 24, INDIGO)
            lcd.text("MANUAL", 87, y7 + 30, BLANCO)

        # BARRA DE SCROLL ANCHA AGARRABLE A LA DERECHA (x=153..170, y=24..288)
        lcd.fill_rect(153, 24, 16, 264, TARJETA)
        lcd.rect(153, 24, 16, 264, BORDE)
        alto_pulgar = 175
        pos_pulgar = 26 + int((260 - alto_pulgar) * (scroll_px / max_sc))
        lcd.fill_rect(155, pos_pulgar, 12, alto_pulgar, ESMERALDA if arrastrando == "scroll" else CIAN)
        # Rayitas de agarre en el centro del pulgar
        mid_p = pos_pulgar + alto_pulgar // 2
        lcd.hline(157, mid_p - 3, 8, NEGRO)
        lcd.hline(157, mid_p, 8, NEGRO)
        lcd.hline(157, mid_p + 3, 8, NEGRO)

        barra_estado(lcd, sd_ok, wlan.isconnected())
        barra_android(lcd)
        lcd.show()

    dibujar()
    inicio_x, inicio_y, prev_y, movido = None, None, None, False

    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if inicio_y is None:
                inicio_x, inicio_y, prev_y, movido = x, y, y, False
                # 1. Si tocas la barra de scroll ancha a la derecha (x >= 148) -> Agarrar barra directo
                if x >= 148 and 24 <= y <= 288:
                    arrastrando = "scroll"
                else:
                    y_rel_ini = y - 26 + scroll_px
                    if 140 <= y_rel_ini <= 186:
                        arrastrando = "brillo"
                    elif 192 <= y_rel_ini <= 238:
                        arrastrando = "cpu"
            else:
                if abs(y - inicio_y) > 8:
                    movido = True

                if arrastrando == "scroll":
                    # Mover la barra directamente según dónde pongas el dedo en vertical
                    pct_y = max(0.0, min(1.0, (y - 60) / 170.0))
                    scroll_px = int(pct_y * max_sc)
                    dibujar()
                elif arrastrando == "brillo":
                    set_brillo(int(((x - 14) / 124) * 100))
                    dibujar()
                elif arrastrando == "cpu":
                    mhz = max(20, min(240, int(((x - 14) / 124) * 240)))
                    try:
                        machine.freq(mhz * 1_000_000)
                    except Exception:
                        for valid in (20, 40, 80, 160, 240):
                            if abs(mhz - valid) <= 25:
                                machine.freq(valid * 1_000_000)
                                break
                    dibujar()
                elif movido and (y - prev_y) != 0:
                    scroll_px = max(0, min(max_sc, scroll_px - (y - prev_y)))
                    dibujar()
                prev_y = y
        else:
            if arrastrando is not None:
                if arrastrando == "brillo":
                    cfg["brillo"] = get_brillo()
                    guardar_config(cfg)
                arrastrando = None
                dibujar()
            elif inicio_y is not None and not movido and inicio_x < 148:
                if toque_home(inicio_x, inicio_y):
                    return
                y_rel = inicio_y - 26 + scroll_px
                if 0 <= y_rel <= 42:
                    ssid, es_guard = escanear_wifi(lcd, touch, wlan, cfg, sd_ok)
                    if ssid:
                        pwd = cfg.get("wifi_pwd", "") if es_guard else pedir_texto(lcd, touch, f"Clave {ssid[:10]}:")
                        conectar_red(wlan, ssid, pwd)
                        if wlan.isconnected():
                            cfg["wifi_ssid"] = ssid
                            cfg["wifi_pwd"] = pwd
                            guardar_config(cfg)
                    dibujar()
                elif 48 <= y_rel <= 90:
                    res = escanear_bluetooth(lcd, touch, ble, sd_ok)
                    if res:
                        cfg["bt_nombre"] = res[0]
                        cfg["bt_mac"] = res[1]
                        guardar_config(cfg)
                    dibujar()
                elif 96 <= y_rel <= 134:
                    menu_personalizacion(lcd, touch, cfg, sd_ok)
                    dibujar()
                elif 244 <= y_rel <= 294:
                    if inicio_x < 54:
                        set_tam_fuente(1)
                    elif inicio_x < 100:
                        set_tam_fuente(2)
                    else:
                        set_tam_fuente(3)
                    cfg["fuente"] = get_tam_fuente()
                    guardar_config(cfg)
                    dibujar()
                elif 300 <= y_rel <= 354:
                    if inicio_x < 77:
                        if wlan.isconnected():
                            try:
                                ntptime.settime()
                                t = time.localtime(time.time() + 3600)
                                machine.RTC().datetime((t[0], t[1], t[2], t[6], t[3], t[4], t[5], 0))
                                aviso_hora = "Hora NTP OK!"
                            except Exception:
                                aviso_hora = "Error NTP"
                        else:
                            aviso_hora = "Sin Wi-Fi"
                        dibujar()
                    else:
                        ajustar_hora_manual(lcd, touch, sd_ok)
                        aviso_hora = "Manual OK!"
                        dibujar()

            inicio_x, inicio_y, prev_y, movido = None, None, None, False
        time.sleep_ms(12)
