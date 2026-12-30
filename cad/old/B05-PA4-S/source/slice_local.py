"""Run the installed mechanism-builder slicer with a local copy fallback.

Some Windows workspaces disallow hard links, even on the same volume. Retain
the child's own completed export by an ordinary file copy. The slicer script
still selects the child path, checks completion and calls check_k1 unmodified.
"""
import importlib.util
import os
from pathlib import Path
import shutil
import sys


class CopyFiles:
    def __getattr__(self, name):
        return getattr(os, name)

    @staticmethod
    def link(source, dest):
        try:
            return os.link(source, dest)
        except OSError:
            pass
        tmp = dest.with_suffix('.partial')
        try:
            shutil.copyfile(source, tmp)
            tmp.replace(dest)
        finally:
            tmp.unlink(missing_ok=True)


if __name__ == '__main__':
    tool = Path(sys.argv.pop(1))
    sys.path.insert(0, str(tool.parent))
    spec = importlib.util.spec_from_file_location('slice_k1', tool)
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    driver.os = CopyFiles()
    check_measurement = driver.measure
    def show_measurement(file, bounds):
        try:
            return check_measurement(file, bounds)
        except ValueError:
            with file.open(encoding='utf8') as f:
                header = f.read(2048)
            marks = [s for s in header.splitlines() if s.startswith(('; MIN','; MAX'))]
            print('Expected bounds', bounds, 'Creality bounds', marks, flush=True)
            raise
    driver.measure = show_measurement
    driver.main()
