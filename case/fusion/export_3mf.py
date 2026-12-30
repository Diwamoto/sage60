# case bodies -> case/sage60_<side>{,_lp,_ec}_{bottom,top,cover}.3mf for test prints (as modelled: plate top z=0; turn the top
# case over in the slicer).  globals: SIDE, LP / EC / EC_TOP (sage60_<side>_ec_gasket_top.3mf only),
# PARTS (e.g. ('bottom', 'top'); one file can take 3 minutes).  Hidden bodies export as empty files, so each body is shown first and the
# file size checked.
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())
OUT = os.path.join(ROOT, 'production', 'case_print', '')

def run(_c):
    d = design(DOC); r = d.rootComponent; em = d.exportManager
    for name, part in (('%s_bottom' % SIDE, 'bottom'), ('MOCK_A', 'top'), ('MCU_COVER', 'cover')):
        b = r.bRepBodies.itemByName(name); b.isLightBulbOn = True
        if part not in globals().get('PARTS', ('bottom', 'top', 'cover')): continue
        if EC_TOP and part != 'top': continue                      # the bottom and the cover are the MX's
        path = OUT + 'sage60_%s%s_%s.3mf' % (SIDE, '_ec_gasket' if EC_TOP else SFX, part)      # '', '_lp', '_ec'
        em.execute(em.createC3MFExportOptions(b, path))
        size = os.path.getsize(path)
        assert size > 5000, (path, size)
        print(os.path.basename(path), size // 1024, 'KB', round(b.volume, 2), 'cm3')
