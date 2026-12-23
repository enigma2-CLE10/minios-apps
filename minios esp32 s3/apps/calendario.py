from ui import *
from teclado import pedir_texto
import time, json

NOMBRE = "Calendario"
ICONO_RAW = "/iconos/calendario.raw"
COLOR = AZUL

MESES = [
    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
]

def cargar_eventos():
    try:
        with open("/eventos.json", "r") as f:
            return json.load(f)
    except Exception:
        return {}

def guardar_eventos(ev):
    try:
        with open("/eventos.json", "w") as f:
            json.dump(ev, f)
    except Exception:
        pass

def dias_en_mes(anio, mes):
    if mes in (1, 3, 5, 7, 8, 10, 12):
        return 31
    if mes in (4, 6, 9, 11):
        return 30
    bisiesto = (anio % 4 == 0 and anio % 100 != 0) or (anio % 400 == 0)
    return 29 if bisiesto else 28

def primer_dia_semana(anio, mes):
    # Devuelve 0=Lunes .. 6=Domingo usando mktime
    t = time.mktime((anio, mes, 1, 12, 0, 0, 0, 0))
    return time.localtime(t)[6]

def vista_dia(lcd, touch, clave_fecha, titulo_fecha, eventos, sd_ok):
    scroll_px = 0

    def dibujar():
        lista = eventos.get(clave_fecha, [])
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)

        # Cabecera estilo Android 4.4 Holo
        lcd.fill_rect(0, 22, 172, 26, TARJETA)
        lcd.hline(0, 47, 172, CIAN)
        lcd.text(titulo_fecha, 8, 31, CIAN)
        lcd.fill_rect(126, 25, 42, 20, AZUL)
        lcd.text("+NOTA", 128, 31, BLANCO)

        if not lista:
            lcd.text("Sin eventos este dia", 6, 130, GRIS)
            lcd.text("Pulsa +NOTA arriba", 14, 150, CIAN)
        else:
            for i, texto in enumerate(lista):
                y = 54 + i * 44 - scroll_px
                if 44 <= y <= 284:
                    lcd.fill_rect(6, y, 160, 38, TARJETA)
                    lcd.fill_rect(6, y, 4, 38, CIAN)
                    lcd.text(texto[:17], 14, y + 7, BLANCO)
                    lcd.text(texto[17:34], 14, y + 21, GRIS)
                    # Botón X a la derecha para borrar nota
                    lcd.fill_rect(144, y + 8, 18, 22, ROJO)
                    lcd.text("X", 149, y + 15, BLANCO)

        barra_android(lcd)
        lcd.show()

    dibujar()
    inicio_x, inicio_y, prev_y, movido = None, None, None, False

    while True:
        pos = touch.get_touch()
        lista = eventos.get(clave_fecha, [])
        max_sc = max(0, len(lista) * 44 - 230)

        if pos:
            x, y = pos
            if inicio_y is None:
                inicio_x, inicio_y, prev_y, movido = x, y, y, False
            else:
                if abs(y - inicio_y) > 8 or abs(x - inicio_x) > 15:
                    movido = True
                if movido and abs(y - prev_y) > abs(x - inicio_x) and max_sc > 0:
                    scroll_px = max(0, min(max_sc, scroll_px - (y - prev_y)))
                    dibujar()
                prev_y = y
        else:
            if inicio_y is not None:
                # Deslizar izquierda -> derecha vuelve al mes
                if movido and prev_y is not None and (pos is None):
                    pass
                if not movido:
                    if toque_home(inicio_x, inicio_y):
                        return True
                    # Botón +NOTA
                    elif 22 <= inicio_y <= 48 and inicio_x >= 122:
                        nota = pedir_texto(lcd, touch, "Evento / Nota:")
                        if nota:
                            eventos.setdefault(clave_fecha, []).append(nota)
                            guardar_eventos(eventos)
                        dibujar()
                    # Botón borrar X de un evento
                    elif 54 <= inicio_y <= 286 and inicio_x >= 140:
                        idx = (inicio_y - 54 + scroll_px) // 44
                        if 0 <= idx < len(lista):
                            lista.pop(idx)
                            if not lista:
                                eventos.pop(clave_fecha, None)
                            guardar_eventos(eventos)
                            dibujar()
                elif prev_y is not None:
                    # Volver al calendario mensual si deslizó horizontalmente
                    return False
            inicio_x, inicio_y, prev_y, movido = None, None, None, False
        time.sleep_ms(12)
def run(lcd, touch, sd_ok):
    eventos = cargar_eventos()
    hoy = time.localtime()
    anio_hoy, mes_hoy, dia_hoy = hoy[0], hoy[1], hoy[2]
    anio, mes = anio_hoy, mes_hoy

    def dibujar_mes():
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok)

        # Barra superior Holo (Mes Año + botones < HOY >)
        lcd.fill_rect(0, 22, 172, 28, TARJETA)
        lcd.hline(0, 49, 172, CIAN)
        lcd.fill_rect(4, 25, 22, 22, BORDE)
        lcd.text("<", 11, 32, BLANCO)

        titulo = f"{MESES[mes][:3]} {anio}"
        lcd.text(titulo, 32, 32, BLANCO)

        lcd.fill_rect(108, 25, 34, 22, AZUL)
        lcd.text("HOY", 113, 32, BLANCO)

        lcd.fill_rect(146, 25, 22, 22, BORDE)
        lcd.text(">", 153, 32, BLANCO)

        # Cabecera días de la semana (L M X J V S D)
        dias_sem = ["L", "M", "X", "J", "V", "S", "D"]
        for c, d in enumerate(dias_sem):
            col_txt = ROJO if c >= 5 else CIAN
            lcd.text(d, 10 + c * 24, 56, col_txt)
        lcd.hline(4, 68, 164, BORDE)

        # Cuadrícula de días del mes
        inicio_sem = primer_dia_semana(anio, mes)
        total_dias = dias_en_mes(anio, mes)

        for d in range(1, total_dias + 1):
            celda = inicio_sem + d - 1
            fila = celda // 7
            col = celda % 7
            x = 4 + col * 24
            y = 74 + fila * 34

            es_hoy = (anio == anio_hoy and mes == mes_hoy and d == dia_hoy)
            clave = f"{anio}-{mes:02d}-{d:02d}"
            tiene_ev = clave in eventos and len(eventos[clave]) > 0

            if es_hoy:
                lcd.fill_rect(x, y, 22, 30, AZUL)
            else:
                lcd.fill_rect(x, y, 22, 30, TARJETA)
                lcd.rect(x, y, 22, 30, BORDE)

            txt_d = str(d)
            off = 7 if len(txt_d) == 1 else 3
            lcd.text(txt_d, x + off, y + 8, BLANCO)

            # Punto indicador si este día tiene notas/eventos guardados
            if tiene_ev:
                lcd.fill_rect(x + 7, y + 23, 8, 4, ESMERALDA if not es_hoy else AMARILLO)

        # Pie informativo con número de eventos del mes
        prefijo_mes = f"{anio}-{mes:02d}-"
        total_ev_mes = sum(len(v) for k, v in eventos.items() if k.startswith(prefijo_mes))
        lcd.text(f"Eventos este mes: {total_ev_mes}", 8, 278, GRIS)

        barra_android(lcd)
        lcd.show()

    dibujar_mes()
    inicio_x, inicio_y, last_x, movido = None, None, None, False

    while True:
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if inicio_x is None:
                inicio_x, inicio_y, last_x, movido = x, y, x, False
            else:
                if abs(x - inicio_x) > 15 or abs(y - inicio_y) > 15:
                    movido = True
                last_x = x
        else:
            if inicio_x is not None:
                # Deslizar izquierda/derecha cambia de mes
                if movido and last_x is not None and abs(last_x - inicio_x) > 35:
                    if last_x - inicio_x < 0:
                        mes += 1
                        if mes > 12:
                            mes = 1
                            anio += 1
                    else:
                        mes -= 1
                        if mes < 1:
                            mes = 12
                            anio -= 1
                    dibujar_mes()
                elif not movido:
                    if toque_home(inicio_x, inicio_y):
                        return
                    # Botones barra superior (< / HOY / >)
                    elif 22 <= inicio_y <= 50:
                        if inicio_x < 30:
                            mes -= 1
                            if mes < 1:
                                mes = 12
                                anio -= 1
                        elif 106 <= inicio_x <= 142:
                            anio, mes = anio_hoy, mes_hoy
                        elif inicio_x > 144:
                            mes += 1
                            if mes > 12:
                                mes = 1
                                anio += 1
                        dibujar_mes()
                    # Toque sobre un día del calendario
                    elif 74 <= inicio_y <= 276:
                        fila = (inicio_y - 74) // 34
                        col = min(6, max(0, (inicio_x - 4) // 24))
                        dia = fila * 7 + col - primer_dia_semana(anio, mes) + 1
                        if 1 <= dia <= dias_en_mes(anio, mes):
                            clave = f"{anio}-{mes:02d}-{dia:02d}"
                            tit = f"{dia} {MESES[mes][:3]} {anio}"
                            salir_home = vista_dia(lcd, touch, clave, tit, eventos, sd_ok)
                            if salir_home:
                                return
                            dibujar_mes()
            inicio_x, inicio_y, last_x, movido = None, None, None, False
        time.sleep_ms(15)
