"""EC right: the sensor board hangs on a 6-wire cable instead of J1 (2026-12-29).
Off: J1, its tongue in the outline, SCLK / CS / SDIO / MOTION / 3.3V copper, ROW0 / ROW1 / ROW3 under the XIAO (rerouted after).
On:  J3, six plated holes under the XIAO for the wires, and J2, a JST SH 6-pin (SM06B-SRSS-TB) footprint on B.Cu on the same
     nets, mouth to +x (optional: left empty when the wires are soldered into J3).
usage (KiCad's python): cable.py in.kicad_pcb out.kicad_pcb [Connector_JST.pretty [sage60.pretty: J3's footprint is saved there]]"""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); mm, FM = pcbnew.ToMM, pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(FM(x), FM(y))
SHLIB = sys.argv[3] if len(sys.argv) > 3 else r'C:\Program Files\KiCad\10.0\share\kicad\footprints\Connector_JST.pretty'
OWN = sys.argv[4] if len(sys.argv) > 4 else None
ORDER = ['CS', 'SDIO', 'GND', '3.3V', 'SCLK', 'MOTION']   # back to front (KiCad y up): no crossing with the XIAO's pads; GND and 3.3V between the two clocked lines
CX, CY = 66.1, 58.1                                       # J2's footprint origin: 0.4 off the XIAO's left pads, 0.8 off its cutout
RIP = (62.0, 83.0, 55.0, 68.6)
net = b.GetNetsByName(); dele = []; dis = []
TB = ('SCLK', 'CS', 'SDIO', 'MOTION', '3.3V')
pts = lambda t: [t.GetPosition()] if t.GetClass() == 'PCB_VIA' else [t.GetStart(), t.GetEnd()]
inside = lambda p, q: q[0] <= mm(p.x) <= q[1] and q[2] <= mm(p.y) <= q[3]
for t in b.GetTracks():
    n = t.GetNetname()
    if n in TB: dele.append(t)
    elif n in ('ROW0', 'ROW1') and all(inside(p, RIP) for p in pts(t)): dele.append(t)
    elif n == 'ROW3' and all(inside(p, (62.0, 79.0, 61.0, 68.3)) for p in pts(t)): dele.append(t)
    elif n == 'DISCHARGE' and t.GetClass() != 'PCB_VIA' and t.GetLayerName() == 'B.Cu' and all(inside(p, (60.0, 64.0, 58.0, 66.9)) for p in pts(t)): dele.append(t); dis += [(round(mm(p.x), 3), round(mm(p.y), 3)) for p in pts(t)]
    elif n == 'GND' and any(inside(p, (165, 176, 128.6, 160)) for p in pts(t)): dele.append(t)
print('tracks off', len(dele))
for t in dele: b.Delete(t)
b.Delete(b.FindFootprintByReference('J1'))
# outline: the tongue off, the front edge straight through
E = [d for d in b.GetDrawings() if d.GetLayerName() == 'Edge.Cuts']
off = [d for d in E if all(inside(p, (165.0, 175.51, 128.88, 157)) for p in (d.GetStart(), d.GetEnd()))]
assert len(off) == 5, len(off)
y0 = {round(mm(p.y), 3) for d in off for p in (d.GetStart(), d.GetEnd()) if mm(p.y) < 128.9}; assert y0 == {128.888}, y0
w = off[0].GetWidth()
for d in off: b.Delete(d)
s = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(w)
ends = [p for d in b.GetDrawings() if d.GetLayerName() == 'Edge.Cuts' for p in (d.GetStart(), d.GetEnd())]
near = lambda x, y: min(ends, key=lambda p: (p - V(x, y)).EuclideanNorm())
A, B_ = near(165.012, 128.888), near(175.497, 128.888); s.SetStart(pcbnew.VECTOR2I(A.x, A.y)); s.SetEnd(pcbnew.VECTOR2I(B_.x, B_.y)); b.Add(s)
print('edge', mm(A.x), mm(A.y), mm(B_.x), mm(B_.y))
# J2
f = pcbnew.FootprintLoad(SHLIB, 'JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal')
f.SetFPID(pcbnew.LIB_ID('Connector_JST', 'JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal'))
f.SetReference('J2'); f.SetValue('SM06B-SRSS-TB(LF)(SN)'); b.Add(f); f.SetPosition(V(CX, CY)); f.Flip(V(CX, CY), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
for a in (0, 90, 180, 270):
    f.SetOrientationDegrees(a); p = f.FindPadByNumber('3').GetPosition()
    if mm(p.x) < CX - 1.9: break
P = sorted([p for p in f.Pads() if p.GetNumber() != 'MP'], key=lambda p: p.GetPosition().y)
for p, n in zip(P, ORDER): p.SetNet(net[n])
# (the two solder tabs hold only, no net: on GND they left islands of the pour between the new tracks)
print('J2 angle', a, [(p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x), 2), round(mm(p.GetPosition().y), 2)) for p in f.Pads()])
f.Reference().SetVisible(False)
# J3: 2 x 3 plated holes (2.4 x 2.54), the wires come from below and are soldered on the back; label = toward the USB end of its hole
XY = {'SDIO': (72.0, 55.6), 'CS': (74.4, 55.6), 'GND': (72.0, 58.14), '3.3V': (74.4, 58.14), 'SCLK': (72.0, 60.68), 'MOTION': (74.4, 60.68)}
g = pcbnew.FOOTPRINT(b); g.SetFPID(pcbnew.LIB_ID('sage60', 'CableHoles_2x03_P2.40x2.54mm')); g.SetReference('J3'); g.SetValue('sensor board wires')
g.SetAttributes(pcbnew.FP_THROUGH_HOLE | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
g.SetLayer(pcbnew.B_Cu); g.SetPosition(V(73.2, 58.14))
LBL = {'CS': 'CS', 'SDIO': 'SD', 'GND': 'G', '3.3V': '3V', 'SCLK': 'CK', 'MOTION': 'MO'}
for i, n in enumerate(ORDER):
    x, y = XY[n]
    p = pcbnew.PAD(g); p.SetNumber(P[i].GetNumber()); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    p.SetSize(pcbnew.VECTOR2I(FM(1.6), FM(1.6))); p.SetDrillSize(pcbnew.VECTOR2I(FM(0.9), FM(0.9))); p.SetLayerSet(pcbnew.PAD.PTHMask()); g.Add(p); p.SetPosition(V(x, y)); p.SetNet(net[n])
    if n == 'GND': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)      # by its 0.3 track only: one spoke fits, and it solders easier
    t = pcbnew.PCB_TEXT(g); t.SetText(LBL[n]); t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True); t.SetTextSize(pcbnew.VECTOR2I(FM(0.8), FM(0.8))); t.SetTextThickness(FM(0.12)); g.Add(t); t.SetPosition(V(x, y - 1.27))
b.Add(g); g.Reference().SetVisible(False); g.Value().SetVisible(False)
if OWN: pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(OWN, g)
# J2 -> J3
def tr(q, n, L=pcbnew.B_Cu):
    for u, v in zip(q, q[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(*u)); t.SetEnd(V(*v)); t.SetWidth(FM(0.3 if n in ('GND', '3.3V') else 0.25)); t.SetLayer(L); t.SetNet(net[n]); b.Add(t)
tr([(64.1, 55.6), (69.3, 55.6), (70.55, 54.35), (73.15, 54.35), (74.4, 55.6)], 'CS')
tr([(64.1, 56.6), (69.9, 56.6), (70.9, 55.6), (72.0, 55.6)], 'SDIO')
tr([(64.1, 57.6), (70.4, 57.6), (70.94, 58.14), (72.0, 58.14)], 'GND')
tr([(64.1, 58.6), (70.2, 58.6), (71.01, 59.41), (73.13, 59.41), (74.4, 58.14)], '3.3V')
tr([(64.1, 59.6), (69.4, 59.6), (70.48, 60.68), (72.0, 60.68)], 'SCLK')
tr([(64.1, 60.6), (69.2, 60.6), (70.5, 61.9), (73.18, 61.9), (74.4, 60.68)], 'MOTION')
# the XIAO's left pads -> J2 by hand; DISCHARGE (amp input) straight down between the XIAO's pins and J2, crossed only at right angles
def via(x, y, n):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(FM(0.8)); v.SetDrill(FM(0.4)); v.SetNet(net[n]); b.Add(v)
F = pcbnew.F_Cu
tr([(59.53, 56.97), (62.0, 56.97), (62.6, 56.37), (62.6, 55.6)], 'CS', F); via(62.6, 55.6, 'CS'); tr([(62.6, 55.6), (64.1, 55.6)], 'CS')
tr([(59.53, 59.51), (62.1, 59.51), (62.6, 59.01), (62.6, 57.5)], 'SDIO', F); via(62.6, 57.5, 'SDIO'); tr([(62.6, 57.5), (62.6, 57.2), (63.2, 56.6), (64.1, 56.6)], 'SDIO')
tr([(59.53, 62.05), (62.6, 62.05), (64.05, 60.6), (65.6, 60.6)], 'MOTION', F); via(65.6, 60.6, 'MOTION')
via(65.6, 57.6, 'GND')                                     # J2's GND pad to the F.Cu pour (its B.Cu pour is fenced in)
dn = max(dis, key=lambda q: q[1]); print('DISCHARGE joins at', dn)
tr([(61.16, 58.24), (62.42, 59.5), (62.42, dn[1] - abs(dn[0] - 62.42)), dn], 'DISCHARGE')
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
