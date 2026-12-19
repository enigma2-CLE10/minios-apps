from ui import *
from teclado import pedir_texto
import urequests, network, json, os, gc, time

NOMBRE = "Tienda"
ICONO_RAW = "/iconos/tienda.raw"
COLOR = AZUL

def descargar_archivo(url, destino):
    gc.collect()
    headers = {"User-Agent": "MiniOS-Store/1.0"}
    r = urequests.get(url, headers=headers)
    if r.status_code == 200:
        with open(destino, "wb") as f:
            f.write(r.content)
        r.close()
        return True
    r.close()
    return False

def asegurar_dns(wlan):
    try:
        ip, mask, gw, dns = wlan.ifconfig()
        if dns in ("0.0.0.0", "") or dns.startswith("192.168."):
            wlan.ifconfig((ip, mask, gw, "8.8.8.8"))
    except Exception:
        pass

def run(lcd, touch, sd_ok):
    cfg = cargar_config()
    wlan = network.WLAN(network.STA_IF)
    repo = cfg.get("github_repo", "enigma2-CLE10/minios-apps")
    catalogo = []
    error_msg = ""
    scroll_px = 0

    def url_base():
        dom = "raw." + "githubusercontent" + ".com/"
        return "https://" + dom + repo.strip("/") + "/main/"

    def cargar_catalogo():
        nonlocal catalogo, error_msg, scroll_px
        if not wlan.isconnected():
            error_msg = "Sin conexion Wi-Fi"
            catalogo = []
            return

        asegurar_dns(wlan)
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok, True)
        lcd.text("Conectando GitHub...", 8, 130, CIAN)
        lcd.text(repo[:20], 8, 150, GRIS)
        lcd.show()

        try:
            gc.collect()
            dom = "raw." + "githubusercontent" + ".com/"
            ok = False
            for rama in ("main", "master"):
                url_test = "https://" + dom + repo.strip("/") + "/" + rama + "/catalogo.json"
                print("Probando URL:", url_test)
                r = urequests.get(url_test, headers={"User-Agent": "MiniOS-Store/1.0"})
                if r.status_code == 200:
                    catalogo = json.loads(r.text)
                    error_msg = ""
                    scroll_px = 0
                    ok = True
                    r.close()
                    break
                r.close()
            if not ok:
                error_msg = "404: Revisa publico/json"
                catalogo = []
        except Exception as e:
            error_msg = "Error: " + str(e)[:15]
            catalogo = []


    def detalle_app(item):
        app_id = item.get("id", "app")
        nombre = item.get("nombre", app_id)
        desc = item.get("desc", "Aplicacion MiniOS")
        arch_py = item.get("archivo", app_id + ".py")
        arch_ico = item.get("icono", "")
        ruta_local = "/apps/" + arch_py
        aviso = ""

        def esta_instalada():
            try:
                os.stat(ruta_local)
                return True
            except Exception:
                return False

        def dibujar_det():
            instalada = esta_instalada()
            lcd.fill(FONDO)
            barra_estado(lcd, sd_ok, wlan.isconnected())
            lcd.fill_rect(0, 22, 172, 24, TARJETA)
            lcd.text(nombre[:18], 8, 30, AMARILLO)

            lcd.text("ID: " + app_id, 10, 58, GRIS)
            for i in range(0, len(desc), 19):
                lcd.text(desc[i:i+19], 10, 78 + (i // 19) * 16, BLANCO)

            lcd.fill_rect(12, 165, 148, 38, ESMERALDA)
            lcd.text("ACTUALIZAR" if instalada else "INSTALAR", 42, 180, NEGRO)

            if instalada:
                lcd.fill_rect(12, 212, 148, 34, ROJO)
                lcd.text("DESINSTALAR", 40, 225, BLANCO)

            if aviso:
                lcd.text(aviso[:20], 10, 260, CIAN)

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
                    if 165 <= inicio_y <= 203:
                        aviso = "Descargando..."
                        dibujar_det()
                        ok_py = descargar_archivo(url_base() + arch_py, ruta_local)
                        if ok_py and arch_ico:
                            try:
                                os.mkdir("/iconos")
                            except Exception:
                                pass
                            descargar_archivo(url_base() + arch_ico, "/iconos/" + app_id + ".raw")
                        aviso = "Instalada! (Reinicia)" if ok_py else "Error al bajar"
                        dibujar_det()
                    elif 212 <= inicio_y <= 246 and esta_instalada():
                        try:
                            os.remove(ruta_local)
                            aviso = "Desinstalada!"
                        except Exception:
                            aviso = "Error al borrar"
                        dibujar_det()
                inicio_x, inicio_y, last_x = None, None, None
            time.sleep_ms(15)

    def dibujar():
        lcd.fill_rect(0, 48, 172, 244, FONDO)

        if error_msg:
            lcd.text(error_msg[:20], 8, 110, ROJO)
            lcd.text("Pulsa REPO arriba", 14, 132, GRIS)
        elif not catalogo:
            lcd.text("Catalogo vacio", 26, 130, GRIS)
        else:
            for i, item in enumerate(catalogo):
                y = 52 + i * 44 - scroll_px
                if 42 <= y <= 286:
                    nom = item.get("nombre", "App")
                    arch = item.get("archivo", "")
                    try:
                        os.stat("/apps/" + arch)
                        inst = True
                    except Exception:
                        inst = False

                    lcd.fill_rect(6, y, 160, 38, TARJETA)
                    lcd.rect(6, y, 160, 38, ESMERALDA if inst else BORDE)
                    lcd.text(nom[:14], 12, y + 7, BLANCO)
                    lcd.text("INSTALADA" if inst else "OBTENER", 12, y + 22, ESMERALDA if inst else CIAN)

        barra_estado(lcd, sd_ok, wlan.isconnected())
        lcd.fill_rect(0, 22, 172, 24, TARJETA)
        lcd.text("TIENDA", 8, 30, CIAN)
        lcd.fill_rect(94, 24, 46, 20, INDIGO)
        lcd.text("REPO", 101, 30, BLANCO)
        lcd.fill_rect(144, 24, 24, 20, AZUL)
        lcd.text("R", 152, 30, BLANCO)

        dibujar_scrollbar(lcd, 50, 240, len(catalogo) * 44, 240, scroll_px)
        barra_android(lcd)
        lcd.show()

    cargar_catalogo()
    dibujar()

    inicio_x, inicio_y, prev_y, movido = None, None, None, False
    while True:
        pos = touch.get_touch()
        max_sc = max(0, len(catalogo) * 44 - 240)
        if pos:
            x, y = pos
            if inicio_y is None:
                inicio_x, inicio_y, prev_y, movido = x, y, y, False
            else:
                if abs(y - inicio_y) > 8:
                    movido = True
                if movido and max_sc > 0:
                    scroll_px = max(0, min(max_sc, scroll_px - (y - prev_y)))
                    dibujar()
                prev_y = y
        else:
            if inicio_y is not None and not movido:
                if toque_home(inicio_x, inicio_y):
                    return
                elif 22 <= inicio_y <= 46 and 92 <= inicio_x <= 140:
                    nuevo_repo = pedir_texto(lcd, touch, "user/repo:", repo)
                    if nuevo_repo:
                        repo = nuevo_repo.strip()
                        cfg["github_repo"] = repo
                        guardar_config(cfg)
                        cargar_catalogo()
                    dibujar()
                elif 22 <= inicio_y <= 46 and inicio_x > 140:
                    cargar_catalogo()
                    dibujar()
                elif 52 <= inicio_y <= 286 and catalogo:
                    idx = (inicio_y - 52 + scroll_px) // 44
                    if 0 <= idx < len(catalogo):
                        salir_home = detalle_app(catalogo[idx])
                        if salir_home:
                            return
                        dibujar()
            inicio_x, inicio_y, prev_y, movido = None, None, None, False
        time.sleep_ms(12)
