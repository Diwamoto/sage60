"""EC (Topre) right case with the trackball -> right_ec_spec.json, right_ec_geo.pkl/png, tb_placed_ec.stl, EC right plate.

= make_ec (the EC left's structure: PCB on M2 bosses, flat underside, ears in seats) on make_right's MX right base (trackball
hole / pocket / thumb access / lowered front), the MCU end mirrored from the EC left.  PCB: pcb/ec/right/ec_right.kicad_pcb
(= the EC left mirrored, the front right replaced by the MX right's trackball part; 26 keys: the two outer thumbs are gone,
the scan module sits where the MX has its two inner keys).  The trackball assembly hangs off the PCB (J1 / sensor board), so
it sits EC_DZ lower than on MX (the EC PCB top is 0.96 lower).  E5 (under the trackball) is dropped: 5 screws.
"""
import json, pickle, struct, sys
import numpy as np
import manifold3d as mf
from casegeo import *
import make_ec as E, make_right as R
from tb import TBX, TBY

EC_DZ = -(E.EC_PCB_GAP - PCB_GAP)                      # -0.70 (-0.96 until 2027-01-01): the trackball assembly follows the PCB
E.SIDE, E.EC_PCB, E.EC_SHIFT = -1, B + 'ec/right/ec_right.kicad_pcb', (-3.61412, 24.1128)
E.SCREWS_KI = [(C2 - x, y) for x, y in E.SCREWS_KI[:4] + E.SCREWS_KI[5:]]   # E1-E4, E6 mirrored (KiCad x' = 245.84 - x)
E.SCREWS = [E.to_mx(p) for p in E.SCREWS_KI]
E.SCAN_KI = (C2 - E.SCAN_KI[0], E.SCAN_KI[1])
E.TOP_MCU_OPEN = (C2 - TOP_MCU_OPEN[2], TOP_MCU_OPEN[1], C2 - TOP_MCU_OPEN[0], TOP_MCU_OPEN[3])
R.TB_ZREL0 -= EC_DZ; R.SHELF_REL = R.TB_ZREL0 - PLATE_T
sys.path.insert(0, 'trackball'); import tb_collar as C
R._COLLAR = C.outer_placed().translate((0, 0, EC_DZ))
pre = {}
def _round(p, r, rc=None):                               # make_right's outline -> the EC's (grown), the trackball cuts follow it
    pre['case'] = round_poly(p, r, rc); return E.grow(pre['case'])
R.round_poly = _round

def base():
    T = R.build_right()
    return dict(case=pre['case'], tabs=T['tabs'], body=T['body'], info=T['info'], opening=T['body'].buffer(OPEN_CLR, quad_segs=16),
                pcb=T['pcb'], inner=T['inner'], tongue=T['tongue'], ring=T['opening'], guard_hole=T['keyhole'],
                guard_box=mirror_poly(box(*GUARD_BOX)).difference(unary_union([T['tbhole'], T['access']]).buffer(3.0)),
                feet_keep=[T['cb'].buffer(FOOT_D / 2)], tb_void=[T['pocket_ec'], T['tbhole'], T['j1_relief']], T=T)

def extra(spec, G):
    T = G['M']['T']
    # where the pocket's wall runs along the EC cavity's (x 150.5), Fusion left zero-area faces (an undercut): the pocket takes
    # 0.5 of the cavity there (make_right does the same with the MX cavity; the cavity is deeper, nothing more is cut)
    pk, cv = T['pocket_ec'], G['cavity']
    touch = pk.exterior.buffer(0.06).intersection(cv.exterior.buffer(0.06)).buffer(0.6)
    touch = unary_union([g for g in getattr(touch, 'geoms', [touch]) if pk.exterior.intersection(cv.exterior.buffer(0.06)).intersection(g).length > 0.2] + [Polygon()])
    pk = Polygon(unary_union([pk, cv.intersection(pk.buffer(0.5, quad_segs=16)).intersection(touch)]).buffer(0).exterior)
    pk = pk.difference(cv.exterior.buffer(0.3, cap_style=2).intersection(cv).intersection(touch))   # (and where it ran along it from the cavity's side: off it, inside the deeper cavity)
    pk = Polygon(max(getattr(pk, 'geoms', [pk]), key=lambda g: g.area).exterior)
    assert pk.buffer(1e-3).contains(T['pocket_ec'].difference(cv)), 'pocket lost ground outside the cavity'
    spec['TB_POCKET'] = fit('TB_POCKET', pk, 0.15)
    # the access cut goes down to the deck through the fill; its small pieces (the ring's tip at the key opening, make_right) only
    # through the ring: down to the deck they left 0.5 fins and R0.15 corners in the fill
    acc = getattr(T['access_cut'], 'geoms', [T['access_cut']])
    spec['TB_ACCESS'] = sum([fit('TB_ACCESS', g) for g in acc if g.area > 5.0], [])
    spec['TB_ACCESS_RING'] = sum([fit('TB_ACCESS_RING', g) for g in acc if g.area <= 5.0], [])
    spec['TB_FRONT_LOW'] = fit('TB_FRONT_LOW', T['front_low'])
    assert T['sensor_slot'].within(unary_union([T['pocket_ec'], G['cavity']]).buffer(-0.05)), 'sensor slot leaves the pocket'
    spec['TB_SENSOR_SLOT'] = fit('TB_SENSOR_SLOT', T['sensor_slot'])
    spec['TB_MAGS'] = [('circle', p, MAG_D / 2) for p in R.TB_SCREWS]
    spec['_rings']['pocket'] = list(pk.exterior.coords)
    # the trackball case at the EC height (reference mesh / interference checks)
    m = C.build(*C.VARIANTS['F0'])[0].translate(tuple(C.REST + [TBX, TBY, EC_DZ])).to_mesh()
    tri = np.array(m.vert_properties)[:, :3][np.array(m.tri_verts)]
    b = np.zeros(len(tri), dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')])); b['v'] = tri.reshape(-1, 9)
    open('tb_placed_ec.stl', 'wb').write(bytes(80) + struct.pack('<I', len(b)) + b.tobytes())

if __name__ == '__main__':
    L = pickle.load(open('left_ec_geo.pkl', 'rb'))      # make_ec.py first
    E.write(E.build_ec(base(), L), 'right', 26, extra)
