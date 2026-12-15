"""Design-review figure (2026-12-12): XIAO on a carrier board plugged into the EC left PCB from below, the XIAO face up in a
corner notch of the main PCB.  Top view (MX left frame) + y-z sections at the XIAO centre, now vs proposal.
XIAO features (antenna ANT1, reset button, LEDs) from Seeed's XIAO-nRF52840 v15.step (board frame: x = length, USB at +x;
z = width; right-handed, so seen from the top with USB up, +z is to the right).  -> case/xiao_carrier_review.png"""
import math, pickle, sys
sys.path.insert(0, '..')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from shapely.geometry import box
from make_ec import ec_housings

plt.rcParams['font.family'] = 'Hiragino Sans'
G = pickle.load(open('../left_ec_geo.pkl', 'rb'))

# --- XIAO (U2 at KiCad 177.05766, 63.321767, rot 90 -> MX (180.67, -39.21); USB end toward +y)
XC0 = 180.67
XC, YC = 182.5, -39.21                  # shifted +1.83: the inner pin row clears SW5/SW11's housing (x <= 170.32) by 0.3 + pad
def xiao(xm, zm):                       # STEP board frame -> MX: length xm (centre 1.8, USB +) -> +y ; width zm (centre -6.4) -> +x
    return XC + (zm + 6.4), YC + (xm - 1.8)
def xbox(x0, x1, z0, z1):
    (a, b), (c, d) = xiao(x0, z0), xiao(x1, z1); return box(min(a, c), min(b, d), max(a, c), max(b, d))
BODY = box(XC - 8.9, YC - 10.5, XC + 8.9, YC + 10.5)
RCPT = box(XC - 4.47, YC + 10.5 - 5.85, XC + 4.47, YC + 10.5 + 1.5)
ANT, BTN, LED = xbox(-8.4, -6.8, -9.52, -6.32), xbox(9.11, 11.71, -12.63, -11.03), xbox(8.99, 11.97, -1.04, 0.23)

# --- z (plate top = 0), EC parameters (fusion/stage0.py EC_PARAMS, cav_z formula)
PLATE_T, GAP, PCB_T = 1.2, 4.76, 1.6
PCB_TOP = -(PLATE_T + GAP); PCB_BOT = PCB_TOP - PCB_T
CAV = -(PLATE_T + GAP + PCB_T + 5.5 + 0.5)            # -13.56: battery height under the PCB
FLOOR_T, TILT_Y = 2.4, -136.171
desk = lambda y: CAV - FLOOR_T - (y - TILT_Y) * math.tan(math.radians(7))
XIAO_T, RCPT_H, USB_H = 1.4, 3.26, 9.0
SOCK_H, CARRIER_T = 4.2, 1.0                          # 6604S round-pin socket (as the scan module), carrier PCB
CAR_TOP = PCB_BOT - SOCK_H

# --- proposal plan
NOTCH = box(XC - 9.4, -50.2, XC + 9.4, 0)              # U notch (user): XIAO + 0.5, open to the back edge only
GROW = box(190.0, -52.6, XC + 12.7, -28.55)          # the PCB widened at the XIAO (case wall 6.3 thick there): outer arm
KEEP = box(XC - 6.5, -55.2, XC + 3.5, -50.2)          # antenna keep-out at the U's closed end (no copper both layers, no parts)
pins = lambda xs, ys: [(x, y) for x in xs for y in ys]
ROW_Y = [-29.6 - 2.54 * i for i in range(9)]
A_PINS = pins([XC - 10.9], ROW_Y)                     # 1 x 9 on each arm of the U (one carrier fits both halves)
B_PINS = pins([XC + 10.9], ROW_Y)
JST = box(177.3, -58.05, 185.99, -51.06)              # Bluetooth1 (B.Cu) courtyard
SW32 = [(188.43, -52.32 - 2.54 * i) for i in range(3)]
pcb, case = G['pcb'].union(GROW), G['case']
sx, sy = G['sx'], G['sy']
SCAN = box(sx - 8.13, sy - 10.68, sx + 8.13, sy + 10.68)

def poly(ax, g, **kw):
    for p in getattr(g, 'geoms', [g]):
        x, y = p.exterior.xy; ax.fill(x, y, **kw)
        for h in p.interiors: ax.fill(*h.xy, color='white')

fig = plt.figure(figsize=(18, 12.5))
gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1], height_ratios=[1, 1])

# ---------- top view
ax = fig.add_subplot(gs[:, 0])
poly(ax, case, color='#eeeeee', ec='#999999', lw=0.8)
poly(ax, pcb.difference(NOTCH), color='#cfe8c9', ec='#4a8a3c', lw=1)
poly(ax, pcb.intersection(NOTCH), color='none', ec='#4a8a3c', lw=1, ls=':', hatch='')
poly(ax, ec_housings().intersection(box(150, -100, 200, -10)), color='#d8d8d8', ec='#888888', lw=0.6, alpha=0.7)
poly(ax, KEEP, color='#ffdddd', ec='red', lw=1, hatch='///')
poly(ax, box(XC - 12.4, -50.0, XC + 12.4, -28.7), color='#fff3c4', ec='#c79a00', lw=1.2, alpha=0.6)   # carrier
poly(ax, BODY, color='#3a6ea5', ec='k', lw=1, alpha=0.85)
poly(ax, RCPT, color='#bbbbbb', ec='k', lw=0.8)
poly(ax, ANT, color='red', ec='k'); poly(ax, BTN, color='orange', ec='k'); poly(ax, LED, color='lime', ec='k')
poly(ax, JST, color='none', ec='purple', lw=1, ls='--')
poly(ax, SCAN, color='#f0e0ff', ec='purple', lw=0.8)
for x, y in A_PINS: ax.add_patch(plt.Circle((x, y), 0.6, color='#c79a00'))
for x, y in B_PINS: ax.add_patch(plt.Circle((x, y), 0.6, color='#c79a00'))
for x, y in SW32: ax.add_patch(plt.Circle((x, y), 0.5, color='purple'))
T = lambda x, y, s, **k: ax.text(x, y, s, **{'fontsize': 9, **k})
T(XC, -39.0, 'XIAO\n(上向き)', color='white', ha='center', va='center', fontsize=11, weight='bold')
T(XC, -33.0, 'USB-C', ha='center', fontsize=8)
T(ANT.bounds[0] - 0.3, ANT.bounds[1] + 0.3, 'アンテナ', color='red', ha='right', weight='bold')
T(BTN.bounds[0] - 0.3, BTN.bounds[3] - 1.4, 'リセット', color='#b35c00', ha='right')
T(LED.bounds[2] + 0.4, LED.bounds[3] - 1.4, 'LED', color='green')
T(160.5, -40.5, '内側の腕に 1×9\n（ハウジングから 0.3 離す）', color='#8a6a00', ha='center')
T(XC + 13.2, -40.5, '外側の腕に 1×9\n（基板を約4mm\n外へ広げる）', color='#8a6a00', fontsize=8)
T(XC - 1.5, -53.0, 'U の底：アンテナの前は\n両面とも銅箔なし', color='red', ha='center', fontsize=8)
T(181.0, -57.3, 'JST（裏面）→ 手前/左へ移す', color='purple', ha='center', fontsize=8)
T(191.6, -55.0, '電源SW', color='purple', fontsize=8)
T(180.67, -78.0, '検知モジュール', color='purple', ha='center')
T(XC, -27.0, 'U字の切り欠き（後ろへ抜く）', color='#4a8a3c', ha='center', fontsize=8)
T(XC, -24.5, '中継基板（XIAO の下、PCB の裏）', color='#8a6a00', ha='center', fontsize=8)
ax.plot([XC, XC], [-95, -15], color='k', lw=0.6, ls='-.'); T(XC + 0.5, -93.5, '断面の位置', fontsize=8)
ax.set_xlim(150, 200); ax.set_ylim(-95, -14); ax.set_aspect('equal'); ax.grid(alpha=0.25)
ax.set_title('上から見た図（左手側、ケースの座標）', fontsize=13)

# ---------- sections
def section(ax, now):
    y0, y1 = -95, -14
    ys = [y0, y1]
    ax.fill_between(ys, [desk(y) for y in ys], CAV, color='#e6e6e6', ec='#999999', lw=0.6)               # bottom case below the cavity
    ax.add_patch(Rectangle((y0, -1.2), -60.01 - y0, 1.2, color='#9aa3ab'))                                 # plate (ends at y -60)
    ax.add_patch(Rectangle((-62.7, 3.9), -18.6 + 62.7, 2.5, color='#d2b48c', ec='#8b6b3c'))                # MCU cover (approx)
    ax.add_patch(Rectangle((-20.2, CAV), 2.0, 3.9 - CAV + 2.5, color='#e6e6e6', ec='#999999', lw=0.6))     # back wall (approx)
    pcb_y1 = -28.55 if now else -50.2
    ax.add_patch(Rectangle((y0, PCB_BOT), pcb_y1 - y0, PCB_T, color='#cfe8c9', ec='#4a8a3c'))
    ax.add_patch(Rectangle((-88.6, PCB_TOP + 4.2), 21.36, 1.6, color='#f0e0ff', ec='purple'))               # scan module board
    ax.add_patch(Rectangle((-58.05, PCB_BOT - 4.85), 7.0, 4.85, fc='none', ec='purple', ls='--'))          # JST (approx)
    z_x = PCB_TOP if now else CAR_TOP
    if not now:
        ax.add_patch(Rectangle((-50.0, CAR_TOP - CARRIER_T), 50.0 - 28.7, CARRIER_T, color='#fff3c4', ec='#c79a00'))
        ax.add_patch(Rectangle((ROW_Y[-1] - 1.27, CAR_TOP), ROW_Y[0] - ROW_Y[-1] + 2.54, SOCK_H, fc='none', ec='#c79a00', ls=':'))
        ax.text(-40.5, CAR_TOP + SOCK_H / 2 + 0.2, 'ソケット 4.2（U の両腕、断面の左右）', ha='center', fontsize=8, color='#8a6a00')
        ax.text(-40, CAR_TOP - CARRIER_T - 0.9, '中継基板', ha='center', fontsize=8, color='#8a6a00')
    ax.add_patch(Rectangle((-49.71, z_x), 21.0, XIAO_T, color='#3a6ea5', ec='k'))
    ax.add_patch(Rectangle((-34.56, z_x + XIAO_T), 7.35, RCPT_H, color='#bbbbbb', ec='k'))
    ax.add_patch(Rectangle((-49.41, z_x + XIAO_T), 1.6, 0.5, color='red'))
    zc = z_x + XIAO_T + RCPT_H / 2
    ax.add_patch(Rectangle((-20.2, zc - USB_H / 2), 2.0, USB_H, color='white', ec='#3a6ea5', ls='--'))
    ax.text(-17.6, zc, 'USB開口\n中心 %.1f' % zc, fontsize=8, va='center', color='#3a6ea5')
    ax.axhline(CAV, color='#999999', lw=0.6, ls=':'); ax.text(-94, CAV + 0.3, '空洞の床 %.2f' % CAV, fontsize=8, color='#777777')
    ax.text(-94, PCB_TOP + 0.3, 'PCB上面 %.2f' % PCB_TOP, fontsize=8, color='#4a8a3c')
    ax.text(-94, -1.0, 'プレート', fontsize=8, color='#555555')
    ax.text(-40, 6.8, 'MCUカバー', fontsize=8, ha='center', color='#8b6b3c')
    ax.text(-39.2, z_x + 0.3, 'XIAO', fontsize=8, ha='center', color='white', weight='bold')
    ax.set_xlim(y0, y1); ax.set_ylim(-20, 10); ax.set_aspect('equal'); ax.grid(alpha=0.25)
    ax.set_xlabel('y（後ろ →）'); ax.set_ylabel('z（プレート上面 = 0）')
ax1 = fig.add_subplot(gs[0, 1]); section(ax1, True); ax1.set_title('断面：いま（XIAO を PCB の上にじか付け）', fontsize=12)
ax2 = fig.add_subplot(gs[1, 1]); section(ax2, False)
ax2.set_title('断面：案（中継基板を PCB の裏から挿す・XIAO は U の中で上向き）', fontsize=12)
fig.suptitle('sage60 EC 左：XIAO 中継基板の設計レビュー（右手側は左右反転）', fontsize=15)
fig.tight_layout()
fig.savefig('../xiao_carrier_review.png', dpi=110)
print('USB centre now %.2f / proposal %.2f, carrier bottom %.2f vs cavity floor %.2f' % (
    PCB_TOP + XIAO_T + RCPT_H / 2, CAR_TOP + XIAO_T + RCPT_H / 2, CAR_TOP - CARRIER_T, CAV))
print('antenna MX', [round(v, 2) for v in ANT.bounds], 'button', [round(v, 2) for v in BTN.bounds], 'led', [round(v, 2) for v in LED.bounds])
