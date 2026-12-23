from machine import Pin, I2C
import time

class AXS5106L:
    def __init__(self, sda=42, scl=41, rst=47, irq=48, addr=0x63):
        self.rst = Pin(rst, Pin.OUT, value=1)
        self.irq = Pin(irq, Pin.IN, Pin.PULL_UP)
        
        self.rst.value(0)
        time.sleep_ms(200)
        self.rst.value(1)
        time.sleep_ms(300)
        
        self.i2c = I2C(0, sda=Pin(sda), scl=Pin(scl), freq=400_000)
        dispositivos = self.i2c.scan()
        self.addr = dispositivos[0] if dispositivos else addr
        
        self.ultimo_toque_ms = 0
        self.ultima_pos = None

    def get_touch(self):
        ahora = time.ticks_ms()
        # Lectura directa sin esperas largas para capturar toques rápidos
        try:
            self.i2c.writeto(self.addr, b'\x01')
            data = self.i2c.readfrom(self.addr, 14)
            if data[1] > 0:
                x = ((data[2] & 0x0F) << 8) | data[3]
                y = ((data[4] & 0x0F) << 8) | data[5]
                x = 171 - x
                if 0 <= x < 172 and 0 <= y < 320:
                    self.ultimo_toque_ms = ahora
                    self.ultima_pos = (x, y)
                    return self.ultima_pos
        except Exception:
            pass
        
        # Margen mínimo de 20ms para evitar microcortes al deslizar sin retrasar los clics
        if time.ticks_diff(ahora, self.ultimo_toque_ms) > 20:
            self.ultima_pos = None
            
        return self.ultima_pos
