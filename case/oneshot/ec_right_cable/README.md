# EC 右 PCB：センサー基板をケーブルでつなぐ（2026-12-29、適用済み）

J1（センサー基板と直結するピンヘッダ）と、そのための外形の舌をやめ、XIAO の裏から 6 本線のケーブルでつなぐ。
理由: トラックボールの配線（SPI 4 本と 3.3V）が基板を端から端まで通り、検知線の近くも走っていた。

- **J3**（本命、2026-12-29 ユーザー「スルーホールがいい」）: XIAO の真下のメッキ穴 6 個（2 列 × 3、2.4 × 2.54、穴 0.9）。線を裏から差してはんだ付けする。線の先は表に出さない（XIAO の底に当たる）。
- **J2**（任意、付けなくてよい）: JST SH 6 ピン横向き `SM06B-SRSS-TB(LF)(SN)` のランド。同じ信号。SH は表面実装だけ。付けるなら高さ 2.9〜2.95、下ケースの床まで 0.49。固定用の 2 つのランドはどこにもつながない。
- **並び**: J3 は穴の USB 側の印字が信号名: 奥の列（スイッチ側）CS / 3V / MO、手前の列 SD / G / CK。J2 は USB 側から CS / SDIO / GND / 3.3V / SCLK / MOTION。
  センサー基板の 7 穴は 1 SCLK, 2 CS, 3 GND, 4 3.3V, 5 空き, 6 SDIO, 7 MOTION。線は信号名で合わせる。
- XIAO のピン割り当ては前と同じ（ファームの変更なし）。

| | 前 | 後 |
|---|---|---|
| 配線の合計 | 3178 mm | 2196 mm |
| COL の 1 mm 以内を並走する SPI | COL4-SDIO 7.1、COL5-SDIO 1.4、COL0-SCLK 1.0 mm | 0 |
| DRC | 未接続 0、XIAO の BAT/GND パッドのエッジ間隔 2 件 | 同じ |

`S` は作業フォルダ。途中の `*.kicad_pcb` には同じ名前の `*.kicad_pro` を置く（`../ec_right_sense/README.md`）。

1. `cable.py ec_right.kicad_pcb S/s1.kicad_pcb <Connector_JST.pretty> <J3 の保存先 .pretty>` … J1・舌・長い配線を外し、J2 / J3 と XIAO の左側の配線を置く（KiCad の python）
2. `../ec_right/geo.py` → 新しい外形を `{"poly": [...]}` の json に（`casegeo.outline`、y は KiCad の向き）
3. `SENSE_EXTRA=1.0 NOGND=1 SENS_NETS=ADC ... ../ec_right/router.py S/geo1.json S/edges1.json S/routes.json 3.3V,SCLK,ROW3,ROW1,ROW0`（scipy が要る。`requirements.txt` には入っていない）
4. `../ec_right/ecr_apply.py` → `trim.py` → `destub.py` → DRC
