from ui import *
from teclado import pedir_texto
import urequests, network, json, os, gc, time

NOMBRE = "Tienda"
ICONO_RAW = "/iconos/tienda.raw"
COLOR = AZUL

def descargar_con_terminal_cruda(lcd, url, destino, tam_total, callback_ui):
    gc.collect()
    ram_kb = gc.mem_free() // 1024
    logs = [
        f"$ gc.collect() [{ram_kb}K]",
        f"$ open('{destino[-12:]}','wb')",
        "$ TCP/TLS handshake..."
    ]
    callback_ui(0.05, logs)

    headers = {"User-Agent": "MiniOS-Store/1.0"}
    try:
        t0 = time.ticks_ms()
        r = urequests.get(url, headers=headers)
        if r.status_code != 200:
            logs.append(f"ERR: HTTP {r.status_code}")
            callback_ui(0.0, logs)
            r.close()
            return False

        logs.append("HTTP/1.1 200 OK")
        callback_ui(0.12, logs)

        descargados = 0
        tam_est = max(1, tam_total)
        with open(destino, "wb") as f:
            while True:
                # Leer bloques de 512 bytes para ver fluir los datos en crudo en tiempo real
                trozo = r.raw.read(512)
                if not trozo:
                    break
                f.write(trozo)
                descargados += len(trozo)

                # Mostrar dirección hex y los primeros bytes en crudo tal cual llegan
                raw_hex = " ".join(f"{b:02X}" for b in trozo[:4])
                logs.append(f"0x{descargados:04X}: {raw_hex}")
                pct = min(0.96, 0.12 + 0.84 * (descargados / tam_est))
                callback_ui(pct, logs)

        r.close()
        ms = max(1, time.ticks_diff(time.ticks_ms(), t0))
        kbps = (descargados / 1024) / (ms / 1000.0)
        logs.append(f"$ f.flush() [{descargados}B]")
        logs.append(f"OK {kbps:.1f} KB/s ({ms}ms)")
        callback_ui(1.0, logs)
        return True
    except Exception as e:
        logs.append("EXC: " + str(e)[:15])
        callback_ui(0.0, logs)
        return False

def asegurar_dns(wlan):
    try:
        ip, mask, gw, dns = wlan.ifconfig()
        if dns in ("0.0.0.0", "") or dns.startswith("192.168."):
            wlan.ifconfig((ip, mask, gw, "8.8.8.8"))
    except Exception:
        pass

def asegurar_carpeta(ruta):
    try:
        os.mkdir(ruta)
    except Exception:
        pass

def run(lcd, touch, sd_ok):
    cfg = cargar_config()
    wlan = network.WLAN(network.STA_IF)
    repo = cfg.get("github_repo", "enigma2-CLE10/minios-apps")
    archivos_repo = []
    pestana = "app"
    error_msg = ""
    scroll_px = 0

    def cargar_catalogo_auto():
        nonlocal archivos_repo, error_msg, scroll_px
        if not wlan.isconnected():
            error_msg = "Sin conexion Wi-Fi"
            archivos_repo = []
            return

        asegurar_dns(wlan)
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok, True)
        lcd.text("Leyendo GitHub...", 16, 130, CIAN)
        lcd.text(repo[:20], 8, 150, GRIS)
        lcd.show()

        try:
            gc.collect()
            api_host = "api." + "github" + ".com/repos/"
            url_api = "https://" + api_host + repo.strip("/") + "/contents"
            r = urequests.get(url_api, headers={"User-Agent": "MiniOS-Store/1.0"})
            if r.status_code == 200:
                items = json.loads(r.text)
                r.close()
                ignorados = ("readme.md", "catalogo.json", ".gitignore")
                nombres_todos = {x.get("name", "") for x in items if x.get("type") == "file"}
                lista_limpia = []
                for x in items:
                    if x.get("type") != "file":
                        continue
                    nom = x.get("name", "")
                    if nom.lower() in ignorados:
                        continue
                    if nom.lower().endswith(".raw") and (nom[:-4] + ".py") in nombres_todos:
                        continue
                    lista_limpia.append({
                        "archivo": nom,
                        "url": x.get("download_url", ""),
                        "tam": x.get("size", 0),
                        "tiene_icono": (nom[:-3] + ".raw") in nombres_todos if nom.lower().endswith(".py") else False
                    })
                archivos_repo = lista_limpia
                error_msg = ""
                scroll_px = 0
            else:
                error_msg = f"HTTP {r.status_code} (Revisa repo)"
                archivos_repo = []
                r.close()
        except Exception as e:
            error_msg = "Error: " + str(e)[:15]
            archivos_repo = []

    def es_aplicacion(item):
        return item.get("archivo", "").lower().endswith(".py")

    def obtener_lista_filtrada():
        if pestana == "app":
            return [x for x in archivos_repo if es_aplicacion(x)]
        return [x for x in archivos_repo if not es_aplicacion(x)]

    def ruta_destino_item(item):
        arch = item.get("archivo", "archivo.bin")
        if es_aplicacion(item):
            asegurar_carpeta("/apps")
            return "/apps/" + arch
        carpeta = "/sd/descargas" if sd_ok else "/descargas"
        asegurar_carpeta(carpeta)
        return carpeta + "/" + arch
    def detalle_item(item):
        arch = item.get("archivo", "item")
        nombre_bonito = arch.rsplit(".", 1)[0].replace("_", " ")
        url_dl = item.get("url", "")
        tam_bytes = item.get("tam", 1024)
        tam_kb = tam_bytes / 1024.0
        es_app = es_aplicacion(item)
        ruta_local = ruta_destino_item(item)

        def esta_descargado():
            try:
                os.stat(ruta_local)
                return True
            except Exception:
                return False

        def dibujar_progreso_terminal(pct, logs):
            # Mantiene visible la info superior de archivo y peso mientras corre la terminal abajo
            lcd.fill_rect(0, 106, 172, 184, FONDO)
            barra_progreso(lcd, 8, 110, 116, 15, pct, ESMERALDA if pct >= 1.0 else CIAN)
            lcd.text(f"{int(pct * 100):3d}%", 128, 114, BLANCO)

            # Terminal negra estilo consola con 8 líneas de datos en crudo y comandos
            lcd.fill_rect(6, 130, 160, 158, NEGRO)
            lcd.rect(6, 130, 160, 158, ESMERALDA if pct >= 1.0 else BORDE)
            lcd.text("TTY0 // RAW STREAM", 10, 134, CIAN)
            lcd.hline(6, 144, 160, BORDE)

            visibles = logs[-8:]
            for idx, linea in enumerate(visibles):
                col_l = ROJO if ("ERR" in linea or "EXC" in linea) else (AMARILLO if linea.startswith("$") else ESMERALDA)
                lcd.text(linea[:19], 10, 148 + idx * 17, col_l)

            barra_android(lcd)
            lcd.show()

        def dibujar_det():
            bajado = esta_descargado()
            lcd.fill(FONDO)
            barra_estado(lcd, sd_ok, wlan.isconnected())
            lcd.fill_rect(0, 22, 172, 24, TARJETA)
            lcd.text(nombre_bonito[:18], 8, 30, AMARILLO)

            # Ficha técnica con archivo, peso exacto y ruta de destino
            lcd.text("Arch: " + arch[:14], 10, 52, BLANCO)
            lcd.text(f"Peso: {tam_kb:.1f}KB ({tam_bytes}B)", 10, 69, AMARILLO)
            lcd.text("Ruta: /apps" if es_app else "Ruta: /sd/descargas", 10, 86, CIAN)

            lcd.fill_rect(12, 118, 148, 38, ESMERALDA)
            txt_btn = ("ACTUALIZAR" if bajado else "INSTALAR") if es_app else ("RE-BAJAR" if bajado else "DESCARGAR")
            lcd.text(txt_btn, 42, 133, NEGRO)

            if bajado:
                lcd.fill_rect(12, 166, 148, 34, ROJO)
                lcd.text("ELIMINAR", 48, 179, BLANCO)

            barra_android(lcd)
            lcd.show()

        dibujar_det()
        while touch.get_touch() is not None:
            time.sleep_ms(10)

        inicio_x, inicio_y, last_x = None, None, None
        while True:
            pos = touch.get_touch()
            if pos:
                x, y = pos
                if inicio_x is None:
                    inicio_x, inicio_y = x, y
                last_x = x
            else:
                if inicio_x is not None and last_x is not None:
                    if (last_x - inicio_x) > 35:
                        return False
                    if toque_home(inicio_x, inicio_y):
                        return True
                    if 118 <= inicio_y <= 156:
                        ok = descargar_con_terminal_cruda(lcd, url_dl, ruta_local, tam_bytes, dibujar_progreso_terminal)
                        if ok and es_app and item.get("tiene_icono"):
                            asegurar_carpeta("/iconos")
                            ico_url = url_dl[:-3] + ".raw"
                            descargar_con_terminal_cruda(lcd, ico_url, "/iconos/" + arch[:-3] + ".raw", 6272, dibujar_progreso_terminal)
                        time.sleep_ms(1200)
                        dibujar_det()
                    elif 166 <= inicio_y <= 200 and esta_descargado():
                        try:
                            os.remove(ruta_local)
                        except Exception:
                            pass
                        dibujar_det()
                inicio_x, inicio_y, last_x = None, None, None
            time.sleep_ms(15)

    def dibujar():
        lista = obtener_lista_filtrada()
        lcd.fill_rect(0, 74, 172, 218, FONDO)

        if error_msg:
            lcd.text(error_msg[:20], 8, 130, ROJO)
            lcd.text("Pulsa REPO arriba", 14, 150, GRIS)
        elif not lista:
            lcd.text("Nada en esta seccion", 6, 145, GRIS)
        else:
            for i, item in enumerate(lista):
                y = 78 + i * 44 - scroll_px
                if 68 <= y <= 286:
                    arch = item.get("archivo", "Item")
                    nom_mostrar = arch.rsplit(".", 1)[0].replace("_", " ")
                    tam_kb = max(1, item.get("tam", 0) // 1024)
                    ruta_loc = ruta_destino_item(item)
                    try:
                        os.stat(ruta_loc)
                        inst = True
                    except Exception:
                        inst = False

                    lcd.fill_rect(6, y, 160, 38, TARJETA)
                    lcd.rect(6, y, 160, 38, ESMERALDA if inst else BORDE)
                    lcd.text(nom_mostrar[:13], 12, y + 7, BLANCO)
                    lcd.text(f"{tam_kb}K", 132, y + 7, GRIS)
                    estado_txt = ("INSTALADA" if pestana == "app" else "DESCARGADO") if inst else arch[-8:]
                    lcd.text(estado_txt, 12, y + 22, ESMERALDA if inst else CIAN)

        barra_estado(lcd, sd_ok, wlan.isconnected())
        lcd.fill_rect(0, 22, 172, 24, TARJETA)
        lcd.text("TIENDA", 8, 30, CIAN)
        lcd.fill_rect(94, 24, 46, 20, INDIGO)
        lcd.text("REPO", 101, 30, BLANCO)
        lcd.fill_rect(144, 24, 24, 20, AZUL)
        lcd.text("R", 152, 30, BLANCO)

        lcd.fill_rect(4, 48, 80, 22, AZUL if pestana == "app" else TARJETA)
        lcd.text("APPS", 28, 55, BLANCO)
        lcd.fill_rect(88, 48, 80, 22, AZUL if pestana == "otro" else TARJETA)
        lcd.text("OTROS", 108, 55, BLANCO)

        dibujar_scrollbar(lcd, 76, 212, len(lista) * 44, 212, scroll_px)
        barra_android(lcd)
        lcd.show()

    cargar_catalogo_auto()
    dibujar()

    inicio_x, inicio_y, prev_pos, movido = None, None, None, False
    while True:
        lista = obtener_lista_filtrada()
        max_sc = max(0, len(lista) * 44 - 212)
        pos = touch.get_touch()

        if pos:
            x, y = pos
            if inicio_y is None:
                inicio_x, inicio_y, prev_pos, movido = x, y, (x, y), False
            else:
                if abs(y - inicio_y) > 8 or abs(x - inicio_x) > 12:
                    movido = True
                dy = y - prev_pos[1]
                if movido and abs(dy) > abs(x - prev_pos[0]) and dy != 0 and max_sc > 0:
                    scroll_px = max(0, min(max_sc, scroll_px - dy))
                    dibujar()
                prev_pos = (x, y)
        else:
            if inicio_y is not None and prev_pos is not None:
                dx = prev_pos[0] - inicio_x
                dy = prev_pos[1] - inicio_y
                if movido and abs(dx) > 35 and abs(dx) > abs(dy):
                    pestana = "otro" if pestana == "app" else "app"
                    scroll_px = 0
                    dibujar()
                elif not movido:
                    if toque_home(inicio_x, inicio_y):
                        return
                    elif 22 <= inicio_y <= 46 and 92 <= inicio_x <= 140:
                        nuevo_repo = pedir_texto(lcd, touch, "user/repo:", repo)
                        if nuevo_repo:
                            repo = nuevo_repo.strip()
                            cfg["github_repo"] = repo
                            guardar_config(cfg)
                            cargar_catalogo_auto()
                        dibujar()
                    elif 22 <= inicio_y <= 46 and inicio_x > 140:
                        cargar_catalogo_auto()
                        dibujar()
                    elif 48 <= inicio_y <= 72:
                        pestana = "app" if inicio_x < 86 else "otro"
                        scroll_px = 0
                        dibujar()
                    elif 76 <= inicio_y <= 286 and lista:
                        idx = (inicio_y - 76 + scroll_px) // 44
                        if 0 <= idx < len(lista):
                            salir_home = detalle_item(lista[idx])
                            if salir_home:
                                return
                            dibujar()
            inicio_x, inicio_y, prev_pos, movido = None, None, None, False
        time.sleep_ms(12)
