"""right case geometry = left mirrored (x' = 245.84 - x) + trackball changes -> right_spec.json, tb_placed.stl, right_geo.png"""
import json, pickle, struct, math, sys, os
import manifold3d as mf
from casegeo import *
def ec_check(*a): import ec_gasket_plate; ec_gasket_plate.check_top(*a)     # the EC goes into the same case (imports make_ec, which imports make_left)
from shapely.geometry import MultiPolygon
from make_left import build_left
from tb import tb_tris, footprint, TBX, TBY

TB_ZREL0 = 2.0 + PLATE_T + PCB_GAP + 0.3 + 3.7   # Fusion z = STL z_rel - this (case bottom z_rel 2 -> TB_SEAT = -(plate_t+pcb_gap+tb_gap+tb_leg_h))
TB_CLR, BALL_R = 0.5, 17.0
TB_TOP_CLR = 0.2   # top case hole around the trackball case / ball (0.5 + ball 1.0 left a gap showing the PCB, 2026-11-09)
BALL_ZC, BALL_CLR = 8.9, 2.0   # ball centre z (sphere fit to the cup), its clearance where it pokes out of the cup over the bottom case
SHELF_REL = TB_ZREL0 - PLATE_T          # z_rel of the shelf top (-shelf_d)
X_R, RIM = 168.0, 5.5   # X_R: capped at the trackball hole's right edge below (2026-11-09, user: no gap right of the sensor housing); thumb access: right limit, rim kept along the thumb cluster (4 -> 5.5: the top case rim was < 3 mm beside the keycaps)
MAG_A2 = (C2 - MAG_NOTCH[0], MAG_NOTCH[1])     # magnet in the right PCB's notch = the shared plate's notch flipped (notch_fillet.py)
MAG_B = (185.5, -110.5)                       # magnet at the right front corner; the outline grows round it (2026-10-05)
HULL_X0 = 110.0                               # the front right of this is one convex hull (2026-10-28)
import os
DEBUG = os.environ.get('DEBUG') == '1'
THIN_TOP, THIN_BOT = 3.0, 2.0       # around the trackball, top / bottom case parts narrower than this are cut away (slivers where the cuts meet the outline)
TB_MAGS_OLD = [(TBX + 9.59, TBY - 7.72), (TBX + 9.59, TBY + 8.48)]   # hex bosses of the trackball case = its two magnets (2026-10-29, were M1.7 screws; tb_socket_cut.py)
TB_MAG_SHIFT = 1.5   # (2026-11-11) magnets moved this far out from the ball axis: their pockets opened into the cup (0.8 lid needs 1.4 / 0.9)
TB_SCREWS = [(TBX + (x - TBX) * (1 + TB_MAG_SHIFT / math.hypot(x - TBX, y - TBY)), TBY + (y - TBY) * (1 + TB_MAG_SHIFT / math.hypot(x - TBX, y - TBY))) for x, y in TB_MAGS_OLD]
TB_CB_D = 3.6                       # (feet keep-out round them)
FRONT_LOW_R = 2.0                   # lowered frame in front of the trackball: corner R
TB_FRONT_LIP = 4.0      # TB_FRONT_LOW under the thumb keys: this far outside their opening's front edge
TB_FRONT_X0 = 88.0      # ... from the trackball side to this x, then out square to the wall
TB_FRONT_LOW_GAP = 3.0  # ... or until this far from the wall, if that comes first
THUMB_FRONT = (0.966, 0.259)   # direction of the thumb keys' front edge
FRONT_N = ((-0.431, -0.902), (0.888, -0.459))   # outward normals of the outline's left / right edges beside the trackball
# J1 tongue, its socket and the sensor board move down with the PCB on the gaskets and hit the bottom case when typing (2026-11-10,
# user: worst on right shift / slash): this much room round the tongue and the socket, and a slot TB_SENSOR_SLOT (tb_sensor_clr deep)
# under the sensor board's bottom edge, which sat on TB_SEAT.  The slot keeps CLR on its -x side: the trackball case's frame is 0.4 off
SENSOR_CLR, SENSOR_SLOT_D = 1.0, 1.5   # SENSOR_SLOT_D = Fusion tb_sensor_clr
YC_J1, SB_X0, SB_X1, SOCK_X1, SB_HALF = -122.395, 157.34, 158.94, 163.14, 11.0   # fusion/stage6.py: J1 row, sensor board, socket face

def opening_rounded(p, r):
    p = p.buffer(-r, quad_segs=16).buffer(r, quad_segs=16)
    return Polygon(max(getattr(p, 'geoms', [p]), key=lambda g: g.area).exterior)

def collar_fp(zmin=-1e9, zmax=1e9):
    """(2026-12-01) MX: footprint of the new trackball case's smooth outside (tb_collar.outer_placed) between two z_rel (the
    frame of tb.footprint): its exact projection, so the cases' openings follow it and nothing of theirs bites its underside"""
    global _COLLAR
    if '_COLLAR' not in globals():
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trackball')); import tb_collar as C
        _COLLAR = C.outer_placed()
    lo, hi = max(zmin - TB_ZREL0, -100), min(zmax - TB_ZREL0, 100)
    pr = (_COLLAR ^ mf.Manifold.cube((1000, 1000, hi - lo)).translate((-500, -500, lo))).project()
    return unary_union([Polygon(p).buffer(0) for p in pr.to_polygons()])

def build_right():
    L = build_left()
    plate, _ = plate_outline('right')
    pcb, _ = outline(B + 'mx/right/mx_right.kicad_pcb')
    spcb = sharp_pcb(B + 'mx/right/mx_right.kicad_pcb')
    tabs, body, info = tabs_and_body(plate, pcb)
    # sharp corners where the PCB is convex, the PCB's own fillets where it is concave
    cav = Polygon(unary_union([spcb.buffer(0.3, join_style=2, mitre_limit=10), pcb.buffer(0.3, quad_segs=16)]).exterior).simplify(0.002)
    tongue = pcb.intersection(box(160, -140, 175, -105.5))                       # J1 tongue (x 163.4..169.9)
    cav = Polygon(unary_union([cav, tongue.buffer(SENSOR_CLR, quad_segs=16)]).exterior)
    assert cav.contains(pcb.buffer(0.1)), 'cavity does not clear the PCB'
    # trackball case footprints
    t = tb_tris()
    fp = (lambda **k: footprint(t, **k)) if LP else collar_fp
    fp_all = fp()
    fp_lo = fp(zmax=SHELF_REL)
    fp_hi = fp(zmin=SHELF_REL)
    # top case hole (above the shelf) and bottom pocket (shelf -> seat) for the trackball case, R1.5 on the solid's inner corners
    h = unary_union([fp_hi, Point(TBX, TBY).buffer(BALL_R + 0.3 - TB_TOP_CLR, quad_segs=32)])   # ball + 0.3 (its section in the top case is <= BALL_R)
    h = Polygon(max(getattr(h, 'geoms', [h]), key=lambda g: g.area).exterior)
    tbhole = opening_rounded(h.buffer(TB_TOP_CLR, quad_segs=16).buffer(2, quad_segs=16).buffer(-2, quad_segs=16), 1.5)
    pocket = opening_rounded(fp_lo.buffer(TB_CLR, quad_segs=16).buffer(1.5, quad_segs=16).buffer(-1.5, quad_segs=16), 1.5)
    # J1's round-pin socket on the sensor board (fusion/stage6.py) reaches 0.27 below the PCB top over the tongue's cut-out: in the
    # pocket with CLR all round (the pocket's fit alone grazed its corner in LP).  The sensor board's bottom edge is then on TB_SEAT,
    # level with the trackball case's legs at its ends (no slot under it: it would undercut the legs)
    pocket = unary_union([pocket, box(SB_X1 - CLR, YC_J1 - 8.89 - SENSOR_CLR, SOCK_X1 + SENSOR_CLR, YC_J1 + 8.89 + SENSOR_CLR)])
    # only under the board (the socket hangs 4 above TB_SEAT): reaching the cavity left a 0.1 wedge between them.  R0.7 >= cnc_r(1.5)
    sensor_slot = box(SB_X0 - CLR, YC_J1 - SB_HALF - 0.5, SB_X1 + SENSOR_CLR, YC_J1 + SB_HALF + 0.5).buffer(-0.7).buffer(0.7, quad_segs=16)   # +x SENSOR_CLR (2026-11-11, FDM: 0.3 too tight); -x CLR: the frame is 0.4 off; ends 0.5: the legs
    frame = fp(zmax=2.05)                     # the trackball case's bottom face on TB_SEAT
    assert sensor_slot.intersection(frame).area < 1e-3, 'sensor slot undercuts the trackball case'
    # top ring opening: plate body + open_clr, keycaps + KEY_CLR, trackball hole -> the top case covers the bare PCB around the trackball
    caps = unary_union(keycaps(B + 'mx/right/mx_right.kicad_pcb')).buffer(2.5, join_style=2).buffer(-2.5, join_style=2)
    keyhole = opening_rounded(unary_union([body.buffer(OPEN_CLR, quad_segs=16), caps.buffer(KEY_CLR - GUARD_R, join_style=2).buffer(GUARD_R, quad_segs=16)]), 1.5)
    keyhole, tbhole = relieve(keyhole, RING_R), relieve(tbhole, RING_R)
    opening = unary_union([keyhole, tbhole]).buffer(0)          # each rounded on its own: rounding the union pinched off the sensor housing
    opening = MultiPolygon([Polygon(g.exterior) for g in getattr(opening, 'geoms', [opening])]) if opening.geom_type == 'MultiPolygon' else Polygon(opening.exterior)   # two loops once the top case runs between them (2026-10-04)
    # cavity: PCB + 0.3 / plate body + open_clr, with CNC reliefs for its depth; the A2 magnet post (PCB notch) stays whole
    post = Point(MAG_A2).buffer(MAG_D / 2 + MAG_WALL)
    inner = inner_outline(cav, body.buffer(OPEN_CLR, quad_segs=16), pcb)
    assert inner.contains(pcb.buffer(0.1)) and inner.contains(body.buffer(OPEN_CLR / 2))
    cavity = relieve(inner, lambda p: cnc_r(cav_depth(p, side=-1)), forbid=post)
    # outline: mirrored left (before its thumb-step magnet) + the trackball envelope.  Tight to the keys and the trackball
    # (2026-10-05): the case's own outline, the envelope (its hull in front of the ball centre: the only curves) and PCB + 3;
    # straight lines elsewhere, R CONCAVE_R where they meet (the top wall outside is ~31 mm tall)
    case_m = mirror_poly(L['case_base'])
    front_y = case_m.bounds[1]
    enc = unary_union([pocket.buffer(THIN_BOT + 0.2, quad_segs=16), tbhole.buffer(max(THIN_TOP - CLR - WALL, 0) + 0.2, quad_segs=16)])
    encf = enc.intersection(box(0, -250, 250, TBY)).convex_hull
    # the notch between the thumb cluster's right edge and the trackball: bridged by a straight line (it left a top case strip
    # under the thumb access that the sliver cut ate down the trackball hole)
    notch = unary_union([case_m.intersection(box(100, -130, 112, -115)), encf.intersection(box(110, -145, 121, -120))]).convex_hull
    ext = unary_union([case_m, encf, notch, pcb.buffer(3.0, join_style=2)])   # PCB at least 3 inside: bottom wall >= THIN_BOT outside the cavity
    # (2026-10-28, user: keep it simple round the trackball) the front from x HULL_X0 rightwards is one convex hull: a straight
    # edge under the trackball, round the J1 tongue (tongue_socket.py) and up to the right edge -- no box round the tongue
    ext = unary_union([ext, ext.intersection(box(HULL_X0, -250, 250, -100)).convex_hull])
    ext = ext.buffer(CONCAVE_R, quad_segs=16).buffer(-CONCAVE_R, quad_segs=16)
    ext = ensure_boss(ext, MAG_A2)
    pockets = gasket_pockets(info)                       # top slots
    pockets_b = gasket_pockets(info, POCKET_OUT_B)       # bottom pockets (run out past the wall)
    # thumb access region (no top case, lowered deck)
    a, b = np.array((104.957, -117.72)), np.array((100.95, -102.81))      # thumb cluster right edge (PCB)
    d = (b - a) / np.linalg.norm(b - a); n = np.array((-d[1], d[0]))
    if n[0] < 0: n = -n
    c = a + n * RIM; top = c + d * ((-95 - c[1]) / d[1])
    access = opening_rounded(Polygon([tuple(top), tuple(c), (c[0], -220), (min(X_R, tbhole.bounds[2]), -220), (min(X_R, tbhole.bounds[2]), -95)]), 2.0)
    # magnet B at the right front corner (2026-10-05, user: a bump just big enough for it is fine)
    keep0 = unary_union([p.buffer(1.0) for p in pockets + pockets_b] + [access.buffer(3.0), tbhole.buffer(1.0), pocket.buffer(1.0), post.buffer(10)])
    mag_b, ext = magnet_bump(ext, opening, cavity, keep0, MAG_B)
    case = round_poly(ext, OUTER_R, CONCAVE_R)
    protrude = case.bounds[1] - fp_all.bounds[1]
    # top case cut / lowered deck: the thumb access behind the ball centre.  (2026-10-03 the top case covered the PCB in it; between
    # the trackball and row 4 that left 2-4 mm strips, hard to print -> dropped 2026-10-04, the PCB edge shows there.)
    # In front of the ball centre the case encloses the trackball case (2026-10-04).
    access_cut = opening_rounded(access.intersection(box(0, TBY, 250, 0)), 2.0)
    # (2026-11-09) the ball pokes out of the cup beside the notch's straight line and grazed the bottom case's top (121.9, -126.2):
    # the whole trackball opening goes down to the deck (2026-11-09, user: no step showing beside the ball; tbhole holds the ball + BALL_CLR)
    access_cut = unary_union([access_cut, opening_rounded(tbhole.intersection(case.buffer(-THIN_BOT - 0.5)), 2.5)])
    # cut away what is left thinner than THIN near the trackball: top case (ring + skirt) and the bottom above the deck share TB_ACCESS,
    # the bottom below the deck goes into TB_POCKET.  CNC: TB_ACCESS goes through the whole top case (R for its height), the pocket
    # is ~8 deep (RING_R), and where the pocket meets the cavity the corners get reliefs too.
    near = access.buffer(8.0)
    def slivers(solid, w):
        t = solid.difference(solid.buffer(-w / 2, quad_segs=16).buffer(w / 2, quad_segs=16)).intersection(near)
        return unary_union([q.buffer(0.05) for q in getattr(t, 'geoms', [t]) if q.area > 0.5])
    acc_r = lambda p: RING_R if case.buffer(-0.5).contains(p) else cnc_r(TOP_H - desk_z(p.y))    # inside the skirt only the ring (8.2) is cut
    for it in range(10):
        sl =unary_union([slivers(top_outer(case).difference(opening).difference(access_cut), THIN_TOP), slivers(case.difference(cavity).difference(pocket).difference(access_cut), THIN_BOT)])
        sp = slivers(case.difference(cavity).difference(pocket), THIN_BOT)
        u = unary_union([cavity, pocket])
        rp = relieve(Polygon(u.exterior) if u.geom_type == 'Polygon' else u, RING_R, forbid=post).difference(u)
        ua = unary_union([access_cut, opening]).buffer(0)         # the top case's openings together: its inner corners are their convex corners
        ra = relieve(ua, acc_r).difference(ua)
        if DEBUG: print(it, 'sl', [(round(q.centroid.x,1), round(q.centroid.y,1), round(q.area,2)) for q in getattr(sl,'geoms',[sl]) if not q.is_empty], 'sp', [(round(q.centroid.x,1), round(q.centroid.y,1), round(q.area,2)) for q in getattr(sp,'geoms',[sp]) if not q.is_empty], 'rp', round(rp.area,3), [(round(q.centroid.x,1), round(q.centroid.y,1)) for q in getattr(rp,'geoms',[rp]) if not q.is_empty][:4], 'ra', round(ra.area,3), [(round(q.centroid.x,1), round(q.centroid.y,1)) for q in getattr(ra,'geoms',[ra]) if not q.is_empty][:4])
        if sl.is_empty and sp.is_empty and rp.area < 1e-3 and ra.area < 1e-3: break
        access_cut = unary_union([access_cut, sl, ra]).buffer(0)
        pocket = unary_union([pocket, sp, rp]).buffer(0)
        pocket = Polygon(max(getattr(pocket, 'geoms', [pocket]), key=lambda g: g.area).exterior) if pocket.geom_type == 'MultiPolygon' and min(g.area for g in pocket.geoms) < 0.01 else pocket
    else:
        raise AssertionError('slivers did not converge')
    # where the pocket's edge runs along the cavity wall (163.1, -108.4) a 0.02 skin was left between them (2026-11-07): the pocket
    # takes 0.5 of the cavity next to it (the cavity is deeper than the pocket, so nothing more is cut)
    touch = pocket.exterior.buffer(0.06).intersection(cavity.exterior.buffer(0.06)).buffer(0.6)   # only where the two edges run together
    touch = unary_union([g for g in getattr(touch, 'geoms', [touch]) if pocket.exterior.intersection(cavity.exterior.buffer(0.06)).intersection(g).length > 1.0])   # not where they merely cross (J1 corner)
    pocket = unary_union([pocket, cavity.intersection(pocket.buffer(0.5, quad_segs=16)).intersection(touch)]).buffer(0)
    pocket_ec = pocket      # make_ec_right fits its own cavity to this one
    # (2026-12-22) since 12-07 the pocket also runs along the cavity's straight wall at x 150.5 from the cavity's side (-104 .. -103.3):
    # an undercut there.  As in make_ec_right: the pocket steps 0.3 off that wall into the (deeper) cavity
    touch = pocket.exterior.buffer(0.06).intersection(cavity.exterior.buffer(0.06)).buffer(0.6)
    touch = unary_union([g for g in getattr(touch, 'geoms', [touch]) if pocket.exterior.intersection(cavity.exterior.buffer(0.06)).intersection(g).length > 0.2] + [Polygon()])
    p0 = pocket
    pocket = pocket.difference(cavity.exterior.buffer(0.3, cap_style=2).intersection(cavity).intersection(touch))
    pocket = Polygon(max(getattr(pocket, 'geoms', [pocket]), key=lambda g: g.area).exterior)
    assert pocket.buffer(1e-3).contains(p0.difference(cavity)), 'pocket lost ground outside the cavity'
    # small detached access pieces (the rim's tip at the key opening) overlap the opening a little: no hairline material between
    access_cut = unary_union([g if g.area > 5.0 else g.buffer(0.15) for g in getattr(access_cut, 'geoms', [access_cut])]).buffer(0)
    ua = unary_union([access_cut, opening]).buffer(0)
    access_cut = unary_union([access_cut, relieve(ua, acc_r).difference(ua)]).buffer(0)      # the corners that join made
    ring = top_outer(case).difference(opening).difference(access_cut)
    islands = [g for g in getattr(ring, 'geoms', [ring]) if g.area < 0.5 * ring.area and g.area < 20.0]
    if islands: access_cut = unary_union([access_cut] + [g.buffer(0.05) for g in islands]).buffer(0)   # loose specks of top case go too
    # in front of the ball centre the frame round the trackball case is lowered by tb_front_drop (2026-10-05, user: keep the frame,
    # take its top off where it hugs the cup).  A pocket from the top whose sides cross the wall square to it (the outline's outward
    # normals FRONT_N), starting where the thumb access's front corners face the same way (square to them too: no wedges)
    acc = max(getattr(access_cut, 'geoms', [access_cut]), key=lambda g: g.area)
    ap = np.array(acc.exterior.coords)
    ends = []
    for n in map(np.array, FRONT_N):
        p = ap[np.argmax(ap @ n)]
        ends.append((tuple(p - 5 * n), tuple(p + 60 * n)))
    # left side (2026-10-07, user sketch): straight down from the thumb rim's front corner, then left parallel to the thumb keys'
    # front edge (TB_FRONT_LIP outside their opening) to TB_FRONT_X0, and out square to it -> no corner left beside the trackball
    kp = np.array(keyhole.exterior.coords)
    T = min((q for q in ap if q[1] < a[1] + 6), key=lambda q: q[0])          # the thumb access's front left corner (rim's right edge)
    e = np.array(THUMB_FRONT) / np.linalg.norm(THUMB_FRONT); m = np.array((e[1], -e[0]))      # along / out of the thumb keys' front edge
    near = kp[(kp[:, 0] > a[0] - 20) & (kp[:, 0] < a[0] + 2) & (kp[:, 1] < a[1] + 2)]
    k0 = near[np.argmax(near @ m)] + m * TB_FRONT_LIP
    on = lambda x: k0 + e * (x - k0[0]) / e[0]
    # stop TB_FRONT_LOW_GAP short of the wall: the wall is ~30 deg off the thumb keys, and running on to TB_FRONT_X0 crossed it at
    # x~90 -> a wedge of lowered top that broke TOP_FILLET (2026-11-08); then out along the wall's normal
    wo = top_outer(case).exterior
    gap = lambda x: Point(*on(x)).distance(wo) if top_outer(case).contains(Point(*on(x))) else -1.0
    x = T[0]
    while x - 0.1 >= TB_FRONT_X0 and gap(x - 0.1) >= TB_FRONT_LOW_GAP: x -= 0.1
    Q, Ql = on(T[0]), on(x)
    (r0, r1) = ends[1]
    w = np.array(wo.interpolate(wo.project(Point(*Ql))).coords[0]); o = (w - Ql) / np.linalg.norm(w - Ql)
    # (2026-11-17, user: no step under the thumb, one straight edge -- design over thumb room) straight from T out square to the wall
    n0 = np.array(FRONT_N[0]); Tw = np.array(T) + 60 * n0
    front_low = opening_rounded(Polygon([tuple(T), tuple(Tw), (Tw[0], -250), (r1[0], -250), r1, r0]), FRONT_LOW_R)
    # J1 header + round-pin socket (fusion/stage6.py: socket on the sensor board's +x face 158.94, header leads into J1 at x 166.64,
    # pins y -122.395 +- 8.89) stand 2.27 above the PCB: in LP that is above the top ring's underside -> a pocket there (stage4 J1_RELIEF)
    j1_relief = box(158.94 - CLR, -122.395 - 8.89 - CLR, 166.64 + 0.25 + CLR, -122.395 + 8.89 + CLR).buffer(-1.0).buffer(1.0, quad_segs=16)
    # MCU / USB / switch: mirrored from the left
    usb = mirror_poly(L['usb']); sw = mirror_poly(L['sw']); mcu = mirror_poly(L['mcu']); mcu_open = mirror_poly(L['mcu_open'])
    mcu_mag = (C2 - MCU_MAG[0], MCU_MAG[1]); mcu_mag2 = (C2 - MCU_MAG2[0], MCU_MAG2[1])
    keep = unary_union([p.buffer(1.0) for p in pockets + pockets_b] + [mirror_poly(box(*MAG_KEEP_OUT)), usb, sw, access_cut.buffer(1.0), tbhole.buffer(1.0), pocket.buffer(1.0), post.buffer(10), Point(mag_b).buffer(10)])
    mags, band = magnet_spots(case, opening, cavity, keep, N_MAG - 2, fixed=[MAG_A2, mag_b])   # (2026-10-28: the hull's new front corner drew one away from the back left)
    mags = [MAG_A2, mag_b] + mags
    guard = guard_fill(keyhole, guard_region(keyhole, keycaps(B + 'mx/right/mx_right.kicad_pcb'), mirror_poly(guard_box()).difference(unary_union([tbhole, access]).buffer(3.0))))
    guard = guard_sink(guard, keyhole, (C2 - MAG_NOTCH[0], MAG_NOTCH[1]))
    if not LP: ec_check('right', keyhole, guard)
    seat = mirror_poly(cover_seat(mirror_poly(case), mirror_poly(opening), mirror_poly(guard))) if LP else None
    copen = mirror_poly(L['copen'])
    cover = mcu_cover(case, copen, [mcu_mag, mcu_mag2], usb, keycaps(B + 'mx/right/mx_right.kicad_pcb'))
    mag_boss, mag_cut = mcu_magnet_boss(case, cavity, cover, usb, sw, mcu_mag, side=-1)
    bat, jst = (None, None) if LP else (mirror_poly(L['bat']), mirror_poly(L['jst']))
    cb = unary_union([Point(p).buffer(TB_CB_D / 2 + 1.5) for p in TB_SCREWS])
    feet = feet_spots(case, keepout=cb.buffer(FOOT_D / 2))
    return locals()

if __name__ == '__main__':
    G = build_right(); L = G['L']
    print('magnets', [tuple(round(v, 2) for v in m) for m in G['mags']])
    print('feet', [tuple(round(v, 2) for v in f) for f in G['feet']])
    print('pocket clr to TB', round(G['pocket'].exterior.distance(G['fp_lo']), 3), ' tbhole clr', round(G['tbhole'].exterior.distance(G['h']), 3))
    print('front edge y %.2f -> %.2f around the trackball, case in front of the trackball case %.2f mm' % (G['front_y'], G['case'].bounds[1], -G['protrude']))
    front = box(0, -250, 250, TBY)
    print('in front of the ball centre: bottom wall %.2f, top case (ring + skirt) %.2f' % (G['case'].exterior.distance(G['pocket'].intersection(front)), G['case'].exterior.distance(G['tbhole'].intersection(front)) + CLR + WALL))
    spec = {}
    spec['PLATE_SURFACE'] = check('PLATE_SURFACE', G['plate'], curves_of(G['plate'].simplify(0.01), short=0.0))
    spec['CASE_OUTER'] = check('CASE_OUTER', G['case'], tangent_joins(curves_of(G['case'])))
    to = top_outer(G['case']); spec['TOP_WALL_OUTER'] = check('TOP_WALL_OUTER', to, tangent_joins(curves_of(to)))
    print('top wall min thickness %.2f' % to.exterior.distance(G['case'].buffer(CLR, quad_segs=32).exterior))
    spec['CAVITY'] = fit('CAVITY', G['cavity'])
    # 0.8: the round of the MAG_NOTCH post as arcs, not 0.7 mm chords (the ledge's R runs out along it: slivers)
    ring_in = mirror_poly(square_end(mirror_poly(G['opening'])))
    spec['TOP_RING_INNER'] = sum([fit('TOP_RING_INNER', g, first=((0.005, 0.8),)) for g in getattr(ring_in, 'geoms', [ring_in])], [])
    spec['TB_POCKET'] = fit('TB_POCKET', G['pocket'], 0.15)
    spec['TOP_GUARD'] = sum([fit('TOP_GUARD', g) for g in getattr(G['guard'], 'geoms', [G['guard']])], [])
    if LP: spec['COVER_SEAT'] = fit('COVER_SEAT', G['seat'])
    spec['TB_ACCESS'] = sum([fit('TB_ACCESS', g) for g in getattr(G['access_cut'], 'geoms', [G['access_cut']])], [])
    spec['TB_FRONT_LOW'] = fit('TB_FRONT_LOW', G['front_low'])
    assert G['sensor_slot'].within(unary_union([G['pocket'], G['cavity']]).buffer(-0.05)), 'sensor slot leaves the pocket'
    assert -TB_ZREL0 + 2.0 - SENSOR_SLOT_D - desk_z(G['sensor_slot'].bounds[1]) >= FLOOR_T, 'sensor slot too close to the desk'
    spec['TB_SENSOR_SLOT'] = fit('TB_SENSOR_SLOT', G['sensor_slot'])
    if LP: spec['J1_RELIEF'] = fit('J1_RELIEF', G['j1_relief'])
    spec['TB_MAGS'] = [('circle', p, MAG_D / 2) for p in TB_SCREWS]
    spec['GASKET_POCKET'] = sum([fit('GASKET_POCKET', p) for p in G['pockets_b']], [])
    spec['TOP_GASKET_SLOT'] = sum([fit('TOP_GASKET_SLOT', p) for p in G['pockets']], [])
    spec['MAGNETS'] = [('circle', m, MAG_D / 2) for m in G['mags']]
    spec['TOP_MAG'] = spec['MAGNETS']
    spec['FEET'] = [('circle', f, FOOT_D / 2) for f in G['feet']]
    if not LP: spec['TENT_MAG'] = [('circle', (C2 - x, y), MAG_D / 2) for x, y in TENT_MAG]
    spec['MCU_COVER'] = fit('MCU_COVER', G['cover'])
    spec['MCU_MAG'] = [('circle', G['mcu_mag'], MAG_D / 2)]
    spec['MCU_MAG2'] = [('circle', G['mcu_mag2'], MAG_D / 2)]
    spec['MCU_DISC'] = [('circle', G[m], DISC_D / 2) for m in ('mcu_mag', 'mcu_mag2')]
    spec['MCU_MAG_BOSS'] = fit('MCU_MAG_BOSS', G['mag_boss'])
    spec['MCU_MAG_CUT'] = fit('MCU_MAG_CUT', G['mag_cut'])
    if G['bat'] is not None: spec['BAT_POCKET'] = fit('BAT_POCKET', G['bat']); spec['JST_POCKET'] = fit('JST_POCKET', G['jst'])
    Ls = json.load(open('left%s_spec.json' % SFX))
    for k in ('USB_RECESS', 'USB_RCPT', 'SW_SCOOP', 'SW_OPEN', 'MCU_RING', 'TOP_MCU_OPEN', 'TOP_COVER_OPEN'):
        spec[k] = mirror_curves(Ls[k])
    spec['_slot_z'] = Ls['_slot_z']
    spec['TILT_AXIS'] = Ls['TILT_AXIS']        # not mirrored: its direction sets the sense of the tilt
    spec['_rings'] = {'case': list(G['case'].exterior.coords), 'cav': list(G['cavity'].exterior.coords), 'pocket': list(G['pocket'].exterior.coords)}
    json.dump(spec, open('right%s_spec.json' % SFX, 'w'))
    # trackball case STL placed in case coordinates (reference mesh / interference checks)
    d = bytearray(open('trackball/trackballcase_low.stl', 'rb').read()); n = struct.unpack('<I', d[80:84])[0]
    a = np.frombuffer(bytes(d[84:84 + 50 * n]), dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')])).copy()
    v = a['v'].reshape(-1, 3); v += np.array([TBX, TBY, -TB_ZREL0], dtype=np.float32); a['v'] = v.reshape(-1, 9)
    open('tb_placed%s.stl' % SFX, 'wb').write(bytes(d[:84]) + a.tobytes())
    if not LP:   # (2026-11-17) MX: the cup drawn from scratch (trackball/tb_collar.py, D3) instead of trackballcase_low
        sys.path.insert(0, 'trackball'); import tb_collar as C
        m = C.build(*C.VARIANTS['F0'])[0].translate(tuple(C.REST + [TBX, TBY, 0])).to_mesh()
        tri = np.array(m.vert_properties)[:, :3][np.array(m.tri_verts)]
        b = np.zeros(len(tri), dtype=a.dtype); b['v'] = tri.reshape(-1, 9)
        open('tb_placed.stl', 'wb').write(bytes(80) + struct.pack('<I', len(b)) + b.tobytes())
    try: import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    except ImportError: print('no matplotlib (requirements-debug.txt): right%s_geo.png not written' % SFX); raise SystemExit
    fig, ax = plt.subplots(figsize=(18, 14))
    def pl(g, c, lw=1):
        for gg in getattr(g, 'geoms', [g]):
            x, y = gg.exterior.xy; ax.plot(x, y, c, lw=lw)
    pl(G['case'].buffer(CLR + WALL), 'purple'); pl(G['case'], 'k', 2); pl(G['plate'], 'g'); pl(G['cavity'], 'b'); pl(G['opening'], 'c'); [pl(g, 'orange', 2) for g in getattr(G['guard'], 'geoms', [G['guard']])]
    pl(G['pocket'], 'm'); pl(G['fp_all'], 'm', 0.5)
    x, y = G['access'].exterior.xy; ax.fill(x, y, color='orange', alpha=.25)
    x, y = G['front_low'].exterior.xy; ax.fill(x, y, color='cyan', alpha=.25)
    for p in G['pockets']: pl(p, 'brown')
    pl(G['usb'], 'orange'); pl(G['sw'], 'orange')
    for m in G['mags']: ax.add_patch(plt.Circle(m, MAG_D / 2, color='r'))
    pl(G['cover'], 'sienna', 2); ax.add_patch(plt.Circle(G['mcu_mag2'], MAG_D / 2, color='m'))
    pl(G['mag_boss'], 'm'); ax.add_patch(plt.Circle(G['mcu_mag'], MAG_D / 2, color='m'))
    for f in G['feet']: ax.add_patch(plt.Circle(f, FOOT_D / 2, fill=False, color='gray', ls='--'))
    for s in TB_SCREWS: ax.add_patch(plt.Circle(s, TB_CB_D / 2, color='k'))
    ax.set_aspect('equal'); ax.grid(True); ax.set_ylim(-150, 0)
    plt.savefig('right%s_geo.png' % SFX, dpi=50, bbox_inches='tight')
