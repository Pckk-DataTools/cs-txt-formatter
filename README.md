# cs-txt-formatter
CSモデル向けの入力TXTを、従来CSVまたはWZYUO CSVから生成するツールです。`main.py` はGUIランチャーで、内部では `cs_formatter` の変換ロジックを呼び出しています。

## できること
- 従来CSV（prof_label/cds2d/value系）を設定CSVに基づいてTXTへ変換
- WZYUO CSV（`WZ??####.CSV`）を設定ファイル（Excel/CSV）に基づいてTXTへ変換
- GUI/CLIの両方に対応
- 入力形式の自動判定（auto）

## 動作環境
- Python 3.13+（`pyproject.toml`）
- 依存ライブラリ: pandas / openpyxl / tkinterweb
- GUIはTkinterを使用（Windowsの標準Pythonで利用可能）

## 使い方（GUI）
```powershell
python main.py
```
- 「フォーマット」を `auto / legacy / wzyuo` から選択
- 従来CSVの場合: CSVファイル + 設定ファイル（CSV/Excel）
- WZYUOの場合: 入力ディレクトリ + 設定ファイル（Excel/CSV）
- 出力ファイルを指定して実行
- ヘルプボタンでHTMLヘルプを表示できます

![GUI起動画面](docs/images/csv_gui.png)

## 使い方（CLI）
### 従来CSV / WZYUO 共通CLI
```powershell
python -m cs_formatter.cli.csv --format legacy \
  --csv-file sample_data/legacy/地形データ+追加点（200ｍ）_tolernce80_横断データ.csv \
  --setting-csv sample_data/legacy/setting_csv/parameter.csv \
  --output-file out/legacy_merged.txt \
  --first-line "任意の1行目"
```

```powershell
python -m cs_formatter.cli.csv --format wzyuo \
  --input-dir sample_data/wzyuo/WZYUO_A \
  --setting-excel sample_data/wzyuo/setting_excel/阿武隈川横断データ.xlsm \
  --output-file out/wzyuo_merged.txt \
  --first-line "任意の1行目"
```

### WZYUO専用CLI
```powershell
python -m cs_formatter.cli.wzyuo \
  --input-dir sample_data/wzyuo/WZYUO_A \
  --setting-excel sample_data/wzyuo/setting_excel/阿武隈川横断データ.xlsm \
  --output-file out/wzyuo_merged.txt \
  --first-line "任意の1行目"
```

## 入力形式
### 従来CSV
- 1列目に `prof_label` を含むことを想定
- `cds2d` と値列（value/z/elev/height/河床/標高 など）を自動選択
- 設定ファイルは以下の3形式に対応（CSV/Excelどちらでも可）
  - 3列: `prof_label,param1,param2`
  - 2列（英語）: `prof_label,param2`
  - 2列（日本語）: `距離標,区間距離`

### WZYUO CSV
- 入力はCSVファイルの入ったディレクトリ
- ファイル名規則: `WZ??####.CSV`（例: `WZAA4001.CSV`）
- 設定ファイル（Excel/CSV）は上記3形式を想定

## 出力TXTの構成
1. 1行目: 指定された文字列（未指定なら空行）
2. ラベルごとに以下を繰り返し出力
   - ヘッダー行: `param1, param2, データ数, -999, -999, 0.000, label`
   - 固定補助行: `-99.000, -999.000, -999.000, -99.000`
   - データ行: 距離と値のペア（2列）
3. データが無いラベルはダミー50点を出力

## 自動判定（auto）
- ディレクトリ入力: `WZ??####.CSV` があればWZYUO
- ファイル入力: ヘッダー/列構成を見て従来CSVかWZYUOを推定
- 判定できない場合は `--format` を明示指定

## サンプルデータ
- `sample_data/legacy/` : 従来CSV + 設定CSV
- `sample_data/wzyuo/` : WZYUO CSV + 設定Excel
- `sample_data/common/setting_common.csv` : 従来CSV/WZYUOの両方で使える2列設定（`距離標,区間距離`）

## パッケージ構成
- `main.py` : GUIランチャー
- `cs_formatter/gui/` : GUI実装（CSV変換画面・ヘルプ表示）
- `cs_formatter/core/` : 変換ロジック（判定・整形・出力）
- `cs_formatter/cli/` : CLIラッパー
