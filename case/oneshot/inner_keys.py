"""MX boards: the inner two keys go (user, 2026-12-30: "no inner keys, all MCU cover").  APPLIED 2026-12-30, do not run again.
Removes SW29, SW30, D29, D30, their own nets' tracks, and the COL4 / COL5 / ROW4 stubs that only led to them (tracks and vias whose
end touches nothing else, repeated until none is left).  Then: kicad-cli pcb drc --refill-zones --save-board.
Run with KiCad's python from the repo root."""
import sys
import pcbnew

GONE = ('SW29', 'SW30', 'D29', 'D30')

def near(t, pt):
    """on the centre line (HitTest takes the width too: a 0.1 stub holds itself up)"""
    if t.GetClass() == 'PCB_VIA': return t.HitTest(pt)
    return pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(pt) < pcbnew.FromMM(0.02)

def strip(path):
    b = pcbnew.LoadBoard(path)
    fps = [f for f in b.GetFootprints() if f.GetReference() in GONE]
    assert len(fps) == 4, 'already applied?'
    nets = {p.GetNetname() for f in fps for p in f.Pads() if p.GetNetname()}
    own = {n for n in nets if n.startswith('Net-(D')}
    for f in fps: b.Delete(f)
    n0 = len(b.GetTracks())
    for t in [t for t in b.GetTracks() if t.GetNetname() in own]: b.Delete(t)
    shared = nets - own
    while True:
        tr = [t for t in b.GetTracks() if t.GetNetname() in shared]
        pads = [p for p in b.GetPads() if p.GetNetname() in shared]
        def held(pt, layer, me):
            """something else of the net at this end"""
            for p in pads:
                if p.GetNetname() == me.GetNetname() and (p.IsOnLayer(layer) or p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH) and p.HitTest(pt): return True
            return any(t.m_Uuid != me.m_Uuid and t.GetNetname() == me.GetNetname() and t.IsOnLayer(layer) and near(t, pt) for t in tr)
        dead = []
        for t in tr:
            if t.GetClass() == 'PCB_VIA':
                pt = t.GetPosition()
                if sum(held(pt, l, t) for l in (pcbnew.F_Cu, pcbnew.B_Cu)) < 2: dead.append(t)
            elif not (held(t.GetStart(), t.GetLayer(), t) and held(t.GetEnd(), t.GetLayer(), t)): dead.append(t)
        if not dead: break
        for t in dead: b.Delete(t)
        b.BuildConnectivity()
    print(path, 'nets', sorted(nets), 'tracks', n0, '->', len(b.GetTracks()))
    pcbnew.SaveBoard(path, b)

if __name__ == '__main__':
    for p in sys.argv[1:] or ('pcb/mx/left/mx.kicad_pcb', 'pcb/mx/right/mx_right.kicad_pcb'): strip(p)
