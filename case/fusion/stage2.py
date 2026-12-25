# bottom case features.  globals: SIDE
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())

def run(_c):
    spec = json.load(open(SCR + '%s%s_spec.json' % (SIDE, SFX))); R = spec['_rings']
    mags = [c[1] for c in spec['MAGNETS' if 'MAGNETS' in spec else 'SCREW_MAG']]
    d = design(DOC); r = d.rootComponent
    ex = r.features.extrudeFeatures
    sk = lambda n: r.sketches.itemByName(n)
    pl = lambda n: r.constructionPlanes.itemByName(n)
    allp = lambda n: oc(profiles(sk(n)))
    def extrude(name, prof, op, start=None, dist=None, to=None, bodies=None):
        i = ex.createInput(prof, op)
        if start is not None: i.startExtent = start
        if to is not None:
            i.setOneSideExtent(adsk.fusion.ToEntityExtentDefinition.create(to, False), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        else:
            i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI.createByString(dist)), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        if bodies is not None: i.participantBodies = bodies
        f = ex.add(i); f.name = name; return f
    fromE = lambda n, off='0 mm': adsk.fusion.FromEntityStartDefinition.create(pl(n), VI.createByString(off))
    offS = lambda expr: adsk.fusion.OffsetStartDefinition.create(VI.createByString(expr))
    bname = '%s_bottom' % SIDE
    get = lambda: r.bRepBodies.itemByName(bname)
    log = []
    f = extrude('CASE_BLOCK', sk('CASE_OUTER').profiles.item(0), FO.NewBodyFeatureOperation, start=fromE('SHELF_TOP'), to=pl('DESK_PLANE'))
    f.bodies.item(0).name = bname
    extrude('CAVITY_CUT', sk('CAVITY').profiles.item(0), FO.CutFeatureOperation, start=fromE('SHELF_TOP'), dist='-( cav_z - shelf_d )')
    # no fillet on the cavity wall: CAVITY already has R1.5 on the solid's inner corners and must stay identical to the top ring
    # MCU walls = (CASE_OUTER - CAVITY) within MCU_RING, shelf .. mcu_cover_z
    w0, wd = ('-( plate_t + pcb_gap + pcb_t - shelf_d )', 'plate_t + pcb_gap + pcb_t + mcu_cover_z') if EC else ('0 mm', 'shelf_d + mcu_cover_z')
    if EC:      # flat underside (2026-12-05): the walls end at the PCB bottom, where the top case's fill sits; the MCU wall rises from there
        extrude('BOTTOM_LOWER_CUT', oc(area_profiles(sk('BOTTOM_LOWER'), spec['_areas']['BOTTOM_LOWER'])), FO.CutFeatureOperation, start=fromE('SHELF_TOP'), dist='-( plate_t + pcb_gap + pcb_t - shelf_d )', bodies=[get()])
    f = extrude('MCU_WALL', sk('CASE_OUTER').profiles.item(0), FO.NewBodyFeatureOperation, start=fromE('SHELF_TOP', w0), dist=wd)
    ring = f.bodies.item(0)
    extrude('MCU_WALL_CAV', sk('CAVITY').profiles.item(0), FO.CutFeatureOperation, start=fromE('SHELF_TOP', w0), dist=wd, bodies=[ring])
    extrude('MCU_WALL_CLIP', sk('MCU_RING').profiles.item(0), FO.IntersectFeatureOperation, start=fromE('SHELF_TOP', w0), dist=wd, bodies=[ring])
    ci = r.features.combineFeatures.createInput(get(), oc([ring])); ci.operation = FO.JoinFeatureOperation
    r.features.combineFeatures.add(ci).name = 'MCU_WALL_JOIN'
    if sk('MAGNETS'): extrude('MAGNET_CUT', allp('MAGNETS'), FO.CutFeatureOperation, dist='-( mag_h )')
    # the top case's magnet boss sits on the MCU wall: lowered under it (+ clr)
    extrude('MCU_MAG_CUT', allp('MCU_MAG_CUT'), FO.CutFeatureOperation, start=offS('mcu_cover_z'), dist='-( mcu_mag_h + mcu_mag_floor + clr )', bodies=[get()])
    # the floor is flat at cav_z (MX too since 2026-10-06, the rest is filled); MX: the battery + JST pocket below it
    if sk('BAT_POCKET'):
        extrude('BAT_POCKET_CUT', sk('BAT_POCKET').profiles.item(0), FO.CutFeatureOperation, start=offS('-cav_z'), dist='-( bat_z - cav_z )')
    if sk('JST_POCKET'):      # deeper under the connector only (2026-12-26)
        extrude('JST_POCKET_CUT', sk('JST_POCKET').profiles.item(0), FO.CutFeatureOperation, start=offS('-bat_z'), dist='-( jst_z - bat_z )')
    body = get()
    es = [e for e in vertical_edges(body) if (lambda i: not i['tangent'] and not near_any(i['xy'], mags, 2.0) and not on_ring(i['xy'], R['cav'], 0.05))(edge_info(e, body))]
    log.append(('F_inner at', [tuple(round(v, 1) for v in edge_info(e, body)['xy']) for e in es]))
    ok, bad = fillet(r, es, 'inner_r', 'FILLET_INNER'); log.append(('F_inner', len(es), bad))
    slot_cuts(r, spec, [get()], '')
    if sk('GASKET_POCKET'):
        extrude('GASKET_POCKET_CUT', allp('GASKET_POCKET'), FO.CutFeatureOperation, start=offS('-( plate_t + gasket_t + gasket_pocket )'), dist='gasket_pocket + plate_t + gasket_t - shelf_d')
    if EC:
        ped = '-( plate_t + pcb_gap + pcb_t + head_clr )'                # pedestal top = under the screw head + washer
        # (no TAB_RELIEF_CUT since 2026-12-05: the walls end at the PCB bottom, far under the tabs)
        # one cut per pocket, specks dropped (right: all at once failed ASM_INCONS_FACE, each alone cuts; a 0.005 mm2 speck at E2)
        for k, p in enumerate([p for p in profiles(sk('EAR_POCKET')) if p.areaProperties().area > 1e-4]):
            extrude('EAR_POCKET_CUT%d' % k, p, FO.CutFeatureOperation, start=fromE('SHELF_TOP'), dist=ped + ' + shelf_d', bodies=[get()])
        extrude('SCREW_PED', allp('SCREW_PED'), FO.JoinFeatureOperation, start=offS('-cav_z'), dist='cav_z + ' + ped, bodies=[get()])
        extrude('SCREW_MAG_CUT', allp('SCREW_MAG'), FO.CutFeatureOperation, start=offS(ped), dist='-( mag_t + 0.1 mm )', bodies=[get()])
    v0 = get().volume
    up_into_body = pl('DESK_PLANE').geometry.normal.z > 0
    extrude('FEET_CUT', allp('FEET'), FO.CutFeatureOperation, dist='foot_t' if up_into_body else '-foot_t', bodies=[get()])
    if sk('TENT_MAG'):
        extrude('TENT_MAG_CUT', allp('TENT_MAG'), FO.CutFeatureOperation, dist='mag_h' if up_into_body else '-mag_h', bodies=[get()])
    log.append(('feet removed cm3', round(v0 - get().volume, 4)))
    if SIDE == 'right':
        extrude('TB_POCKET_CUT', sk('TB_POCKET').profiles.item(0), FO.CutFeatureOperation, start=fromE('SHELF_TOP'), to=pl('TB_SEAT'))
        extrude('TB_SENSOR_SLOT_CUT', sk('TB_SENSOR_SLOT').profiles.item(0), FO.CutFeatureOperation, start=fromE('TB_SEAT'), dist='-tb_sensor_clr')
        extrude('TB_MAG_CUT', allp('TB_MAGS'), FO.CutFeatureOperation, dist='-tb_mag_h')
        bf = r.features.baseFeatures.add(); bf.name = 'TB_CASE_REF'
        bf.startEdit()
        r.meshBodies.add(SCR + 'tb_placed%s.stl' % SFX, adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
        bf.finishEdit()
        r.meshBodies.item(0).name = 'trackballcase'
    body = get(); bb = body.boundingBox
    print('body bbox', [round(v * 10, 2) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)], 'vol', round(body.volume, 2), 'lumps', body.lumps.count)
    for l in log: print(l)
    print('health', [(d.timeline.item(i).name, d.timeline.item(i).healthState) for i in range(d.timeline.count) if d.timeline.item(i).healthState != 0])
