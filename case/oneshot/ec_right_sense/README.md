# EC 右 PCB：検知線の近くを通る配線の引き直し（2026-12-14、適用済み）

ADC で読む線（COL、アンプ入力の DISCHARGE）の近くを、読み取り中に切り替わる線（ROW、トラックボールの SPI）が並走していた 3 か所を引き直した。

| 場所 | 前（並走の長さ: 隙間 0.45 mm 未満 / 1 mm 未満） | 後 |
|---|---|---|
| COL0 と SDIO（ボールの手前、F.Cu y≈120） | 5.0 / 17.2 mm | 0 / 0 |
| COL2 と ROW3（F.Cu y≈101〜105） | 13.4 / 32.6 mm | 0 / 1.9 mm |
| DISCHARGE と XIAO の ROW の THT パッド（B.Cu x≈62.4） | 2.7 / 9.6 mm | 0 / 0.5 mm |

DRC は元と同じ（未接続 0、残りは XIAO の BAT/GND パッドのエッジ間隔 2 件）。

`S` は作業フォルダ。途中の `*.kicad_pcb` には同じ名前の `*.kicad_pro`（`pcb/ec/right/ec_right.kicad_pro` のコピー）を置くこと。ないと LoadBoard が既定のルールでベタを塗り、GND が切れる。

1. `rip.py ec_right.kicad_pcb S/s1.kicad_pcb` … 3 か所を外す（KiCad の python）
2. `../ec_right/geo.py S/s1.kicad_pcb S/geo1.json`
3. `SENSE_EXTRA=1.0 NOGND=1 venv/bin/python oneshot/ec_right/router.py S/geo1.json oneshot/ec_right/ecr_edges.json S/routes.json DISCHARGE,ROW3,SDIO`（`case/` から）
   - `SENSE_EXTRA`: 検知線と切り替わる線のあいだを通常より 1 mm 多く空ける。禁止ではなくコスト（`SENSE_COST`、既定 20）にしている。XIAO のパッドは 2.54 mm ピッチなので、禁止にするとパッドから出られない。
   - `NOGND`: 元の手順の「J1 の GND をつなぐ」を再実行しない。
4. `../ec_right/ecr_apply.py S S/s2.kicad_pcb S/s1.kicad_pcb S/routes.json` → `trim.py` → `destub.py` → `drc.sh`
5. `via2track.py S/s4.kicad_pcb S/drc_x.json S/s5.kicad_pcb` … 片側の層にしかつながらなくなった古いビア（ROW3 の 101.334, 103.795）をその層の配線に置き換える。

そのまま残したもの（どちらも小さく、1 キーの無押下値が少し上がるだけでキャリブレーションで吸収できる）:
- COL4 と ROW4 が反対の層で重なる約 16 mm（U1 の下の斜めの束）。1.6 mm 離れていて周りは GND ベタなので 0.1 pF 未満、ずれは約 0.1 V。
- COL4 と SDIO が 0.85 mm ピッチで約 5 mm。約 80 mV。
- ここを引き直すと狭い通路の GND ベタが切れたので、見送った。
