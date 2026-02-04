"""設定ファイル（CSV/Excel）を共通形式に読み込むユーティリティ。"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def _read_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv":
        try:
            return pd.read_csv(path, encoding="utf-8")
        except UnicodeDecodeError:
            return pd.read_csv(path, encoding="cp932")
    return pd.read_excel(path)


def read_setting_table(path: str | Path) -> pd.DataFrame:
    """設定ファイルを読み込み、共通列 (prof_label, param1, param2) に整形する。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"設定ファイルが見つかりません: {path}")

    df = _read_table(path)
    df.columns = [str(c).strip() for c in df.columns]

    if {"prof_label", "param1", "param2"}.issubset(df.columns):
        out = df[["prof_label", "param1", "param2"]].copy()
    elif {"prof_label", "param2"}.issubset(df.columns):
        out = df[["prof_label", "param2"]].copy()
        out["param1"] = out["prof_label"]
    elif {"距離標", "区間距離"}.issubset(df.columns):
        out = df[["距離標", "区間距離"]].copy()
        out = out.rename(columns={"距離標": "prof_label", "区間距離": "param2"})
        out["param1"] = out["prof_label"]
    else:
        if len(df.columns) < 2:
            raise ValueError("設定ファイルに2列以上ありません")
        prof_col = df.columns[0]
        param2_col = df.columns[1]
        out = df[[prof_col, param2_col]].copy()
        out = out.rename(columns={prof_col: "prof_label", param2_col: "param2"})
        out["param1"] = out["prof_label"]

    return out[["prof_label", "param1", "param2"]]
