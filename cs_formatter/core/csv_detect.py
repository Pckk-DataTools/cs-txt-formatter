"""CSV入力の種別（従来CSV / WZYUO）を判定する共通ロジック。

- CLI/GUI どちらからも使えるよう core に集約
- 自動判定は補助的に使い、最終判断はユーザー指定を優先する前提
"""

from __future__ import annotations

import csv
import logging
import re
from pathlib import Path
from typing import Iterable, Literal

logger = logging.getLogger(__name__)

# 判定結果の型: 従来CSV / WZYUO / 不明
CsvKind = Literal["legacy", "wzyuo", "unknown"]

# WZYUO ファイル名の規則（例: WZAB0123.csv）
_WZYUO_PATTERN = re.compile(r"^WZ..\d{4}\.csv$", re.IGNORECASE)


def _read_text_lines(path: Path) -> list[str]:
    """UTF-8 で読み込み、失敗したら CP932 にフォールバックする。

    - WZYUO CSV は Shift JIS が多いため CP932 を想定
    - どちらも失敗した場合は置換読み込みで最低限の解析を行う
    """
    for enc in ("utf-8", "cp932"):
        try:
            return path.read_text(encoding=enc).splitlines()
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def _first_nonempty_lines(lines: Iterable[str], max_lines: int = 3) -> list[str]:
    """空行を除いた先頭数行（max_linesまで）を返す。

    - CSV の先頭だけで判定したいので、全行を読む必要はない
    - 空行が混ざっているケースを想定してスキップする
    """
    out: list[str] = []
    for line in lines:
        if line.strip():
            out.append(line)
        if len(out) >= max_lines:
            break
    return out


def _looks_like_wzyuo_file(path: Path) -> bool:
    """WZYUO っぽい構造かの簡易判定。

    判定条件（簡易）:
    - 1行目が 16 列以上
    - 1行目の先頭が数値（距離標）
    - 2行目が 3 列以上で value1/value2 が数値
    """
    lines = _first_nonempty_lines(_read_text_lines(path), max_lines=2)
    if not lines:
        return False

    # メタ行は 16 列以上かつ先頭が数値（距離標）であることを想定
    meta = next(csv.reader([lines[0]]))
    if len(meta) < 16:
        return False
    try:
        float(meta[0])
    except ValueError:
        return False

    # データ行は 3 列以上（cds2d, value1, value2）を想定
    if len(lines) >= 2:
        data = next(csv.reader([lines[1]]))
        if len(data) < 3:
            return False
        try:
            float(data[1])
            float(data[2])
        except ValueError:
            return False
    return True


def _looks_like_legacy_csv(path: Path) -> bool:
    """従来CSVっぽい構造かの簡易判定。

    判定条件（簡易）:
    - ヘッダーに prof_label/param1/param2 がある
    - もしくは prof_label/cds2d がある
    """
    lines = _first_nonempty_lines(_read_text_lines(path), max_lines=1)
    if not lines:
        return False
    header = [c.strip().lower() for c in next(csv.reader([lines[0]]))]
    if "prof_label" in header and "param1" in header and "param2" in header:
        return True
    if "prof_label" in header and "cds2d" in header:
        return True
    return False


def detect_csv_kind(input_path: str | Path) -> CsvKind:
    """ファイル/ディレクトリからCSV種別を判定する。

    ルール:
    - ディレクトリの場合、WZ??####.CSV があれば WZYUO とみなす
    - ファイルの場合、WZYUO -> 従来CSV -> WZYUO の順で簡易判定
    - どれにも当てはまらない場合は unknown を返す
    """
    path = Path(input_path)
    if path.is_dir():
        # ディレクトリは WZYUO 用の想定。該当ファイルがあれば wzyuo
        for child in path.iterdir():
            if child.is_file() and _WZYUO_PATTERN.match(child.name):
                return "wzyuo"
        return "unknown"

    if not path.exists():
        raise ValueError(f"入力が見つかりません: {path}")

    # ファイル名が WZYUO 規則に一致し、内容もそれっぽい場合は wzyuo
    if _WZYUO_PATTERN.match(path.name) and _looks_like_wzyuo_file(path):
        return "wzyuo"

    # 従来CSVのヘッダーなら legacy
    if _looks_like_legacy_csv(path):
        return "legacy"

    # 最後に WZYUO っぽい構造なら wzyuo
    if _looks_like_wzyuo_file(path):
        return "wzyuo"

    return "unknown"
