"""Audit the actual EasyEDA Gerber export in a disposable work directory."""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import dfm_plot
import jlc_audit
from integrate import ROOT
from jlc_plane import separate


def prepare(work):
    if work.parent.resolve() != (ROOT / 'automation').resolve():
        raise ValueError('Choose a work folder under pcb/automation')
    if not (work / 'Gerber.zip').is_file():
        raise FileNotFoundError('Export Gerber.zip in EasyEDA Pro first')
    for script in (ROOT / 'cam').glob('*.py'):
        shutil.copyfile(script, work / script.name)
    dfm_plot.plot(work)
    for test in ('copper', 'nets', 'mask', 'silk', 'paste', 'contacts'):
        with (work / (test + '.log')).open('wb') as log:
            subprocess.run(
                [sys.executable, '-B', '-X', 'utf8', str(work / (test + '.py'))], stdout=log, check=True
            )
    report = jlc_audit.audit(work)
    copper = report['copper']
    if copper['opens'] or copper['shorts'] or copper['orphan_groups']:
        raise ValueError('Disconnected copper or wrong connections')
    for layer, results in copper['layers'].items():
        if results['nearest_different_net'][0] < 0.2 or results['outside']:
            raise ValueError(f'Check clearance and perimeter on {layer}')
    return report


def online_zip(work, dest):
    layers = ('GTL', 'GBL', 'G1', 'G2', 'GTO', 'GBO', 'GTS', 'GBS', 'GTP', 'GKO')
    with zipfile.ZipFile(work / 'Gerber.zip') as z:
        keep = [n for n in z.namelist() if Path(n).suffix[1:] in layers]
        assert sorted(Path(n).suffix[1:] for n in keep) == sorted(layers)
        # The PTH file also contains all the vias. Do not drill them twice.
        keep.extend(['Drill_PTH_Through.DRL', 'Drill_NPTH_Through.DRL'])
        data = {n: separate(z.read(n)) if n.endswith(('.G1', '.G2')) else z.read(n) for n in keep}
        with zipfile.ZipFile(dest, 'x', zipfile.ZIP_DEFLATED) as out:
            for n in keep:
                out.writestr(n, data[n])
        with zipfile.ZipFile(dest) as out:
            assert out.namelist() == keep and all(out.read(n) == data[n] for n in keep)


if __name__ == '__main__':
    directory = ROOT / 'automation' / sys.argv[1]
    prepare(directory)
    online_zip(directory, directory / 'RobotDog_Main_v0.9.8_4L_1oz.zip')
