# EC integrated-plate test variant (2026-12-04, for an A/B print against the floating plate): MOCK_A copied to MOCK_INT, plus a
# plate_t sheet in the top ring's hole (INT_SHEET: Topre cutouts + scan window, not over the MCU) and the gasket slots under the
# ring filled (INT_SLOT_FILL).  The bottom case is shared.  Run after stage3; exports production/case_print/sage60_left_ec_top_int.3mf.
# globals: SIDE (left), EC
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())
import os

def run(_c):
    spec = json.load(open(SCR + '%s%s_spec.json' % (SIDE, SFX)))
    d = design(DOC); r = d.rootComponent; ex = r.features.extrudeFeatures
    for n in ('MOCK_INT',):
        b = r.bRepBodies.itemByName(n)
        if b: b.deleteMe()
    m = r.features.copyPasteBodies.add(r.bRepBodies.itemByName('MOCK_A')).bodies.item(0); m.name = 'MOCK_INT'
    def join(name, prof, start, dist):
        i = ex.createInput(prof, FO.JoinFeatureOperation)
        i.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByString(start))
        i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI.createByString(dist)), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        i.participantBodies = [m]
        f = ex.add(i); f.name = name
    s = new_sketch(r, 'INT_SHEET', r.xYConstructionPlane, spec['INT_SHEET'])
    join('INT_SHEET', oc([largest_profile(s)]), '-shelf_d', 'plate_t')
    s = new_sketch(r, 'INT_SLOT_FILL', r.xYConstructionPlane, spec['INT_SLOT_FILL'])
    join('INT_SLOT_FILL', oc(profiles(s)), '-shelf_d', 'shelf_d + gasket_t + gasket_pocket')
    s = new_sketch(r, 'INT_FILL', r.xYConstructionPlane, spec['INT_FILL'])   # flat underside, under the sheet too (all but the PCB + housings)
    join('INT_FILL', oc(area_profiles(s, spec['_areas']['INT_FILL'])), '-( plate_t + pcb_gap + pcb_t )', 'plate_t + pcb_gap + pcb_t - shelf_d')
    i = ex.createInput(r.sketches.itemByName('TOP_MCU_OPEN').profiles.item(0), FO.CutFeatureOperation)   # flush with the ring's ends (as stage3)
    i.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByString('-( plate_t + pcb_gap + pcb_t )'))
    i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI.createByString('plate_t + pcb_gap + pcb_t - shelf_d')), adsk.fusion.ExtentDirections.PositiveExtentDirection)
    i.participantBodies = [m]; ex.add(i).name = 'INT_MCU_OPEN_FILL'
    print('MOCK_INT', [round(v * 10, 2) for v in (m.boundingBox.minPoint.z, m.boundingBox.maxPoint.z)], 'vol cm3', round(m.volume, 2),
          'MOCK_A', round(r.bRepBodies.itemByName('MOCK_A').volume, 2), 'lumps', m.lumps.count, 'health', [e for e in [m] if not m.isSolid])
    path = os.path.join(ROOT, 'production', 'case_print', 'sage60_%s%s_top_int.3mf' % (SIDE, SFX))
    em = d.exportManager; em.execute(em.createC3MFExportOptions(m, path))
    assert os.path.getsize(path) > 5000
    print(os.path.basename(path), os.path.getsize(path) // 1024, 'KB')
