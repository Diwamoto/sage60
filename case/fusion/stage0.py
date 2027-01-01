# clear the document and (re)create the user parameters.  globals: SIDE = 'left' | 'right'
import os; ROOT = os.path.normpath(globals().get('ROOT') or os.path.expanduser('~/Projects/sage60'))
exec(open(os.path.join(ROOT, 'case', 'fusion', 'fx.py'), encoding='utf-8').read())

PARAMS = [
    ('tilt', '7 deg', 'deg', '傾斜角（底面だけをこの角度で切る）'),
    ('plate_t', '1.2 mm', 'mm', 'プレート厚（MX もロープロと同じ 1.2mm の共通プレートを使う。2026-10-04）'),
    ('gasket_t', '3 mm', 'mm', 'ガスケット厚（タブの上下とも。2026-11-09 ユーザー決定）'),
    ('clr', '0.3 mm', 'mm', '上下ケースの嵌め合いクリアランス'),
    ('tab_depth', '3.4 mm', 'mm', 'プレートのタブの長さ（形は駆動しない）'),
    ('wall', '2 mm', 'mm', '上ケース外壁の厚さ'),
    ('inner_r', '1.5 mm', 'mm', '内角R（CNCの工具半径以上）'),
    ('top_fillet', '1 mm', 'mm', '上ケース天面の外周のR（2026-11-07。sage60-top-case と同じ R1。前は 0.5 の面取りでピン角に見えた）'),
    ('cav_z', '11 mm', 'mm', '空洞の深さ（プレート上面から）。床は水平（2026-10-06）：ソケットの下に薄い吸音フォームの隙間 2.6mm'),
    ('floor_t', '2 mm', 'mm', '床の最小の厚さ（手前の端）'),
    ('bat_z', 'plate_t + pcb_gap + pcb_t + sock_h + bat_t + bat_clr + bat_sink', 'mm', 'バッテリー＋JSTのポケットの底（プレート上面から）＝ソケットの下にバッテリー'),
    ('bat_sink', '2.5 mm', 'mm', 'MX：PCBがガスケットで沈む分1.5＋配線・両面テープ1.0（2026-12-27。沈むとソケットがバッテリーに当たった）'),
    ('jst_z', 'plate_t + pcb_gap + pcb_t + 8 mm + 4.5 mm', 'mm', 'MX：コネクタの真下だけのポケットの底（プレート上面から）＝縦挿しのPHを挿した高さ8.0＋沈む分1.5＋リード線3.0（2026-12-26。コネクタが床に触れてガスケットが沈まなかった）'),
    ('cover_t', '3 mm', 'mm', 'MCUカバー（ウォルナット）の厚さ。下面 mcu_cover_z、上面は天面より0.1低い'),
    ('mag_d', '6.1 mm', 'mm', '磁石穴径（ダイソーのφ6磁石、2026-10-03。前はφ2×2）'),
    ('mag_t', '3 mm', 'mm', '磁石の厚さ（ダイソー φ6×3、2026-10-03 確認）'),
    ('mag_h_top', 'mag_t + 0.1 mm', 'mm', '磁石穴の深さ（上ケース）'),
    ('mag_h', '2 * mag_t - mag_h_top + 0.2 mm', 'mm', '磁石穴の深さ（下ケース）。上の磁石が mag_h_top より厚い分だけ下に突き出るので、その分深くする'),
    ('outer_r', '2 mm', 'mm', '外形の角R（Pythonで計算・形は駆動しない）'),
    ('shelf_w', '3.7 mm', 'mm', '棚幅（形は駆動しない）'),
    ('pcb_gap', '3.8 mm', 'mm', 'プレート下面〜PCB上面（MX: プレート上面〜PCB上面 5.0）'),
    ('xiao_t', '1.4 mm', 'mm', 'PCB上面〜XIAO上面（基板1.2＋はんだで浮く0.17。SeeedのSTEPで確認）'),
    ('usb_h_c', '3.26 mm', 'mm', 'USB-Cレセプタクルの高さ'),
    ('usb_w', '15 mm', 'mm', 'USB開口の幅（形は駆動しない）'),
    ('usb_h', '9 mm', 'mm', 'USBの凹み（成形部用）の高さ。下端を決める（上は開いた溝で、MCUカバーが閉じる。2026-10-05 CNC）'),
    ('usb_rcpt_w', '10.6 mm', 'mm', '差込口の面の壁のレセプタクル穴の幅（2026-12-30：9.8 から。EC の XIAO が 0.33 横にずれている。角R1.6、形は駆動しない）'),
    ('usb_rcpt_h', '4.0 mm', 'mm', 'レセプタクルの切り欠きの高さ。下端を決める（上は開いている）'),
    ('usb_sink', '2.5 mm', 'mm', 'USBの凹みとレセプタクルの切り欠きの下端を下げる量＝PCBがガスケットで沈む分1.5＋1.0（2026-12-30：同じケースに入れる EC の PCB が 0.96 低い）（2026-12-26。レセプタクルの下が0.37しかなく、壁に当たって沈まなかった）'),
    ('mcu_mag_h', 'mag_t + 0.1 mm', 'mm', 'MCUカバー用の磁石穴の深さ（上ケースの保持部。2026-10-24 ネジをやめて磁石1個）'),
    ('mcu_mag_floor', '0.8 mm', 'mm', 'MCUカバー用の磁石穴の下の肉（保持部の下面＝mcu_cover_z−mcu_mag_h−これ）'),
    ('disc_d', '8.2 mm', 'mm', 'MCUカバー裏の鉄の円板の凹みの径（φ8の円板。形はPythonの DISC_D）'),
    ('disc_t', '0.6 mm', 'mm', 'MCUカバー裏の鉄の円板の凹みの深さ（0.5mm厚の円板）'),
    ('mcu_cover_z', '3.9 mm', 'mm', 'MCU部の壁の上面＝MCUカバーの下面（プレート上面基準）。USBの凹みの上に1.4mmの肉を残す（xiao_t 1.4 で 3.5→3.9）'),
    ('top_h', '7 mm', 'mm', '上ケース天面の高さ（プレート上面から）'),
    ('guard_z', '1 mm', 'mm', '親指〜MCU間のガード（上ケース）の下面。プレート上面から浮かせる（ガスケットで動くため）'),
    ('open_clr', '1 mm', 'mm', '上ケース開口とプレート本体の隙間（形は駆動しない）'),
    ('gasket_pocket', '-0.6 mm', 'mm', 'ガスケット溝の余裕（負＝潰し量。3mmを2.4mmに潰す＝20%。2026-11-09）'),
    ('shelf_d', 'plate_t', 'mm', '上下の合わせ面（棚の上面）の深さ'),
    ('foot_d', '10.5 mm', 'mm', 'ゴム足の凹みの径（φ10ゴム足）'),
    ('foot_t', '1 mm', 'mm', 'ゴム足の凹みの深さ。足は厚さ1mm以下を埋めて底を平らにする（テント・左右の連結磁石を密着させるため、2026-11-07）'),
]
TB_PARAMS = [
    ('tb_clr', '0.5 mm', 'mm', 'トラックボールケースとの隙間（形は駆動しない）'),
    ('tb_gap', '0.3 mm', 'mm', 'センサー箱の下面とPCB上面の隙間'),
    ('tb_leg_h', '3.7 mm', 'mm', 'トラックボールケース底面〜センサー箱下面（STL実測）'),
    ('tb_mag_h', 'mag_t + 0.1 mm', 'mm', 'トラックボールケース用の磁石穴の深さ（座面から。2026-10-29 ネジをやめ、ケースの耳の磁石と向かい合わせ）'),
    ('tb_sensor_clr', '1.5 mm', 'mm', 'センサー基板の下端の下の逃げ TB_SENSOR_SLOT（TB_SEAT から。打鍵で PCB ごと沈んで当たった、2026-11-10。make_right.SENSOR_SLOT_D と同じ）'),
    ('tb_deck_d', '2.5 mm', 'mm', 'トラックボール奥の床の深さ（棚の上面から）'),
    ('tb_front_drop', '7 mm', 'mm', 'トラックボールの手前で上ケースの天面を下げる量（枠は残す。MXはプレート上面の高さまで＝リング1.2mm）'),
    ('j1_hdr_h', '2.5 mm', 'mm', 'J1のL字細ピンヘッダ（秋月 PHA-1x40RG、2.0）と丸ピンソケット（6604S、ピンの中心1.0から±1.27で上端2.27）の高さ（PCB上面から）。LPは上ケースのリング下面に逃げ J1_RELIEF'),
]

# low profile (Choc on the same PCB): thinnest stack, no spare gaps
LP_PARAMS = {
    'tilt': ('0 deg', '傾斜角（LPは傾斜なし。底面は水平）'),
    'plate_t': ('1.2 mm', 'プレート厚（Choc）'),
    'pcb_gap': ('1 mm', 'プレート下面〜PCB上面（Choc: プレート上面〜PCB上面 2.2）'),
    'gasket_t': ('1 mm', 'ガスケット厚（タブの上下とも、潰す前）'),
    'gasket_pocket': ('-0.2 mm', 'ガスケット溝の余裕（負＝潰し量。1mm厚を0.8mmに潰す）'),
    'clr': ('0.2 mm', None),
    'wall': ('1.5 mm', None),
    'open_clr': ('0.5 mm', None),
    'cav_z': ('plate_t + pcb_gap + pcb_t + sock_h + bat_t + bat_clr', '空洞の深さ（プレート上面から）＝ソケットの下にバッテリー（JSTの4.85より深い）'),
    'floor_t': ('1.5 mm', None),
    'top_h': ('gasket_t + gasket_pocket + 1.2 mm', '上ケース天面の高さ（プレート上面から）＝ガスケット溝の上に1.2mm'),
    'mcu_cover_z': ('4.8 mm', 'MCU部の壁の上面＝カバーの下面。MCU部を天面より一段高い台にして、USBケーブルの成形部の上端 +4.3 より上にカバーを載せる（カバーにUSBの切り欠きを作らない。2026-10-06）'),
    'usb_h': ('8 mm', None),
    'usb_sink': ('0 mm', None),
    'usb_rcpt_w': ('9.8 mm', None),
    'bat_sink': ('0 mm', None),
    'guard_z': ('0.5 mm', None),
    'mag_h_top': ('2.1 mm', '磁石穴の深さ（上ケース）。リングが3.2mmしかないので上に1.1mm残し、磁石は下に0.9mm突き出す（下ケースの穴 mag_h が4.1になり、位置決めピンを兼ねる）'),
    'foot_t': ('0.5 mm', None),
    'cover_t': ('2.5 mm', 'MCUカバー（合板）の厚さ。上面 +7.3（キーキャップの上面 +6.8 とほぼ同じ）'),
    'tb_front_drop': ('0.7 mm', 'LP: 天面 +1.3。J1_RELIEF（+0.5まで）の上に0.8mm残す（2026-10-28。1.0だと0.5mm）'),
    'mcu_mag_floor': ('0 mm', 'MCUカバー用の磁石穴は貫通（下の肉 0.8 だと保持部の下面 +0.9 が XIAO のシールドの上面 +1.27 に当たる）。磁石は接着'),
}
# EC (Topre, left only): the PCB hangs from top-case bosses (M2), the plate floats on the housings, gasket over the tabs only
EC_PARAMS = {
    'pcb_gap': ('4.5 mm', 'プレート下面〜PCB上面（Bit Trade One のハウジングの図面：つば 3.90＋脚 0.60。2027-01-01、前は custom-topre-guide の 3/16 インチ＝4.76）'),
    'sock_h': ('0 mm', 'EC はホットスワップソケット無し'),
    'usb_sink': ('0 mm', 'EC：PCBは上ケースにネジ留めで沈まない'),
    'bat_sink': ('0 mm', 'EC：PCBは上ケースにネジ留めで沈まない'),
    'floor_t': ('2.4 mm', '床の最小の厚さ（手前の端）。EC：ネジ頭の下の磁石（E3）の下に 0.8 残す（2.0 だと 0.64）'),
    'tb_mag_h': ('mag_t', 'EC 右：トラックボールケース用の磁石穴は座面と面一（ボールが PCB ごと 0.96 低く、mag_t + 0.1 だと下の肉が 0.7）'),
}
EC_EXTRA = [
    ('tab_clr', '0.5 mm', 'mm', 'EC：プレートのタブの下の逃げ（プレートはハウジングで浮く。下にガスケット無し）'),
    ('head_clr', '2 mm', 'mm', 'EC：PCB下面〜磁石の台の上面（M2なべ頭＋鉄ワッシャ）'),
    ('tap_l', '5 mm', 'mm', 'EC：ボスの M2 タップの深さ（PCB上面から）'),
    ('mcu_r', '1.8 mm', 'mm', 'EC：MCU 開口の角の R（PCB 下面まで埋めたので深さ 11.5 → R1.65 以上。make_ec.EC_MCU_R）'),
]
LP_EXTRA = [            # (both since 2026-10-06: MX's battery pocket)
    ('pcb_t', '1.6 mm', 'mm', 'PCB厚'),
    ('sock_h', '1.8 mm', 'mm', 'ホットスワップソケットの高さ（PCB下面から）'),
    ('bat_t', '5.5 mm', 'mm', 'バッテリー厚（EEMB 552036 360mAh: 5.5×20×36）'),
    ('bat_clr', '0.5 mm', 'mm', 'バッテリーの膨らみ代'),
]

def ensure_doc():
    if any(d.name.startswith(DOC) for d in app.documents): return
    prj = [p for p in app.data.dataProjects if p.name == 'Admin Project'][0]
    saved = [f for f in prj.rootFolder.dataFiles if f.name == DOC]
    if saved:                            # closed but in the cloud: reopen, a second saveAs would eat another editable slot
        app.documents.open(saved[0]); return
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    doc.saveAs(DOC, prj.rootFolder, 'sage60 case (generated by case/fusion)', '')

def run(_c):
    ensure_doc()
    d = design(DOC)
    d.designType = adsk.fusion.DesignTypes.ParametricDesignType
    tl = d.timeline
    tl.markerPosition = 0
    tl.deleteAllAfterMarker()
    up = d.userParameters
    for _ in range(10):         # dependents first (deleteMe fails while another parameter refers to it)
        for p in [up.item(i) for i in range(up.count)][::-1]:
            if not p.dependentParameters.count: p.deleteMe()
    assert up.count == 0
    ps = []
    for n, e, u, cm in LP_EXTRA + PARAMS + (EC_EXTRA if EC else []) + (TB_PARAMS if SIDE == 'right' else []):
        if LP and n in LP_PARAMS:
            e, c2 = LP_PARAMS[n]; cm = c2 or cm
        if EC and n in EC_PARAMS:
            e, cm = EC_PARAMS[n]
        ps.append((up.add(n, VI.createByString('1 ' + u), u, cm), e))
    for p, e in ps:             # expressions may refer to parameters added later
        p.expression = e
    print(SIDE, 'timeline', tl.count, 'params', up.count, 'bodies', d.rootComponent.bRepBodies.count)
