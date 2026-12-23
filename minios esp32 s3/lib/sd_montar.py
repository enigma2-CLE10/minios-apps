import machine, os

def montar_sd():
    try:
        sd = machine.SDCard(slot=1, width=4, sck=16, cmd=15, data=(17, 18, 13, 14))
        os.mount(sd, "/sd")
        stat = os.statvfs("/sd")
        gb_totales = (stat[0] * stat[2]) / (1024**3)
        gb_libres = (stat[0] * stat[3]) / (1024**3)
        return True, gb_totales, gb_libres
    except Exception as e:
        return False, 0, str(e)
