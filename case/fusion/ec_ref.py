# EC stand-ins for the mock pictures while models/left_ec_pcb.step can't be made (kicad-cli blocked): plate, PCB, Topre housings
# (14.6 x 14, PCB top .. plate top + 2), the scan module on the PCB and keycaps (18 x 18, plate + 6 .. + 14).  globals: SIDE (left), EC
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())

def run(_c):
    spec = json.load(open(SCR + '%s%s_spec.json' % (SIDE, SFX)))
    d = design(DOC); r = d.rootComponent
    for o in [o for o in r.occurrences if o.component.name == 'EC_REF']: o.deleteMe()
    occ = r.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c = occ.component; c.name = 'EC_REF'
    v = lambda n: d.userParameters.itemByName(n).value * 10
    pt, gap = v('plate_t'), v('pcb_gap')
    def slab(name, curves, z0, h, pick=max):
        sk = c.sketches.add(c.xYConstructionPlane); sk.name = name; draw(sk, curves)
        prof = oc(profiles(sk)) if pick is None else oc([pick(profiles(sk), key=lambda p: p.areaProperties().area)])
        i = c.features.extrudeFeatures.createInput(prof, FO.NewBodyFeatureOperation)
        i.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(z0 / 10))
        i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI.createByReal(h / 10)), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        f = c.features.extrudeFeatures.add(i)
        for k in range(f.bodies.count): f.bodies.item(k).name = name
        sk.isVisible = False
        return f
    slab('PLATE', spec['PLATE_SURFACE'], -pt, pt)
    if spec.get('PLATE_HOLE') or spec.get('PLATE_WINDOW'):
        sk = c.sketches.add(c.xYConstructionPlane); sk.name = 'PLATE_HOLE'; draw(sk, spec.get('PLATE_HOLE', []) + spec.get('PLATE_WINDOW', []))
        i = c.features.extrudeFeatures.createInput(oc(profiles(sk)), FO.CutFeatureOperation)
        i.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(-pt / 10))
        i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI.createByReal(pt / 10)), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        i.participantBodies = [b for b in c.bRepBodies if b.name == 'PLATE']
        c.features.extrudeFeatures.add(i); sk.isVisible = False
    slab('PCB', spec['EC_PCB'], -(pt + gap) - 1.6, 1.6)
    slab('SCAN_MODULE', spec['EC_SCAN_MODULE'], -(pt + gap), 4.2 + 1.6)   # on the top face, upside down in round-pin sockets 4.2 + board 1.6 (through PLATE_WINDOW)
    caps = spec['EC_KEYCAPS']
    housings = spec['EC_PLATE_CUTS']                     # the plate cutouts of the footprint (14.6 along the key's x; was 90 deg off before 2026-12-04)
    slab('HOUSING', housings, -(pt + gap), pt + gap + 2.0, None)
    slab('KEYCAP', caps, 6.0, 8.0, None)
    for b in c.bRepBodies:
        b.opacity = 1.0
    print('EC_REF bodies', c.bRepBodies.count)
