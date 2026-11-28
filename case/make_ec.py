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
import json, pickle, subprocess, tempfile
from casegeo import *
import make_left

EC_PCB = B + 'ec/main/ec.kicad_pcb'
EC_SHIFT = (3.61412, 24.1128)          # EC (Fusion coords) -> MX left frame
EC_PCB_GAP, EC_HEAD_CLR = 4.76, 2.0          # = Fusion pcb_gap / head_clr (stage0 EC_PARAMS / EC_EXTRA)
EC_GROW = 2.6                          # 2.0 left the corner ears (E3, E4) outside the skirt (its inside keeps the OUTER_R + CLR corners, 2026-11-26)
SCREWS_KI = [(84.6, 49.0678), (157.0, 45.85), (174.05, 157.4), (50.9, 130.6), (95.6, 130.6), (180.6, 117.1)]   # KiCad EC (case/oneshot/ec_ears.py)
EARS = 4                               # the first four stick out of the original PCB
BOSS_R, TAP_R, PLATE_HOLE_R = 2.5, 0.8, 3.0    # top case boss, M2 tap drill 1.6, plate clearance round the boss
THUMB_TAB_SHIFT = 1.5

def to_mx(p): return (p[0] + EC_SHIFT[0], -p[1] + EC_SHIFT[1])
SCREWS = [to_mx(p) for p in SCREWS_KI]

def ec_keycaps():
    import re
    s = open(EC_PCB).read(); out = []
    for m in re.finditer(r'\n\t\(footprint "[^"]*ecs_pad[^"]*"\n\t\t\(layer "[^"]+"\)(.*?)\n\t\)', s, re.S):
        a = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)', m.group(1))
        x, y = to_mx((float(a.group(1)), float(a.group(2)))); rot = float(a.group(3) or 0)
        out.append(affinity.rotate(box(x - KEYCAP / 2, y - KEYCAP / 2, x + KEYCAP / 2, y + KEYCAP / 2), rot, origin=(x, y)))
    return out

def build_ec():
    M = make_left.build_left()
    pcb = affinity.translate(outline(EC_PCB)[0], *EC_SHIFT)
    # outline: the MX case grown, its corners back to the MX radii (growing made each convex one OUTER_R + EC_GROW; user 2026-11-28)
    grown = M['case'].buffer(EC_GROW, quad_segs=32); r0 = OUTER_R + EC_GROW
    corners = grown.buffer(-r0, quad_segs=32).buffer(r0, join_style=2, mitre_limit=20).difference(grown)
    corners = [g for g in getattr(corners, 'geoms', [corners]) if g.area > 0.05]   # the corners only (not the specks along the polygonised back arc)
    case = round_poly(unary_union([grown] + corners), OUTER_R, CONCAVE_R)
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
    # cavity: the PCB without the ears + 0.3 (the ears get EAR_POCKET only: the cavity's CNC reliefs ran out through the wall
    # at E3 / E4 and split it, 2026-11-26); the top ring keeps the MX inner wall (the ears hide under it)
    body_pcb = pcb.difference(unary_union(lobes).buffer(0.01))
    body_pcb = max(getattr(body_pcb, 'geoms', [body_pcb]), key=lambda g: g.area)
    cav = Polygon(body_pcb.buffer(0.3, quad_segs=16).exterior)
    inner = M['inner']
    cavity = relieve(unary_union([inner_outline(cav, opening, body_pcb), inner]), lambda p: cnc_r(cav_depth(p)))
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
    mcu_open, mcu = mcu_regions(case)
    mcu = Polygon(unary_union([mcu, box(180.0, MCU_RING[1] + CLR, MCU_RING[2], MCU_RING[1] + 8).intersection(case)]).exterior)   # square bottom end at the outline: the grown outline left a notch and thin tips there (2026-11-26)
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
    left = fins(Polygon(case.exterior).difference(unary_union([cavity] + ear_pockets)))
    print('ear pocket fins left', [(tuple(round(v, 1) for v in q.centroid.coords[0]), round(q.area, 3)) for q in left])
    miss = pcb.buffer(0.3 - 1e-3).difference(unary_union([cavity] + ear_pockets).buffer(1e-6))
    if miss.area >= 0.01:
        import pickle; pickle.dump(dict(miss=miss, cavity0=cavity0, cavity=cavity, solid=solid, ears=ear_pockets, pcb=pcb), open('/private/tmp/claude-501/-Users-daiki-Projects-sage60/a95f52b9-cff4-5ec1-89c2-bc054cad117d/scratchpad/miss.pkl', 'wb'))
    assert miss.area < 0.01, ('PCB (ears) not cleared above the pedestals', round(miss.area, 3), [tuple(round(v, 1) for v in g.centroid.coords[0]) + (round(g.area, 3),) for g in getattr(miss, 'geoms', [miss])])
    pockets = gasket_pockets(info)                        # top slots only (no gasket under the plate)
    import casegeo
    casegeo.SW_SCOOP = (12.4, SW_SCOOP[1], SW_SCOOP[2])   # EC: the grown outline makes the scoop deeper; 14 left 0.4 of MCU wall after its R1.5 (2026-11-26)
    casegeo.SW_OPEN, casegeo.SW_OPEN_Y = (10.4, SW_OPEN[1], SW_OPEN[2]), SW_OPEN_Y + 0.3   # stays inside the scoop (-60.76 .. -50.36; the switch body needs -60.5)
    slots = port_slots(case)
    fixed = fix_cuts({k: v[0] for k, v in slots.items()}, case.difference(cavity))
    slots = {k: (fixed[k], slots[k][1]) for k in slots}
    usb = unary_union([slots['USB_RECESS'][0], slots['USB_RCPT'][0]]); sw = unary_union([slots['SW_SCOOP'][0], slots['SW_OPEN'][0]])
    caps = ec_keycaps()
    feet = feet_spots(case, unary_union([Point(s).buffer(MAG_D / 2 + FOOT_D / 2 + 1.0) for s in SCREWS]))   # feet clear of the screw magnets
    cover = mcu_cover(case, mcu_open, MCU_MAG, usb, caps)
    mag_boss, mag_cut = mcu_magnet_boss(case, cavity, cover, usb, sw, MCU_MAG)
    bat = battery_pocket()
    guard = guard_fill(inner, guard_region(inner, caps, box(*GUARD_BOX)))
    bosses = [Point(s).buffer(BOSS_R, quad_segs=32) for s in SCREWS]
    mags = []
    for s in SCREWS:                                    # under the screw head; slid toward the PCB (max 1.0) until MAG_WALL to the outline
        f = np.array(M['pcb'].exterior.interpolate(M['pcb'].exterior.project(Point(s))).coords[0]); n = (f - np.array(s)) / (np.linalg.norm(f - np.array(s)) or 1)
        for t in np.arange(0, 1.01, 0.05):
            m = tuple(np.array(s) + n * t)
            if case.exterior.distance(Point(m)) - MAG_D / 2 >= MAG_WALL: break
        else: raise SystemExit('no room for the magnet under %s' % (s,))
        mags.append(m)
    return locals()

def report(G):
    case, cavity, inner, guard = G['case'], G['cavity'], G['inner'], G['guard']
    top = case.buffer(CLR + WALL)                          # top wall outer (before the WALL_OUT_R sharpening)
    ring = Polygon(case.exterior).difference(inner)
    for i, (s, b) in enumerate(zip(SCREWS, G['bosses'])):
        ov = b.intersection(inner).difference(guard.buffer(0.01))     # under the ring hole: fine below the ring (the hole only cuts the ring)
        hung = 'ring' if ov.area < 1e-3 else 'guard' if guard.buffer(0.01).contains(b) else 'ring, %.2f under the hole' % max(inner.exterior.distance(Point(q)) for q in ov.exterior.coords)
        print('E%d boss: under %-24s in cavity/ear pocket %s  to gasket slot %.2f  keycaps %.2f  magnet %.2f off, wall %.2f  plate web %.2f'
              % (i + 1, hung, unary_union([cavity] + G['ear_pockets']).buffer(1e-6).contains(b.buffer(CLR)), min(b.distance(p) for p in G['pockets']),
                 Point(s).distance(unary_union(G['caps'])), math.dist(s, G['mags'][i]), case.exterior.distance(Point(G['mags'][i])) - MAG_D / 2,
                 G['plate'].exterior.distance(Point(s)) - PLATE_HOLE_R if G['plate'].buffer(PLATE_HOLE_R + 0.01).contains(Point(s)) else -1))
    print('ears inside the top skirt (case outline, clearance CLR to its inner face):', [round(case.exterior.distance(l) if case.contains(l) else -l.difference(case).area, 2) for l in G['lobes']])
    print('feet to screw magnets', [round(min(Point(f).distance(Point(m)) - FOOT_D / 2 - MAG_D / 2 for m in G['mags']), 2) for f in G['feet']])
    print('ear pockets vs gasket slots', [round(min(e.distance(p) for p in G['pockets']), 2) for e in G['ear_pockets']])
    print('case %.1f x %.1f (MX %.1f x %.1f)' % (case.bounds[2] - case.bounds[0], case.bounds[3] - case.bounds[1],
          G['M']['case'].bounds[2] - G['M']['case'].bounds[0], G['M']['case'].bounds[3] - G['M']['case'].bounds[1]))

if __name__ == '__main__':
    G = build_ec(); report(G)
    case = G['case']
    spec = {}
    spec['PLATE_SURFACE'] = check('PLATE_SURFACE', G['plate'], curves_of(G['plate'].simplify(0.01), short=0.0), 0.08)
    spec['PLATE_HOLE'] = [('circle', s, PLATE_HOLE_R) for s in SCREWS if any(Polygon(h).contains(Point(s)) for h in G['plate'].interiors)]   # holes inside the plate (PLATE_SURFACE is its outer ring only)
    spec['CASE_OUTER'] = check('CASE_OUTER', case, tangent_joins(curves_of(case)))
    to = top_outer(case); spec['TOP_WALL_OUTER'] = check('TOP_WALL_OUTER', to, tangent_joins(curves_of(to)))
    spec['TOP_RING_INNER'] = check('TOP_RING_INNER', G['inner'], curves_of(G['inner'].simplify(0.005), short=0.6))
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
    spec['MCU_MAG'] = [('circle', MCU_MAG, MAG_D / 2)]
    spec['MCU_DISC'] = [('circle', MCU_MAG, DISC_D / 2)]
    spec['MCU_MAG_BOSS'] = fit('MCU_MAG_BOSS', G['mag_boss'])
    spec['MCU_MAG_CUT'] = fit('MCU_MAG_CUT', G['mag_cut'])
    spec['BAT_POCKET'] = fit('BAT_POCKET', G['bat'])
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
    json.dump(spec, open('left_ec_spec.json', 'w'))
    pickle.dump({k: v for k, v in G.items() if k != 'M' and not callable(v) and type(v).__name__ != 'module'}, open('left_ec_geo.pkl', 'wb'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(18, 14))
    def pl(g, c, lw=1, **k):
        for gg in getattr(g, 'geoms', [g]):
            x, y = gg.exterior.xy; ax.plot(x, y, c, lw=lw, **k)
    pl(to, 'purple', 1.5); pl(G['M']['case'].buffer(CLR + WALL), 'violet', 1, ls=':'); pl(case, 'k', 2); pl(G['plate'], 'g'); pl(G['pcb'], 'b')
    pl(G['inner'], 'r'); pl(G['cavity'], 'm'); [pl(g, 'orange', 2) for g in getattr(G['guard'], 'geoms', [G['guard']])]
    for p in G['pockets']: pl(p, 'brown')
    for p in G['ear_pockets']: pl(p, 'teal', 1.5)
    pl(G['usb'], 'orange'); pl(G['sw'], 'orange'); pl(G['cover'], 'saddlebrown')
    for c in G['caps']: pl(c, 'lightgray', 0.6)
    for i, s in enumerate(SCREWS):
        ax.add_patch(plt.Circle(G['mags'][i], MAG_D / 2, color='r', alpha=0.4)); ax.add_patch(plt.Circle(s, BOSS_R, fill=False, color='k')); ax.text(s[0] + 3, s[1] + 3, 'E%d' % (i + 1), color='r', fontsize=14, weight='bold')
    for f in G['feet']: ax.add_patch(plt.Circle(f, FOOT_D / 2, fill=False, color='gray', ls='--'))
    ax.set_aspect('equal'); ax.grid(True)
    ax.set_title('EC left (MX frame): black=case, purple=top wall outer (violet dotted=MX), green=plate, blue=EC PCB, red=top ring hole, magenta=cavity, teal=ear pockets, brown=gasket slots, orange=guard/USB/switch, red disc=screw+magnet')
    plt.savefig('left_ec_geo.png', dpi=60, bbox_inches='tight')
