"""One native SolidCraft feature for a circular-section helical compression spring.

The nominal axis is +Z. The start reference is the lower *outside* face, not
the wire centre. The coil has uniform pitch and open axial end cuts. This is
an installed-length reference, not a drawing of a ground-ended supplier part.

Run standalone to regenerate the .sc, .step and measurement report under
evidence. Optional --snapshot adds a mesh check at the leg's export quality.
"""
import argparse
import hashlib
import math
import subprocess

from cad import CAD, OUT, dump, sc


def add_coil(self, n, xy, zmin, length, od, wire, turns):
    """Append geometry only. Register group, category and finish in the caller."""
    if od <= 2 * wire or wire <= 0 or turns < 1 or (length - wire) / turns <= wire:
        raise ValueError('Coil needs positive bore and open turns at installed length')
    self.c('solid.coil', diameter=round(od-wire, 9), turns=turns, height=length,
           height_measure='overall', section='circular', section_position='center',
           section_size=wire, axis='Z', base=[*xy, round(zmin + wire/2, 9)],
           end_cut='axial', **self.style(n, 'new'))


def standalone(args):
    v = CAD()
    n = 'R_Coil'
    add_coil(v, n, args.xy, args.zmin, args.length, args.od, args.wire, args.turns)
    v.c('document.inspect', measure=True)
    path = OUT / 'full-coil.sc'
    step = path.with_suffix('.step')
    result = sc(v.cmds, '--save', path, '--out', step)[-1]
    assert len(result['timeline']) == len(result['bodies']) == 1
    feature, = result['timeline']
    body, = result['bodies']
    assert feature['type'] == 'CoilFeature' and not feature.get('error') and not feature.get('warning')
    assert body['closed'] and body['name'] == n
    # With axial cuts SolidCraft holds the section in the radial/axial plane.
    # Its swept volume is wire area times the circumferential projection.
    volume = math.pi * (args.wire/2)**2 * math.pi * (args.od-args.wire) * args.turns
    expected = {'min': [x-args.od/2 for x in args.xy]+[args.zmin],
                'max': [x+args.od/2 for x in args.xy]+[args.zmin+args.length]}
    assert abs(body['volume_mm3']/volume - 1) < .001
    assert max(abs(x-y) for side in expected for x, y in
               zip(body['bbox'][side], expected[side])) < .002
    with step.open('rb') as stream:
        assert sum(b'MANIFOLD_SOLID_BREP(' in line for line in stream) == 1
    roundtrip, = sc([v.cmds[-1]], '--in', step)
    checked, = roundtrip['bodies']
    assert checked['closed'] and checked['name'] == n
    assert abs(checked['volume_mm3'] - body['volume_mm3']) < .01
    report = dict(input=vars(args),
                  pitch_mm=(args.length-args.wire)/args.turns,
                  feature=feature['type'], volume_theoretical_mm3=volume,
                  volume_native_mm3=body['volume_mm3'], bbox=body['bbox'],
                  closed=body['closed'], step_solids=1, step_reimport_mm3=checked['volume_mm3'],
                  limits='Uniform pitch, axial ends. Dimensions at stated length only. Not a manufacturing specification.')
    if args.snapshot:
        from check import snapshot, make
        mesh = path.with_suffix('.json')
        subprocess.run(['solidcraft-cli', 'export-snapshot', str(path), '--tolerance', '.015',
                        '--out', str(mesh)], check=True)
        (name, vertices, faces), = snapshot(mesh)
        measured = make(vertices, faces).volume()
        assert name == n and abs(measured/body['volume_mm3']-1) < .03
        report.update(mesh_triangles=len(faces), mesh_volume_mm3=measured)
    report['sha256'] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (path, step)}
    dump('evidence/full-coil-check.json', report)
    print(report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--xy', type=float, nargs=2, default=[36., -26.])
    parser.add_argument('--zmin', type=float, default=-2.5)
    parser.add_argument('--length', type=float, default=40.)
    parser.add_argument('--od', type=float, default=12.)
    parser.add_argument('--wire', type=float, default=1.4)
    parser.add_argument('--turns', type=int, default=18)
    parser.add_argument('--snapshot', action='store_true')
    standalone(parser.parse_args())
