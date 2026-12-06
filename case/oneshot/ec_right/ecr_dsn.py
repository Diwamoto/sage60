import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
u = b.FindFootprintByReference('U2')
for num, net in (('11', 'SCLK'), ('15', 'CS'), ('16', 'SDIO'), ('17', 'MOTION'), ('12', '3.3V')):
    for p in u.Pads():
        if p.GetNumber() == num: p.SetNet(b.FindNet(net))
print([(p.GetNumber(), p.GetNetname()) for p in u.Pads() if not p.GetNetname().startswith('unconn')])
b.Save(sys.argv[2])
print('dsn', pcbnew.ExportSpecctraDSN(b, sys.argv[3]))
