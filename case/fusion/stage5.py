# reference PCB + parts + switches + keycaps (models/<side>[_lp]_pcb.step from pcb_step.py) as occurrence PCB_REF, PCB top at -(plate_t + pcb_gap)
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())

def ec_parts(d, r, top):
    """what the EC STEP has no models of: Topre housings + sliders (models/ec_switch.step, from ec_switch.py), the scan module (upside down on 4.2 sockets, pin ends 1.1 over the plate),
    the M2 x 8 screws from under the PCB, ends 0.7 over the plate (low head 1.3 + the pan head's 2.1 as EC_PAN: check only)"""
    P = json.load(open(SCR + 'checkpts.json'))[SIDE + '_ec']; IDN = (adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0))
    for o in [o for o in r.occurrences if o.component.name.startswith('EC_PARTS')]: o.deleteMe()
    c = r.occurrences.addNewComponent(adsk.core.Matrix3D.create()).component; c.name = 'EC_PARTS'
    tbm = adsk.fusion.TemporaryBRepManager.get(); bf = c.features.baseFeatures.add(); bf.startEdit()
    def block(name, x, y, a, w, h, z0, z1):
        u, t = adsk.core.Vector3D.create(math.cos(a), math.sin(a), 0), adsk.core.Vector3D.create(-math.sin(a), math.cos(a), 0)
        c.bRepBodies.add(tbm.createBox(adsk.core.OrientedBoundingBox3D.create(P3((x, y), (z0 + z1) / 2), u, t, w / 10, h / 10, (z1 - z0) / 10)), bf).name = name
    sw = r.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    app.importManager.importToTarget(app.importManager.createSTEPImportOptions(os.path.join(SCR, 'models', 'ec_switch.step')), sw.component)
    def solids(q): return list(q.bRepBodies) + [b for h in q.occurrences for b in solids(h.component)]
    src = sorted((tbm.copy(b) for b in solids(sw.component)), key=lambda b: b.boundingBox.minPoint.z); sw.deleteMe(); assert len(src) == 2
    for x, y, a in P['keys']:
        for b0, name in zip(src, ('EC_HOUSING', 'EC_SLIDER')):
            b, q = tbm.copy(b0), adsk.core.Matrix3D.create()
            q.setToRotation(a, adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0)); q.translation = adsk.core.Vector3D.create(x / 10, y / 10, 0)
            tbm.transform(b, q); c.bRepBodies.add(b, bf).name = name
    x0, y0, x1, y1 = P['module']; block('EC_MODULE', (x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0, y1 - y0, top + 4.2, top + 5.8)
    for x in ((x0 + x1) / 2 - 6.35, (x0 + x1) / 2 + 6.35): block('EC_MODULE_PINS', x, (y0 + y1) / 2, 0, 2.5, 20.3, top - 1.6 - 1.4, top + 6.86)
    for x, y in P['screws']:
        for z0, z1, rad in ((top - 1.6 - 1.3, top - 1.6, 0.2), (top - 1.6, top - 1.6 + 8, 0.1)):
            c.bRepBodies.add(tbm.createCylinderOrCone(P3((x, y), z0), rad, P3((x, y), z1), rad), bf).name = 'EC_SCREW'
    bf.finishEdit(); print('EC_PARTS', c.bRepBodies.count)

def run(_c):
    d = design(DOC); r = d.rootComponent
    for o in [o for o in r.occurrences if o.component.name.startswith('PCB_REF')]: o.deleteMe()
    v = lambda n: d.userParameters.itemByName(n).value          # cm
    m = adsk.core.Matrix3D.create()
    gap = 0.45 if EC_TOP else v('pcb_gap')     # EC: Topre housings, PCB 0.70 lower than the MX's in the same case
    sx, sy = ((0.361412 if SIDE == 'left' else -0.361412), 2.41128) if EC_TOP else (0, 0)      # EC frame -> MX frame (ec_gasket_plate.EC)
    m.translation = adsk.core.Vector3D.create(sx, sy, -(v('plate_t') + gap) - 0.151)   # STEP board: bottom 0, top 1.51 mm
    # import into an occurrence that is already in place (moving the imported occurrence afterwards leaves some parts behind)
    occ = r.occurrences.addNewComponent(m); occ.component.name = 'PCB_REF'
    app.importManager.importToTarget(app.importManager.createSTEPImportOptions(os.path.join(SCR, 'models', '%s%s_pcb.step' % (SIDE, '_ec' if EC_TOP else SFX))), occ.component)
    bb = occ.boundingBox
    print(SIDE, 'PCB_REF bbox mm', [round(c * 10, 1) for c in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)])

# SW32 = Switronic ISH-1260-HA-G (Akizuki 115370; KiCad has a pin header in its place): body 9.1 x 2.6 x 3.5 standing on its pins,
# the pin row 0.3 in from its back face, knob 2.0 out of the front face (toward the outer wall), 1.5 wide + travel 2, centred on the
# middle pin; z from the PCB top (knob height from the datasheet's front view, approximate)
    pin_x, sgn = (188.428, 1) if SIDE == 'left' else (245.84 - 188.428, -1)
    def xs(a, b): return tuple(sorted((pin_x + sgn * a, pin_x + sgn * b)))
    boxes = {'SW_BODY': (xs(-0.3, 2.3), (-54.864 - 4.55, -54.864 + 4.55), (0.0, 3.5)),
             'SW_KNOB': (xs(2.3, 4.3), (-54.864 - 1.75, -54.864 + 1.75), (1.0, 2.5))}
    for o in [o for o in r.occurrences if o.component.name.startswith('SW_REF')]: o.deleteMe()
    top = -(v('plate_t') + gap) * 10
    if EC_TOP:
        ec_parts(d, r, top)
        for o in occ.childOccurrences.item(0).childOccurrences:          # the footprint's own housing model stands in the same place: hidden, still checked
            if o.component.name.startswith('Topre_OEM'): o.isLightBulbOn = False
    so = r.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c = so.component; c.name = 'SW_REF'
    tbm = adsk.fusion.TemporaryBRepManager.get(); bf = c.features.baseFeatures.add(); bf.startEdit()
    for name, ((x0, x1), (y0, y1), (z0, z1)) in boxes.items():
        ob = adsk.core.OrientedBoundingBox3D.create(P3(((x0 + x1) / 2, (y0 + y1) / 2), top + (z0 + z1) / 2), adsk.core.Vector3D.create(1, 0, 0),
                                                    adsk.core.Vector3D.create(0, 1, 0), (x1 - x0) / 10, (y1 - y0) / 10, (z1 - z0) / 10)
        c.bRepBodies.add(tbm.createBox(ob), bf).name = name
    bf.finishEdit()
