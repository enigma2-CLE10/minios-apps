from ui import *
from teclado import pedir_texto
import urequests, ure, network, json, gc, time

NOMBRE = "Internet"
ICONO_RAW = "/iconos/navegador.raw"
COLOR = AZUL

def preparar_red(wlan):
    try:
        ip, mask, gw, dns = wlan.ifconfig()
        if dns in ("0.0.0.0", "") or dns.startswith("192.168."):
            wlan.ifconfig((ip, mask, gw, "8.8.8.8"))
    except Exception:
        pass

def run(lcd, touch, sd_ok):
    wlan = network.WLAN(network.STA_IF)
    modo = "inicio"
    url_actual = "Inicio"
    resultados = []
    texto_crudo = ""
    lineas = []
    scroll_px = 0
    headers = {"User-Agent": "MiniOS-ESP32/1.0"}

    def formatear_texto():
        nonlocal lineas
        tam = get_tam_fuente()
        cols = 20 if tam == 1 else (13 if tam == 2 else 10)
        lineas = [texto_crudo[i:i+cols] for i in range(0, len(texto_crudo), cols)] or ["Sin texto."]

    def buscar_lista(consulta):
        nonlocal modo, url_actual, resultados, texto_crudo, scroll_px
        if not wlan.isconnected():
            modo = "articulo"
            texto_crudo = "Sin Wi-Fi. Abre Ajustes para conectar."
            formatear_texto()
            scroll_px = 0
            return

        preparar_red(wlan)
        gc.collect()
        url_actual = consulta
        lcd.fill_rect(0, 52, 172, 238, FONDO)
        lcd.text("Buscando...", 40, 150, CIAN)
        lcd.show()

        try:
            q = consulta.strip().replace(" ", "%20")
            host = "es.wikipedia.org"
            ruta = "/w/api.php?action=query&list=search&format=json&utf8=1&srlimit=7&srsearch=" + q
            r = urequests.get("https://" + host + ruta, headers=headers)
            data = json.loads(r.text)
            r.close()
            hits = data.get("query", {}).get("search", [])
            resultados = [h.get("title", "") for h in hits if h.get("title")]
            if resultados:
                modo = "resultados"
                scroll_px = 0
            else:
                modo = "articulo"
                texto_crudo = "No se encontraron resultados para esa busqueda."
                formatear_texto()
                scroll_px = 0
        except Exception as e:
            modo = "articulo"
            texto_crudo = "Error de red: " + str(e)
            formatear_texto()
            scroll_px = 0

    def abrir_articulo(titulo):
        nonlocal modo, url_actual, texto_crudo, scroll_px
        gc.collect()
        url_actual = titulo
        lcd.fill_rect(0, 52, 172, 238, FONDO)
        lcd.text("Abriendo...", 40, 150, CIAN)
        lcd.show()

        try:
            t_url = titulo.replace(" ", "_")
            host = "es.wikipedia.org"
            ruta = "/api/rest_v1/page/summary/" + t_url
            r = urequests.get("https://" + host + ruta, headers=headers)
            txt = ""
            if r.status_code == 200:
                data = json.loads(r.text)
                txt = data.get("extract", "")
            r.close()
            texto_crudo = txt or "No hay resumen disponible."
            formatear_texto()
            modo = "articulo"
            scroll_px = 0
        except Exception as e:
            modo = "articulo"
            texto_crudo = "Error: " + str(e)
            formatear_texto()
            scroll_px = 0

    def dibujar():
        tam = get_tam_fuente()
        alto_linea = 14 if tam == 1 else (18 if tam == 2 else 22)
        lcd.fill_rect(0, 52, 172, 240, FONDO)

        if modo == "inicio":
            lcd.text("Buscador Web", 38, 68, NARANJA)
            lcd.fill_rect(10, 88, 152, 34, TARJETA)
            lcd.rect(10, 88, 152, 34, NARANJA)
            lcd.text("Toca para buscar", 22, 101, GRIS)

            lcd.text("Ejemplos:", 12, 138, CIAN)
            ejemplos = ["Suspension neumatica", "Motor turbo", "Zaragoza"]
            for i, ej in enumerate(ejemplos):
                y = 156 + i * 36
                lcd.fill_rect(10, y, 152, 30, TARJETA)
                lcd.rect(10, y, 152, 30, BORDE)
                lcd.text(ej[:18], 16, y + 11, BLANCO)

        elif modo == "resultados":
            lcd.text("Elige un resultado:", 8, 56, AMARILLO)
            for i, tit in enumerate(resultados):
                y = 74 + i * 31
                if y > 265:
                    break
                lcd.fill_rect(6, y, 160, 27, TARJETA)
                lcd.rect(6, y, 160, 27, AZUL)
                lcd.text(tit[:19], 10, y + 9, BLANCO)

        elif modo == "articulo":
            alto_ven = 234
            alto_tot = len(lineas) * alto_linea
            for i, l in enumerate(lineas):
                y = 56 + i * alto_linea - scroll_px
                if 38 <= y <= 286:
                    dibujar_texto_ui(lcd, l, 4, y, BLANCO, tam)
            dibujar_scrollbar(lcd, 54, alto_ven, alto_tot, alto_ven, scroll_px)

        barra_estado(lcd, sd_ok, wlan.isconnected())
        lcd.fill_rect(4, 25, 24, 24, TARJETA)
        lcd.text("H", 12, 33, CIAN)
        lcd.fill_rect(32, 25, 136, 24, TARJETA)
        lcd.rect(32, 25, 136, 24, AZUL)
        lcd.text(url_actual[:15], 38, 33, BLANCO)

        barra_android(lcd)
        lcd.show()

    dibujar()
    inicio_x, inicio_y, prev_y, movido = None, None, None, False

    while True:
        tam = get_tam_fuente()
        alto_linea = 14 if tam == 1 else (18 if tam == 2 else 22)
        max_sc = max(0, len(lineas) * alto_linea - 234)
        pos = touch.get_touch()

        if pos:
            x, y = pos
            if inicio_y is None:
                inicio_x, inicio_y, prev_y, movido = x, y, y, False
            else:
                if abs(y - inicio_y) > 8:
                    movido = True
                if modo == "articulo" and movido and (y - prev_y) != 0 and max_sc > 0:
                    scroll_px = max(0, min(max_sc, scroll_px - (y - prev_y)))
                    dibujar()
                prev_y = y
        else:
            if inicio_y is not None and not movido:
                if toque_home(80, inicio_y):
                    return
                if 24 <= inicio_y <= 50 and inicio_x < 30:
                    modo = "inicio"
                    url_actual = "Inicio"
                    dibujar()
                elif 24 <= inicio_y <= 50 and inicio_x >= 30:
                    q = pedir_texto(lcd, touch, "Buscar tema:")
                    if q:
                        buscar_lista(q)
                    dibujar()
                elif modo == "inicio":
                    if 88 <= inicio_y <= 122:
                        q = pedir_texto(lcd, touch, "Buscar tema:")
                        if q:
                            buscar_lista(q)
                        dibujar()
                    elif 156 <= inicio_y <= 264:
                        idx = (inicio_y - 156) // 36
                        ejemplos = ["Suspension neumatica", "Motor turbo", "Zaragoza"]
                        if idx < len(ejemplos):
                            buscar_lista(ejemplos[idx])
                            dibujar()
                elif modo == "resultados":
                    if 74 <= inicio_y <= 285:
                        idx = (inicio_y - 74) // 31
                        if idx < len(resultados):
                            abrir_articulo(resultados[idx])
                            dibujar()
            inicio_x, inicio_y, prev_y, movido = None, None, None, False
        time.sleep_ms(10)
