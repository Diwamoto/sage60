# top-case mocks A/B.  globals: SIDE
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())

def run(_c):
    spec = json.load(open(SCR + '%s%s_spec.json' % (SIDE, SFX)))
    d = design(DOC); r = d.rootComponent
    up = d.userParameters
    ex = r.features.extrudeFeatures
    sk = lambda n: r.sketches.itemByName(n)
    pl = lambda n: r.constructionPlanes.itemByName(n)
    XY = r.xYConstructionPlane
    outside = adsk.core.Point3D.create(12.2, 5.0, 0)
    def proj_offset(s, dists):
        prj = s.project(oc([c for c in sk('CASE_OUTER').sketchCurves]))
        for e in prj: e.isConstruction = True
        base = oc([e for e in prj])
        res = []
        for dexpr in dists:
            cur = s.offset(base, outside, up.itemByName('clr').value if dexpr == 'clr' else (up.itemByName('clr').value + up.itemByName('wall').value))
            res.append(cur)
        return res
    # TOP_WALL : CASE_OUTER + clr .. TOP_WALL_OUTER (= + clr + wall, convex corners WALL_OUT_R; casegeo.top_outer)
    s = r.sketches.add(XY); s.name = 'TOP_WALL'; proj_offset(s, ['clr']); draw(s, spec['TOP_WALL_OUTER'])
    # TOP_RING : outer = CASE_OUTER + clr, inner = keys opening U trackball hole
    s = r.sketches.add(XY); s.name = 'TOP_RING'; proj_offset(s, ['clr']); draw(s, spec['TOP_RING_INNER'])
    for n in ['TOP_MCU_OPEN', 'TOP_COVER_OPEN', 'COVER_SEAT', 'TOP_MAG']:
        if n in spec: s = new_sketch(r, n, XY, spec[n])
    for c in (s.sketchCurves.sketchCircles if 'TOP_MAG' in spec else []):
        g = c.centerSketchPoint.geometry
        s.sketchDimensions.addDiameterDimension(c, adsk.core.Point3D.create(g.x + 0.3, g.y + 0.3, 0)).parameter.expression = 'mag_d'
    def widest(s):
        return max(profiles(s), key=lambda p: p.boundingBox.maxPoint.x - p.boundingBox.minPoint.x + p.boundingBox.maxPoint.y - p.boundingBox.minPoint.y)
    for n in ('TOP_WALL', 'TOP_RING'):
        print(n, 'profiles', sk(n).profiles.count, 'curves', sk(n).sketchCurves.count)
    def extrude(name, prof, op, start, dist=None, to=None, bodies=None):
        i = ex.createInput(prof, op)
        i.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByString(start))
        if to is not None:
            i.setOneSideExtent(adsk.fusion.ToEntityExtentDefinition.create(to, False), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        else:
            i.setOneSideExtent(adsk.fusion.DistanceExtentDefinition.create(VI.createByString(dist)), adsk.fusion.ExtentDirections.PositiveExtentDirection)
        if bodies is not None: i.participantBodies = bodies
        f = ex.add(i); f.name = name; return f
    allp = lambda n: oc(profiles(sk(n)))
    new_sketch(r, 'TOP_GUARD', XY, spec['TOP_GUARD'])
    mocks = []
    for X in ('A',):              # case A decided 2026-10-03 (skirt down to the desk); B dropped
        f = extrude('TOP_RING_' + X, widest(sk('TOP_RING')), FO.NewBodyFeatureOperation, '-shelf_d', 'shelf_d + top_h')
        m = f.bodies.item(0); m.name = 'MOCK_' + X; mocks.append(m)
        extrude('TOP_GUARD_' + X, allp('TOP_GUARD'), FO.JoinFeatureOperation, 'guard_z', 'top_h - guard_z', bodies=[m])
        extrude('TOP_MCU_OPEN_' + X, sk('TOP_MCU_OPEN').profiles.item(0), FO.CutFeatureOperation, '-shelf_d', 'shelf_d + top_h', bodies=[m])
        extrude('TOP_GASKET_SLOT_' + X, allp('TOP_GASKET_SLOT'), FO.CutFeatureOperation, '-shelf_d', 'shelf_d + gasket_t + gasket_pocket', bodies=[m])
        if sk('TOP_MAG'): extrude('TOP_MAG_' + X, allp('TOP_MAG'), FO.CutFeatureOperation, '-shelf_d', 'mag_h_top', bodies=[m])
        if EC:      # M2 bosses from the PCB top up into the ring / guard, tapped from below
            # flat underside (2026-12-05): solid round the PCB down to its bottom, the ears in 1.6 seats (make_ec.ec_fill)
            void = point_profiles(sk('TOP_FILL'), spec['_pts']['TOP_FILL_VOID'])
            extrude('TOP_FILL_' + X, oc([p for p in profiles(sk('TOP_FILL')) if not any(p == v for v in void)]), FO.JoinFeatureOperation, '-( plate_t + pcb_gap + pcb_t )', 'plate_t + pcb_gap + pcb_t - shelf_d', bodies=[m])
            extrude('TOP_SEAT_' + X, oc(point_profiles(sk('TOP_FILL'), spec['_pts']['TOP_SEAT'])), FO.CutFeatureOperation, '-( plate_t + pcb_gap + pcb_t )', 'pcb_t', bodies=[r.bRepBodies.itemByName('MOCK_' + X)])
            extrude('TOP_MCU_OPEN_FILL_' + X, sk('TOP_MCU_OPEN').profiles.item(0), FO.CutFeatureOperation, '-( plate_t + pcb_gap + pcb_t )', 'plate_t + pcb_gap + pcb_t - shelf_d', bodies=[r.bRepBodies.itemByName('MOCK_' + X)])
            m = r.bRepBodies.itemByName('MOCK_' + X)
            extrude('TOP_BOSS_' + X, allp('TOP_BOSS'), FO.JoinFeatureOperation, '-( plate_t + pcb_gap )', 'pcb_gap + plate_t - shelf_d', bodies=[m])    # to the ring underside
            extrude('TOP_BOSS_GUARD_' + X, allp('TOP_BOSS_GUARD'), FO.JoinFeatureOperation, '-( plate_t + pcb_gap )', 'plate_t + pcb_gap + guard_z + 0.5 mm', bodies=[r.bRepBodies.itemByName('MOCK_' + X)])
            extrude('TOP_TAP_' + X, allp('TOP_TAP'), FO.CutFeatureOperation, '-( plate_t + pcb_gap )', 'tap_l', bodies=[r.bRepBodies.itemByName('MOCK_' + X)])
        extrude('TOP_WALL_A', widest(sk('TOP_WALL')), FO.JoinFeatureOperation, 'top_h', to=pl('DESK_PLANE'), bodies=[m])
        # the walnut MCU cover runs out over the skirt (2026-10-06): the skirt in the MCU opening is lowered to mcu_cover_z
        if LP:          # low profile: the MCU part stands above top_h (raised block) -> the outer wall there goes up to mcu_cover_z
            # (2026-12-30: + the ledge at the cover's front: casegeo.cover_seat in the ring, the guard's own outline inside it)
            f = extrude('TOP_MCU_WALL_' + X, widest(sk('TOP_WALL')), FO.NewBodyFeatureOperation, 'top_h', 'mcu_cover_z - top_h')
            wall = [f.bodies.item(0)]
            extrude('TOP_MCU_WALL_CLIP_' + X, sk('TOP_COVER_OPEN').profiles.item(0), FO.IntersectFeatureOperation, 'top_h', 'mcu_cover_z - top_h', bodies=wall)
            f = extrude('TOP_MCU_BLOCK_' + X, sk('COVER_SEAT').profiles.item(0), FO.NewBodyFeatureOperation, 'top_h', 'mcu_cover_z - top_h')
            blk = [f.bodies.item(0)]
            extrude('TOP_MCU_BLOCK_CLIP_' + X, allp('TOP_WALL'), FO.IntersectFeatureOperation, 'top_h', 'mcu_cover_z - top_h', bodies=blk)      # flush with the outer face
            f = extrude('TOP_LEDGE_' + X, allp('TOP_GUARD'), FO.NewBodyFeatureOperation, 'top_h', 'mcu_cover_z - top_h')
            y0 = min(p[1] for c in spec['TOP_COVER_OPEN'] if c[0] == 'line' for p in c[1:3]) / 10
            for b in [f.bodies.item(i) for i in range(f.bodies.count)]:      # only the guard part that reaches in under the cover
                if b.boundingBox.maxPoint.y > y0 + 0.01: blk.append(b)
                else: r.features.removeFeatures.add(b)
            extrude('TOP_LEDGE_CLIP_' + X, sk('TOP_COVER_OPEN').profiles.item(0), FO.IntersectFeatureOperation, 'top_h', 'mcu_cover_z - top_h', bodies=blk[1:])
            ci = r.features.combineFeatures.createInput(r.bRepBodies.itemByName('MOCK_' + X), oc(wall + blk)); ci.operation = FO.JoinFeatureOperation
            r.features.combineFeatures.add(ci).name = 'TOP_MCU_BLOCK_JOIN_' + X
        else:
            # the ring and the guard's ledge too, as far as the cover reaches (2026-12-30)
            extrude('TOP_MCU_SKIRT_' + X, sk('TOP_COVER_OPEN' if 'TOP_COVER_OPEN' in spec else 'TOP_MCU_OPEN').profiles.item(0), FO.CutFeatureOperation, 'mcu_cover_z', 'top_h - mcu_cover_z + 1 mm', bodies=[r.bRepBodies.itemByName('MOCK_' + X)])
        m = r.bRepBodies.itemByName('MOCK_' + X)
        # CNC: the ring ends at the MCU opening meet the skirt in concave corners -> R inner_r (the bottom MCU block is rounded to match)
        bx = [p for c in spec['TOP_MCU_OPEN'] if c[0] == 'line' for p in c[1:3]]
        xs, y0 = {round(min(p[0] for p in bx), 3), round(max(p[0] for p in bx), 3)}, min(p[1] for p in bx)
        es = [e for e in vertical_edges(m) if (lambda i: i['concave'] and not i['tangent'] and (any(abs(i['xy'][0] - x) < 0.05 for x in xs) or abs(i['xy'][1] - y0) < 0.05))(edge_info(e, m))]
        ok, bad = fillet(r, es, 'mcu_r' if EC else 'inner_r', 'TOP_MCU_FILLET_' + X)
        print('TOP_MCU_FILLET', len(es), bad)
        m = r.bRepBodies.itemByName('MOCK_' + X)
        # the MCU cover's magnet (2026-10-24): a boss off the skirt under the cover, over the XIAO's USB end
        extrude('MCU_MAG_BOSS_' + X, allp('MCU_MAG_BOSS'), FO.JoinFeatureOperation, 'mcu_cover_z - mcu_mag_h - mcu_mag_floor', 'mcu_mag_h + mcu_mag_floor', bodies=[m])
        thru = up.itemByName('mcu_mag_floor').value < 1e-6       # LP: through the boss (glued)
        extrude('MCU_MAG_' + X, allp('MCU_MAG'), FO.CutFeatureOperation, 'mcu_cover_z', '-( mcu_mag_h + 1 mm )' if thru else '-mcu_mag_h', bodies=[m])
        m = r.bRepBodies.itemByName('MOCK_' + X)
        if 'MCU_MAG2' in spec:      # the cover's second magnet, in the ledge: through and glued where the ledge is thinner than the hole (MX: 2.9, the plate is right below)
            thin = up.itemByName('mcu_cover_z').value - up.itemByName('guard_z').value < up.itemByName('mcu_mag_h').value + 0.05
            extrude('MCU_MAG2_' + X, allp('MCU_MAG2'), FO.CutFeatureOperation, 'mcu_cover_z', '-( mcu_mag_h + 1 mm )' if thin else '-mcu_mag_h', bodies=[m])
            m = r.bRepBodies.itemByName('MOCK_' + X)
        slot_cuts(r, spec, [m], '_' + X, ('USB_RECESS', 'SW_SCOOP'))      # USB / switch: notches open at the top through the skirt
        top_fillet(r, spec)                                             # right too: before stage4's cuts, which leave its lowered front sharp
    # MCU cover (walnut, cut from mcu_cover_dxf.py's DXF): on the MCU wall and the lowered skirt
    cs = new_sketch(r, 'MCU_COVER', pl('MCU_RING_TOP'), spec['MCU_COVER'])
    f = extrude('MCU_COVER', oc([max(profiles(cs), key=lambda p: p.areaProperties().area)]), FO.NewBodyFeatureOperation, '0 mm', 'cover_t')   # the sketch plane is already at mcu_cover_z
    cov = f.bodies.item(0); cov.name = 'MCU_COVER'
    extrude('MCU_DISC', allp('MCU_DISC'), FO.CutFeatureOperation, 'mcu_cover_z', 'disc_t', bodies=[cov])     # steel disc recess (underside)
    aps = [l.appearances.item(i) for l in app.materialLibraries for i in range(l.appearances.count)]   # (iterating .appearances yields nothing)
    wal = [a for a in aps if 'walnut' in a.name.lower() or 'クルミ' in a.name]                          # name follows the UI language
    if wal: cov.appearance = d.appearances.itemByName(wal[0].name) or d.appearances.addByCopy(wal[0], wal[0].name)
    print('MCU_COVER appearance', wal[0].name if wal else None)
    for s in r.sketches:
        s.isVisible = False
    for b in r.bRepBodies:
        bb = b.boundingBox
        print(b.name, [round(v * 10, 2) for v in (bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z)], round(b.volume, 2))
    print('health', [(d.timeline.item(i).name, d.timeline.item(i).healthState) for i in range(d.timeline.count) if d.timeline.item(i).healthState != 0])
