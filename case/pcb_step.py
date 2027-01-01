"""PCB + parts (XIAO, sockets, diodes, JST, switch) + key switches + keycaps -> models/{left,right}{,_lp}_pcb.step
for the Fusion mocks (fusion/stage5.py). MX: Cherry MX + keycap_mx, LP: Kailh Choc + keycap_lp (keycap STEPs from fusion/keycap.py).
The boards point at ${KIPRJMOD}/../../../case/models, which a temporary copy can't resolve, so those paths are made absolute first.
Origin = KiCad (0,0), so STEP x = KiCad x, y = -KiCad y (= Fusion), board bottom z = 0, top z = 1.51."""
import os, re, subprocess, sys, tempfile
from geo import B

HERE = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/') + '/models/'     # forward slashes: a backslash is an escape in .kicad_pcb
KICAD = os.environ.get('KICAD_ROOT', 'C:/Program Files/KiCad/10.0')   # KiCad's install folder
PCBS = {'left': 'mx/left/mx.kicad_pcb', 'right': 'mx/right/mx_right.kicad_pcb', 'left_ec': 'ec/main/ec.kicad_pcb', 'right_ec': 'ec/right/ec_right.kicad_pcb'}
LOCAL = {'XIAO-nRF52840 v15.step', 'Kailh-CherryMX-Socket.step'}
# switch model (origin = PCB top), keycap model, keycap rim height above the PCB top (mm)
# MX: plate top = PCB + 5.0, stem top = plate + 10.2, rim = plate + 6.0 (4 mm travel leaves 2.0 above the plate)
# LP: plate top = PCB + 2.2, stem top = plate + 5.8 (Choc v1 model; v2 not measured), rim = plate + 3.3
VARIANTS = {'': ('cherry_mx.step', 'keycap_mx.step', 5.0 + 6.0), '_lp': ('kailh_choc.step', 'keycap_lp.step', 2.2 + 3.3)}

def fix(m):
    path = m.group(1); name = os.path.basename(path)
    if name in LOCAL: return '(model "%s"' % (HERE + name)
    return m.group(0)

def model(f, z=0.0):
    return '\n\t\t(model "%s"\n\t\t\t(offset\n\t\t\t\t(xyz 0 0 %g)\n\t\t\t)\n\t\t\t(scale\n\t\t\t\t(xyz 1 1 1)\n\t\t\t)\n\t\t\t(rotate\n\t\t\t\t(xyz 0 0 0)\n\t\t\t)\n\t\t)' % (HERE + f, z)

for side, f in PCBS.items():
    if sys.argv[1:] and side not in sys.argv[1:]: continue                 # pcb_step.py [left right left_ec right_ec]
    ec = side.endswith('_ec')
    txt = re.sub(r'\(model "([^"]*)"', fix, open(B + f, encoding='utf-8').read())
    for sfx, (sw, cap, rim) in ({'': (None, 'keycap_mx.step', 5.70 + 6.0)} if ec else VARIANTS).items():
        n = [0]
        def add(m):
            n[0] += 1; return m.group(1) + (model(sw) if sw else '') + model(cap, rim) + m.group(2)
        t = re.sub(r'(\n\t\(footprint "[^"]*%s[^"]*".*?)(\n\t\))' % ('ecs_pad' if ec else 'Hotswap'), add, txt, flags=re.S)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'pcb.kicad_pcb'); open(p, 'w', encoding='utf-8', newline='\n').write(t)
            out = HERE + '%s%s_pcb.step' % (side, sfx)
            r = subprocess.run([KICAD + '/bin/kicad-cli.exe', 'pcb', 'export', 'step', '--subst-models', '--user-origin', '0x0mm', '-f', '-o', out, p],
                               capture_output=True, encoding='utf-8', errors='replace')
        miss = [l for l in (r.stdout + r.stderr).splitlines() if 'not found' in l.lower() or 'cannot' in l.lower()]
        assert r.returncode == 0 and os.path.getsize(out) > 1e6, r.stderr[-2000:]
        print(side + sfx, '%d keys' % n[0], '%.1f MB' % (os.path.getsize(out) / 1e6), 'missing:', len(miss))
        for l in miss: print('  ', l)
