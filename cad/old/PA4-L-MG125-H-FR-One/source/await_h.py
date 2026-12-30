from pathlib import Path
import time,ctypes
E=Path(__file__).resolve().parents[2]/'PA4-L-MG125-H/evidence'
m=(ctypes.c_uint64*8)();m[0]=64
for i in range(120):
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    if (E/'leg-pilot-inspect.json').is_file() and m[4]>=1e9:
        time.sleep(.5)
        print('ready')
        break
    time.sleep(2)
else: raise RuntimeError('waiting for pilot or memory')
