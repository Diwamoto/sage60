"""EC (Topre) left case, plan only -> left_ec_spec.json (+ left_ec_geo.png).  Heights come later (Fusion).

Structure (memory sage60-ec-case): the PCB is screwed (M2, from below) to bosses of the top case; the plate floats between
the top ring (gasket on the MX plate tabs, top side only) and the Topre housings standing on the PCB.  The bottom case is a
tray held by magnets under the screw heads (steel washer).  Everything is the MX left case except:
  - outline = MX left case outline grown by EC_GROW (user 2026-11-24: "MX の外径を拡大して EC のケースに")
  - the EC PCB (ears) -> cavity; at the ears the bottom wall is cut through (EAR_POCKET) and the top skirt covers it
  - no wall magnets / bottom gasket pockets; TOP_BOSS + SCREW_MAG at the six screws
  - the thumb tab of the plate moves 1.5 along its edge (clear of E3's boss)
Works in the MX left frame (Fusion coords): EC PCB + EC_SHIFT = MX PCB (same switch layout; the MX's two keys at x 180 are
the EC's scan module).
"""
import json, math, os, pickle, subprocess, tempfile
from casegeo import *
from emit import _circ
import make_left

EC_PCB = B + 'ec/main/ec.kicad_pcb'
EC_SHIFT = (3.61412, 24.1128)          # EC (Fusion coords) -> MX left frame
EC_PCB_GAP, EC_HEAD_CLR = 4.50, 2.0          # = Fusion pcb_gap / head_clr (stage0 EC_PARAMS / EC_EXTRA)
EC_MCU_R = 1.8                         # TOP_MCU_FILLET (Fusion mcu_r): the flat-underside fill makes that corner 11.5 deep -> R >= 1.65 (2026-12-05)
EC_SEAT_LIP = CLR / 2   # fill left along the skirt face at the seat level (the ears there: CLR / 2 off it)
EAR_OUT = 0.55                         # ear tip to the case outline at least: below it the outline grows there (2026-12-23, user: the right's 0.27 ear)
EC_GROW = 2.6                          # 2.0 left the corner ears (E3, E4) outside the skirt (its inside keeps the OUTER_R + CLR corners, 2026-11-26)
SCREWS_KI = [(84.6, 49.0678), (157.0, 45.85), (174.05, 157.4), (50.9, 130.6), (95.6, 130.6), (180.6, 117.1)]   # KiCad EC (case/oneshot/ec_ears.py)
EARS = 4                               # the first four stick out of the original PCB
BOSS_R, TAP_R, PLATE_HOLE_R = 2.5, 0.8, 3.0    # top case boss, M2 tap drill 1.6, plate clearance round the boss
THUMB_TAB_SHIFT = 1.5
# the scan module (16.26 x 21.36, footprint on B.Cu but mounted on the top face upside down: the pin order only matches that way)
# in round-pin sockets (Akizuki 6604S, 4.2 tall, as the trackball sensor board; user 2026-12-04): 4.2 + board 1.6 = 5.8 over the
# PCB top = 0.16 under the plate top -> a window in the plate (SCAN_CLR round it; E6's hole joins it, 0.9 between them otherwise).
# The right tab stays beside it (its straight edge is too short to move the 22.7 tab clear): 1.8 strip + the 3.4 tab.
# Above the plate only the pin ends, up to the guard (guard_z 1.0).  SCAN_ROW: the pin rows (their ends under the PCB -> foam)
SIDE = 1                               # -1: the right half (make_ec_right.py sets the globals here)
SCAN_KI, SCAN_WH, SCAN_ROW, SCAN_CLR, SCAN_SOCK_H = (177.01766, 102.03959), (16.26, 21.36), (6.35, 8.89), 0.5, 4.2

def to_mx(p): return (p[0] + EC_SHIFT[0], -p[1] + EC_SHIFT[1])
SCREWS = [to_mx(p) for p in SCREWS_KI]

def ec_keycaps():
    import re
    s = open(EC_PCB, encoding='utf-8').read(); out = []
    for m in re.finditer(r'\n\t\(footprint "[^"]*ecs_pad[^"]*"\n\t\t\(layer "[^"]+"\)(.*?)\n\t\)', s, re.S):
        a = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', m.group(1))
        x, y = to_mx((float(a.group(1)), float(a.group(2)))); rot = float(a.group(3) or 0)
        out.append(affinity.rotate(box(x - KEYCAP / 2, y - KEYCAP / 2, x + KEYCAP / 2, y + KEYCAP / 2), rot, origin=(x, y)))
    return out

# plate cutout for a Topre housing, 14.6 x 14 with 1.33 chamfers (the octagon on Dwgs.User of 0_tako:ecs_pad_1U_no_ring)
EC_PLATE_CUT = [(-7.3, -5.67), (-5.97, -7), (5.97, -7), (7.3, -5.67), (7.3, 5.67), (5.97, 7), (-5.97, 7), (-7.3, 5.67)]

def ec_plate_cuts():
    import re
    s = open(EC_PCB, encoding='utf-8').read(); out = []
    for m in re.finditer(r'\n\t\(footprint "[^"]*ecs_pad[^"]*"\n\t\t\(layer "[^"]+"\)(.*?)\n\t\)', s, re.S):
        a = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', m.group(1))
        x, y = to_mx((float(a.group(1)), float(a.group(2))))
        out.append(affinity.translate(affinity.rotate(Polygon(EC_PLATE_CUT), float(a.group(3) or 0), origin=(0, 0)), x, y))
    return out

def grow(case0, lobes=()):
    """outline: the MX case grown, its corners back to the MX radii (growing made each convex one OUTER_R + EC_GROW; user 2026-11-28).
    Where an ear (lobes) comes closer than EAR_OUT to it, it grows there by the hull of the local outline and the ear + EAR_OUT
    (straight sides, as magnet_bump); rounded once, so the rest of the outline stays as it was"""
    grown = case0.buffer(EC_GROW, quad_segs=32); r0 = OUTER_R + EC_GROW
    corners = grown.buffer(-r0, quad_segs=32).buffer(r0, join_style=2, mitre_limit=20).difference(grown)
    corners = [g for g in getattr(corners, 'geoms', [corners]) if g.area > 0.05]   # the corners only (not the specks along the polygonised back arc)
    base = unary_union([grown] + corners)
    case = round_poly(base, OUTER_R, CONCAVE_R)
    for l in lobes:
        for it in range(5):
            short = EAR_OUT - case.exterior.distance(l)
            if short < 1e-3: break
            need = l.buffer(EAR_OUT + it * 0.05, quad_segs=32)
            base = unary_union([base, unary_union([base.intersection(need.buffer(6.0)), need]).convex_hull]).buffer(0)
            case = round_poly(base, OUTER_R, CONCAVE_R)
        else:
            raise AssertionError('ear bump did not reach EAR_OUT: %.3f' % short)
    return case

def build_ec(M=None, L=None):
    """M: the MX base (make_left.build_left; the right: make_ec_right.base), L: the EC left's geometry when building the right
    (its MCU end mirrored)"""
    M = M or make_left.build_left()
    pcb = affinity.translate(outline(EC_PCB)[0], *EC_SHIFT)
    # plate: the MX plate, thumb tab moved along its edge away from E3
    tabs, body, info = M['tabs'], M['body'], [dict(t) for t in M['info']]
    k = min(range(len(info)), key=lambda i: Point(SCREWS[2]).distance(info[i]['poly']))
    for sgn in (1, -1):
        mv = affinity.translate(info[k]['poly'], *(info[k]['d'] * THUMB_TAB_SHIFT * sgn))
        if Point(SCREWS[2]).distance(mv) > Point(SCREWS[2]).distance(info[k]['poly']): break
    info[k] = dict(info[k], poly=mv, mid=info[k]['mid'] + THUMB_TAB_SHIFT * sgn)
    tabs = [t['poly'] for t in info]
    plate0 = unary_union([body] + [t.buffer(0.02) for t in tabs]).buffer(-0.01)
    def plate_cut(s):                                   # a hole, or an open notch where the hole would leave < 1.5 of plate
        c = Point(s).buffer(PLATE_HOLE_R, quad_segs=32)
        if not plate0.contains(Point(s)) or plate0.exterior.distance(Point(s)) - PLATE_HOLE_R >= 1.5: return c
        f = np.array(plate0.exterior.interpolate(plate0.exterior.project(Point(s))).coords[0]); n = (f - np.array(s)) / np.linalg.norm(f - np.array(s))
        return unary_union([c, affinity.translate(c, *(n * 6))]).convex_hull
    plate = plate0.difference(unary_union([plate_cut(s) for s in SCREWS]))
    plate = Polygon(max(getattr(plate, 'geoms', [plate]), key=lambda g: g.area).exterior) if plate.geom_type == 'MultiPolygon' else plate
    opening = M['opening']
    # ears: bottom wall cut through outward (like the MX bottom gasket pockets), the top skirt covers it
    lobes = [g for g in getattr(pcb.difference(M['pcb'].buffer(0.05)), 'geoms', []) if min(g.distance(Point(s)) for s in SCREWS[:EARS]) < 0.1]
    assert len(lobes) == EARS, len(lobes)
    case = grow(M['case'], lobes)
    # cavity: the PCB without the ears + 0.3 (the ears get EAR_POCKET only: the cavity's CNC reliefs ran out through the wall
    # at E3 / E4 and split it, 2026-11-26); the top ring keeps the MX inner wall (the ears hide under it)
    body_pcb = pcb.difference(unary_union(lobes).buffer(0.01))
    body_pcb = max(getattr(body_pcb, 'geoms', [body_pcb]), key=lambda g: g.area)
    cav = Polygon(body_pcb.buffer(0.3, quad_segs=16).exterior)
    if 'tongue' in M: cav = Polygon(unary_union([cav, M['tongue'].buffer(1.0, quad_segs=16)]).exterior)   # right: J1 tongue + make_right.SENSOR_CLR
    inner = M['inner']
    cavity = relieve(unary_union([inner_outline(cav, opening, body_pcb), inner]), lambda p: cnc_r(cav_depth(p, SIDE)))
    assert cavity.contains(body_pcb.buffer(0.1)) and case.buffer(-THIN).contains(cavity), cavity.difference(case.buffer(-THIN)).area
    # under an ear the bottom case stays solid below EAR_POCKET (its magnet is cut there): the cavity keeps off that pedestal,
    # the joins rounded for the cavity depth (an island pedestal joined in Fusion met the cavity wall in sharp corners, 2026-11-26)
    rp = cnc_r(CAV_Z - PLATE_T) + 0.1
    cavity0 = cavity
    solid = Polygon(case.exterior).difference(cavity0)
    for s in SCREWS[:EARS]:                             # the pedestal joins the wall: closing only adds the R fillets round it
        ped = Point(s).buffer(MAG_D / 2 + MAG_WALL, quad_segs=32)
        add = unary_union([solid, ped])
        solid = unary_union([add, add.buffer(rp, quad_segs=16).buffer(-rp, quad_segs=16).intersection(ped.buffer(rp + 1.0))])
    cavity = cavity0.difference(solid)
    cavity = Polygon(max(getattr(cavity, 'geoms', [cavity]), key=lambda g: g.area).exterior)
    tab_relief = list(fix_cuts({i: p for i, p in enumerate(gasket_pockets(info, POCKET_OUT_B))}, Polygon(case.exterior).difference(cavity), POCKET_R).values())   # bottom: the tabs float (tab_clr), run out past the wall like MX's pockets
    import casegeo
    casegeo.RING_R, ring_r = EC_MCU_R, casegeo.RING_R   # the MCU opening's corners (mcu_regions, mcu_cover; = Fusion mcu_r)
    mcu_open, mcu = mcu_regions(case)
    casegeo.RING_R = ring_r                          # (fix_cuts' default R below stays)
    mcu = Polygon(unary_union([mcu, box(180.0, MCU_RING[1] + CLR, MCU_RING[2], MCU_RING[1] + 8).intersection(case)]).exterior)
    if L: mcu_open, mcu = mirror_poly(L['mcu_open']), mirror_poly(L['mcu'])     # right: the same outline there, mirrored   # square bottom end at the outline: the grown outline left a notch and thin tips there (2026-11-26)
    EAR_R = cnc_r(EC_PCB_GAP + 1.6 + EC_HEAD_CLR) + 0.15   # ear pocket corners: shelf (plate bottom) -> pedestal top, 8.4 deep (= Fusion pcb_gap, pcb_t, head_clr)
    ear_pockets = []
    for s in SCREWS[:EARS]:                             # exactly what the cavity lost round this ear + the ear, flared out through the wall
        lobe = min(lobes, key=lambda g: g.distance(Point(s))).buffer(CLR, quad_segs=16)
        f = np.array(M['pcb'].exterior.interpolate(M['pcb'].exterior.project(Point(s))).coords[0]); n = (np.array(s) - f) / np.linalg.norm(np.array(s) - f)   # normal from the PCB without ears
        hull = unary_union([lobe, affinity.translate(lobe.buffer(2.5), *(n * 8))]).convex_hull
        lost = cavity0.difference(cavity).intersection(Point(s).buffer(MAG_D / 2 + MAG_WALL + rp + 1.5))
        pk = unary_union([hull, lost]).difference(cavity).difference(mcu.intersection(Polygon(case.exterior).difference(cavity)))   # not under the raised MCU wall (undercut); flush with its face (+CLR left a 0.28 fin)
        e = unary_union([pk.buffer(-EAR_R).buffer(EAR_R), lost, lobe.difference(cavity)]).buffer(0)   # R only where it meets the wall (the cavity side and the ear stay exact)
        cut = unary_union([e, cavity])                   # no wedges / fins between the pocket and the cavity: close the cut region locally
        e = unary_union([e, cut.buffer(EAR_R).buffer(-EAR_R).difference(cavity).intersection(e.buffer(6.0))])
        tr = unary_union([e] + tab_relief)                # nor the < 0.9 gaps to a tab relief (E2: 0.2)
        e = unary_union([e, tr.buffer(0.45).buffer(-0.45).difference(unary_union(tab_relief)).intersection(e.buffer(1.0))])
        ear_pockets.append(unary_union([e, cavity.intersection(e.buffer(0.3))]))   # overlap the (deeper) cavity: separately fitted curves left 0.03 seams
    ear_pockets = list(fix_cuts({i: p for i, p in enumerate(ear_pockets)}, Polygon(case.exterior).difference(cavity), EAR_R).values())   # no fins between them and the wall
    # inner corners of the solid at the pocket depth (cavity + pockets) >= EAR_R: dog-bone reliefs, then only the part outside the cavity
    mcu_wall = mcu.intersection(Polygon(case.exterior).buffer(0.2).difference(cavity))   # +0.2: Fusion's fitted outline runs a hair outside
    big = box(*Polygon(case.exterior).buffer(20).bounds)   # the outside counts as cut: no reliefs where a pocket runs out through the wall (from 0.5 out: the pocket sides must cross Fusion's fitted outline straight, not bend along it)
    U = relieve(unary_union([cavity, big.difference(Polygon(case.exterior).buffer(0.5))] + ear_pockets).buffer(0), EAR_R, forbid=unary_union([Point(m).buffer(MAG_D / 2) for m in SCREWS[:EARS]] + [mcu_wall]))   # no relief under the raised MCU wall
    U = U.intersection(Polygon(case.exterior).buffer(3))
    def near_part(e):                                    # the relieved pocket: pieces of U - cavity round this pocket that touch it
        g = U.intersection(e.buffer(EAR_R * 2 + 0.5)).difference(cavity)
        return unary_union([q for q in getattr(g, 'geoms', [g]) if q.intersects(e.buffer(0.05))])
    def into_cavity(n):                                  # where the pocket meets the cavity, carry it on into the (deeper) cavity: a seam on the
        edge = cavity.exterior.intersection(n.buffer(1e-4))   # cavity's outline, or a turn just at it, came out 0.07-0.35 off once both were fitted
        add = [edge.buffer(0.4, cap_style=2).intersection(cavity)]   # (R0.06 / R0.14, 2026-11-28): a band 0.4 deep under the shared outline,
        rings = [q.exterior for q in getattr(n, 'geoms', [n])]   # and the wall that meets the cavity at an angle runs straight on (a 45deg turn
        for g in getattr(edge, 'geoms', [edge]):         # at the outline was fitted round: R0.39 in the wall)
            if g.geom_type != 'LineString' or g.length < 1e-3: continue
            for T, Q in ((g.coords[0], g.coords[1]), (g.coords[-1], g.coords[-2])):
                T = np.array(T); t = (np.array(Q) - T) / np.linalg.norm(np.array(Q) - T)
                u = np.array((-t[1], t[0])); u = u if cavity.contains(Point(T + u * 0.05)) else -u
                ring = min(rings, key=lambda r: r.distance(Point(T))); s0 = ring.project(Point(T)); L = ring.length
                p = max((np.array(ring.interpolate((s0 + k) % L).coords[0]) for k in (-0.3, 0.3)), key=lambda q: cavity.exterior.distance(Point(q)) * (not cavity.contains(Point(q))))
                d = (T - p) / np.linalg.norm(T - p)
                if d @ u > 0.34: add.append(Polygon([T, T + d * 0.6, T + u * 0.4]).intersection(cavity))   # > 20deg off the outline (a tangent wall keeps the band's square end)
        return unary_union([n] + add).buffer(0)
    ear_pockets = [into_cavity(near_part(e)).difference(mcu_wall.buffer(0.3)) for e in ear_pockets]
    ear_pockets = [Polygon(max(getattr(e, 'geoms', [e]), key=lambda g: g.area).exterior) if e.geom_type == 'MultiPolygon' else e for e in ear_pockets]
    wall = Polygon(case.exterior).difference(unary_union([cavity] + ear_pockets))           # wall islands (E2: a 0.3 triangle between its
    isl = [g for g in getattr(wall, 'geoms', [wall]) if g.area < 1.0]                       # pocket's 45 deg side and the cavity, 2026-12-05):
    for g in isl:                                                                            # into the pocket next to it
        k = min(range(len(ear_pockets)), key=lambda i: ear_pockets[i].distance(g))
        ear_pockets[k] = Polygon(unary_union([ear_pockets[k], g.buffer(0.05, join_style=2).difference(cavity.buffer(-0.3))]).buffer(0).exterior)
    print('ear pocket wall islands', [(tuple(round(v, 1) for v in g.centroid.coords[0]), round(g.area, 3)) for g in isl])
    # E2 at the MCU wall foot (2026-12-05, with the R1.8 MCU corners): a 0.08 spike of the pocket where it follows the block's
    # flared corner (sharp 58 deg) and a wedge of wall < THIN between its 45 deg side and the cavity: spike off, wedge into the pocket
    for k, e in enumerate(ear_pockets):
        sp = e.difference(e.buffer(-0.15, quad_segs=16).buffer(0.15, quad_segs=16)).difference(cavity.buffer(0.05))
        sp = [g for g in getattr(sp, 'geoms', [sp]) if 1e-5 < g.area < 0.05 and g.distance(mcu_wall) < 0.6]   # (only at the MCU wall)
        wall = Polygon(case.exterior).difference(unary_union([cavity] + ear_pockets))
        tip = wall.difference(wall.buffer(-THIN / 2, quad_segs=16).buffer(THIN / 2, quad_segs=16))
        tip = [g.convex_hull for g in getattr(tip, 'geoms', [tip]) if 1e-4 < g.area < 0.5 and g.distance(e) < 1e-6 and g.distance(cavity) < 1e-6]
        if sp or tip:
            print('ear pocket %d: spikes %s, wedge tips %s' % (k, [round(g.area, 4) for g in sp], [round(g.area, 3) for g in tip]))
            e = unary_union([e.difference(unary_union(sp + [Polygon()]).buffer(0.01)), *[g.buffer(0.02, join_style=2).difference(cavity.buffer(-0.3)).difference(mcu_wall.buffer(0.3)) for g in tip]]).buffer(0)
            ear_pockets[k] = Polygon(max(getattr(e, 'geoms', [e]), key=lambda g: g.area).exterior)
    left = fins(Polygon(case.exterior).difference(unary_union([cavity] + ear_pockets)))
    print('ear pocket fins left', [(tuple(round(v, 1) for v in q.centroid.coords[0]), round(q.area, 3)) for q in left])
    miss = pcb.buffer(0.3 - 1e-3).difference(unary_union([cavity] + ear_pockets).buffer(1e-6))
    if miss.area >= 0.01:
        pickle.dump(dict(miss=miss, cavity0=cavity0, cavity=cavity, solid=solid, ears=ear_pockets, pcb=pcb), open(os.path.join(tempfile.gettempdir(), 'sage60_miss.pkl'), 'wb'))
    assert miss.area < 0.01, ('PCB (ears) not cleared above the pedestals', round(miss.area, 3), [tuple(round(v, 1) for v in g.centroid.coords[0]) + (round(g.area, 3),) for g in getattr(miss, 'geoms', [miss])])
    pockets = gasket_pockets(info)                        # top slots only (no gasket under the plate)
    import casegeo
    casegeo.SW_SCOOP = (12.4, SW_SCOOP[1], SW_SCOOP[2])   # EC: the grown outline makes the scoop deeper; 14 left 0.4 of MCU wall after its R1.5 (2026-11-26)
    casegeo.SW_OPEN, casegeo.SW_OPEN_Y = (10.4, SW_OPEN[1], SW_OPEN[2]), SW_OPEN_Y + 0.3   # stays inside the scoop (-60.76 .. -50.36; the switch body needs -60.5)
    slots = port_slots(case)
    fixed = fix_cuts({k: v[0] for k, v in slots.items()}, case.difference(cavity))
    slots = {k: (fixed[k], slots[k][1]) for k in slots}
    if L: slots = {k: (mirror_poly(p), z) for k, (p, z) in L['slots'].items()}
    usb = unary_union([slots['USB_RECESS'][0], slots['USB_RCPT'][0]]); sw = unary_union([slots['SW_SCOOP'][0], slots['SW_OPEN'][0]])
    caps = ec_keycaps()
    feet = feet_spots(case, unary_union([Point(s).buffer(MAG_D / 2 + FOOT_D / 2 + 1.0) for s in SCREWS] + M.get('feet_keep', [])))   # feet clear of the screw magnets
    mcu_mag = (C2 - MCU_MAG[0], MCU_MAG[1] - 1.0) if L else MCU_MAG    # right: 1.0 toward the front, its boss's end stays off the skirt's corner arc (y -27.5: sliver faces where it met it, CNC)
    # on this case's own outline (the right's, re-rounded, is ~0.02 off the left's mirror: mirrored parts left slivers)
    casegeo.RING_R = EC_MCU_R; cover = mcu_cover(case, mcu_open, mcu_mag, usb, caps); casegeo.RING_R = ring_r
    mag_boss, mag_cut = mcu_magnet_boss(case, cavity, cover, usb, sw, mcu_mag, side=-1 if L else 1)
    bat = mirror_poly(L['bat']) if L else battery_pocket(BAT_GAP_EC, box(*JST_BOX).buffer(0.8, join_style=2))
    inner = M.get('ring', inner)                         # the top ring's hole (right: keys + trackball, make_right)
    gh = M.get('guard_hole', inner)
    guard = guard_fill(gh, guard_region(gh, caps, M.get('guard_box', box(*GUARD_BOX))))
    tb_void = M.get('tb_void', [])
    bosses = [Point(s).buffer(BOSS_R, quad_segs=32) for s in SCREWS]
    mags = []
    for s in SCREWS:                                    # under the screw head; slid toward the PCB (max 1.0) until MAG_WALL to the outline
        f = np.array(M['pcb'].exterior.interpolate(M['pcb'].exterior.project(Point(s))).coords[0]); n = (f - np.array(s)) / (np.linalg.norm(f - np.array(s)) or 1)
        for t in np.arange(0, 1.01, 0.05):
            m = tuple(np.array(s) + n * t)
            if case.exterior.distance(Point(m)) - MAG_D / 2 >= MAG_WALL: break
        else: raise SystemExit('no room for the magnet under %s' % (s,))
        mags.append(m)
    sx, sy = to_mx(SCAN_KI)
    scan_rows = [LineString([(sx + dx, sy - SCAN_ROW[1]), (sx + dx, sy + SCAN_ROW[1])]).buffer(1.25, quad_segs=16) for dx in (-SCAN_ROW[0], SCAN_ROW[0])]
    win = box(sx - SCAN_WH[0] / 2, sy - SCAN_WH[1] / 2, sx + SCAN_WH[0] / 2, sy + SCAN_WH[1] / 2).buffer(SCAN_CLR, join_style=2)
    near = [Point(q).buffer(PLATE_HOLE_R, quad_segs=32) for q in SCREWS if Point(q).buffer(PLATE_HOLE_R).distance(win) < 1.5]
    scan_win = unary_union([win] + near).buffer(1.0, quad_segs=16).buffer(-1.0, quad_segs=16).buffer(-1.0, quad_segs=16).buffer(1.0, quad_segs=16)   # join, then R1 corners
    return locals()

def ec_housings():
    """Topre housing footprints (Eco1.User of ecs_pad, 18.6 x 18.2, notches ignored) in the MX left frame"""
    import re
    s = open(EC_PCB, encoding='utf-8').read(); out = []
    for m in re.finditer(r'\n\t\(footprint "[^"]*ecs_pad[^"]*"\n\t\t\(layer "[^"]+"\)(.*?)\n\t\)', s, re.S):
        a = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', m.group(1))
        x, y = to_mx((float(a.group(1)), float(a.group(2))))
        out.append(affinity.translate(affinity.rotate(box(-9.3, -9.1, 9.3, 9.1), float(a.group(3) or 0), origin=(0, 0)), x, y))
    return unary_union(out)

def ec_fill(G):
    """flat underside (user 2026-12-05: "PCB とケースの内側が水平に"): the top case is solid from the ring underside down to the PCB
    bottom round the PCB (TOP_FILL), the ears sit in 1.6 seats cut into it from below (TOP_SEAT), the bottom case's walls come
    down to the PCB bottom (BOTTOM_LOWER) -> the halves meet on that plane.  The plate, the PCB and the housings go in from
    below: the fill keeps CLR off their outlines, off the gasket slots (machined from below through it) and out of the ring's
    hole (its walls under the guard are machined from below).  One outline for the whole height (two fitted outlines left
    0.03 steps -> undercut ledges).  Over the MCU (TOP_MCU_OPEN) the bottom case's MCU wall stands as before.
    Integrated variant (print only): INT_FILL, everything but the PCB and the housings (+ CLR), no seats."""
    case, plate = G['case'], G['plate']
    pcb = Polygon(G['pcb'].exterior)                                                  # (its screw holes are interiors)
    H = ec_housings()
    big = box(*Polygon(case.exterior).buffer(20).bounds)
    outer = Polygon(case.exterior).buffer(CLR + 1.0, quad_segs=32)                   # well into the skirt (WALL 2.0; 0.05 failed the skirt join in Fusion)
    outside = big.difference(Polygon(case.exterior).buffer(CLR, quad_segs=32))
    skirt = Polygon(case.exterior).buffer(CLR + WALL, quad_segs=32).difference(Polygon(case.exterior).buffer(CLR, quad_segs=32))
    mcu_box = box(*TOP_MCU_OPEN).buffer(-0.5, join_style=2)                         # runs 0.5 into the MCU opening: Fusion cuts it there with the
                                                                                     # exact box, flush with the ring's ends (TOP_MCU_FILLET; fitted, it was 0.06 off -> sliver faces)
    def solid(void, R):                    # outer - void, its inner corners dog-boned, no part thinner than THIN (counting the skirt)
        v = unary_union([void, mcu_box, outside]); v = relieve(v, R) if R else v   # R None: print only (integrated)
        s = unary_union([outer.difference(v), skirt]).buffer(-THIN / 2, quad_segs=16).buffer(THIN / 2, quad_segs=16).intersection(outer)
        assert not s.intersects(void.buffer(-1e-3)), 'fill into the clearance'
        return s
    under_guard = G['inner'].intersection(G['guard'].buffer(1.0))        # ring's hole under the guard only (E5/E6 bosses there)
    W = unary_union([Polygon(plate.exterior), H, under_guard] + list(G['pockets']) + list(G.get('tb_void', []))).buffer(CLR + 0.6, quad_segs=16).buffer(-0.6, quad_segs=16)   # closed: no slits between the plate and the housings (no relief fits)
    pc = pcb.buffer(CLR, quad_segs=16)
    fill = solid(W, round(cnc_r(EC_PCB_GAP + 1.6) + 0.05, 1))
    # seats: the ears (PCB outside W) + RS round them, cut 1.6 up from the PCB bottom.  As a pocket from below it joins what is
    # already open there (W; the MCU box, cut exactly later); strips of fill < THIN between them go too.  Corners: RS dog-bones
    # into the fill at its walls (rounded, they ran tangent into the separately fitted walls -> slivers), rounded (RS) at the
    # skirt: a lip (EC_SEAT_LIP) of fill stays along the skirt face at the seat level (a seat reaching the face met it at 16 deg:
    # no tool gets there, a dog-bone would undercut the skirt), the rounding tangent to the lip -- a line of its own ring.
    # The seat edges go into TOP_FILL's sketch (seat_split): a separate seat outline, fitted on its own, ran along the walls 0.03
    # off -> 0.3 mm internal faces / ledges in Fusion
    RS = round(cnc_r(1.6) + 0.05, 1)
    inside = Polygon(case.exterior).buffer(CLR, quad_segs=32)
    lip = inside.buffer(-EC_SEAT_LIP, quad_segs=32)
    op = lambda g, d, **k: g.buffer(-d, quad_segs=16, **k).buffer(d, quad_segs=16, **k)
    sq = dict(join_style=2, mitre_limit=10)
    mbox = box(*TOP_MCU_OPEN)
    A = fill.intersection(lip).difference(mbox).buffer(0)                  # solid at the seat level the seats may cut
    void = unary_union([big.difference(fill), mbox])                      # open there already
    room = unary_union([A, void])                                          # where a seat may go (not the lip, the skirt)
    ears = pc.difference(W).intersection(lip)
    no_go = big.difference(room)                                           # the lip, the skirt
    P = unary_union([ears.buffer(RS, quad_segs=16), void]).intersection(room)
    for it in range(3):
        S = A.difference(P); T = S.difference(op(S, THIN / 2 + 0.01))                         # fill bits < THIN go; a wedge's tip
        T = [g.convex_hull.intersection(A) if g.convex_hull.area < 2 * g.area else g for g in getattr(T, 'geoms', [T]) if g.area > 1e-6]
        P = unary_union([P] + T).buffer(0)                                                     # is cut square (its hull): rounded, it ran tangent into the wall
        lost = P.difference(op(P, RS))                                                          # at the lip: rounded (the corners a tool
        P = P.difference(unary_union([g for g in getattr(lost, 'geoms', [lost]) if g.distance(no_go) < RS + 0.1] + [Polygon()])).buffer(0)   # misses there)
        P = relieve(P, RS, forbid=no_go.buffer(-1e-3)).intersection(room).buffer(0)
    assert P.buffer(1e-3).contains(ears), ('seat rounding into the ear clearance', round(ears.difference(P).area, 4))
    core = op(P.intersection(A), 0.02, **sq); core = unary_union([g for g in getattr(core, 'geoms', [core]) if g.area > 0.05])   # (no numerical slivers along the walls)
    seat = core
    assert A.difference(seat).intersection(pc.buffer(-1e-3)).area < 1e-3, 'PCB not cleared'
    out = dict(TOP_FILL=fill, SEAT_CORE=core, SEAT_A=A, INT_FILL=solid(unary_union([pc, H.buffer(CLR)]), None))
    # bottom case: walls down to the PCB bottom; 0.2 into the cavity (fitted on the cavity's line it left 0.01 skins, 2026-12-05).
    # The MCU wall is cut too and stage2 builds it from the PCB bottom up (exact sketches, no seam with this outline)
    out['BOTTOM_LOWER'] = Polygon(case.exterior).buffer(1.0).difference(G['cavity'].buffer(-0.2))
    return out

def seat_split(spec, F):
    """the seats' edges into TOP_FILL's sketch: its fitted outline + the edges between the seat (core) and the rest, each run
    straight on past the fill's outline where it meets it (a wall's or the skirt face's: the fill runs 1.0 into the skirt)
    -> the sketch's faces; Fusion joins every face but the holes (TOP_FILL_VOID) full height and cuts the seat faces 1.6 (spec['_pts'], by centroid)"""
    from shapely.ops import polygonize
    core, A, fill_curves = F['SEAT_CORE'], F['SEAT_A'], spec['TOP_FILL']
    rings, cur = [], []
    for c in fill_curves:                                       # the fitted rings back as polygons (curves run ring by ring)
        pts = sample(c)
        if cur and np.hypot(*np.subtract(cur[-1], pts[0])) > 1e-6: rings.append(cur); cur = []
        cur = cur + list(pts)
    rings.append(cur)
    fit_fill = Polygon()
    for r in rings: fit_fill = fit_fill.symmetric_difference(Polygon(r).buffer(0))     # even-odd: the rings with their holes
    assert abs(fit_fill.area / F['TOP_FILL'].area - 1) < 0.002, (fit_fill.area, F['TOP_FILL'].area)
    wall_b = unary_union([F['TOP_FILL'].boundary, box(*TOP_MCU_OPEN).boundary])
    seat_curves = []
    for g in getattr(core, 'geoms', [core]):
        for r in [g.exterior] + list(g.interiors):
            for c in curves_of(Polygon(r).simplify(0.005), short=0.3):
                d = sorted(wall_b.distance(Point(q)) for q in sample(c))
                if d[len(d) // 2] > 0.04: seat_curves.append(c)   # not on a wall (fitted ones run up to 0.03 off it)
    key = lambda q: (round(q[0], 5), round(q[1], 5))
    ends = {}
    for c in seat_curves:
        S = sample(c)
        for e in (S[0], S[-1]): ends[key(e)] = ends.get(key(e), 0) + 1
    # a free end (on a wall) runs on past the wall's line in the sketch (fill outline / skirt face) by 0.3: the curve itself is
    # extended (a line on, an arc round its circle) -- a separate run-on line left a face as wide as the end's miss (0.004 mm)
    walls = fit_fill.boundary
    def first_cross(path):                      # arc length along path (from its first point) to its first crossing of a wall
        L = LineString(path); h = L.intersection(walls)
        ds = sorted(L.project(Point(q)) for g in getattr(h, 'geoms', [h]) if not g.is_empty for q in [g.coords[0]])
        return ds[0] if ds else None
    ext, angs = [], []
    for k, c in enumerate(seat_curves):
        for end in (0, 1):
            S = sample(c)
            E, Q = (S[0], S[1]) if end == 0 else (S[-1], S[-2])
            if ends[key(E)] != 1: continue
            E, Q = np.array(E), np.array(Q); t = (E - Q) / np.linalg.norm(E - Q)
            wb = F['TOP_FILL'].boundary; wb = min(getattr(wb, 'geoms', [wb]), key=lambda g: g.distance(Point(E)))
            s0 = wb.project(Point(E)); w = np.array(wb.interpolate(s0 + 0.05).coords[0]) - np.array(wb.interpolate(s0).coords[0])
            angs.append(math.degrees(math.acos(min(1.0, abs(np.dot(w / np.linalg.norm(w), t))))))
            if angs[-1] < 20: print('  shallow run-on at (%.2f, %.2f) %.0f deg' % (E[0], E[1], angs[-1]))
            if c[0] == 'line':
                d = first_cross([E - 0.1 * t, E + 3.0 * t]); L = (d - 0.1 if d is not None else 0.0) + 0.3
                P2 = tuple(E + max(L, 0.3) * t)
                c = ('line', P2, c[2]) if end == 0 else ('line', c[1], P2)
            else:
                ux, uy, r = _circ(c[1], c[2], c[3]); U = np.array([ux, uy])
                a_e = math.atan2(E[1] - uy, E[0] - ux); sgn = 1 if (E - U)[0] * t[1] - (E - U)[1] * t[0] > 0 else -1      # direction round the circle at E
                path = [U + r * np.array([math.cos(a_e + sgn * (j - 2) * 0.05 / r), math.sin(a_e + sgn * (j - 2) * 0.05 / r)]) for j in range(int(min(3.0, r * math.pi / 2) / 0.05) + 3)]
                d = first_cross(path)
                if d is None:                           # curls away (at the MCU box, cut exactly later): a straight run-on
                    d = first_cross([E - 0.1 * t, E + 3.0 * t]); assert d is not None, 'seat end at (%.2f, %.2f) reaches no wall' % tuple(E)
                    ext.append(('line', tuple(E), tuple(E + (d - 0.1 + 0.3) * t))); continue
                da = sgn * (d - 0.1 + 0.3) / r
                a1, a3 = (math.atan2(c[3][1] - uy, c[3][0] - ux), a_e + da) if end == 1 else (a_e + da, math.atan2(c[3][1] - uy, c[3][0] - ux))
                if end == 0: a3 = math.atan2(c[3][1] - uy, c[3][0] - ux)
                st = c[1] if end == 1 else tuple(U + r * np.array([math.cos(a_e + da), math.sin(a_e + da)]))
                en = c[3] if end == 0 else tuple(U + r * np.array([math.cos(a_e + da), math.sin(a_e + da)]))
                ang = lambda q: math.atan2(q[1] - uy, q[0] - ux)
                sw = (ang(en) - ang(st)) % (2 * math.pi)                    # the sweep st -> en through the old mid (same side)
                if (ang(c[2]) - ang(st)) % (2 * math.pi) > sw: sw -= 2 * math.pi
                am = ang(st) + sw / 2
                c = ('arc', st, (ux + r * math.cos(am), uy + r * math.sin(am)), en)
            seat_curves[k] = c
    seat_curves += ext
    lines = [LineString(sample(c)) for c in fill_curves + seat_curves]
    bad = [c for c, l in zip(fill_curves + seat_curves, lines) if not l.is_valid or not np.all(np.isfinite(np.array(l.coords)))]
    assert not bad, ('bad curves', bad[:3])
    import shapely
    allf = [f for f in polygonize(unary_union(shapely.set_precision(shapely.GeometryCollection(lines), 1e-6))) if f.area > 1e-6]   # (arc ends meet to ~1e-12: snapped)
    faces = [f for f in allf if fit_fill.contains(f.representative_point())]
    voids = [f for f in allf if not fit_fill.contains(f.representative_point()) and f.area > 0.01]
    seat = [f for f in faces if f.intersection(core).area > 0.5 * f.area]
    tiny = [f for f in allf if f.area < 0.01]
    print('  tiny faces', [(round(f.centroid.x, 2), round(f.centroid.y, 2), round(f.area, 5)) for f in tiny])
    print('seat split: %d edges, %d ends run on (angle to the wall min %.0f deg), %d fill faces, %d seat faces, seat - core %.3f / core - seat %.3f mm2'
          % (len(seat_curves), len(angs), min(angs) if angs else 0, len(faces), len(seat), unary_union(seat).difference(core).area, core.difference(unary_union(seat)).area))
    assert core.difference(unary_union(seat)).area < 1.0
    assert abs(sum(f.area for f in faces) / fit_fill.area - 1) < 1e-3, ('fill faces do not tile the fill', sum(f.area for f in faces), fit_fill.area, [round(f.area, 1) for f in faces], [round(f.area, 1) for f in voids])
    spec['TOP_FILL'] = fill_curves + seat_curves
    spec['_pts'] = {'TOP_FILL_VOID': [(f.centroid.x, f.centroid.y, f.area) for f in voids], 'TOP_SEAT': [(f.centroid.x, f.centroid.y, f.area) for f in seat]}
    spec.pop('TOP_SEAT', None)

def report(G):
    case, cavity, inner, guard = G['case'], G['cavity'], G['inner'], G['guard']
    top = case.buffer(CLR + WALL)                          # top wall outer (before the WALL_OUT_R sharpening)
    ring = Polygon(case.exterior).difference(inner)
    for i, (s, b) in enumerate(zip(SCREWS, G['bosses'])):
        ov = b.intersection(inner).difference(guard.buffer(0.01))     # under the ring hole: fine below the ring (the hole only cuts the ring)
        hung = 'ring' if ov.area < 1e-3 else 'guard' if guard.buffer(0.01).contains(b) else 'ring, %.2f under the hole' % max(inner.boundary.distance(Point(q)) for q in ov.exterior.coords)
        print('E%d boss: under %-24s in cavity/ear pocket %s  to gasket slot %.2f  keycaps %.2f  magnet %.2f off, wall %.2f  plate web %.2f'
              % (i + 1, hung, unary_union([cavity] + G['ear_pockets']).buffer(1e-6).contains(b.buffer(CLR)), min(b.distance(p) for p in G['pockets']),
                 Point(s).distance(unary_union(G['caps'])), math.dist(s, G['mags'][i]), case.exterior.distance(Point(G['mags'][i])) - MAG_D / 2,
                 G['plate'].exterior.distance(Point(s)) - PLATE_HOLE_R if G['plate'].buffer(PLATE_HOLE_R + 0.01).contains(Point(s)) else -1))
    print('ears inside the top skirt (case outline, clearance CLR to its inner face):', [round(case.exterior.distance(l) if case.contains(l) else -l.difference(case).area, 2) for l in G['lobes']])
    print('feet to screw magnets', [round(min(Point(f).distance(Point(m)) - FOOT_D / 2 - MAG_D / 2 for m in G['mags']), 2) for f in G['feet']])
    print('ear pockets vs gasket slots', [round(min(e.distance(p) for p in G['pockets']), 2) for e in G['ear_pockets']])
    print('case %.1f x %.1f (MX %.1f x %.1f)' % (case.bounds[2] - case.bounds[0], case.bounds[3] - case.bounds[1],
          G['M']['case'].bounds[2] - G['M']['case'].bounds[0], G['M']['case'].bounds[3] - G['M']['case'].bounds[1]))

def write(G, side='left', ncuts=28, extra=None):
    """<side>_ec_spec.json, <side>_ec_geo.pkl, the plate (DXF / 3MF), <side>_ec_geo.png.  extra(spec, G): the right's trackball keys"""
    report(G)
    case = G['case']
    spec = {}
    spec['PLATE_SURFACE'] = check('PLATE_SURFACE', G['plate'], curves_of(G['plate'].simplify(0.01), short=0.0), 0.08)
    spec['PLATE_HOLE'] = [('circle', s, PLATE_HOLE_R) for s in SCREWS if any(Polygon(h).contains(Point(s)) for h in G['plate'].interiors) and not G['scan_win'].contains(Point(s))]   # holes inside the plate (PLATE_SURFACE is its outer ring only; E6's is in the scan window)
    spec['PLATE_WINDOW'] = check('PLATE_WINDOW', G['scan_win'], curves_of(G['scan_win'].simplify(0.005), short=0.3))
    spec['CASE_OUTER'] = check('CASE_OUTER', case, tangent_joins(curves_of(case)))
    to = top_outer(case); spec['TOP_WALL_OUTER'] = check('TOP_WALL_OUTER', to, tangent_joins(curves_of(to)))
    spec['TOP_RING_INNER'] = sum([check('TOP_RING_INNER', g, curves_of(g.simplify(0.005), short=0.6)) for g in getattr(G['inner'], 'geoms', [G['inner']])], [])   # (right: keys + trackball, two loops)
    spec['CAVITY'] = check('CAVITY', G['cavity'], curves_of(G['cavity'].simplify(0.005), short=0.3))   # 0.6 fit one arc the wrong way round (2.1 off)
    spec['EAR_POCKET'] = sum([fit('EAR_POCKET', p) for p in G['ear_pockets']], [])
    spec['TOP_GASKET_SLOT'] = sum([fit('TOP_GASKET_SLOT', p) for p in G['pockets']], [])
    spec['TOP_BOSS'] = [('circle', s, BOSS_R) for s in SCREWS[:EARS]]          # up to the ring underside (E3 / E4 are partly under the ring hole)
    spec['TOP_BOSS_GUARD'] = [('circle', s, BOSS_R) for s in SCREWS[EARS:]]   # up into the guard
    spec['TOP_TAP'] = [('circle', s, TAP_R) for s in SCREWS]
    spec['SCREW_MAG'] = [('circle', m, MAG_D / 2) for m in G['mags']]
    spec['SCREW_PED'] = [('circle', m, MAG_D / 2 + MAG_WALL) for m in G['mags'][EARS:]]      # inner screws: island pedestal from the floor up to the screw heads (the ears' are solid already)
    spec['TAB_RELIEF'] = sum([fit('TAB_RELIEF', p) for p in G['tab_relief']], [])
    spec['MCU_COVER'] = fit('MCU_COVER', G['cover'])
    spec['MCU_MAG'] = [('circle', G['mcu_mag'], MAG_D / 2)]
    spec['MCU_DISC'] = [('circle', G['mcu_mag'], DISC_D / 2)]
    spec['MCU_MAG_BOSS'] = fit('MCU_MAG_BOSS', G['mag_boss'])
    spec['MCU_MAG_CUT'] = fit('MCU_MAG_CUT', G['mag_cut'])
    spec['BAT_POCKET'] = fit('BAT_POCKET', G['bat'])
    sx, sy = to_mx(SCAN_KI); spec['EC_SCAN_MODULE'] = fit('EC_SCAN_MODULE', box(sx - SCAN_WH[0] / 2, sy - SCAN_WH[1] / 2, sx + SCAN_WH[0] / 2, sy + SCAN_WH[1] / 2))   # stand-in (ec_ref)
    spec['FEET'] = [('circle', f, FOOT_D / 2) for f in G['feet']]
    for k, (poly, z0) in G['slots'].items():
        spec[k] = check(k, poly, curves_of(poly.simplify(0.005), short=0.3))
    spec['TOP_GUARD'] = sum([fit('TOP_GUARD', g) for g in getattr(G['guard'], 'geoms', [G['guard']])], [])
    spec['MCU_RING'] = fit('MCU_RING', G['mcu'])
    spec['TOP_MCU_OPEN'] = fit('TOP_MCU_OPEN', G['mcu_open'])
    spec['TILT_AXIS'] = [('line', (30, TILT_Y), (220, TILT_Y))]
    pcbtop = '-( plate_t + pcb_gap )'                   # same as make_left (the Fusion parameters carry the EC heights)
    spec['_slot_z'] = {'USB_RECESS': pcbtop + ' + xiao_t + usb_h_c / 2 - usb_h / 2', 'USB_RCPT': pcbtop + ' + xiao_t + usb_h_c / 2 - usb_rcpt_h / 2',
                       'SW_SCOOP': pcbtop + ' + %.2f mm' % (SW_ZC - PCB_TOP - SW_SCOOP[1] / 2), 'SW_OPEN': pcbtop + ' + %.2f mm' % (SW_ZC - PCB_TOP - SW_OPEN[1] / 2)}
    spec['_ec_shift'] = EC_SHIFT
    spec['EC_PCB'] = check('EC_PCB', G['pcb'], curves_of(G['pcb'].simplify(0.01), short=0.6))      # for the stand-in PCB in Fusion (no STEP while kicad-cli is blocked)
    spec['EC_KEYCAPS'] = sum([fit('EC_KEYCAPS', c) for c in G['caps']], [])
    spec['_rings'] = {'case': list(case.exterior.coords), 'cav': list(G['cavity'].exterior.coords)}
    json.dump(spec, open('%s_ec_spec.json' % side, 'w'))
    pickle.dump({k: v for k, v in G.items() if k not in ('M', 'L') and not callable(v) and type(v).__name__ != 'module'}, open('%s_ec_geo.pkl' % side, 'wb'))
    # plate for ordering (DXF, Fusion XY of the MX left frame, mm) and a test print (3MF, 1.2): outline + screw holes + Topre cutouts
    import mcu_cover_dxf, plate_3mf
    cuts = ec_plate_cuts(); P = G['plate']
    assert len(cuts) == ncuts and all(P.buffer(-1.5).contains(c) for c in cuts), 'cutout too near the plate edge'
    assert min(Point(s).distance(c) for s in SCREWS for c in cuts) - PLATE_HOLE_R >= 1.5, 'cutout too near a screw hole'
    W = G['scan_win']
    assert Polygon(P.exterior).buffer(-1.5).contains(W) and min(W.distance(c) for c in cuts) >= 1.5, 'scan window'
    plate = Polygon(P.exterior, [h for h in P.interiors if Polygon(h).area > 1]).difference(unary_union(cuts + [W]))   # drops union specks
    assert plate.geom_type == 'Polygon' and len(plate.interiors) == len(spec['PLATE_HOLE']) + ncuts + 1
    cut_lines = [('line', c.exterior.coords[i], c.exterior.coords[i + 1]) for c in cuts for i in range(8)]
    # integrated-plate test variant (fusion/ec_integrated.py, 2026-12-04, for an A/B print against the floating plate): a 1.2 sheet
    # filling the top ring's hole (not over the MCU: antenna), the Topre cutouts and the scan window through it
    sheet = G['inner'].difference(G['mcu_open'].buffer(CLR).difference(Polygon(P.exterior))).difference(unary_union(cuts + [W]))   # the MCU opening only beyond the plate
    sheet = max(getattr(sheet, 'geoms', [sheet]), key=lambda g: g.area)
    assert sheet.area > 0.9 * plate.area, (sheet.area, plate.area)
    spec['INT_SHEET'] = sum([check('INT_SHEET', Polygon(r), curves_of(Polygon(r).simplify(0.005), short=0.3)) for r in [sheet.exterior] + list(sheet.interiors)], [])
    spec['EC_PLATE_CUTS'] = [('line', c.exterior.coords[i], c.exterior.coords[i + 1]) for c in cuts for i in range(8)]   # ec_ref's housings (same octagons)
    fill = [p.buffer(0.05, join_style=2).difference(G['inner']) for p in G['pockets']]   # the gasket slots under the ring (no gasket); +0.05 into the ring, or a 0.005 slit is left at the slot wall
    fill = [g for f in fill for g in getattr(f, 'geoms', [f]) if g.area > 0.5]
    spec['INT_SLOT_FILL'] = sum([check('INT_SLOT_FILL', g, curves_of(g.simplify(0.005), short=0.3)) for g in fill], [])
    F = ec_fill(G); spec['_areas'] = {}            # flat underside (ec_fill); Fusion picks the profiles by area (a ring + its hole otherwise)
    for k, n in (('TOP_FILL', 'TOP_FILL'), ('INT_FILL', 'INT_FILL'), ('BOTTOM_LOWER', 'BOTTOM_LOWER')):
        gs = [g for g in getattr(F[k], 'geoms', [F[k]]) if g.area > 0.5]
        spec[n] = sum([check(n, Polygon(r), curves_of(Polygon(r).simplify(0.005), short=0.3)) for g in gs for r in [g.exterior] + list(g.interiors)], [])
        spec['_areas'][n] = [g.area for g in gs]
    seat_split(spec, F)
    if extra: extra(spec, G)
    json.dump(spec, open('%s_ec_spec.json' % side, 'w'))
    open('../production/plate/ec_%s_plate.dxf' % side, 'w', encoding='utf-8', newline='\n').write(mcu_cover_dxf.dxf(spec['PLATE_SURFACE'] + spec['PLATE_HOLE'] + spec['PLATE_WINDOW'] + cut_lines))
    vol, lo, hi = plate_3mf.write_3mf(plate_3mf.extrude(plate, PLATE_T), '../production/plate/sage60_%s_ec_plate.3mf' % side)
    assert abs(vol / (plate.area * PLATE_T) - 1) < 0.001
    print('EC plate %.1f x %.1f mm, %d cutouts, %d screw holes, scan window to plate edge %.2f / to cutouts %.2f' % (hi[0] - lo[0], hi[1] - lo[1], len(cuts), len(spec['PLATE_HOLE']),
          P.exterior.distance(W), min(W.distance(c) for c in cuts)))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(18, 14))
    def pl(g, c, lw=1, **k):
        for gg in getattr(g, 'geoms', [g]):
            x, y = gg.exterior.xy; ax.plot(x, y, c, lw=lw, **k)
    pl(to, 'purple', 1.5); pl(G['M']['case'].buffer(CLR + WALL), 'violet', 1, ls=':'); pl(case, 'k', 2); pl(G['plate'], 'g'); pl(G['pcb'], 'b')
    pl(G['inner'], 'r'); pl(G['cavity'], 'm'); [pl(g, 'orange', 2) for g in getattr(G['guard'], 'geoms', [G['guard']])]
    for p in G['pockets']: pl(p, 'brown')
    for p in G['ear_pockets']: pl(p, 'teal', 1.5)
    pl(G['scan_win'], 'g', 1.5); pl(G['usb'], 'orange'); pl(G['sw'], 'orange'); pl(G['cover'], 'saddlebrown')
    for c in G['caps']: pl(c, 'lightgray', 0.6)
    for i, s in enumerate(SCREWS):
        ax.add_patch(plt.Circle(G['mags'][i], MAG_D / 2, color='r', alpha=0.4)); ax.add_patch(plt.Circle(s, BOSS_R, fill=False, color='k')); ax.text(s[0] + 3, s[1] + 3, 'E%d' % (i + 1), color='r', fontsize=14, weight='bold')
    for f in G['feet']: ax.add_patch(plt.Circle(f, FOOT_D / 2, fill=False, color='gray', ls='--'))
    ax.set_aspect('equal'); ax.grid(True)
    ax.set_title('EC left (MX frame): black=case, purple=top wall outer (violet dotted=MX), green=plate, blue=EC PCB, red=top ring hole, magenta=cavity, teal=ear pockets, brown=gasket slots, orange=guard/USB/switch, red disc=screw+magnet')
    plt.savefig('%s_ec_geo.png' % side, dpi=60, bbox_inches='tight')

if __name__ == '__main__':
    write(build_ec())
