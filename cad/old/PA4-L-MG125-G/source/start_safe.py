from time import sleep
import ctypes,sys
def wait(required):
    m=(ctypes.c_uint64*8)();m[0]=64
    for _ in range(180):
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        if m[4]>required*1.e6:return
        sleep(2)
    raise RuntimeError('Insufficient commit')
if __name__=='__main__':wait(float(sys.argv[1]))
