"""one-shot LP right mock (2026-11-12): plate + trackball case in one print, for trying Choc switches/keycaps and the ball position.
No PCB, no top case.  A solid block from the desk (LP: -(cav_z + floor_t)) to the plate top, every switch hole through to the bed
(1.2 ledge for the clips, +RELIEF below for the clips/pins; push switches out from below), the trackball case (unmodified) on TB_SEAT
moved by (dx, dy).  Run: SAGE60_LP=1 venv/bin/python mock_lp.py [dx dy]  -> production/case_print/sage60_right_lp_mock.stl
(holds the GPL trackball mesh: gitignored, don't commit).  ponytail: no magnets/sensor/J1; a real shift means moving the PCB's J1 tongue."""
import sys
import numpy as np
import manifold3d as mf
from shapely.geometry import Point, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient
from casegeo import PLATE_T, KEY_CLR, keycaps, B
from geo import plate_outline
from tb import footprint, TBX, TBY
from stl import load
import trimesh

BALL_R = 17.0

def ball_z(t):
    """as site/build_models.ball_z (importing that rebuilds the site models): the z where most cup vertices sit just outside BALL_R"""
    v = np.unique(t.reshape(-1, 3), axis=0)
    n = lambda z: ((np.linalg.norm(v - [TBX, TBY, z], axis=1) > BALL_R + .1) & (np.linalg.norm(v - [TBX, TBY, z], axis=1) < BALL_R + 1.2)).sum()
    return round(float(max(np.arange(v[:, 2].min(), v[:, 2].max(), .1), key=n)), 1)

DX, DY = (float(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (-3.0, 3.0)   # toward the MCU (upper left)
DESK = -(11.6 + 1.5)          # LP cav_z + floor_t (stage0 LP_PARAMS)
TB_SEAT = -6.2                # LP -(plate_t + pcb_gap + tb_gap + tb_leg_h)
RELIEF = 0.6                  # under-plate pocket = cutout + this (Choc v2 clips, pins)
OUT = '/Users/daiki/Projects/sage60/production/case_print/sage60_right_lp_mock.stl'

def prism(poly, z0, z1):
    poly = orient(poly, 1.0)                              # CCW exterior: CrossSection fills positive winding
    cs = mf.CrossSection([np.array(r.coords[:-1]) for r in [poly.exterior, *poly.interiors]])
    return mf.Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))

def polys(g):
    return list(getattr(g, 'geoms', [g]))

def union(ms):
    return mf.Manifold.batch_boolean(ms, mf.OpType.Add)

placed = load('tb_placed_lp.stl')
BZ = ball_z(placed)
tri = (placed + [DX, DY, 0]).reshape(-1, 3)
v, inv = np.unique(tri.round(4), axis=0, return_inverse=True)
tb = mf.Manifold(mf.Mesh(vert_properties=v.astype(np.float32), tri_verts=inv.reshape(-1, 3).astype(np.uint32)))
assert tb.status() == mf.Error.NoError, tb.status()
fp = max(polys(footprint(placed + [DX, DY, 0])), key=lambda g: g.area)   # drop zero-area specks
bc = (TBX + DX, TBY + DY, BZ)

outer, ps = plate_outline('right')
holes = ps[1:]
caps = unary_union(keycaps(B + 'mx/right/mx_right.kicad_pcb'))
d_cap, d_plate = fp.distance(caps), fp.distance(outer)
print('shift (%+.1f, %+.1f)  ball z %.1f  case->keycaps %.2f  case->plate %.2f' % (DX, DY, BZ, d_cap, d_plate))
assert d_cap >= KEY_CLR and d_plate >= KEY_CLR, 'trackball case runs into the keys'

# plan: plate + 2, bridged to the trackball case by the hull of the case and the plate's front edge near it
near = outer.intersection(box(*(np.array(fp.bounds) + [-5, -5, 5, 15])))
plan = unary_union([outer.buffer(2.0, join_style=2), unary_union([fp, near]).convex_hull.buffer(1.0)]).buffer(-1).buffer(1)
assert plan.geom_type == 'Polygon'

base = union([prism(p, DESK, 0.0) for p in polys(plan.difference(fp))] + [prism(p, DESK, TB_SEAT + 0.05) for p in [fp]])
cuts = [prism(h, -PLATE_T - 0.01, 1.0) for h in holes] + [prism(h.buffer(RELIEF, join_style=2), DESK - 1, -PLATE_T) for h in holes]
cuts.append(mf.Manifold.sphere(BALL_R + 1.0, 128).translate(bc))
base = base - union(cuts)
m = (base + tb).translate((0, 0, -DESK))

# checks: one piece; base stays out of the case's envelope and the ball; ledges 1.2
parts = sorted(m.decompose(), key=lambda c: -c.volume())
assert all(c.volume() < 100 for c in parts[1:]), [c.volume() for c in parts]   # rest: zero-volume specks of the STL, the case's magnet holes sealed by the base (voids)
m = parts[0]
env = union([prism(p, TB_SEAT + 0.05, 40.0) for p in [fp]]).translate((0, 0, -DESK))
print('in envelope', round(((m - tb.translate((0, 0, -DESK))) ^ env).volume(), 1)); assert (base.translate((0, 0, -DESK)) ^ env).volume() < 1e-3, 'base inside the trackball case envelope'
assert (base ^ mf.Manifold.sphere(BALL_R + 0.5, 64).translate(bc)).volume() < 1e-3, 'base in the ball'
mesh = m.to_mesh()
tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=False)
assert tm.is_watertight and tm.is_winding_consistent
tm.export(OUT)
lo, hi = tm.bounds
print('%s  %.1f x %.1f x %.1f mm  %.0f cm3  holes %d' % (OUT, *(hi - lo), tm.volume / 1000, len(holes)))
