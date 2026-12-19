from ui import *
from teclado import pedir_texto
import os, gc, time

NOMBRE = "Terminal"
ICONO_RAW = "/iconos/terminal.raw"
COLOR = NEGRO

def run(lcd, touch, sd_ok):
    cwd = "/"
    historial = ["MiniOS CMD v1.0", "Escribe 'help'", ""]

    def log(texto):
        for i in range(0, len(texto), 20):
            historial.append(texto[i:i+20])
        while len(historial) > 15:
            historial.pop(0)

    def dibujar():
        lcd.fill(NEGRO)
        barra_estado(lcd, sd_ok)
        for i, linea in enumerate(historial):
            lcd.text(linea, 4, 26 + i * 14, ESMERALDA)
        
        # Botón grande inferior para abrir teclado y escribir comando
        lcd.fill_rect(4, 254, 164, 32, TARJETA)
        lcd.rect(4, 254, 164, 32, CIAN)
        lcd.text(f"{cwd[-8:]}> [ESCRIBIR]", 10, 266, BLANCO)
        barra_android(lcd)
        lcd.show()

    def ejecutar_cmd(linea):
        nonlocal cwd
        log(f"{cwd}> {linea}")
        partes = linea.strip().split(" ")
        cmd = partes[0].lower()
        args = partes[1:]

        try:
            if cmd == "help":
                log("dir cd md rd del")
                log("copy ren type cls")
                log("mem wget py <cod>")
            elif cmd == "cls":
                historial.clear()
            elif cmd in ("dir", "ls"):
                for f in os.listdir(cwd):
                    log(" " + f)
            elif cmd == "cd" and args:
                destino = args[0]
                if destino == "..":
                    cwd = "/".join(cwd.rstrip("/").split("/")[:-1]) or "/"
                elif destino.startswith("/"):
                    os.listdir(destino)
                    cwd = destino
                else:
                    nueva = cwd.rstrip("/") + "/" + destino
                    os.listdir(nueva)
                    cwd = nueva
            elif cmd in ("md", "mkdir") and args:
                os.mkdir(cwd.rstrip("/") + "/" + args[0])
                log("Carpeta creada")
            elif cmd in ("rd", "rmdir") and args:
                os.rmdir(cwd.rstrip("/") + "/" + args[0])
                log("Carpeta borrada")
            elif cmd in ("del", "rm") and args:
                os.remove(cwd.rstrip("/") + "/" + args[0])
                log("Archivo borrado")
            elif cmd in ("ren", "move") and len(args) >= 2:
                os.rename(cwd.rstrip("/") + "/" + args[0], cwd.rstrip("/") + "/" + args[1])
                log("Movido/Renombrado")
            elif cmd == "copy" and len(args) >= 2:
                with open(cwd.rstrip("/") + "/" + args[0], "rb") as f1, open(cwd.rstrip("/") + "/" + args[1], "wb") as f2:
                    f2.write(f1.read())
                log("Copiado OK")
            elif cmd in ("type", "cat") and args:
                with open(cwd.rstrip("/") + "/" + args[0], "r") as f:
                    log(f.read(200))
            elif cmd == "echo" and ">" in args:
                idx = args.index(">")
                txt = " ".join(args[:idx])
                arch = cwd.rstrip("/") + "/" + args[idx+1]
                with open(arch, "w") as f:
                    f.write(txt)
                log("Guardado")
            elif cmd == "mem":
                gc.collect()
                log(f"Libre: {gc.mem_free()//1024} KB")
            elif cmd == "wget" and len(args) >= 2:
                import urequests
                log("Descargando...")
                dibujar()
                r = urequests.get(args[0])
                with open(cwd.rstrip("/") + "/" + args[1], "wb") as f:
                    f.write(r.content)
                r.close()
                log("Descarga OK!")
            elif cmd == "py" and args:
                res = eval(" ".join(args))
                log(str(res))
            else:
                log("Comando no valido")
        except Exception as e:
            log("Err: " + str(e))

    dibujar()
    tocando_antes = False

    while True:
        pos = touch.get_touch()
        if pos and not tocando_antes:
            x, y = pos
            if toque_home(x, y):
                return
            if 252 <= y <= 288:
                cmd = pedir_texto(lcd, touch, f"CMD ({cwd}):")
                if cmd:
                    ejecutar_cmd(cmd)
                dibujar()
            tocando_antes = True
        elif not pos:
            tocando_antes = False
        time.sleep_ms(15)
