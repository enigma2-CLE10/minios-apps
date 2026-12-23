from ui import *
import socket, network, os, gc, time

NOMBRE = "Recibir"
ICONO_RAW = "/iconos/recibir.raw"
COLOR = ESMERALDA

HTML_PAGINA = """<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{background:#12151c;color:#fff;font-family:sans-serif;text-align:center;padding:20px}
.btn{background:#2d87ff;color:#fff;padding:15px 25px;border:none;border-radius:10px;font-size:18px;margin-top:15px}
</style></head><body><h2>MiniOS ESP32</h2><p>Elige una foto de tu movil:</p>
<input type="file" id="f" accept="image/*"><br><button class="btn" onclick="enviar()">Enviar a Galeria</button>
<p id="st"></p><canvas id="c" width="172" height="320" style="display:none"></canvas>
<script>
async function enviar(){
 let file=document.getElementById('f').files[0]; if(!file)return;
 document.getElementById('st').innerText='Enviando '+file.name+'...';
 let img=new Image(); img.src=URL.createObjectURL(file);
 await img.decode();
 let cv=document.getElementById('c'), ctx=cv.getContext('2d');
 ctx.fillStyle='#000'; ctx.fillRect(0,0,172,320);
 let s=Math.min(172/img.width, 320/img.height);
 let w=img.width*s, h=img.height*s;
 ctx.drawImage(img, (172-w)/2, (320-h)/2, w, h);
 let d=ctx.getImageData(0,0,172,320).data;
 let buf=new Uint8Array(172*320*2), j=0;
 for(let i=0;i<d.length;i+=4){
  let c=((d[i]&0xF8)<<8)|((d[i+1]&0xFC)<<3)|(d[i+2]>>3);
  buf[j++]=(c>>8)&0xFF; buf[j++]=c&0xFF;
 }
 let nombre=encodeURIComponent(file.name.replace(/\.[^/.]+$/, ""));
 await fetch('/upload?name='+nombre,{method:'POST',body:buf});
 document.getElementById('st').innerText='Guardada: '+nombre+'.raw';
}
</script></body></html>"""

def limpiar_nombre(raw_name):
    permitidos = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
    base = raw_name.replace("%20", "_").replace(" ", "_")
    limpio = "".join(c for c in base if c in permitidos)
    return (limpio[:22] or "foto") + ".raw"

def run(lcd, touch, sd_ok):
    wlan = network.WLAN(network.STA_IF)
    recibidas = 0
    ultima_foto = ""

    def dibujar(aviso=""):
        lcd.fill(FONDO)
        barra_estado(lcd, sd_ok, wlan.isconnected())
        lcd.text("TRANSFERENCIA", 26, 30, CIAN)
        
        if not wlan.isconnected():
            lcd.text("Conecta Wi-Fi en", 16, 110, ROJO)
            lcd.text("Ajustes primero.", 16, 128, BLANCO)
        else:
            ip = wlan.ifconfig()[0]
            lcd.text("Abre en tu movil:", 12, 65, GRIS)
            lcd.fill_rect(6, 85, 160, 32, TARJETA)
            lcd.rect(6, 85, 160, 32, ESMERALDA)
            lcd.text(f"http://{ip}", 10, 97, AMARILLO)
            lcd.text(f"Recibidas: {recibidas}", 12, 138, BLANCO)
            if aviso:
                lcd.text(aviso[:20], 12, 160, CIAN)
            elif ultima_foto:
                lcd.text(ultima_foto[:20], 12, 160, ESMERALDA)

        barra_android(lcd)
        lcd.show()

    dibujar()
    if not wlan.isconnected():
        while True:
            pos = touch.get_touch()
            if pos and toque_home(*pos):
                return
            time.sleep_ms(20)

    carpeta_dest = "/sd/fotos" if sd_ok else "/fotos"
    try:
        os.mkdir(carpeta_dest)
    except Exception:
        pass

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('', 80))
    s.listen(2)
    s.setblocking(False)

    TAM_EXACTO = 172 * 320 * 2  # 110.080 bytes

    while True:
        pos = touch.get_touch()
        if pos and toque_home(*pos):
            s.close()
            return

        try:
            conn, _ = s.accept()
            conn.settimeout(5.0)
            
            buffer_rx = bytearray()
            while b"\r\n\r\n" not in buffer_rx and len(buffer_rx) < 4096:
                trozo = conn.recv(512)
                if not trozo:
                    break
                buffer_rx.extend(trozo)

            if b"POST /upload" in buffer_rx:
                gc.collect()
                dibujar("Recibiendo...")
                cabecera_raw, resto = bytes(buffer_rx).split(b"\r\n\r\n", 1)
                primera_linea = cabecera_raw.split(b"\r\n")[0].decode("utf-8", "ignore")
                
                nombre_arch = "foto.raw"
                if "name=" in primera_linea:
                    parte_n = primera_linea.split("name=")[1].split(" ")[0]
                    nombre_arch = limpiar_nombre(parte_n)

                ruta_final = carpeta_dest + "/" + nombre_arch
                escritos = 0
                with open(ruta_final, "wb") as f:
                    if resto:
                        trozo_ini = resto[:TAM_EXACTO]
                        f.write(trozo_ini)
                        escritos += len(trozo_ini)
                    while escritos < TAM_EXACTO:
                        chunk = conn.recv(min(4096, TAM_EXACTO - escritos))
                        if not chunk:
                            break
                        f.write(chunk)
                        escritos += len(chunk)
                    if escritos < TAM_EXACTO:
                        f.write(bytearray(TAM_EXACTO - escritos))

                for f_res in os.listdir(carpeta_dest):
                    if f_res.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                        os.remove(carpeta_dest + "/" + f_res)

                recibidas += 1
                ultima_foto = nombre_arch
                conn.send(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK")
                conn.close()
                gc.collect()
                dibujar()
            else:
                resp = HTML_PAGINA.encode("utf-8")
                conn.send(b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: " + str(len(resp)).encode() + b"\r\n\r\n")
                conn.sendall(resp)
                conn.close()
        except Exception:
            pass
        time.sleep_ms(15)
