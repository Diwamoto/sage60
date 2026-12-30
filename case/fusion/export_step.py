# case bodies -> production/case_cnc/sage60_<side>{,_lp}_{bottom,top}.step for the JLCCNC quote (as modelled: plate top z=0).
# globals: SIDE, LP / EC_TOP (the EC's top case only, sage60_<side>_ec_gasket_top.step; its bottom is the MX's).  Run it before stage5. The walnut MCU cover is ordered from the DXF, not here.
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())
OUT = os.path.join(ROOT, 'production', 'case_cnc', '')

def run(_c):
    os.makedirs(OUT, exist_ok=True)
    d = design(DOC); r = d.rootComponent; em = d.exportManager
    for name, part in (('%s_bottom' % SIDE, 'bottom'), ('MOCK_A', 'top')):
        if EC_TOP and part != 'top': continue
        b = r.bRepBodies.itemByName(name); b.isLightBulbOn = True
        path = OUT + 'sage60_%s%s_%s.step' % (SIDE, '_ec_gasket' if EC_TOP else '_lp' if LP else '', part)
        occ = r.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        b.copyToComponent(occ)
        em.execute(em.createSTEPExportOptions(path, occ.component))
        occ.deleteMe()
        size = os.path.getsize(path)
        assert size > 5000, (path, size)
        print(os.path.basename(path), size // 1024, 'KB', round(b.volume, 2), 'cm3')
