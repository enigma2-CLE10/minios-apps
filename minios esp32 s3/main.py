from jd9853 import JD9853
from axs5106l import AXS5106L
from sd_montar import montar_sd
from ui import *
from fondos import obtener_fondo, pintar_fondo_parcial
import os, sys, time, network, framebuf, machine, gc, esp32

lcd = JD9853()
cfg = cargar_config()
set_brillo(cfg.get("brillo", 100))

_boot_logs = []

def boot_log(msg, color=ESMERALDA):
    _boot_logs.append((msg[:20], color))
    lcd.fill(rgb(4, 6, 8))
    lcd.text("MiniOS v2.4", 4, 6, BLANCO)
    lcd.text("CARGANDO SISTEMA", 4, 18, CIAN)
    lcd.hline(0, 30, 172, BORDE)
    visibles = _boot_logs[-15:]
    for i, (linea, col) in enumerate(visibles):
        lcd.text(linea, 4, 38 + i * 17, col)
    lcd.show()
    time.sleep_ms(60)

boot_log("> init AXS5106L...", GRIS)
touch = AXS5106L()
boot_log("[OK] Touch I2C", ESMERALDA)

boot_log("> montar_sd()...", GRIS)
sd_ok, _, _ = montar_sd()
boot_log("[OK] SD lista" if sd_ok else "[--] Sin SD", ESMERALDA if sd_ok else NARANJA)

wlan = network.WLAN(network.STA_IF)
if cfg.get("wifi_ssid"):
    boot_log(f"> WiFi {cfg['wifi_ssid'][:13]}", GRIS)
    wlan.active(True)
    wlan.connect(cfg["wifi_ssid"], cfg.get("wifi_pwd", ""))
    conectado = False
    for _ in range(10):
        if wlan.isconnected():
            ip, mask, gw, _ = wlan.ifconfig()
            wlan.ifconfig((ip, mask, gw, "8.8.8.8"))
            boot_log(f"[OK] {ip}", ESMERALDA)
            try:
                import ntptime
                boot_log("> sync NTP...", GRIS)
                ntptime.settime()
                t = time.localtime(time.time() + 3600)
                machine.RTC().datetime((t[0], t[1], t[2], t[6], t[3], t[4], t[5], 0))
                boot_log(f"[OK] {t[3]:02d}:{t[4]:02d}", CIAN)
            except Exception:
                boot_log("[--] NTP omitido", NARANJA)
            conectado = True
            break
        time.sleep_ms(300)
    if not conectado:
        boot_log("[--] WiFi timeout", NARANJA)
else:
    boot_log("[--] WiFi libre", GRIS)

if cfg.get("bt_nombre"):
    boot_log("> init BLE...", GRIS)
    try:
        import bluetooth
        ble = bluetooth.BLE()
        ble.active(True)
        boot_log("[OK] BLE activo", ESMERALDA)
    except Exception:
        boot_log("[ERR] BLE fallo", ROJO)

sys.path.append("/apps")
if sd_ok:
    try:
        os.listdir("/sd/apps")
        sys.path.append("/sd/apps")
        boot_log("[OK] /sd/apps", CIAN)
    except Exception:
        pass

cache_iconos = {}

def precargar_icono_44(app):
    nombre_id = getattr(app, "_id", "")
    if nombre_id in cache_iconos:
        return cache_iconos[nombre_id]

    ruta_custom = getattr(app, "ICONO_RAW", "")
    posibles = [ruta_custom, f"/iconos/{nombre_id}.raw", f"/sd/iconos/{nombre_id}.raw"]

    for ruta in posibles:
        if ruta:
            try:
                with open(ruta, "rb") as f:
                    raw56 = f.read(56 * 56 * 2)
                if len(raw56) == 56 * 56 * 2:
                    datos44 = bytearray(44 * 44 * 2)
                    p = 0
                    for y in range(44):
                        oy = int(y * (56 / 44)) * 56 * 2
                        for x in range(44):
                            ox = oy + int(x * (56 / 44)) * 2
                            datos44[p] = raw56[ox]
                            datos44[p + 1] = raw56[ox + 1]
                            p += 2
                    fb = framebuf.FrameBuffer(datos44, 44, 44, framebuf.RGB565)
                    cache_iconos[nombre_id] = fb
                    return fb
            except Exception:
                pass
    cache_iconos[nombre_id] = None
    return None

def cargar_apps(mostrar_log=False):
    lista = []
    for carpeta in ["/apps", "/sd/apps"]:
        try:
            for archivo in sorted(os.listdir(carpeta)):
                if archivo.endswith(".py") and not archivo.startswith("_"):
                    modulo_nombre = archivo[:-3]
                    if mostrar_log:
                        boot_log(f"load {archivo[:15]}", GRIS)
                    mod = __import__(modulo_nombre)
                    mod._id = modulo_nombre
                    precargar_icono_44(mod)
                    lista.append(mod)
        except Exception:
            pass
    return lista

def dibujar_icono_44(x, y, app):
    fb = cache_iconos.get(getattr(app, "_id", ""))
    if fb is not None:
        lcd.blit(fb, x, y)
        lcd.rect(x - 1, y - 1, 46, 46, BORDE)
    else:
        color = getattr(app, "COLOR", AZUL)
        nombre = getattr(app, "NOMBRE", "App")
        lcd.fill_rect(x, y, 44, 44, color)
        lcd.rect(x, y, 44, 44, BLANCO)
        dibujar_texto_ui(lcd, nombre[0].upper(), x + 15, y + 14, BLANCO, nivel=3)
todas_apps = cargar_apps(True)
boot_log(f"[OK] {len(todas_apps)} apps listas", ESMERALDA)
boot_log("> cache fondo...", GRIS)
obtener_fondo(cfg.get("fondo", "sys_oscuro1"))
boot_log("C:\\> start MiniOS", BLANCO)
time.sleep_ms(300)

ids_dock = ("archivos", "navegador", "ajustes")
dock_apps = [a for a in todas_apps if getattr(a, "_id", "") in ids_dock][:3]
apps_grid = [a for a in todas_apps if a not in dock_apps]

def recargar_escritorio_apps():
    global todas_apps, dock_apps, apps_grid, pagina
    todas_apps = cargar_apps(False)
    dock_apps = [a for a in todas_apps if getattr(a, "_id", "") in ids_dock][:3]
    apps_grid = [a for a in todas_apps if a not in dock_apps]
    if pagina >= total_paginas():
        pagina = max(0, total_paginas() - 1)

DIAS_SEM = ["Lun", "Mar", "Mie", "Jue", "Vie", "Sab", "Dom"]
MESES_CORTOS = ["", "Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

def dibujar_widget_principal():
    t = time.localtime()
    hora = f"{t[3]:02d}:{t[4]:02d}"
    fecha = f"{DIAS_SEM[t[6]]} {t[2]} {MESES_CORTOS[t[1]]}"
    temp = esp32.mcu_temperature()
    gc.collect()
    ram_mb = gc.mem_free() / (1024 * 1024)

    lcd.fill_rect(6, 26, 160, 68, TARJETA)
    lcd.rect(6, 26, 160, 68, BORDE)
    lcd.fill_rect(6, 26, 4, 68, CIAN)

    dibujar_texto_ui(lcd, hora, 16, 36, BLANCO, nivel=3)
    lcd.text(fecha, 16, 66, CIAN)
    lcd.text(f"{temp}C", 122, 38, NARANJA)
    lcd.text(f"{ram_mb:.1f}M", 114, 54, ESMERALDA)
    lcd.text("WiFi" if wlan.isconnected() else "Off", 118, 70, AZUL if wlan.isconnected() else GRIS)

def obtener_apps_pagina(pag):
    if pag == 0:
        return apps_grid[:6]
    inicio = 6 + (pag - 1) * 9
    return apps_grid[inicio:inicio + 9]

def total_paginas():
    if len(apps_grid) <= 6:
        return 1
    return 1 + ((len(apps_grid) - 6 + 8) // 9)

pagina = 0

def animar_transicion(pag_ant, pag_nueva, direccion):
    fondo_id = cargar_config().get("fondo", "sys_oscuro1")
    fb_fondo = obtener_fondo(fondo_id)
    for despl in (34, 68, 102, 136, 172):
        pintar_fondo_parcial(lcd, fb_fondo, 22, 208)
        for pag_act, offset_base in ((pag_ant, 0), (pag_nueva, -direccion * 172)):
            ox = offset_base + (direccion * despl)
            if pag_act == 0:
                if -160 < 6 + ox < 172:
                    lcd.fill_rect(6 + ox, 26, 160, 68, TARJETA)
                    lcd.rect(6 + ox, 26, 160, 68, BORDE)
                y_ini = 104
            else:
                y_ini = 30

            vis = obtener_apps_pagina(pag_act)
            for i, app in enumerate(vis):
                col = i % 3
                fila = i // 3
                x = 10 + col * 54 + ox
                y = y_ini + fila * 64
                if -44 <= x <= 168:
                    dibujar_icono_44(x, y, app)
        lcd.show()

def dibujar_escritorio():
    fondo_id = cargar_config().get("fondo", "sys_oscuro1")
    fb_fondo = obtener_fondo(fondo_id)
    lcd.blit(fb_fondo, 0, 0)

    barra_estado(lcd, sd_ok, wlan.isconnected())

    if pagina == 0:
        dibujar_widget_principal()
        y_inicio = 104
    else:
        y_inicio = 30

    col_txt = NEGRO if fondo_id in ("sys_claro1", "sys_claro2") else BLANCO
    visibles = obtener_apps_pagina(pagina)
    for i, app in enumerate(visibles):
        col = i % 3
        fila = i // 3
        x = 10 + col * 54
        y = y_inicio + fila * 64
        dibujar_icono_44(x, y, app)
        nombre = getattr(app, "NOMBRE", "App")[:6]
        off = (44 - len(nombre) * 8) // 2
        lcd.text(nombre, x + max(0, off), y + 47, col_txt)

    tot_p = total_paginas()
    if tot_p > 1:
        for p in range(tot_p):
            cx = 86 - (tot_p * 6) + p * 12
            lcd.fill_rect(cx, 224, 6, 6, CIAN if p == pagina else BORDE)

    lcd.fill_rect(6, 234, 160, 54, TARJETA)
    lcd.rect(6, 234, 160, 54, BORDE)
    for i, app in enumerate(dock_apps):
        x = 12 + i * 52
        dibujar_icono_44(x, 239, app)

    barra_android(lcd)
    lcd.show()

dibujar_escritorio()
inicio_toque = None
fin_toque = None
ultimo_reloj = time.ticks_ms()

while True:
    ahora = time.ticks_ms()
    if time.ticks_diff(ahora, ultimo_reloj) > 15000:
        dibujar_escritorio()
        ultimo_reloj = ahora

    revisar_boton_boot(lcd, touch, sd_ok)

    pos = touch.get_touch()
    if pos:
        if inicio_toque is None:
            inicio_toque = pos
        fin_toque = pos
    else:
        if inicio_toque is not None and fin_toque is not None:
            dx = fin_toque[0] - inicio_toque[0]
            tot_p = total_paginas()

            if dx < -25 and tot_p > 1:
                pag_ant = pagina
                pagina = (pagina + 1) % tot_p
                animar_transicion(pag_ant, pagina, -1)
                dibujar_escritorio()
            elif dx > 25 and tot_p > 1:
                pag_ant = pagina
                pagina = (pagina - 1) % tot_p
                animar_transicion(pag_ant, pagina, 1)
                dibujar_escritorio()
            else:
                x, y = inicio_toque
                lanzada = False

                if 234 <= y <= 288:
                    for i, app in enumerate(dock_apps):
                        bx = 10 + i * 52
                        if bx <= x <= bx + 48:
                            app.run(lcd, touch, sd_ok)
                            lanzada = True
                            break

                if not lanzada:
                    y_inicio = 104 if pagina == 0 else 30
                    visibles = obtener_apps_pagina(pagina)
                    for i, app in enumerate(visibles):
                        col = i % 3
                        fila = i // 3
                        bx = 6 + col * 54
                        by = y_inicio - 2 + fila * 64
                        if bx <= x <= bx + 52 and by <= y <= by + 60:
                            app.run(lcd, touch, sd_ok)
                            lanzada = True
                            break

                if lanzada:
                    while touch.get_touch() is not None:
                        time.sleep_ms(10)
                    recargar_escritorio_apps()
                    dibujar_escritorio()

        inicio_toque = None
        fin_toque = None
    time.sleep_ms(8)
