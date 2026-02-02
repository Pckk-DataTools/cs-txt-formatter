import logging
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd

from .csv_formatter import fixed_parapara, write_txt

logger = logging.getLogger(__name__)

__all__ = [
    "convert_wzyuo_dir_to_txt",
    "build_rows_from_wzyuo",
]


_WZYUO_PATTERN = re.compile(r"^(WZ..)(\d{4})\.csv$", re.IGNORECASE)


def _list_wzyuo_csv_files(input_dir: Path) -> List[Path]:
    files: List[Tuple[str, int, Path]] = []
    for path in input_dir.iterdir():
        if not path.is_file():
            continue
        m = _WZYUO_PATTERN.match(path.name)
        if not m:
            continue
        prefix, num = m.group(1).upper(), int(m.group(2))
        files.append((prefix, num, path))
    files.sort(key=lambda x: (x[0], x[1]))
    return [p for _, _, p in files]


def _read_setting_excel(path: Path) -> Dict[float, float]:
    df = pd.read_excel(path)
    cols = [str(c).strip() for c in df.columns]
    df.columns = cols

    if "prof_label" in df.columns and "param2" in df.columns:
        prof_col = "prof_label"
        param2_col = "param2"
    elif "距離標" in df.columns and "区間距離" in df.columns:
        prof_col = "距離標"
        param2_col = "区間距離"
    else:
        # 2列前提: 先頭2列を使用
        if len(df.columns) < 2:
            raise ValueError("設定Excelに2列以上ありません")
        prof_col = df.columns[0]
        param2_col = df.columns[1]

    settings: Dict[float, float] = {}
    seen_labels: set[float] = set()
    for _, row in df.iterrows():
        if pd.isna(row[prof_col]) or pd.isna(row[param2_col]):
            continue
        label = float(str(row[prof_col]).strip())
        if label in seen_labels:
            raise ValueError(f"設定Excelに重複した距離標があります: {label}")
        seen_labels.add(label)
        param2 = float(row[param2_col])
        settings[label] = param2
    return settings


def _parse_wzyuo_csv(path: Path) -> Tuple[float, List[Tuple[float, float]], Dict[str, str]] | None:
    text = path.read_text(encoding="cp932", errors="replace")
    lines = text.splitlines()
    if not lines:
        raise ValueError("空ファイル")
    meta = lines[0].split(",")
    if len(meta) < 16:
        logger.warning("メタ情報行の列数が不足のためスキップします: %s", path.name)
        return None

    cds2d = float(meta[0])
    meta_info = {
        "data_count": meta[6],
        "date": meta[12],
        "water_system_id": meta[13],
        "water_system_name": meta[14],
        "river_name": meta[15],
    }

    pairs: List[Tuple[float, float]] = []
    for line in lines[1:]:
        if not line.strip():
            continue
        cols = line.split(",")
        if len(cols) < 3:
            continue
        try:
            v1 = float(cols[1])
            v2 = float(cols[2])
        except ValueError:
            continue
        pairs.append((v1, v2))

    return cds2d, pairs, meta_info


def build_rows_from_wzyuo(input_dir: str, setting_excel: str) -> Tuple[List[List[str]], List[Tuple[str, int]]]:
    input_path = Path(input_dir)
    if not input_path.is_dir():
        raise ValueError(f"入力ディレクトリが見つかりません: {input_dir}")
    setting_path = Path(setting_excel)
    if not setting_path.exists():
        raise ValueError(f"設定Excelが見つかりません: {setting_excel}")

    settings = _read_setting_excel(setting_path)
    rows: List[List[str]] = []
    debug_files: List[Tuple[str, int]] = []

    data_map: Dict[float, List[Tuple[float, float]]] = {}
    for file in _list_wzyuo_csv_files(input_path):
        m = _WZYUO_PATTERN.match(file.name)
        if m:
            debug_files.append((m.group(1).upper(), int(m.group(2))))
        parsed = _parse_wzyuo_csv(file)
        if parsed is None:
            continue
        cds2d, pairs, _meta = parsed
        if cds2d in data_map:
            raise ValueError(f"距離標が重複しています: {cds2d} ({file.name})")
        data_map[cds2d] = pairs

    extra = set(data_map.keys()) - set(settings.keys())
    if extra:
        sample = ", ".join([f"{v:g}" for v in sorted(extra)[:5]])
        logger.warning(
            "設定にない距離標が入力に存在するためスキップします: %s ... (合計 %d 件)",
            sample,
            len(extra),
        )
        for k in list(extra):
            data_map.pop(k, None)

    for label in sorted(settings.keys()):
        param1 = label
        param2 = settings[label]
        data = data_map.get(label, [])
        n = len(data)
        header = [
            f"{param1:>10.3f}",
            f"{param2:>10.1f}",
            f"{n if n else 50:>5}",
            f"{-999:>5}",
            f"{-999:>5}",
            f"{0.000:>10.3f}",
            f"{label:>10.3f}",
        ]
        rows.append(header)
        rows.append([f"{x:>10.3f}" for x in fixed_parapara])

        if n > 0:
            for v1, v2 in sorted(data, key=lambda x: x[0]):
                rows.append([v1, v2])
        else:
            step = 100 / (50 - 1)
            for i in range(50):
                rows.append([i * step, 100.000])

    return rows, debug_files


def convert_wzyuo_dir_to_txt(
    input_dir: str,
    setting_excel: str,
    output_dir: str,
    prefix: str,
    first_line: str | None = None,
    output_path: str | None = None,
) -> str:
    rows, debug_files = build_rows_from_wzyuo(input_dir, setting_excel)

    if debug_files:
        sample = ", ".join([f"{p}{n:04d}" for p, n in debug_files[:5]])
        logger.info("読み込んだWZYUOファイル: %s ... (%d件)", sample, len(debug_files))

    name = first_line or ""
    fname = f"{prefix}_merged.txt" if prefix else "merged.txt"
    if output_path is None:
        output_path = os.path.join(output_dir, fname)
    os.makedirs(output_dir, exist_ok=True)
    write_txt(rows, output_path, name=name)
    return output_path
