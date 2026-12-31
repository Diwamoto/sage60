# the user's own Topre housing + MX slider (Fusion document `ec-switch`, 2021, read-only archive) -> models/ec_switch.step (stage5's EC_HOUSING /
# EC_SLIDER) and models/ec_switch.stl (site/build_models.py).  Only reads the document (the STEP goes
# through a component in sage60_case, removed again: Fusion personal exports no SAT).  Run once; again only if ec-switch changes.
# In the files: key centre at (0, 0), plate top z = 0, the 14.6 of the neck along the key's x (the document has it along y),
# the housing's flange (3.9 over its foot) against the plate's underside, the slider up against the housing (at rest).
import os, struct; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())
FLANGE, PLATE_T, LIFT = 3.9, 1.2, 1.2        # LIFT: slider flange top 6.8 -> housing ceiling 8.0

def run(_c):
    prev = app.activeDocument
    d = [d for d in app.documents if d.name.startswith('ec-switch')]
    doc = d[0] if d else app.documents.open(app.data.findFileById('urn:adsk.wipprod:dm.lineage:4jW8JSzISsOWy48novB5vQ'), True)
    r = adsk.fusion.Design.cast(doc.products.itemByProductType('DesignProductType')).rootComponent
    tbm = adsk.fusion.TemporaryBRepManager.get(); out = []; tris = []
    for src, name, lift in ((r.bRepBodies.item(0), 'EC_HOUSING', 0), (r.bRepBodies.item(1), 'EC_SLIDER', LIFT)):
        b = tbm.copy(src); m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(-0.925, 0.925, (lift - PLATE_T - FLANGE) / 10)
        q = adsk.core.Matrix3D.create(); q.setToRotation(math.pi / 2, adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0)); m.transformBy(q)
        tbm.transform(b, m); out.append(b); bb = b.boundingBox
        print(name, [round(v * 10, 2) for v in bb.minPoint.asArray() + bb.maxPoint.asArray()], 'volume', round(b.volume * 1000, 1))
        c = src.meshManager.createMeshCalculator(); c.surfaceTolerance = 0.008; g = c.calculate()       # cm
        P = [adsk.core.Point3D.create(*g.nodeCoordinatesAsFloat[3 * i:3 * i + 3]) for i in range(g.nodeCount)]
        for p in P: p.transformBy(m)
        n = len(tris); tris += [[P[i] for i in g.nodeIndices[3 * k:3 * k + 3]] for k in range(g.triangleCount)]; print('  triangles', len(tris) - n)
    t = tbm.copy(out[0]); tbm.booleanOperation(t, tbm.copy(out[1]), adsk.fusion.BooleanTypes.IntersectionBooleanType)
    print('slider in housing mm3', round(t.volume * 1000, 3) if t.faces.count else 0)
    with open(os.path.join(SCR, 'models', 'ec_switch.stl'), 'wb') as f:
        f.write(b'ec_switch'.ljust(80, b'\0') + struct.pack('<I', len(tris)))
        for t in tris: f.write(struct.pack('<12fH', 0, 0, 0, *[v * 10 for p in t for v in p.asArray()], 0))
    d = design(DOC); o = d.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create()); c = o.component; c.name = 'ec_switch'
    bf = c.features.baseFeatures.add(); bf.startEdit()
    for b, n in zip(out, ('EC_HOUSING', 'EC_SLIDER')): c.bRepBodies.add(b, bf).name = n
    bf.finishEdit(); e = d.exportManager
    assert e.execute(e.createSTEPExportOptions(os.path.join(SCR, 'models', 'ec_switch.step'), c)); o.deleteMe()
    prev.activate()
