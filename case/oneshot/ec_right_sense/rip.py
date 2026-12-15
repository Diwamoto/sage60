"""rip up the three sections that ran a switching net beside a sense net (2026-12-14):
SDIO beside COL0 (in front of the trackball), the ROW3 F.Cu trunk beside COL2, DISCHARGE past the XIAO's ROW pads.
usage: rip.py in.kicad_pcb out.kicad_pcb   (KiCad's python)"""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
RIP = [('SDIO', None, (130, 173, 110, 123.5)), ('ROW3', 'F.Cu', (90, 153, 100, 106)), ('DISCHARGE', None, (55, 70, 58.5, 73.5))]
def pts(t):
    if t.GetClass() == 'PCB_VIA': return [t.GetPosition()]
    return [t.GetStart(), t.GetEnd()]
dele = []
for t in b.GetTracks():
    for net, lay, (x0, x1, y0, y1) in RIP:
        if t.GetNetname() != net: continue
        if lay and (t.GetClass() == 'PCB_VIA' or t.GetLayerName() != lay): continue
        if all(x0 <= mm(p.x) <= x1 and y0 <= mm(p.y) <= y1 for p in pts(t)): dele.append(t); break
for t in dele: print('rip', t.GetNetname(), t.GetClass(), t.GetLayerName() if t.GetClass() != 'PCB_VIA' else '', [(round(mm(p.x), 1), round(mm(p.y), 1)) for p in pts(t)]); b.Delete(t)
b.Save(sys.argv[2])
