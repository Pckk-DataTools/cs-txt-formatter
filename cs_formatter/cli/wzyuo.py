import argparse
import logging
from pathlib import Path

from ..core.wzyuo_csv_formatter import convert_wzyuo_dir_to_txt  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="WZYUO CSV を設定Excelに基づいて TXT へ変換するラッパー")
    parser.add_argument("--input-dir", required=True, help="変換対象のCSVディレクトリ")
    parser.add_argument("--setting-excel", required=True, help="設定Excel（2列: prof_label, param2）")
    parser.add_argument("--output-file", required=True, help="出力先ファイルパス")
    parser.add_argument("--first-line", default="", help="TXT 先頭に書き込む文字列（未指定時は空行）")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")

    input_dir = Path(args.input_dir)
    setting_path = Path(args.setting_excel)
    output_path = Path(args.output_file)

    if not input_dir.is_dir():
        logging.error(f"入力ディレクトリが見つかりません: {input_dir}")
        return 1
    if not setting_path.exists():
        logging.error(f"設定Excel が見つかりません: {setting_path}")
        return 1
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        out = convert_wzyuo_dir_to_txt(
            str(input_dir),
            str(setting_path),
            str(output_path.parent),
            "",
            args.first_line,
            output_path=str(output_path),
        )
        logging.info(f"出力: {out}")
    except Exception as exc:  # noqa: BLE001
        logging.exception(f"変換中に失敗しました: {exc}")
        return 1

    logging.info("変換完了")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
