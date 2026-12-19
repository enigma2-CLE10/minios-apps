from ui import *
import math, time

NOMBRE = "Cubo 3D"
ICONO_RAW = "/iconos/cubo3d.raw"
COLOR = INDIGO

# 8 vértices de un cubo centrado en (0, 0, 0)
VERTICES = [
    (-1, -1, -1), ( 1, -1, -1), ( 1,  1, -1), (-1,  1, -1),
    (-1, -1,  1), ( 1, -1,  1), ( 1,  1,  1), (-1,  1,  1)
]

# 12 aristas conectando los vértices
ARISTAS = [
    (0, 1), (1, 2), (2, 3), (3, 0),  # Cara trasera
    (4, 5), (5, 6), (6, 7), (7, 4),  # Cara delantera
    (0, 4), (1, 5), (2, 6), (3, 7)   # Uniones laterales
]

def run(lcd, touch, sd_ok):
    ang_x = 0.0
    ang_y = 0.0
    ang_z = 0.0

    # Variables para medir FPS reales cada medio segundo
    frames = 0
    t_fps = time.ticks_ms()
    fps_actual = 0

    prev_touch = None

    while True:
        # 1. Leer táctil: si arrastras el dedo giras el cubo a mano, si tocas abajo sales
        pos = touch.get_touch()
        if pos:
            x, y = pos
            if prev_touch is None and toque_home(x, y):
                return
            if prev_touch is not None:
                ang_y += (x - prev_touch[0]) * 0.04
                ang_x += (y - prev_touch[1]) * 0.04
            prev_touch = (x, y)
        else:
            prev_touch = None
            # Rotación automática continua en los 3 ejes
            ang_x += 0.05
            ang_y += 0.07
            ang_z += 0.03

        # 2. Precalcular senos y cosenos de este fotograma
        sx, cx = math.sin(ang_x), math.cos(ang_x)
        sy, cy = math.sin(ang_y), math.cos(ang_y)
        sz, cz = math.sin(ang_z), math.cos(ang_z)

        # 3. Proyectar los 8 vértices 3D a coordenadas 2D de pantalla (172x320)
        puntos_2d = []
        for vx, vy, vz in VERTICES:
            # Rotación X
            y1 = vy * cx - vz * sx
            z1 = vy * sx + vz * cx
            # Rotación Y
            x2 = vx * cy + z1 * sy
            z2 = -vx * sy + z1 * cy
            # Rotación Z
            x3 = x2 * cz - y1 * sz
            y3 = x2 * sz + y1 * cz

            # Proyección en perspectiva
            factor = 145 / (z2 + 3.6)
            px = int(86 + x3 * factor)
            py = int(152 + y3 * factor)
            puntos_2d.append((px, py))

        # 4. Dibujar fotograma
        lcd.fill(NEGRO)

        # Dibujar las 12 aristas con grosor doble para que se vea nítido
        for idx, (a, b) in enumerate(ARISTAS):
            x1, y1 = puntos_2d[a]
            x2, y2 = puntos_2d[b]
            col = CIAN if idx < 4 else (ESMERALDA if idx < 8 else AZUL)
            lcd.line(x1, y1, x2, y2, col)
            lcd.line(x1 + 1, y1, x2 + 1, y2, col)

        # Dibujar puntos brillantes en las 8 esquinas del cubo
        for px, py in puntos_2d:
            lcd.fill_rect(px - 2, py - 2, 5, 5, BLANCO)

        # 5. Calcular y mostrar FPS en la esquina superior izquierda
        frames += 1
        ahora = time.ticks_ms()
        diff = time.ticks_diff(ahora, t_fps)
        if diff >= 500:
            fps_actual = int((frames * 1000) / diff)
            frames = 0
            t_fps = ahora

        lcd.text(f"FPS: {fps_actual}", 6, 8, AMARILLO)
        barra_android(lcd)
        lcd.show()
