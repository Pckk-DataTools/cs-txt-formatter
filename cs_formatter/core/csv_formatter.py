import logging
import os
from pathlib import Path
import pandas as pd

logger = logging.getLogger(__name__)

# 固定補助行（TXT出力時の2行目に挿入する値）
fixed_parapara = [-99.000, -999.000, -999.000, -99.000]

__all__ = ["convert_csv_file_to_txt", "write_txt", "build_rows_from_csv", "main"]


def write_txt(rows, output_path, name=None):
    """
    TXTファイルにデータを書き込む。
    - 1行目：名前（ユーザー入力）
    - 2行目：固定補助行
    - 以降：ヘッダー行＋距離と河床高ペア
    アルゴリズム:
    1. 先頭行に name（空でも改行）を書き込む。
    2. rows の各要素の長さで出力フォーマットを切り替え、固定桁で書き込む。
    """
    logger.info(f"write_txt に渡された1行目: {name!r}, 出力先: {output_path}")
    with open(output_path, "w", encoding="cp932") as f:
        # 名前が空でも1行目として必ず改行を書き込み、ヘッダー行が1行目に出ないようにする
        f.write((name or "") + "\n")
        for row in rows:
            if len(row) == 2:
                formatted_row = f"{float(row[0]):>10.3f}{float(row[1]):>10.3f}"
            elif len(row) == 7:
                formatted_row = f"{row[0]:>10}{row[1]:>10}{row[2]:>5}{row[3]:>5}{row[4]:>5}{row[5]:>10}{row[6]:>10}"
            elif len(row) == 4:
                formatted_row = "".join([f"{val:>10}" for val in row])
            else:
                continue
            f.write(formatted_row + "\n")


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _read_csv_with_fallback(csv_file) -> pd.DataFrame:
    """
    CSVファイルを UTF-8 で読み込み、失敗したら cp932 で再試行する。
    """
    csv_path = Path(csv_file)
    try:
        return pd.read_csv(csv_path, encoding="utf-8")
    except UnicodeDecodeError:
        return pd.read_csv(csv_path, encoding="cp932")


def _select_value_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    距離列(cds2d)の右側を優先して value 列を決定し、df['value'] を追加する。
    アルゴリズム:
    1. 優先リスト（value/z/elev/height/河床/標高/200）でマッチする列を最優先。
    2. 見つからない場合、数値を含む列群を列挙し、cds2d の右側にある最初の数値列を優先（無ければ先頭の数値列）。
    3. 見つかった列を数値化して df['value'] にコピー。見つからなければ警告を出す。
    """
    cds2d_col = "cds2d" if "cds2d" in df.columns else None
    value_col = "value" if "value" in df.columns else None
    if value_col is None:
        preferred = ["value", "z", "elev", "height", "河床", "標高", "200", " 200 "]
        for col_name in df.columns:
            if col_name.strip().lower() in preferred:
                value_col = col_name
                break
    if value_col is None:
        numeric_cols = []
        for col in df.columns:
            if col in ["prof_label", "cds2d", "prof_id", "rec_id", "x", "y"]:
                continue
            if pd.to_numeric(df[col], errors="coerce").notna().any():
                numeric_cols.append(col)
        if cds2d_col and numeric_cols:
            cds_idx = df.columns.get_loc(cds2d_col) if cds2d_col in df.columns else -1
            right = [c for c in numeric_cols if df.columns.get_loc(c) > cds_idx]
            value_col = right[0] if right else numeric_cols[0]
        elif numeric_cols:
            value_col = numeric_cols[0]
    if value_col:
        df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
        df["value"] = df[value_col]
        logger.debug(f"CSV value列を '{value_col}' として使用")
    else:
        logger.warning("CSVに value 列がなく、代替候補も見つかりませんでした")
    return df


def _read_setting_csv(tage_file: str) -> pd.DataFrame:
    """
    設定CSV（prof_label,param1,param2）を読み込み、prof_label を str 化して返す。
    UTF-8 で失敗した場合は cp932 を試す。
    """
    try:
        dftage = pd.read_csv(tage_file, encoding="utf-8")
    except UnicodeDecodeError:
        dftage = pd.read_csv(tage_file, encoding="cp932")
    dftage["prof_label"] = dftage["prof_label"].astype(str)
    return dftage


def _prompt_first_line(first_line):
    """
    1行目に書き込む文字列を決定する。
    - first_line が渡されていればそれを使用（数値は空文字に置換）。
    - None の場合は空文字を使用する（GUI入力は行わない）。
    """
    if first_line is not None:
        if isinstance(first_line, (int, float)):
            logger.warning(f"first_line が数値 ({first_line!r}) のため空文字に置換します")
            return ""
        return first_line
    return ""


def _build_rows_for_labels(df: pd.DataFrame, dftage: pd.DataFrame):
    """
    設定CSVに従ってラベルごとのヘッダー・固定補助行・データ行を rows に組み立てる。
    アルゴリズム:
    1. 設定ラベル順にループし、入力dfからラベル一致行を抽出。
    2. rec_id がある場合は prof_label, rec_id でソート。
    3. cds2d/value の2列が揃う行のみ NaN を落として件数 n を算出。
    4. param1/param2/n/-999/-999/0/ラベル のヘッダー行と固定補助行を追加。
    5. データがあれば距離・値ペアを追加、無ければダミー50点を生成。
    """
    tagekyo = dftage["prof_label"].tolist()
    df = df.sort_values(["prof_label"], ignore_index=True)
    df["prof_label"] = df["prof_label"].astype(str)
    logger.debug(f"設定CSVラベル数: {len(tagekyo)}, 抽出ラベル数: {df['prof_label'].nunique()}")

    rows = []
    for label in tagekyo:
        dfin = df[df["prof_label"] == label].copy()
        sort_cols = ["prof_label"]
        if "rec_id" in dfin.columns:
            sort_cols.append("rec_id")
        dfin = dfin.sort_values(sort_cols, ignore_index=True)

        data_cols = ["cds2d", "value"] if "value" in dfin.columns and "cds2d" in dfin.columns else []
        if data_cols:
            combined = dfin[data_cols].dropna(how="any")
            n = len(combined)
        else:
            combined = pd.DataFrame()
            n = 0

        tage_rows = dftage.loc[dftage["prof_label"] == label]
        if tage_rows.empty:
            logger.debug(f"設定ラベル '{label}' が設定CSVに見つからずスキップ")
            continue
        tage = tage_rows.iloc[0]
        param1 = float(tage["param1"])
        param2 = float(tage["param2"])

        header = [
            f"{param1:>10.3f}",
            f"{param2:>10.1f}",
            f"{n:>5}",
            f"{-999:>5}",
            f"{-999:>5}",
            f"{0.000:>10.3f}",
            f"{label:>10}"
        ]
        rows.append(header)
        rows.append([f"{x:>10.3f}" for x in fixed_parapara])

        if n > 0:
            for _, r in combined.iterrows():
                rows.append([r["cds2d"], r["value"]])
        else:
            logger.debug(f"ラベル '{label}' はデータ0件のためダミー50点を出力")
            step = 100 / (50 - 1)
            for i in range(50):
                rows.append([i * step, 100.000])
    return rows


def build_rows_from_csv(csv_file, tage_file: str):
    """
    CSVファイルと設定CSVを読み込み、TXT出力用の rows を組み立てて返す。
    """
    df = _read_csv_with_fallback(csv_file)
    df = _normalize_columns(df)
    df = _select_value_column(df)
    dftage = _read_setting_csv(tage_file)
    return _build_rows_for_labels(df, dftage)


def convert_csv_file_to_txt(csv_file, p, tage_file, output_dir, first_line=None, name=None, output_path=None):
    """
    CSVファイルを設定CSVに基づいてTXTへ変換するメイン関数。
    - ヘッダー：param1, param2, データ数, 固定値, ラベル
    - 固定補助行
    - データ行：距離と河床高
    """
    rows = build_rows_from_csv(csv_file, tage_file)

    # first_line が優先。後方互換のため name も受け付ける。
    resolved_first_line = first_line if first_line is not None else name
    resolved_first_line = _prompt_first_line(resolved_first_line)
    fname = f"{p}_merged.txt" if p else "merged.txt"
    if output_path is None:
        output_path = os.path.join(output_dir, fname)
    write_txt(rows, output_path, resolved_first_line)
    return output_path


def setting_csv(*args, **kwargs):
    """
    後方互換のためのエイリアス。convert_csv_file_to_txt を使用してください。
    """
    logger.warning("setting_csv は非推奨です。convert_csv_file_to_txt を使用してください。")
    return convert_csv_file_to_txt(*args, **kwargs)


def main(csv_file, p, tage_file, output_dir, first_line=None, name=None):
    """設定CSVと入力CSVパスからTXTを出力するラッパー。"""
    return convert_csv_file_to_txt(csv_file, p, tage_file, output_dir, first_line=first_line, name=name)
