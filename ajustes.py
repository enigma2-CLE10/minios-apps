from ui import *
from teclado import pedir_texto
from fondos import obtener_fondo
import network, ntptime, machine, bluetooth, os, time

NOMBRE = "Ajustes"
ICONO_RAW = "/iconos/ajustes.raw"
COLOR = INDIGO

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
    arrastrando = None
    tocando_antes = False

    def dibujar():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok, wlan.isconnected())

        lcd.fill_rect(6, 25, 160, 38, TARJETA)
        lcd.text("Wi-Fi", 12, 29, CIAN)
        if wlan.isconnected():
            lcd.text(("Conect: " + cfg.get("wifi_ssid", ""))[:19], 12, 44, ESMERALDA)
        elif cfg.get("wifi_ssid"):
            lcd.text(("Guard: " + cfg["wifi_ssid"])[:19], 12, 44, AMARILLO)
        else:
            lcd.text("Toca para buscar", 12, 44, GRIS)

        lcd.fill_rect(6, 67, 160, 38, TARJETA)
        lcd.text("Bluetooth", 12, 71, AZUL)
        bt_guard = cfg.get("bt_nombre", "")
        lcd.text(("Guard: " + bt_guard)[:19] if bt_guard else "Visible: MiniOS", 12, 86, ESMERALDA if bt_guard else GRIS)

        lcd.fill_rect(6, 109, 160, 34, TARJETA)
        lcd.rect(6, 109, 160, 34, INDIGO)
        lcd.text("Personalizacion >", 14, 122, BLANCO)

        lcd.fill_rect(6, 147, 160, 42, TARJETA)
        lcd.text(f"Brillo: {get_brillo()}%", 12, 151, AMARILLO)
        dibujar_slider(lcd, 18, 166, 136, get_brillo() / 100.0, AMARILLO, arrastrando == "brillo")

        freq = machine.freq() // 1_000_000
        lcd.fill_rect(6, 193, 160, 42, TARJETA)
        lcd.text(f"CPU: {freq} MHz", 12, 197, NARANJA)
        dibujar_slider(lcd, 18, 212, 136, freq / 240.0, NARANJA, arrastrando == "cpu")

        tam = get_tam_fuente()
        lcd.fill_rect(6, 239, 160, 46, TARJETA)
        lcd.text("Letra:", 12, 244, BLANCO)
        lcd.fill_rect(12, 258, 46, 20, AZUL if tam == 1 else BORDE)
        lcd.text("PEQ", 23, 264, BLANCO)
        lcd.fill_rect(63, 258, 46, 20, AZUL if tam == 2 else BORDE)
        lcd.text("MED", 74, 264, BLANCO)
        lcd.fill_rect(114, 258, 46, 20, AZUL if tam == 3 else BORDE)
        lcd.text("GRA", 125, 264, BLANCO)

        barra_android(lcd)
        lcd.show()

    dibujar()

    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if not tocando_antes:
                if toque_home(x, y):
                    return
                elif 147 <= y <= 189:
                    arrastrando = "brillo"
                elif 193 <= y <= 235:
                    arrastrando = "cpu"
                elif 25 <= y <= 63:
                    ssid, es_guard = escanear_wifi(lcd, touch, wlan, cfg, sd_ok)
                    if ssid:
                        pwd = cfg.get("wifi_pwd", "") if es_guard else pedir_texto(lcd, touch, f"Clave {ssid[:10]}:")
                        conectar_red(wlan, ssid, pwd)
                        if wlan.isconnected():
                            cfg["wifi_ssid"] = ssid
                            cfg["wifi_pwd"] = pwd
                            guardar_config(cfg)
                    dibujar()
                elif 67 <= y <= 105:
                    res = escanear_bluetooth(lcd, touch, ble, sd_ok)
                    if res:
                        cfg["bt_nombre"] = res[0]
                        cfg["bt_mac"] = res[1]
                        guardar_config(cfg)
                    dibujar()
                elif 109 <= y <= 143:
                    menu_personalizacion(lcd, touch, cfg, sd_ok)
                    dibujar()
                elif 239 <= y <= 285:
                    if x < 60:
                        set_tam_fuente(1)
                    elif x < 112:
                        set_tam_fuente(2)
                    else:
                        set_tam_fuente(3)
                    cfg["fuente"] = get_tam_fuente()
                    guardar_config(cfg)
                    dibujar()

            if arrastrando == "brillo":
                set_brillo(int(((x - 18) / 136) * 100))
                dibujar()
            elif arrastrando == "cpu":
                mhz = max(20, min(240, int(((x - 18) / 136) * 240)))
                try:
                    machine.freq(mhz * 1_000_000)
                except Exception:
                    for valid in (20, 40, 80, 160, 240):
                        if abs(mhz - valid) <= 25:
                            machine.freq(valid * 1_000_000)
                            break
                dibujar()

            tocando_antes = True
        else:
            if arrastrando is not None:
                if arrastrando == "brillo":
                    cfg["brillo"] = get_brillo()
                    guardar_config(cfg)
                arrastrando = None
                dibujar()
            tocando_antes = False
        time.sleep_ms(10)
