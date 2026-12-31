# the PCB sunk on its gaskets: every PCB_REF part (board and sockets too), J1 / switch refs and the plate moved down by SINK vs the
# bottom and top case (2026-12-26, user: the battery connector, then the USB receptacle, touched the bottom case, so the gaskets could
# not sink).  MX only (EC: the PCB is screwed to the top case).  All volumes should be 0.  globals: SIDE, SINK (mm), EC_TOP (the EC board in the
# MX case; its sensor board hangs on a cable in the trackball case and does not sink)
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())
import collections

def bodies(o):
    out = list(o.bRepBodies)
    for ch in o.childOccurrences: out += bodies(ch)
    return out

def run(_c):
    r = design(DOC).rootComponent; tbm = adsk.fusion.TemporaryBRepManager.get(); IN = adsk.fusion.PointContainment.PointInsidePointContainment
    case = [r.bRepBodies.itemByName(n) for n in ('%s_bottom' % SIDE, 'MOCK_A')]
    for s in globals().get('SINKS', (0.5, 1.0, 1.5)):
        mv = adsk.core.Matrix3D.create(); mv.translation = adsk.core.Vector3D.create(0, 0, -s / 10)
        hits, n, err = collections.Counter(), 0, collections.Counter()
        items = []
        top = [o for o in r.occurrences if o.component.name.startswith('PCB_REF')][0].childOccurrences.item(0)
        for ch in top.childOccurrences:
            name = ch.component.name.split(' (')[0]
            if 'keycap' in name.lower(): continue
            items += [(name, b) for b in bodies(ch)]
        for o in [o for o in r.occurrences if o.component.name.startswith(('SW_REF', 'EC_PARTS') if EC_TOP else ('J1_REF', 'SW_REF'))]:
            items += [(b.name.split(' (')[0].rstrip('_0123456789'), b) for b in o.bRepBodies]
        for name, b in items:
            a = tbm.copy(b); tbm.transform(a, mv); n += 1
            for cb in case:
                if not a.boundingBox.intersects(cb.boundingBox): continue
                t = tbm.copy(a)
                try: tbm.booleanOperation(t, tbm.copy(cb), adsk.fusion.BooleanTypes.IntersectionBooleanType)
                except RuntimeError: err[(name, cb.name)] += 1; continue
                if t.faces.count and t.volume > 1e-6:
                    bb = t.boundingBox
                    hits[(name, cb.name, tuple(round(v * 10, 1) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)))] += round(t.volume * 1000, 3)
        # the battery (EEMB 552036, 36 x 20 x 5.5; make_left's place, right mirrored) lying in its pocket: what is above it sinks onto it
        up = r.parentDesign.userParameters; zb = -up.itemByName('bat_z').value * 10; X = (lambda x: x) if SIDE == 'left' else (lambda x: 245.84 - x)
        def block(z0, z1):
            c = P3((X(153.8), -54.55), (z0 + z1) / 2)
            return tbm.createBox(adsk.core.OrientedBoundingBox3D.create(c, adsk.core.Vector3D.create(1, 0, 0), adsk.core.Vector3D.create(0, 1, 0), 3.6, 2.0, (z1 - z0) / 10))
        low = []
        for name, b in items:
            a = tbm.copy(b); tbm.transform(a, mv); col = block(-30, 0)
            if not a.boundingBox.intersects(col.boundingBox): continue
            tbm.booleanOperation(a, col, adsk.fusion.BooleanTypes.IntersectionBooleanType)
            if a.faces.count: low.append((round(a.boundingBox.minPoint.z * 10, 2), name))
        zt = zb + up.itemByName('bat_t').value * 10
        print(SIDE, 'sunk', s, 'battery top %.2f, lowest part above it' % zt, min(low), '-> gap %.2f' % (min(low)[0] - zt))
        P = json.load(open(os.path.join(ROOT, 'case', 'checkpts.json')))[SIDE + ('_ec' if EC_TOP else '')]
        pl = {b.name: sum(1 for (x, y) in P['plate'] for z in (-0.2, -0.6, -1.0) if b.pointContainment(P3((x, y), z - s)) == IN) for b in case}
        print(SIDE, 'sunk', s, 'bodies', n, 'hits mm3:', dict(hits), 'boolean errors:', dict(err), 'plate points inside', pl)
