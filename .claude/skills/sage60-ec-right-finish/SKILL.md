---
name: sage60-ec-right-finish
description: sage60 EC（Topre）右＋トラックボールの残り作業を1タスクずつ進める手順書。「EC右の続き」「EC右を仕上げて」「ec right finish」と言われたら使う。下の TODO を上から1つだけ実行し、終わったらチェックを付けて止まる（コンテキスト節約のため1回1タスク）。
---

# EC右 仕上げ（1回1タスク）

**進め方**: 下の「TODO」で最初の未完了 `[ ]` を1つだけ実行 → 結果を `[x]` にして一行メモを残す → 次のタスク名を伝えて止まる。複数やらない。
先に `.claude/skills/sage60-case/SKILL.md` と memory（sage60-cnc-priority, sage60-ec-case, fusion-mcp）を読む。

## 共通ルール
- JLCCNC 加工ルール最優先（machinability.py 全0）。形状は Python で計算 → Fusion で再構築（stage0 はドキュメントを消す）。
- 画像は PCB・部品・キーキャップ込み。**Fusion ドキュメントは保存しない。commit もユーザーが言うまでしない。**ユーザー情報（メール等）は外に出さない。
- 判断が要るときは AskUserQuestion。
- 他セッションが編集中のファイルは触る前に聞く: `case/make_right.py`, `case/right_spec.json`, `case/trackball/tb_collar.py`, `case/site/tune.html`, `firmware/**`（sage60_ec.keymap / *.conf など）。読むのは自由。
- Python: `case/venv/bin/python`（shapely 等）。KiCad は `/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3`（Delete を使う、反復中に消さない。kicad-cli は `KICAD_DOCUMENTS_HOME` が要る）。
- Fusion: MCP `http://127.0.0.1:27182/mcp`（skill fusion-mcp）。スクラッチは scratchpad ディレクトリ。リポジトリの geo.py を隠さないよう、リポジトリを import する scratch は `py/` に置き `PYTHONPATH=.` で `case/` から実行。

## 現状（2026-12-05 時点）
- **基板**: `pcb/ec/right/ec_right.kicad_pcb` 完成（26キー、DRC 未接続0、残りは XIAO の BAT/GND パッドのエッジ間隔 2 件のみ＝左と同じ）。
- **ケース**: `case/make_ec_right.py`（make_right のトラックボール部＋make_ec の構造）→ `right_ec_spec.json`。Fusion: stage0〜4, ec_ref, stage6 を `{'SIDE':'right','EC':True}` で実行済み。machinability は right_bottom / MOCK_A とも全0。
  - 干渉チェック: bottom∩top 0、トラックボールメッシュ頂点は両ケース内に0。トラックボールの脚は問題なし（T1：本体の底面 484 mm² が全部ポケットの床の上）。
  - 3MF 出力済み: `production/case_print/sage60_right_ec_{bottom,top,cover}.3mf`（※T1 の修正後に出し直し）。
  - 画像（scratchpad）: ecr_full.png / ecr_open.png / ecr_tb.png（T1 の修正後に撮り直し）。
- **ファーム**: 追加済み = `sage60_ec.dtsi` に `trackball_split`（zmk,input-split）、`sage60_ec_right.overlay` を新基板用に全面書き換え（左と同じマトリクスピン、ROW4 は COL5/COL4 のみ＝`strobe-input-masks BIT(2..5)`、PMW3610 は SCLK P1.15 / SDIO P0.19 / CS P0.15 / MOTION P1.01、spi2、`invert-y`）。**ビルド未確認**。
- 設計の要点: ネジ5本（E5 は廃止＝トラックボール下）、キー26（外側親指2つ無し、EC に内側キー無し）、トラックボールは PCB に追従して MX より 0.96 低い（EC_DZ）、TB 磁石穴は座面と面一（`tb_mag_h = mag_t`）、右の MCU 磁石は 1.0 前方へ、親指アクセスの床は PCB 上の −3.7 のフィル。

## TODO

- [x] **T1 トラックボールの脚が宙に浮く問題**（形の変更なし、下の完了メモ）
  - 症状: TB_SEAT(−9.96) の脚 16 点中 7 点だけが下ケースに乗る（`feet supported 7/20`）。ポケット（TB_POCKET）の床が −13.01 で、座面より 3.05 深い。MX 右は座面＝ポケット底のはず。
  - 調べる: `stage2.py:68` `TB_POCKET_CUT … to=pl('TB_SEAT')` と `TB_MAG_CUT`。EC では下ケース底（DESK_PLANE −13.4）まで平らな床で、ポケットが TB_SEAT まで彫れていない／彫った後に別の cut（CAVITY_CUT・BOTTOM_LOWER_CUT）で広く掘れている可能性。実測: (142.7,−113.0) の真下は −13.01 まで空き、(148.41,−111.48) だけ −10.01 に床。
  - 期待: 足の接地点（`tb_placed_ec.stl` の最下面頂点 20 点）が全て下ケースに乗る、または MX 右と同じ判定（`fusion/check.py:65` の feet supported）で足りる。足の下の肉厚（0.8 以上）と machinability 全0 を維持。
  - 確認: scratchpad の `fz/ecr_check.py`（干渉＋脚）と `fz/floor.py`（床の高さ）を再利用。`make_ec_right.extra` の `TB_POCKET` 修正（touch fix）が原因の可能性もある。
  - 直したら Fusion を stage0〜6 で再構築 → 干渉・CNC を再実行。

- [x] **T2 干渉チェックの最終実行**
  - EC_REF（PCB/ハウジング/キーキャップ/スキャンモジュール）・J1_REF・MCU_COVER と right_bottom / MOCK_A の重なりが 0。`fz/ecr_check.py`（出力は 0 のものは出ない）。

- [x] **T3 3MF 出し直し＋画像**
  - `export_3mf.py` を `{'SIDE':'right','EC':True}` で実行 → `production/case_print/sage60_right_ec_{bottom,top,cover}.3mf`。
  - 画像: scratchpad の `fz/shot_r.py`（EC_REF + J1_REF + トラックボールメッシュ + キーキャップ。`TB_EC` メッシュ追加済みなら再利用）で ecr_full / ecr_open / ecr_tb を撮り、ユーザーに見せる（SendUserFile）。

- [x] **T4 ファーム：EC右の conf**（ユーザー承認済み＝MX 同等で編集してよい）
  - `sage60_ec_right.conf`: `CONFIG_SPI=y` `CONFIG_INPUT=y` `CONFIG_PMW3610_ALT=y` `CONFIG_ZMK_POINTING=y` `CONFIG_ZMK_INPUT_SPLIT_MSG_QUEUE_SIZE=128` を追加（`sage60/sage60_right.conf` を参照）。EC は ZMK_SLEEP を使わない（既存コメントのとおり）。別セッションの差分（BLE 設定）は残す。

- [x] **T5 ファーム：EC左（セントラル）のトラックボール処理**
  - `sage60_ec_left.overlay` に `sage60/sage60_left.overlay` と同じ `trackball_rot` / `sage60_scroll` / `sage60_gesture` / `mouse_gate` / `trackball_listener` / `uart-tap`（`zmk,studio-rpc-uart`）を追加。`sage60_ec_left.conf` に POINTING、USB CDC ACM 一式、`INPUT_THREAD_STACK_SIZE=2048` など `sage60_left.conf` と同じものを追加（EC 左は `snippet: studio-rpc-usb-uart` を使っているので、**重複する Studio 経路の扱いを build.yaml と照合**。必要なら AskUserQuestion）。
  - `rotate/` モジュール（input_rotate.c 等）は EC でも使えるか確認（CMake/Kconfig は共通）。`sage60_ec_left` の `ZMK_SPLIT_ROLE_CENTRAL` はそのまま。

- [x] **T6 ファーム：EC keymap にマウスレイヤー**
  - `sage60_ec.keymap` に MOUSE / SCROLL / GESTURE レイヤーとクリック（`&mkp`）を追加（`sage60/sage60.keymap` を参照、`&ind_bat` は除く）。EC の物理配列は 28 キー/半分 → **右は 26 キー**なので、右の `RC(4,6)` `RC(4,7)` `RC(4,8)` `RC(4,9)` の割り当てと `sage60_ec.dtsi` の `default_transform` / `physical_layout`（右の親指が COL5・COL4 の 2 キーだけ）を実機配置に合わせて直す。左右で同じ dtsi を共有しているので、右だけ `&default_transform` の map と layout を上書きするか、左右 keymap で `&none` にする（最小は keymap 側で `&none`）。
  - `zip_temp_layer excluded-positions` の位置番号は EC のキー位置に合わせて作り直す。

- [x] **T7 ファーム：ビルド確認**
  - `firmware/zmk/build.sh sage60_ec_left sage60_ec_right sage60_ec_right_calibrator`（Docker、`sage60-zmk` ボリューム。docker が無ければユーザーに伝える）。エラーを直す。uf2 は `firmware/zmk/out/`。
  - 実機未確認の注意: 右基板の SPI/SDIO ピン（P0.19 / P0.15 / P1.01）、`strobe-input-masks`、トラックボール向き（`swap-xy` / `invert-x/y`）は実機で要調整。

- [x] **T8 ドキュメント更新**
  - `.claude/skills/sage60-case/SKILL.md` に EC右の節（`make_ec_right.py`、stage2 の EAR_POCKET 1つずつ cut、stage4 の TB_DECK_CUT 省略・TB_ACCESS_RING、stage0 の `tb_mag_h`、E5 廃止＝5ネジ、右 MCU 磁石 −1.0、トラックボール EC_DZ −0.96）を追記。
  - memory: `ec-right-mirror-method.md` は古い（旧: 左のミラー）。新方式「make_right の TB 部＋make_ec の構造、PCB は ec_main のミラー＋MX 右のフロントに差し替え」に更新し、MEMORY.md の一行も直す。
  - 任意: PCB 生成スクリプト（router.py / drive.py / trim.py / gndfix.py など scratchpad にある）を `case/oneshot/ec_right/` へコピー、右用フォーム DXF・サイトモデル。

- [x] **T9 最終報告**（ユーザー向け）
  - 含める: ネジ5本（E5 廃止）／キー26（以前の「内側キー2つ追加」は誤り）／ボールは PCB 追従で MX より 0.96 低い／TB 磁石穴は面一／右 MCU 磁石 1mm 移動／自作ルーターと DRC 結果（未接続0、BAT/GND エッジ 2 件は左と同じ）／**未決: 右耳の1つがアウトラインから 0.27 しか無く 0.15 リップの可否**／親指アクセスの床は PCB 上 −3.7 のフィル／ファームは実機調整が要る箇所。
  - commit / push はしない（頼まれたら）。

## 完了メモ
（各タスクを終えたらここに日付と一行を追記）
- 2026-12-05 T1：誤検知。「足」16点は tb_collar が旧 MX 下ケース＋0.1 で底を削った残りの、磁石穴の縁（r≈3.05）にある高さ 0.1 のリング片（MX の tb_placed.stl も同じ）。穴の縁ちょうどなので pointContainment がばらつく（7/16）。−13.01 は TB_MAG_CUT（φ6.1×3）の底。本体の底面（−9.85、484 mm²）は空洞・磁石穴に掛からず、Fusion のグリッド 2277 点で全点、0.05 と 0.8 下に床があり、座面の上に肉は無し（scratchpad `fz/support.py`、`fz/fp_pts.json`）。形は変えていないので再構築・CNC の再実行はしていない。
- 2026-12-06 T2：`fz/ecr_check.py`（readOnly）で EC_REF 55 体・J1_REF 17 体・MCU_COVER × right_bottom / MOCK_A の重なり 0、bottom∩top 0、トラックボールメッシュ頂点 45589 点は両ケース内に 0。脚 7/20 は T1 の誤検知のまま。
- 2026-12-06 T3：export_3mf（right/EC）で bottom 72KB・186.16 cm³／top 131KB・75.98 cm³／cover 5KB・4.08 cm³。`fz/shot_r.py` で ecr_full / ecr_open / ecr_tb を撮り直し（SendUserFile はプロジェクトのスレッドが無いので届かず、Mac で `open`）。
- 2026-12-06 T4：`sage60_ec_right.conf` に SPI / INPUT / PMW3610_ALT / ZMK_POINTING / INPUT_SPLIT_MSG_QUEUE_SIZE=128 を追加（ZMK_SLEEP は入れない、BLE 設定はそのまま）。ビルドは T7 で確認。
- 2026-12-06 T5：`sage60_ec_left.overlay` に trackball_rot / scroll / gesture / mouse_gate / listener / uart-tap（レイヤー番号 LOWER 1・MOUSE 4・SCROLL 5・GESTURE 6 は MX と同じ前提、`zip_temp_layer excluded-positions` は T6 で）、`.conf` に POINTING・USB CDC ACM 一式・CONSOLE=n・MOUSE_REPORT_QUEUE 64・INPUT_THREAD_STACK 2048。ユーザー判断で build.yaml の EC 左から snippet studio-rpc-usb-uart を外し `DTS_EXTRA_CPPFLAGS=-DZMK_BEHAVIORS_KEEP_ALL` を追加（MX 左と同じ）。calibrator は snippet が別の CDC ACM を足すのでそのまま。rotate/ は compat ベースで EC でもそのまま使える。ビルドは T7。
- 2026-12-06 T6：ユーザー承認で `sage60_ec.keymap` に MOUSE(4)/SCROLL(5)/GESTURE(6) を MX と同じ位置で追加（P=MB5、|=RCLK、L=MB4、;=LCLK、'=SCROLL、/ と RShift=GESTURE、pointing.h を include）、右の親指 RC(4,8)/(4,9)（位置 54/55）は base で `&none`（dtsi・physical_layout は触らず）。全レイヤー 56 個。`sage60_ec_left.overlay` に `&zip_temp_layer excluded-positions = <22 23 33 34 35 46 24 36 47 48 49>`。ビルドは T7。
- 2026-12-06 T7：`build.sh sage60_ec_left sage60_ec_right sage60_ec_right_calibrator` 全て成功、修正なし。FLASH/RAM は 左 35.6%/31.5%・右 25.4%/17.8%・右calib 28.6%/20.5%。生成 .config で右に SPI/INPUT/PMW3610_ALT/POINTING/QUEUE 128、左に CENTRAL/STUDIO/POINTING/CDC ACM、左 dts に excluded-positions を確認。警告は KSCAN 非推奨・temp_layer の unused ret・右の ZMK_USB（周辺側では無効になるだけ）で実害なし。uf2 は `firmware/zmk/out/`。実機要調整: 右 SPI ピン（P0.19/P0.15/P1.01）・strobe-input-masks・ボールの向き。
- 2026-12-06 T8：sage60-case SKILL.md に「### EC 右」の節（make_ec_right、PCB の作り方、26 キー・5 ネジ、EC_DZ、tb_mag_h、MCU 磁石 −1.0、EAR_POCKET 1 つずつ、TB_DECK_CUT 省略・TB_ACCESS_RING、TB_POCKET の食い込み、検査結果、未決の耳 0.27）。memory `ec-right-mirror-method.md` と MEMORY.md の行を新方式に。PCB スクリプト（newedge / ecr_build / e5 / ecr_rip / ecr_dsn / geo / router / drive / ecr_apply / trim / destub* / gndfix / drc.sh＋ecr_edges.json）を `case/oneshot/ec_right/`（README に順番）へコピー、case/README.md に一行。右用フォーム DXF・サイトモデルは作っていない（任意）。
- 2026-12-06 T9：最終報告をユーザーに伝えた（commit / push はしていない）。全タスク完了。
