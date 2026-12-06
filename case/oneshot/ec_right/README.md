# EC 右 PCB（pcb/ec/right）の生成記録（2026-12-05、適用済み）

再実行すると上書き・二重になる。記録として残す。`S` は作業フォルダ（入力の json と途中の kicad_pcb を置く）。
KiCad 同梱の Python（pcbnew）で動かすもの: ecr_build / ecr_rip / ecr_dsn / geo / ecr_apply / trim / destub / destub2 / gndfix。
`case/venv/bin/python`（shapely・scipy、`case/` から）: newedge / e5 / router / drive。

1. `newedge.py S` … ec_main の外形を左右ミラーし、MX 右（`DX,DY` = 3.614, 24.113 だけずらす）の手前側（トラックボール側）と継いだ外形 → `ecr_edges.json`。`C = 245.84`（x_r = C − x）。
2. `ecr_build.py S out` … ec_main の銅（配線・ゾーン）をミラー、電極パッドは位置と角度をミラー、実部品（U1/U2/Bluetooth1/SW32）はミラーせず courtyard が合う向きに置き直す。SW24/SW25（外側の親指）を削除、J1（PMW3610）は MX 右から同じ位置へ、外形を差し替え（stage1）。
3. `e5.py` … E5 の取付穴の移し先を探した探索（書き換えなし）。E5 はトラックボールの下に来るので廃止し、次の ecr_rip で H5 を削除（ネジ 5 本）。
4. `ecr_rip.py S in out` … ミラーで壊れた配線（MCU 周り、外形外、ボールを通っていた前列の束、ROW4）と H5 を外す（stage2）。
5. `ecr_dsn.py in out dsn` … U2 に SCLK/CS/SDIO/MOTION/3.3V を割り当て（stage3）。
6. `geo.py` で銅を json に → `drive.py S`（`router.py` = 自作の 2 層グリッドルーター、失敗したネットを先頭に回して最大 10 回）→ `routes.json`。
7. `ecr_apply.py` で配線を追加 → `trim.py` / `destub*.py` で宙に浮いた端を削る → `gndfix.py`（SW22 のガードに GND ビア、U1 pad11 をベタ接続）。
8. `drc.sh board S` … DRC。結果: 未接続 0、残りは XIAO の BAT/GND パッドのエッジ間隔 2 件（左と同じ）。
