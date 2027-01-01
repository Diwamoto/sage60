# sage60 ケース生成スクリプト（左右）

Fusion の `sage60_case`（左右・MX/ロープロ共用、切り替えは stage0 から作り直し。下ケース＋上ケース MOCK_A。A案で確定）をKiCadから作り直す。
設計の前提とルールは `.claude/skills/sage60-case/SKILL.md`。

## 手順
Windows で動かす（2026-12-23〜）。コマンドは `case/` の PowerShell から。KiCad の場所は既定で `C:/Program Files/KiCad/10.0`、違うときは環境変数 `KICAD_ROOT`。
```powershell
# Docker でも可: docker build -t sage60-case . && docker run --rm -v "$PWD/..":/w -w /w/case sage60-case python make_right.py
& "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe" -m venv venv   # 初回のみ
./venv/Scripts/python.exe -m pip install --require-hashes --only-binary :all: -r requirements.txt   # 初回のみ
./venv/Scripts/python.exe -m pip install --require-hashes --only-binary :all: -r requirements-debug.txt   # 任意: *_geo.png が要るときだけ（matplotlib）
./venv/Scripts/python.exe make_left.py      # left_spec.json  (+ left_geo.png で確認)
./venv/Scripts/python.exe make_right.py     # right_spec.json, tb_placed.stl (+ right_geo.png)
./venv/Scripts/python.exe make_ec.py       # EC 左（東プレ）の平面だけ: left_ec_spec.json (+ left_ec_geo.png)。MX 左の外形を EC_GROW 広げ、PCB を上ケースのボスに M2 で留める
./venv/Scripts/python.exe ec_dummy_pcb.py  # EC 左のダミーPCB（外形＋M2穴＋XIAO・読み取りモジュールの箱）-> production/case_print/sage60_left_ec_dummy_pcb.3mf（make_ec.py の後）
& "C:/Program Files/KiCad/10.0/bin/python.exe" ec_plate_step.py  # EC プレートの板金発注用 STEP（1.2mm）: production/plate/ec_{left,right}_plate.dxf -> .step（make_ec.py の後）
./venv/Scripts/python.exe ec_gasket_plate.py  # EC プレート（ガスケットマウント版、2026-12-30）: MX プレートの外形＋東プレの穴＋M2 タップ11か所（SCREWS）-> production/plate/ec_{left,right}_gasket_plate.{dxf,pdf}（pdf はねじの指示を書いた図面）、ec_gasket_plate.png。STEP は続けて KiCad の python で `ec_plate_step.py left_gasket right_gasket`
./venv/Scripts/python.exe make_checkpts.py  # 干渉チェック用の点
./venv/Scripts/python.exe pcb_step.py       # models/{left,right}{,_lp}_pcb.step（PCB＋部品＋スイッチ＋キーキャップ。KiCadが変わったら）
```
Fusion（fusion-mcp の script 実行）で、左右それぞれ順に:
```python
import os
root = os.path.expanduser('~/Projects/sage60')                     # リポジトリの場所（ROOT を渡さないときの既定も同じ）
def run(c):
    for st in ['stage0', 'stage1', 'stage2', 'stage3', 'stage5']:   # 右は 'stage4' も（stage5 の前）と 'stage6'（最後）
        g = {'SIDE': 'left', 'ROOT': root}                          # 'right'
        exec(open(root + '/case/fusion/%s.py' % st, encoding='utf-8').read(), g)
        g['run'](c)
```
- stage0: ドキュメントのタイムラインとユーザーパラメータを全部消して作り直す（保存済みの版は履歴に残る）
- stage1: 平面とスケッチ / stage2: 下ケース（右はトラックボールのポケット・磁石穴・参照メッシュも）/ stage3: 上ケース MOCK_A（A案） / stage4: 右だけ、トラックボール奥の床と上ケースの切り欠き、手前の枠の天面を `tb_front_drop` 下げる / stage6: 右だけ、J1_REF（センサー基板・J1 の丸ピンソケットとL字ヘッダの箱。J1 は x 166.64、細ピンのL字ヘッダ PHA-1x40RG のピンを 2.5 に切ってソケットに突き当て）/ stage5: PCB_REF（PCB＋部品のSTEP。PCB上面を −(plate_t+pcb_gap) に置く。モックの画像は必ずこれを入れて撮る）
- 最後に `fusion/check.py` で干渉チェック（PCB・プレート・トラックボールケース・USBプラグの通り道・上下の重なり。全部0になること）
- CNC の加工性は `fusion/machinability.py`（globals に `SIDE`、ロープロは `LP`）。アンダーカット・鋭い内角・R と深さ（R ≥ H/10+0.5）・穴の深さ・肉厚 0.8 を B-Rep で調べ、`cnc_<side><sfx>.json` に書く。全部0になること（2026-10-05〜）

## ロープロファイル版（Choc、2026-10-03〜）
同じPCB（フットプリントが MX/Choc 両対応）に Choc を載せる薄型ケース。Fusion のドキュメントは MX と同じ `sage60_case`（`LP=True` で stage0 から作り直す）。
```sh
$env:SAGE60_LP = '1'
./venv/Scripts/python.exe make_left.py    # left_lp_spec.json, left_lp_geo.png
./venv/Scripts/python.exe make_right.py   # right_lp_spec.json, tb_placed_lp.stl
Remove-Item Env:SAGE60_LP         # 通常版に戻す
```
Fusion では exec の globals に `'LP': True` を足す（`{'SIDE': 'left', 'LP': True}`）。check.py も `{'LP': True}`（片側だけなら `'SIDES': ('left',)`）。
サイト（`site/`）の 3D モデルは `./venv/Scripts/python.exe site/build_models.py` で `production/` と KiCad から作る。形を変えたら 3MF を書き出し直してから流す。Docs の基板写真・図面・`img/boards.json`（引き出し線の座標）は `site/build_figs.py` で作る（基板だけなら `boards mx_left` のように名前を渡す）。トラックボールケース（GPL-3.0）は `site/models/` に置かず、ページが fork から取得する。`main` に push すると GitHub Pages に公開される（`.github/workflows/pages.yml`）。
平面の差分は `casegeo.py` の `LP` 分岐（CASE_OFF 3.5 / clr 0.2 / wall 1.5 / open_clr 0.5 / Zスタック）、高さ方向は `fusion/stage0.py` の `LP_PARAMS`。

## EC（東プレ）のケース（2026-12-30〜）
ケースと MCU カバーは MX と同じもの（2026-12-30 に MX の内側キーをやめ、上ケースも共通になった）。書き出しも MX のものを使う。
EC の基板・部品との干渉を見るときだけ、Fusion の exec の globals に `'EC_TOP': True` を足して stage5 と検査を流す。`make_left.py` / `make_right.py` は、共通の上ケースと EC のキーキャップ・読み取りモジュールの隙間も確かめる（`ec_gasket_plate.check_top`）。
`'EC': True` と `make_ec.py` / `make_ec_right.py` は廃止した耳＋ボスの構造。`casegeo.py` の MCU まわりが変わったので、今流しても当時の形にはならない（要るときはコミット 5001468 で流す）。`foam_dxf.py` の `left_ec` のフォームもこの古い構造のもので、今のケースには合わない。
- 基板モデルは `pcb_step.py left_ec right_ec`（EC の座標のまま出し、stage5 が MX の座標へずらす）。
- 検査も同じ（`check.py`・`check_parts.py`・`check_sink.py`・`machinability.py` に `EC_TOP`）。右の `check_sink` は J2（JST SH、付けない）だけが床に当たる。それ以外は 0。stage6 の J1 のヘッダは EC には無い（ケーブル）。
- スイッチの形は Fusion の `ec-switch`（自作のハウジング＋MX 軸スライダー、読み取り専用で保管）。`fusion/ec_switch.py` が `models/ec_switch.{step,stl}` に書き出し、stage5 とサイトのモデルが使う。つばは 18.5 角に簡略化してあるが、Bit Trade One の図面（ADELCPS、btoshop.jp/products/adelcps の Housing.pdf）では 18.50（プレート穴 14.6 の向き）× 18.10（14 の向き。寸法の記入は無く図面の線から）、角 R2.85。M2 の軸との隙間は 0.07〜0.10（KiCad の OEM モデル 18.6 × 18.2 R3.2 で 0.14〜0.16）で、ネジ位置はそのまま。東プレ純正の図面は見つからない。
- プレート下面〜基板上面は 4.50（2027-01-01、ユーザー「BTO版でいいよとりあえず」）：同図面の つば 3.90＋脚 0.60。前は OEM モデルと custom-topre-guide の 4.76。`make_ec.EC_PCB_GAP`・`stage5.py`・`check.py`・`pcb_step.py`・`build_models.py`・`ec_dome.py` に同じ値があるので、変えるときは全部直す。
- ラバードームと円錐バネは `ec_dome.py` が Bit Trade One の図面（btoshop.jp/products/adelcpru の rubber.pdf、adelcps の spring.pdf）から起こす見た目用（`models/ec_dome.stl`・`ec_spring.stl`、サイトの EC モデルに使う）。ドームは全高 7.11・裾 φ13・上 φ7・シート 0.5。売り物はフルサイズ 1 枚のシートで、1 キーごとの正方形（18.3 角）に切って縁をハウジングに押さえさせる想定。成形の型には使えない。
- 静止時のドームの上の遊び：BTO のプランジャーで 0.24（静音リングが入る所）、`ec-switch` のスライダーだと 0.45。BTO のプランジャーは MX 軸（十字 3.95）なので、そのまま MX のキーキャップが付く。
- `export_3mf.py` と `export_step.py` は stage5 より前に流す（基板モデルがあると 1 ファイル 3 分、無ければ 1 秒）。

## プレートの3MF（試作プリント用）
```sh
./venv/Scripts/python.exe plate_3mf.py      # production/plate/sage60_{left,right}_plate.3mf（左右別プレート 1.2mm、MX / Choc v2 共通。`production/plate/mx_{left,right}_plate.dxf` を Python で押し出す）
./venv/Scripts/python.exe mcu_cover_3mf.py  # production/case_print/sage60{,_lp}_cover.3mf（左右まとめて1ファイル。MCU カバーの3Dプリント代替。DXF と同じ spec から押し出し＋裏の φ8.2×0.6 凹み）
# ケース: Fusion で fusion/export_3mf.py を exec（globals SIDE / LP）→ production/case_print/sage60_<side>{,_lp}_{bottom,top,cover}.3mf（モデルの向きのまま。上ケースはスライサーで裏返す）
```

## Python の依存
直接依存は `requirements.in`（numpy / shapely / manifold3d）と `requirements-debug.in`（matplotlib）に書き、`requirements*.txt` に推移的依存までバージョンとハッシュを固定する。Python は 3.14（3.15 には固定版の shapely / manifold3d の wheel がない）。`fusion/` は Fusion 内蔵の Python、`oneshot/centre_reroute.py` は KiCad の Python で動くので対象外。

上げるときは pip-tools（venv には入れない）で、この順に作り直す:
```sh
pip-compile --generate-hashes --strip-extras --upgrade-package <パッケージ> requirements.in
pip-compile --generate-hashes --strip-extras requirements-debug.in
```
数値の丸めで形状が変わりうるので、上げたら `make_left.py` / `make_right.py` を通常版と `SAGE60_LP=1` で流し、`*_spec.json` の差分（`git diff`）を確認してから発注データに使う。

## 形を決めている数値
`casegeo.py` の先頭（外形オフセット、角R、壁、磁石、ゴム足、USB、スライドスイッチ）と `make_right.py` の先頭（トラックボール）。
Fusion のユーザーパラメータで動くのは高さ方向と穴径など。平面形状はPythonで計算してスケッチに焼き込むので、外形を変えたらスクリプトから作り直す。

## トラックボールケース
`trackball/README.md`（元データ・改造版・出典とライセンス）。

## pcb_step.py
基板の 3D モデルは `${KIPRJMOD}/../../../case/models/` と KiCad 標準ライブラリを指す（2026-12-23 に他人の環境のパスから直した）。一時コピーでは `${KIPRJMOD}` が変わるので、`models/` のパスを絶対パスにして `kicad-cli pcb export step` する。KiCad のファイルは変えない。
- `models/XIAO-nRF52840 v15.step`（Seeed 公式）と `models/Kailh-CherryMX-Socket.step`（foostan/kbd）はコピーして置いてある。
- XIAO の offset z は左右とも 0.381（左は 6 で5.6mm 浮いていた）。右と EC は XIAO 5種のモデルが重なっていたので nRF52840 だけ残した（2026-12-23）。
- 実物の XIAO は基板1.2mm＋はんだで0.17mm 浮くので `xiao_t` は 1.4（1.0 だと MX でレセプタクルが穴の上端に0.05mm 当たっていた。2026-10-03）。
- スイッチ（`models/cherry_mx.step`、`models/kailh_choc.step`。どちらも foostan/kbd、原点はPCB上面）とキーキャップ（`models/keycap_{mx,lp}.step`、`fusion/keycap.py` で作る簡易形状）を各スイッチのフットプリントに足す。キーキャップの下端はプレート上面＋6.0（MX）／＋3.3（ロープロ）。
- 干渉チェックは `fusion/check_parts.py`（globals に `SIDE` / `LP`。キーキャップは押し込んだ状態も見る）。
- MX は `fusion/check_sink.py`（globals に `SIDE`）で、PCB と全部品をガスケットの分（0.5 / 1.0 / 1.5）沈めても、ケースにもバッテリーにも当たらないことを見る。

## mcu_cover_dxf.py
MCU カバー（ウォルナット）の発注用 DXF を `production/mcu_cover/sage60_{left,right}{,_lp}_mcu_cover.dxf` に書き出す（make_left.py / make_right.py の spec の `MCU_COVER` から。mm、上から見た Fusion の XY、レイヤー 0 が外形（貫通）、`RECESS_UNDERSIDE_0.6` が裏の φ8.2×深さ0.6 の凹み（φ8×0.5 の鉄の円板。カバーは上ケースの φ6×3 磁石で留める、2026-10-24。2026-12-30 から2か所）。厚さは MX 3.0 / ロープロ 2.5。

## oneshot/centre_hole.py / centre_reroute.py
一回限り（2026-10-14 適用済み）。KiCad の Python（`C:/Program Files/KiCad/10.0/bin/python.exe`）で動かす。numpy と shapely はその Python 用に `kicad_site/` へ入れる（`<KiCad python> -m pip install --target kicad_site numpy shapely`）。
- `centre_hole.py`：スイッチの中心穴 φ4.1→φ5（Choc v2）。`centre_reroute.py <pcb> [--dry]`：穴のクリアランスに入った配線を引き直す（右は `REVERSE=1`。左右とも HEAD のPCBから `centre_hole.py` → これ、で同じ結果になる）。

## oneshot/（mag_notch.py / tongue_*.py / j1_thin_pin.py / notch_fillet.py）
`oneshot/` は PCB・プレートを直接書き換えた一回限りのスクリプト（記録として残す）。いずれも（2026-10-03〜04 に適用済み。再実行すると二重に入る／tongue_edge は assert で止まる）。
- `mag_notch.py`：左 PCB・左プレート・右プレート（鏡像）の右下の縁に、φ6 磁石の柱用の半円の切り欠きを入れる（中心は `casegeo.MAG_NOTCH`）。左 PCB の ROW4 は先に手で引き直してある。
- `j1_stock.py`（2026-11-01 適用済み）：右 PCB の J1 のフットプリントとシンボルを、roBa のもの（GPL-3.0）から KiCad 標準へ。パッドの位置と結線は変えない。
- `sclk_corners.py`（2026-11-01 適用済み）：右 PCB の SCLK の45°の折り返しと行き止まり、COL4 / Net-(D28-A) / ROW4 の鋭角と重なりをなくし、センサー配線の近くと舌に GND ビアを13個追加。適用後に `kicad-cli pcb drc --refill-zones --save-board`。
- `tongue_golden.py`（2026-11-01 適用済み）：右 PCB の J1 の舌を J1 の軸（x 166.64）で左右対称に。幅 6.48、長さ = 幅×φ³、先端は半円、根元 R = 半幅/φ。新しい外形は元の内側。SDIO / MOTION は左の F.Cu、SCLK は左・CS / 3.3V は右の B.Cu で、舌の信号ビアは無し。適用後に `kicad-cli pcb drc --refill-zones --save-board`。
- `xiao_own.py`（2026-11-01 適用済み）：`mx/right` と `ec/main` の XIAO のフットプリントとシンボルを、Seeed のもの（CC BY-SA 4.0）から自作（`pcb/modules/`）へ。銅箔・穴・切り抜きは同じで、シルクとシンボルの本体が変わる。
- `j1_thin_pin.py`（2026-10-29）：右 PCB の J1 を細ピンのL字ヘッダ用に x 166.64 へ。丸ピンソケットの胴が当たる舌の左下を x 163.4 まで削り、SDIO / MOTION を引き直し。適用後に `kicad-cli pcb drc --refill-zones --save-board`。
- `tongue_trim.py`（2026-10-06）：右 PCB の J1 の舌の左の辺を 158.9→159.9（センサー基板との隙間）。SDIO / MOTION を J1 の右側へ引き直し（MOTION はビアで裏面）、GND のステッチビアを2つ。適用後に `kicad-cli pcb drc --refill-zones --save-board`。
- `tongue_edge.py`：右 PCB の J1 の舌の左の辺を x 158.0→158.9 にして、トラックボールケースの脚の腕を避ける（0.49mm 重なり→0.36mm の隙間）。舌に沿う SDIO / MOTION の配線も0.32右へ。

## oneshot/ec_ears.py
EC 左 PCB（`pcb/ec/main`）に、上ケースへ M2 で留める耳4か所と M2 の穴6か所（H1〜H6）を入れた一回限りのスクリプト（2026-11-24 適用済み。再実行すると二重に入る）。KiCad の Python で動かし、あと `kicad-cli pcb drc --refill-zones --save-board`。耳は縁に垂直な幅8の長方形＋R4の半円（付け根 R1.5）。E1 は段差の上の辺を左へ伸ばした形、角の E3・E4 は縁から円へ直線で伸ばす（へこみ無し）。Edge.Cuts は元の線・円弧を残し、耳のまわりだけ線と円弧で描き直す。kicad-cli は起動時のフォルダ読み込みで止まることがあるので、ゾーンの塗り直しは KiCad の Python（`pcbnew.ZONE_FILLER`）でもできる。

## oneshot/inner_keys.py / inner_keys_plate.py
MX の親指内側の 2 キー（SW29・SW30 と D29・D30、配線、右の回路図のシンボル）と、左右プレートのその穴を消した一回限りのスクリプト（2026-12-30 適用済み）。外形・ネジ・ほかの配線は変えていない。前の基板とプレートも、内側の 2 か所に何も付けなければ今のケースで使える。

## oneshot/ec_right/
EC 右 PCB（`pcb/ec/right`）を ec_main のミラー＋MX 右の手前から作った一回限りのスクリプト一式（2026-12-05 適用済み）。順番と使う Python は同じフォルダの `README.md`。

## oneshot/ec_gasket/
EC 左右 PCB の耳を取り、プレートへの M2 の穴 11 か所を開けた一回限りのスクリプト（2026-12-30 適用済み）。順番と結果は同じフォルダの `README.md`。上の `ec_ears.py` の耳はこれで無くなった。

## oneshot/shorten_tabs.py
プレートのタブを5→2.5mmにした一回限りのスクリプト（2026-10-02に適用済み。再実行するとさらに短くなる）。2026-10-09 に `cut -0.9 keep 1.2` で 2.5→3.4mm に伸ばした（適用済み）。
