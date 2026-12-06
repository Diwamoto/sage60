import subprocess, sys
S = sys.argv[1]
order = ['ROW4', 'BAT', 'Net-(Bluetooth1--)', 'ADC', 'DISCHARGE', 'POWER', 'EN', 'SEL0', 'SEL1', 'SEL2', 'COL0', 'COL1', 'COL2', 'COL3', 'COL4', 'COL5', 'ROW0', 'ROW1', 'ROW2', 'ROW3', '3.3V', 'SCLK', 'CS', 'SDIO', 'MOTION']
for it in range(10):
    out = subprocess.run(['venv/bin/python', S + '/router.py', S + '/ecr3_geo.json', S + '/ecr_edges.json', S + '/routes.json', ','.join(order)], capture_output=True, text=True).stdout
    fails = [l for l in out.splitlines() if l.startswith('FAILS=')][0][6:]
    fails = [f for f in fails.split(',') if f]
    print(it, flush=True, *[]) or print(it, 'fails', fails, out.splitlines()[-1])
    if not fails: break
    order = fails + [o for o in order if o not in fails]
