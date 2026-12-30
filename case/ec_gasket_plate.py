"""EC (Topre) plates for the MX-style gasket mount (user, 2026-12-30): the PCB is screwed to the plate from below (M2 x 8, tapped holes in
the plate), the plate's MX tabs sit between the gaskets of the MX case.  No ears on the PCB, no bosses in the top case.
  = the MX plate's outline + tabs, the Topre cutouts, the scan module's window, 11 x M2 x 0.4 tapped (in the model: the 1.6 tap drill)
-> production/plate/ec_{left,right}_gasket_plate.dxf  (mm, seen from above; layer TAP_M2x0.4_THRU: the tapped holes)
                                               .pdf  (the drawing with the thread callout: JLCCNC "Thread or Riveting File")
                                               .step (ec_plate_step.py left_gasket right_gasket, with KiCad's python: the 3D model to quote)
   ec_gasket_plate.png (the screws over PCB / housings)
NOT to be ordered before the EC PCBs have the same 11 holes: SCREWS is the one list both must follow.
Run: venv/Scripts/python.exe ec_gasket_plate.py"""
import os
from casegeo import *
import make_ec as E, mcu_cover_dxf

# MX left / right frame (Fusion coords).  True: tracks of the EC PCB run there now and have to go round the hole
SCREWS = {
    'left': [((75.30, -47.62), True), ((75.30, -85.72), True), ((93.37, -66.66), True), ((95.32, -39.99), True), ((100.67, -100.44), False),
             ((131.52, -38.12), True), ((131.52, -76.22), True), ((143.40, -104.99), False), ((152.47, -44.75), True), ((152.47, -82.85), True),
             ((163.37, -110.93), False)],
    'right': [((68.56, -109.33), False), ((74.16, -94.93), False), ((75.75, -64.11), False), ((95.14, -100.14), False), ((95.32, -40.94), True),
              ((112.47, -79.03), True), ((132.44, -39.05), True), ((132.44, -58.10), True), ((150.52, -78.12), True), ((170.54, -47.62), True),
              ((170.54, -85.72), True)]}
TAP_DRILL = 1.6                 # M2 x 0.4; JLCCNC's thread table has the same (metric-threaded-hole-details.png)
SHAFT_CLR = 1.13                # screw axis (r 1.0) to a housing: all there is between staggered columns (housing size from the footprint, not measured)
WEB = 1.8                       # tapped hole to a cutout / the edge: 1.5 x the sheet
EC = {'left': (B + 'ec/main/ec.kicad_pcb', (3.61412, 24.1128), (177.01766, 102.03959), 28),
      'right': (B + 'ec/right/ec_right.kicad_pcb', (-3.61412, 24.1128), (C2 - 177.01766, 102.03959), 26)}
OUT = '../production/plate/ec_%s_gasket_plate.%s'

def keycaps(side):
    """the EC's keycap squares (MX frame)"""
    old = E.EC_PCB, E.EC_SHIFT; E.EC_PCB, E.EC_SHIFT = EC[side][:2]
    try: return E.ec_keycaps()
    finally: E.EC_PCB, E.EC_SHIFT = old

def scan_module(side):
    """plan of the scan module (MX frame)"""
    _, (dx, dy), (x, y), _ = EC[side]; w, h = E.SCAN_WH
    return box(x + dx - w / 2, dy - y - h / 2, x + dx + w / 2, dy - y + h / 2)

def check_top(side, hole, guard):
    """the EC goes into the MX's top case (one top for both since the MX lost its inner keys, 2026-12-30): its keycaps and the scan
    module's pin rows (7.62 / 2.54 grid, tips at about +1.0 = the guard's underside) clear of the guard"""
    caps = keycaps(side); solid = guard.union(hole.buffer(5.0).difference(hole)); m = scan_module(side).centroid
    pins = [Point(m.x + sx * 6.35, m.y - 8.89 + 2.54 * i).buffer(0.5) for sx in (-1, 1) for i in range(8)]
    gap, pin = min(solid.distance(c) for c in caps), min(guard.distance(p) for p in pins)
    print('EC in the top case, %s: %d keys, keycap to the top case %.2f, scan module pins to the guard %.2f' % (side, len(caps), gap, pin))
    assert gap > 0.6 and pin > 0.5

def build(side):
    E.EC_PCB, E.EC_SHIFT, scan, n = EC[side]
    outer = plate_outline(side)[0]
    cuts, H = E.ec_plate_cuts(), []
    for c in cuts:                                         # housings 18.6 x 18.2, R3.2 (ec_mock.housings)
        r = np.array(c.exterior.coords); d = r[2] - r[1]
        h = box(-9.3, -9.1, 9.3, 9.1).buffer(-3.2).buffer(3.2, quad_segs=16)
        H.append(affinity.translate(affinity.rotate(h, np.degrees(np.arctan2(d[1], d[0])), origin=(0, 0)), *c.centroid.coords[0]))
    sx, sy = E.to_mx(scan); w, h = E.SCAN_WH
    win = box(sx - w / 2, sy - h / 2, sx + w / 2, sy + h / 2).buffer(E.SCAN_CLR, join_style=2).buffer(-1.0).buffer(1.0, quad_segs=16)
    S = [Point(p) for p, _ in SCREWS[side]]
    pcb = Polygon(affinity.translate(outline(E.EC_PCB)[0], *E.EC_SHIFT).exterior)
    # checks
    assert len(cuts) == n and len(S) == 11
    C, Hu = unary_union(cuts + [win]), unary_union(H)
    webs = [min(c.distance(d) for d in cuts[:i] + [win]) for i, c in enumerate(cuts)]
    num = dict(edge=min(outer.exterior.distance(c) for c in cuts + [win]), web=min(webs), housing=min(Hu.distance(s) for s in S),
               hole_cut=min(C.distance(s) for s in S) - TAP_DRILL / 2, hole_edge=min(outer.exterior.distance(s) for s in S) - TAP_DRILL / 2,
               pcb_edge=min(pcb.exterior.distance(s) for s in S), pitch=min(a.distance(b) for i, a in enumerate(S) for b in S[:i]),
               key=max(min(c.centroid.distance(s) for s in S) for c in cuts))
    print(side, {k: round(v, 2) for k, v in num.items()})
    assert all(outer.contains(g) for g in cuts + [win] + S) and num['edge'] >= 1.5 and num['web'] >= 1.5
    assert num['housing'] >= SHAFT_CLR - 1e-3 and num['hole_cut'] >= WEB and num['hole_edge'] >= WEB and num['pcb_edge'] >= 2.3 and num['key'] < 16
    plate = outer.difference(unary_union(cuts + [win] + [s.buffer(TAP_DRILL / 2, quad_segs=16) for s in S]))
    assert plate.geom_type == 'Polygon' and len(plate.interiors) == n + 1 + len(S), 'the plate falls apart'
    return dict(side=side, outer=outer, cuts=cuts, H=H, win=win, S=S, pcb=pcb, plate=plate)

def write_dxf(G):
    side = G['side']
    lines = lambda p: [('line', a, b) for a, b in zip(p.exterior.coords, p.exterior.coords[1:])]
    cv = check('outline ' + side, G['outer'], curves_of(G['outer'].simplify(0.01), short=0.0), 0.05)
    cv += check('window ' + side, G['win'], curves_of(G['win'].simplify(0.005), short=0.3)) + sum([lines(c) for c in G['cuts']], [])
    text = mcu_cover_dxf.dxf(cv, [('circle', (s.x, s.y), TAP_DRILL / 2) for s in G['S']])
    open(OUT % (side, 'dxf'), 'w', encoding='utf-8', newline='\n').write(text.replace('RECESS_UNDERSIDE_0.6', 'TAP_M2x0.4_THRU'))

def write_pdf(G):
    """A4 landscape, 1:1"""
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    matplotlib.rcParams['pdf.fonttype'] = 42; matplotlib.rcParams['font.family'] = 'Arial'
    side, mm = G['side'], 1 / 25.4
    x0, y0, x1, y1 = G['outer'].bounds
    fig = plt.figure(figsize=(297 * mm, 210 * mm)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 297); ax.set_ylim(0, 210); ax.axis('off')
    ox, oy = 24 - x0, 40 - y0                            # datum (left / front extreme of the plate) at (24, 40) on the sheet
    assert x1 + ox < 192 and y1 + oy < 196, 'plate does not fit the sheet at 1:1'
    ax.add_patch(plt.Rectangle((7, 7), 283, 196, fill=False, lw=.8))
    for r in [G['outer'].exterior] + [c.exterior for c in G['cuts']] + [G['win'].exterior]:
        q = np.array(r.coords) + (ox, oy); ax.plot(q[:, 0], q[:, 1], 'k', lw=.7)
    rows = []
    for i, s in enumerate(G['S'], 1):
        x, y = s.x + ox, s.y + oy
        ax.add_patch(plt.Circle((x, y), .8, fill=False, ec='r', lw=.7)); ax.add_patch(plt.Circle((x, y), 1.0, fill=False, ec='r', lw=.35, ls=(0, (3, 2))))
        ax.plot([x - 2, x + 2], [y, y], 'r', lw=.25); ax.plot([x, x], [y - 2, y + 2], 'r', lw=.25)
        ax.text(x + 1.3, y + 1.2, 'T%d' % i, color='r', fontsize=6.5, weight='bold'); rows.append(('T%d' % i, '%.2f' % (s.x - x0), '%.2f' % (s.y - y0)))
    dim = dict(arrowstyle='<->', lw=.5, shrinkA=0, shrinkB=0)
    ax.annotate('', (24, 31), (24 + x1 - x0, 31), arrowprops=dim); ax.text(24 + (x1 - x0) / 2, 32, '%.2f' % (x1 - x0), ha='center', fontsize=8)
    ax.annotate('', (15, 40), (15, 40 + y1 - y0), arrowprops=dim); ax.text(14, 40 + (y1 - y0) / 2, '%.2f' % (y1 - y0), va='center', ha='right', rotation=90, fontsize=8)
    for x in (24, 24 + x1 - x0): ax.plot([x, x], [29.5, 39], 'k', lw=.25)
    for y in (40, 40 + y1 - y0): ax.plot([13.5, 23], [y, y], 'k', lw=.25)
    ax.plot([24], [40], 'b+', ms=9, mew=.8); ax.text(25.5, 41.5, 'datum (0, 0)', color='b', fontsize=6.5)
    ax.text(200, 193, '11 x M2 x 0.4 - 6H  TAPPED THRU', color='r', fontsize=10.5, weight='bold')
    ax.text(200, 187.5, 'holes T1 - T11 only (red). Tap drill dia. 1.6,\nas modelled in the STEP file.', fontsize=7.5, va='top')
    ax.text(200, 174, 'Hole centres from the datum (mm)', fontsize=7.5, weight='bold')
    for k, r in enumerate([('hole', 'X', 'Y', 'thread')] + [r + ('M2 x 0.4 THRU',) for r in rows]):
        for x, v in zip((200, 214, 230, 246), r): ax.text(x, 168 - 5.2 * k, v, fontsize=7.5, weight='bold' if not k else 'normal')
    ax.text(200, 98, 'NOTES', fontsize=8.5, weight='bold')
    ax.text(200, 94, '1. Flat laser-cut sheet, no bends.\n2. Material: stainless steel SUS304, t = 1.2 mm.\n3. All other openings are plain cutouts, no thread.\n'
            '4. Threads must accept an M2 x 0.4 screw by hand\n    through the full thickness.\n5. Deburr both sides; keep threads free of burrs.\n6. If M2 tapping is not possible in 1.2 mm SUS304,\n'
            '    contact the customer before production.\n7. Outline and cutouts: see the STEP file.', fontsize=7.5, va='top', linespacing=1.45)
    ax.add_patch(plt.Rectangle((196, 7), 94, 36, fill=False, lw=.8))
    ax.text(199, 37, 'sage60 EC %s plate (gasket mount)' % side, fontsize=9, weight='bold')
    ax.text(199, 32, 'File: ec_%s_gasket_plate\nUnits: mm    Scale 1:1 (A4)    Qty: per order\nView: from above (key side)\nDate: 2026-12-30' % side, fontsize=7.5, va='top', linespacing=1.5)
    fig.savefig(OUT % (side, 'pdf')); fig.savefig(os.path.join(os.environ.get('TEMP', '.'), 'ec_%s_gasket_plate_pdf.png' % side), dpi=110); plt.close(fig)

def picture(Gs):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib.path import Path; from matplotlib.patches import PathPatch
    def fill(ax, p, **k): ax.add_patch(PathPatch(Path.make_compound_path(*[Path(np.array(r.coords)) for r in [p.exterior, *p.interiors]]), **k))
    matplotlib.rcParams['font.family'] = 'Meiryo'
    fig, axs = plt.subplots(1, 2, figsize=(22, 9.6))
    for ax, G in zip(axs, Gs):
        fill(ax, G['pcb'], fc='#cfe3d2', ec='#3b7d4f', lw=1.2); fill(ax, G['plate'], fc='#9fb4c8', ec='k', lw=.8, alpha=.75)
        for h in G['H']: fill(ax, h, fc='none', ec='#666', lw=.7, ls='--')
        for i, (p, mv) in enumerate(SCREWS[G['side']], 1):
            ax.add_patch(plt.Circle(p, 2.0, fc='tab:orange' if mv else 'tab:green', ec='k', lw=.8, zorder=5)); ax.text(p[0] + 2.4, p[1] + 1.6, 'T%d' % i, fontsize=12, weight='bold', color='#b00000', zorder=6)
        c = G['win'].centroid; ax.text(c.x, c.y, '読み取り\nモジュール\nの窓', ha='center', va='center', fontsize=10)
        ax.set_title({'left': '左', 'right': '右'}[G['side']] + '：M2 11本（緑=基板の配線そのまま、橙=配線の移動が要る）', fontsize=14)
        ax.set_aspect('equal'); ax.autoscale_view(); ax.axis('off')
    fig.text(.5, .02, '青灰=プレート（MXと同じ外形・タブ）　緑の面=今のEC基板（はみ出している耳はなくす）　点線=東プレのハウジング', ha='center', fontsize=13)
    fig.savefig('ec_gasket_plate.png', dpi=70, bbox_inches='tight')

if __name__ == '__main__':
    Gs = [build(s) for s in ('left', 'right')]
    for G in Gs: write_dxf(G); write_pdf(G)
    picture(Gs)
