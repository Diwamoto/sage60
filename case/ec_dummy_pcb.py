"""EC left dummy PCB for the case fit print (2026-12-08): left_ec_geo.pkl's PCB outline 1.6 thick with the M2 holes (H1..H6, phi 2.2),
plus stand-ins on its top face: the XIAO soldered flat (+ USB-C receptacle, face at the case's USB_FACE_Y) and the scan module
(two round-pin socket strips 4.2 + its board 1.6, as fusion/ec_ref.py).  Case 3MF frame, top face up.  -> production/case_print/sage60_left_ec_dummy_pcb.3mf
Right: add when the left fits (its XIAO sits elsewhere)."""
import pickle
import numpy as np
from shapely.geometry import Point, box
from plate_3mf import extrude, write_3mf
from casegeo import XIAO_X, USB_FACE_Y, XIAO_T
from make_ec import SCAN_WH, SCAN_SOCK_H, SCAN_ROW, SCREWS

PCB_T, HOLE_D = 1.6, 2.2
XIAO_W, XIAO_L = 17.8, 21.0
RCPT_W, RCPT_L, RCPT_H = 8.94, 7.35, 3.26
XIAO_EDGE = USB_FACE_Y - 1.5          # board's USB end (casegeo: -28.5525)

def block(poly, z0, h):
    t = extrude(poly, h); t[:, :, 2] += z0; return t

if __name__ == '__main__':
    G = pickle.load(open('left_ec_geo.pkl', 'rb'))
    pcb = G['pcb']
    for s in SCREWS: pcb = pcb.difference(Point(s).buffer(HOLE_D / 2, quad_segs=24))
    sx, sy = G['sx'], G['sy']
    xiao = box(XIAO_X - XIAO_W / 2, XIAO_EDGE - XIAO_L, XIAO_X + XIAO_W / 2, XIAO_EDGE)
    rcpt = box(XIAO_X - RCPT_W / 2, USB_FACE_Y - RCPT_L, XIAO_X + RCPT_W / 2, USB_FACE_Y)
    scan = box(sx - SCAN_WH[0] / 2, sy - SCAN_WH[1] / 2, sx + SCAN_WH[0] / 2, sy + SCAN_WH[1] / 2)
    assert pcb.buffer(1e-6).contains(xiao) and pcb.contains(scan), 'stand-in off the board'
    # separate closed shells in one mesh (they only touch at faces; slicers merge them)
    socks = [box(sx + dx - 1.27, sy - SCAN_ROW[1] - 1.27, sx + dx + 1.27, sy + SCAN_ROW[1] + 1.27) for dx in (-SCAN_ROW[0], SCAN_ROW[0])]   # 6604S strips, 8 pins
    parts = [block(pcb, 0, PCB_T), block(xiao, PCB_T, XIAO_T), block(rcpt, PCB_T + XIAO_T, RCPT_H)]
    parts += [block(k, PCB_T, SCAN_SOCK_H) for k in socks] + [block(scan, PCB_T + SCAN_SOCK_H, 1.6)]   # module board on the sockets (bridges 10.2)
    vol, lo, hi = write_3mf(np.concatenate(parts), '../production/case_print/sage60_left_ec_dummy_pcb.3mf')
    print('vol %.0f size' % vol, np.round(hi - lo, 2), 'holes', len(pcb.interiors))
