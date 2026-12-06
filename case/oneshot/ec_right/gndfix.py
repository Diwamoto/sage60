"""SW22: a GND via at the end of its guard strip (pad 3, F and B: joins them; between the electrodes there is no room);
U1 pad 11: solid zone connection (starved thermal)"""
import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); FM = pcbnew.FromMM
x, y = float(sys.argv[3]), float(sys.argv[4])
v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(FM(x), FM(y))); v.SetWidth(FM(0.8)); v.SetDrill(FM(0.4)); v.SetNet(b.GetNetsByName()['GND']); b.Add(v)
u1 = [f for f in b.GetFootprints() if f.GetReference() == 'U1'][0]
for p in u1.Pads():
    if p.GetNumber() == '11': p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
