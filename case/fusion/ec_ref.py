# EC stand-ins for the mock pictures while models/left_ec_pcb.step can't be made (kicad-cli blocked): plate, PCB, Topre housings
# (14.6 x 14, PCB top .. plate top + 2) and keycaps (18 x 18, plate + 6 .. + 14).  globals: SIDE (left), EC
exec(open('/Users/daiki/Projects/sage60/case/fusion/fx.py').read())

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
    if spec.get('PLATE_HOLE'):
        sk = c.sketches.add(c.xYConstructionPlane); sk.name = 'PLATE_HOLE'; draw(sk, spec['PLATE_HOLE'])
        i = c.features.extrudeFeatures.createInput(oc(profiles(sk)), FO.CutFeatureOperation)
        i.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(-pt / 10))
        i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI.createByReal(pt / 10)), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        i.participantBodies = [b for b in c.bRepBodies if b.name == 'PLATE']
        c.features.extrudeFeatures.add(i); sk.isVisible = False
    slab('PCB', spec['EC_PCB'], -(pt + gap) - 1.6, 1.6)
    caps = spec['EC_KEYCAPS']
    housings = []
    for k in range(0, len(caps), 4):                     # each keycap square is 4 lines; the housing = the same centre, 14.6 x 14
        pts = [l[1] for l in caps[k:k + 4]]
        cx, cy = sum(p[0] for p in pts) / 4, sum(p[1] for p in pts) / 4
        a = math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])
        hw, hh = 7.3, 7.0
        q = [(cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a)) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]
        housings += [('line', q[i], q[(i + 1) % 4]) for i in range(4)]
    slab('HOUSING', housings, -(pt + gap), pt + gap + 2.0, None)
    slab('KEYCAP', caps, 6.0, 8.0, None)
    for b in c.bRepBodies:
        b.opacity = 1.0
    print('EC_REF bodies', c.bRepBodies.count)
