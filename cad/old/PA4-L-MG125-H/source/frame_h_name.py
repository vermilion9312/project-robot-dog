import sys,types
from pathlib import Path
path=Path(__file__).with_name('full_native.py')
a=types.ModuleType('full_native')
a.__file__=str(path);sys.modules[a.__name__]=a
exec(compile(path.read_text().replace('NAME="PA4-L-MG125-G"','NAME="PA4-L-MG125-H"'),str(path),'exec'),a.__dict__)
import runpy
runpy.run_path(str(path.with_name("frame_g.py")),run_name="__main__")
