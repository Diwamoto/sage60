cd $(dirname $1) && KICAD_DOCUMENTS_HOME=$2/kdh /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb drc --format json --all-track-errors -o $2/drc_x.json $(basename $1) >/dev/null 2>&1
cd /Users/daiki/Projects/sage60/case; venv/bin/python - $2/drc_x.json <<'PY'
import json, collections, sys
d = json.load(open(sys.argv[1]))
print('violations', dict(collections.Counter((v['type'], v['severity']) for v in d['violations'])))
print('unconnected', len(d['unconnected_items']))
for u in d['unconnected_items'][:20]: print(' ', [ (i['description'], i['pos']) for i in u['items']])
for v in d['violations']:
    if v['type'] in ('track_dangling', 'starved_thermal', 'clearance', 'shorting_items', 'tracks_crossing', 'hole_clearance', 'via_dangling'): print(v['type'], [(i['description'][:60], i['pos']) for i in v['items']])
PY
