from machine import Pin, SPI
import time, framebuf

class JD9853(framebuf.FrameBuffer):
    def __init__(self):
        self.width = 172
        self.height = 320
        
        self.cs = Pin(21, Pin.OUT, value=1)
        self.dc = Pin(45, Pin.OUT, value=1)
        self.rst = Pin(40, Pin.OUT, value=1)
#       self.bl = Pin(46, Pin.OUT, value=1)
        
        self.spi = SPI(1, baudrate=80_000_000, polarity=0, phase=0,
                       sck=Pin(38), mosi=Pin(39), miso=None)
        
        self.buffer = bytearray(self.width * self.height * 2)
        super().__init__(self.buffer, self.width, self.height, framebuf.RGB565)
        self.init_display()

    def write_cmd(self, cmd):
        self.dc.value(0)
        self.cs.value(0)
        self.spi.write(bytearray([cmd]))
        self.cs.value(1)

    def write_data(self, data):
        self.dc.value(1)
        self.cs.value(0)
        self.spi.write(bytearray(data) if isinstance(data, list) else data)
        self.cs.value(1)

    def init_display(self):
        self.rst.value(1)
        time.sleep_ms(50)
        self.rst.value(0)
        time.sleep_ms(50)
        self.rst.value(1)
        time.sleep_ms(120)

        self.write_cmd(0x11) # Sleep out
        time.sleep_ms(120)
        self.write_cmd(0x36) # Espejo horizontal corregido
        self.write_data([0x48])
        self.write_cmd(0x3A) # 16-bit RGB565
        self.write_data([0x05])
        self.write_cmd(0x20) # Inversion off (colores normales)
        self.write_cmd(0x29) # Display On

    def show(self):
        self.write_cmd(0x2A)
        self.write_data([0x00, 34, 0x00, 34 + self.width - 1])
        self.write_cmd(0x2B)
        self.write_data([0x00, 0, (self.height - 1) >> 8, (self.height - 1) & 0xFF])
        self.write_cmd(0x2C)
        self.write_data(self.buffer)
