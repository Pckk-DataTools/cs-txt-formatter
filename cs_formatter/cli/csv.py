"""従来CSVとWZYUOの両方に対応するCLI。"""

import argparse
import logging
from pathlib import Path

from ..core.csv_detect import detect_csv_kind
from ..core.csv_formatter import convert_csv_file_to_txt
from ..core.wzyuo_csv_formatter import convert_wzyuo_dir_to_txt


def main() -> int:
    parser = argparse.ArgumentParser(description="CSV を設定ファイルに基づいて TXT へ変換するラッパー")

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--csv-file", help="従来形式のCSVファイルパス")
    input_group.add_argument("--input-dir", help="WZYUO CSV のディレクトリ")

    parser.add_argument(
        "--format",
        choices=["auto", "legacy", "wzyuo"],
        default="auto",
        help="入力CSVの形式（auto/legacy/wzyuo）",
    )
    parser.add_argument("--setting-csv", help="従来CSV用の設定CSV（prof_label,param1,param2）")
    parser.add_argument("--setting-excel", help="WZYUO 用の設定Excel（2列）")
    parser.add_argument("--output-file", required=True, help="出力先ファイルパス")
    parser.add_argument(
        "--first-line",
        "--name",
        dest="first_line",
        default=None,
        help="TXT 先頭に書き込む文字列（旧 --name も使用可）",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")

    output_path = Path(args.output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    input_path = Path(args.csv_file) if args.csv_file else Path(args.input_dir)

    if args.format == "auto":
        kind = detect_csv_kind(input_path)
        if kind == "unknown":
            logging.error("CSV形式を判定できませんでした。--format を指定してください。")
            return 1
    else:
        kind = args.format

    try:
        if kind == "legacy":
            if not args.csv_file:
                logging.error("従来CSVは --csv-file を指定してください。")
                return 1
            if not args.setting_csv:
                logging.error("従来CSVは --setting-csv を指定してください。")
                return 1
            prefix = ""
            convert_csv_file_to_txt(
                str(Path(args.csv_file)),
                prefix,
                str(Path(args.setting_csv)),
                str(output_path.parent),
                first_line=args.first_line,
                output_path=str(output_path),
            )
        elif kind == "wzyuo":
            if args.csv_file:
                logging.error("WZYUO はディレクトリ指定です。--input-dir を使用してください。")
                return 1
            if not args.setting_excel:
                logging.error("WZYUO は --setting-excel を指定してください。")
                return 1
            input_dir = Path(args.input_dir)
            if not input_dir.is_dir():
                logging.error(f"入力ディレクトリが見つかりません: {input_dir}")
                return 1
            prefix = ""
            convert_wzyuo_dir_to_txt(
                str(input_dir),
                str(Path(args.setting_excel)),
                str(output_path.parent),
                prefix,
                args.first_line,
                output_path=str(output_path),
            )
        else:
            logging.error("未対応の形式です。--format を指定してください。")
            return 1
    except Exception as exc:  # noqa: BLE001
        logging.exception(f"変換中に失敗しました: {exc}")
        return 1

    logging.info("変換完了")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
