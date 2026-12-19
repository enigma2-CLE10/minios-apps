from ui import *
import math, time

NOMBRE = "Cubo 3D"
ICONO_RAW = "/iconos/cubo3d.raw"
COLOR = INDIGO

FIGURAS = [
    (
        "Cubo 3D",
        [(-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
         (-1,-1, 1), (1,-1, 1), (1,1, 1), (-1,1, 1)],
        [(0,1),(1,2),(2,3),(3,0), (4,5),(5,6),(6,7),(7,4), (0,4),(1,5),(2,6),(3,7)]
    ),
    (
        "Piramide",
        [(0,-1.3,0), (-1.1,1.0,-1.1), (1.1,1.0,-1.1), (1.1,1.0,1.1), (-1.1,1.0,1.1)],
        [(0,1),(0,2),(0,3),(0,4), (1,2),(2,3),(3,4),(4,1)]
    ),
    (
        "Diamante",
        [(0,-1.5,0), (0,1.5,0), (-1.1,0,-1.1), (1.1,0,-1.1), (1.1,0,1.1), (-1.1,0,1.1)],
        [(0,2),(0,3),(0,4),(0,5), (1,2),(1,3),(1,4),(1,5), (2,3),(3,4),(4,5),(5,2)]
    ),
    (
        "Prisma",
        [(0,-1.1,-1.1), (-1.1,0.9,-1.1), (1.1,0.9,-1.1),
         (0,-1.1, 1.1), (-1.1,0.9, 1.1), (1.1,0.9, 1.1)],
        [(0,1),(1,2),(2,0), (3,4),(4,5),(5,3), (0,3),(1,4),(2,5)]
    ),
    (
        "Estrella",
        [(0,0,0), (0,-1.6,0), (0,1.6,0), (-1.6,0,0), (1.6,0,0), (0,0,-1.6), (0,0,1.6),
         (-0.7,-0.7,-0.7), (0.7,-0.7,-0.7), (0.7,0.7,-0.7), (-0.7,0.7,-0.7),
         (-0.7,-0.7,0.7),  (0.7,-0.7,0.7),  (0.7,0.7,0.7),  (-0.7,0.7,0.7)],
        [(1,7),(1,8),(1,11),(1,12), (2,9),(2,10),(2,13),(2,14),
         (3,7),(3,10),(3,11),(3,14), (4,8),(4,9),(4,12),(4,13),
         (5,7),(5,8),(5,9),(5,10), (6,11),(6,12),(6,13),(6,14)]
    )
]

def run(lcd, touch, sd_ok):
    idx_fig = 0
    zoom = 145
    vel = 1.0
    ang_x, ang_y, ang_z = 0.0, 0.0, 0.0

    frames = 0
    t_fps = time.ticks_ms()
    fps_actual = 0
    prev_touch = None
    tocando_ui = False

    while True:
        nombre_fig, vertices, aristas = FIGURAS[idx_fig]

        pos = touch.get_touch()
        if pos:
            x, y = pos
            if prev_touch is None:
                if toque_home(x, y):
                    return
                elif 258 <= y <= 288:
                    tocando_ui = True
                    if x < 68:
                        idx_fig = (idx_fig + 1) % len(FIGURAS)
                    elif x < 102:
                        zoom = min(230, zoom + 20)
                    elif x < 136:
                        zoom = max(75, zoom - 20)
                    else:
                        vel = 0.0 if vel > 0 else 1.0
                else:
                    tocando_ui = False

            if not tocando_ui and prev_touch is not None:
                ang_y += (x - prev_touch[0]) * 0.04
                ang_x += (y - prev_touch[1]) * 0.04
            prev_touch = (x, y)
        else:
            prev_touch = None
            tocando_ui = False
            ang_x += 0.05 * vel
            ang_y += 0.07 * vel
            ang_z += 0.03 * vel

        sx, cx = math.sin(ang_x), math.cos(ang_x)
        sy, cy = math.sin(ang_y), math.cos(ang_y)
        sz, cz = math.sin(ang_z), math.cos(ang_z)

        puntos_2d = []
        for vx, vy, vz in vertices:
            y1 = vy * cx - vz * sx
            z1 = vy * sx + vz * cx
            x2 = vx * cy + z1 * sy
            z2 = -vx * sy + z1 * cy
            x3 = x2 * cz - y1 * sz
            y3 = x2 * sz + y1 * cz

            factor = zoom / (z2 + 3.6)
            puntos_2d.append((int(86 + x3 * factor), int(142 + y3 * factor)))

        lcd.fill(NEGRO)

        paleta = (CIAN, ESMERALDA, AZUL, AMARILLO)
        for i, (a, b) in enumerate(aristas):
            x1, y1 = puntos_2d[a]
            x2, y2 = puntos_2d[b]
            col = paleta[i % len(paleta)]
            lcd.line(x1, y1, x2, y2, col)
            lcd.line(x1 + 1, y1, x2 + 1, y2, col)

        for px, py in puntos_2d:
            lcd.fill_rect(px - 2, py - 2, 5, 5, BLANCO)

        frames += 1
        ahora = time.ticks_ms()
        diff = time.ticks_diff(ahora, t_fps)
        if diff >= 500:
            fps_actual = int((frames * 1000) / diff)
            frames = 0
            t_fps = ahora

        lcd.text(f"FPS:{fps_actual}", 6, 8, AMARILLO)
        lcd.text(nombre_fig, 86, 8, CIAN)

        lcd.fill_rect(4, 260, 62, 26, INDIGO)
        lcd.text("FIGURA", 11, 269, BLANCO)

        lcd.fill_rect(70, 260, 30, 26, TARJETA)
        lcd.text("+", 81, 269, ESMERALDA)

        lcd.fill_rect(104, 260, 30, 26, TARJETA)
        lcd.text("-", 115, 269, ROJO)

        lcd.fill_rect(138, 260, 30, 26, AZUL if vel > 0 else NARANJA)
        lcd.text("||" if vel > 0 else ">", 146, 269, BLANCO)

        barra_android(lcd)
        lcd.show()
