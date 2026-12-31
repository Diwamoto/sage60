# EC 左右 PCB：プレートにネジ留めする形へ（2026-12-30、適用済み）

耳（上ケースへのネジ留め）をやめ、MX と同じガスケットマウントにするための改造。再実行しない（記録）。

- 外形 = MX の PCB と同じ（耳なし、磁石の切り欠きあり）。右は MX の J1 の舌だけ無い。
- 古い取付穴（H1〜）を消し、M2 の通し穴 φ2.2 を 11 か所（`case/ec_gasket_plate.py` の `SCREWS`。プレートのタップ穴と同じ一覧）。
- 穴とネジ頭に当たる配線だけ切ってつなぎ直した。表: 穴の縁から 0.25 以上、裏: ネジ頭 φ4 の外（GND ベタは頭の下にあってよい）。

| | 左 | 右 |
|---|---|---|
| 切った配線・ビア | ROW0〜4 の 39 | ROW0〜3・COL2・COL3 の 33 |
| 未接続 | 0 | 0 |
| DRC の件数（前 → 後） | 32 → 32 | 37 → 37 |
| ネジ頭 φ4 から裏の配線まで（最小） | 0.13 mm | 0.13 mm |
| 検知線（COL）の 1 mm 以内を並走する ROW / SPI | 0 → 0 mm | 20.5 → 19.8 mm |

DRC のエラーは左右とも XIAO の BAT/GND パッドのエッジ間隔 2 件だけ（前と同じ）。

`W` は作業フォルダ。`s0.kicad_pcb`（改造前の基板）、`s0`〜`s5.kicad_pro`（基板の `.kicad_pro` のコピー）、`fp-lib-table` / `sym-lib-table`、`drc0.json`（改造前の DRC、`kicad-cli pcb drc --format json --all-track-errors`）を置く。

```powershell
./case/venv/Scripts/python.exe case/oneshot/ec_gasket/run.py left W     # 約3分。右は right。結果は W/s5.kicad_pcb と W/drc5.json
```
`board.py`（外形・穴・配線を切る）→ `../ec_right/` の `geo` → `router`（scipy が要る。`requirements.txt` には入っていない）→ `ecr_apply` → `trim` → `destub` → DRC → `tidy.py`（新しく浮いた切れ端が無くなるまで）。

改造前の基板と発注データは `pcb/ec/*/production/*_old_ears_*`（git の管理外）。