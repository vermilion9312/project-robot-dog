from outlines import *
import subprocess,time
def run_embedded(exe, work):
    log = work / 'job.log'
    dest = work / 'offline.gcode'
    cmd = [str(exe), '--cli', '--slice', '0', '--z-hop-types','Normal Lift','--outputdir', str(work),
           str(work / 'plate.3mf')]
    # Some Windows builds discard the staged export on exit. Preserve only this
    # child process's own staged file. Require successful finalization after exit.
    tmp = (Path(tempfile.gettempdir()) / 'crealityprint_model').resolve()
    with log.open('wb') as stream:
        child = subprocess.Popen(cmd, cwd=work, stdout=stream, stderr=subprocess.STDOUT,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        candidate = None
        deadline = time.monotonic() + 360
        try:
            while child.poll() is None:
                if time.monotonic() >= deadline:
                    raise ValueError('Local slicer timed out')
                if candidate is None:
                    hit = re.search(r'export path ([^\r\n]+?\.gcode)\s*$', log.read_text(
                        encoding='utf-8', errors='replace'), re.MULTILINE)
                    if hit:
                        path = Path(hit[1]).resolve()
                        if (tmp in path.parents and path.parent.name == 'Metadata'
                                and f'#{child.pid}#' in path.parent.parent.name
                                and path.name == f'.{child.pid}.0.gcode'):
                            candidate = path
                if candidate is None:
                    for folder in tmp.glob(f'*#{child.pid}#*'):
                        path=folder/'Metadata'/f'.{child.pid}.0.gcode'
                        if path.parent.is_dir() and path.resolve()==path:
                            candidate=path
                            break
                if candidate and not dest.exists():
                    try:
                        if candidate.is_file() and not candidate.is_symlink():
                            tool.os.link(candidate, dest)
                    except OSError:
                        pass
                time.sleep(0 if candidate and not dest.exists() else .001)
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait(timeout=15)
    require(child.returncode == 0, f'Slicer exit code {child.returncode}')
    if dest.is_file():
        final_log = log.read_text(encoding='utf-8', errors='replace').replace('\\', '/')
        require(f'to {candidate.as_posix()} successfully' in final_log and
                'Exporting G-code finished' in final_log, 'Incomplete slicer export')
    else:
        normal = [p for p in work.glob('*.gcode') if p.is_file()]
        require(len(normal) == 1, 'CLI did not retain an unambiguous export. Use the slicer UI.')
        dest = normal[0]
    return dest


