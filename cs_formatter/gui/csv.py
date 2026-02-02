"""CSV -> CS TXT 変換GUI（従来CSV / WZYUO 対応）。"""

import logging
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from tkinter import ttk

from ..core.csv_detect import detect_csv_kind
from ..core.csv_formatter import convert_csv_file_to_txt
from ..core.wzyuo_csv_formatter import convert_wzyuo_dir_to_txt

from .help_viewer import open_help_for_csv


def _select_file(entry: tk.Entry, filetypes):
    path = filedialog.askopenfilename(filetypes=filetypes)
    if path:
        entry.configure(state="normal")
        entry.delete(0, tk.END)
        entry.insert(0, path)




def _select_save_file(entry: tk.Entry, filetypes):
    path = filedialog.asksaveasfilename(filetypes=filetypes, defaultextension=".txt")
    if path:
        entry.configure(state="normal")
        entry.delete(0, tk.END)
        entry.insert(0, path)

def _select_dir(entry: tk.Entry):
    path = filedialog.askdirectory()
    if path:
        entry.configure(state="normal")
        entry.delete(0, tk.END)
        entry.insert(0, path)


def _set_placeholder(entry: ttk.Entry, text: str):
    entry.configure(state="normal")
    entry.delete(0, tk.END)
    entry.insert(0, text)
    entry._placeholder = text  # type: ignore[attr-defined]
    entry.configure(state="disabled")


def _clear_placeholder(entry: ttk.Entry):
    entry.configure(state="normal")
    entry.delete(0, tk.END)
    if hasattr(entry, "_placeholder"):
        entry._placeholder = None  # type: ignore[attr-defined]


def _get_entry_value(entry: tk.Entry) -> str:
    if str(entry.cget("state")) == "disabled":
        return ""
    value = entry.get().strip()
    placeholder = getattr(entry, "_placeholder", None)
    if placeholder and value == placeholder:
        return ""
    return value


def _run_conversion(
    csv_entry: tk.Entry,
    input_dir_entry: tk.Entry,
    setting_csv_entry: tk.Entry,
    setting_excel_entry: tk.Entry,
    out_entry: tk.Entry,
    first_line_entry: tk.Entry,
    fmt_var: tk.StringVar,
    status_var: tk.StringVar,
    run_button: ttk.Button,
):
    output_path = Path(out_entry.get().strip())
    if not output_path:
        messagebox.showerror("エラー", "出力ファイルを指定してください。")
        status_var.set("エラー")
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)

    prefix = ""
    first_line = first_line_entry.get()

    fmt = fmt_var.get().lower().strip()
    if fmt not in ("auto", "legacy", "wzyuo"):
        messagebox.showerror("エラー", "フォーマットを選択してください（auto/legacy/wzyuo）")
        status_var.set("エラー")
        return

    csv_value = _get_entry_value(csv_entry)
    csv_path = Path(csv_value) if csv_value else None
    input_value = _get_entry_value(input_dir_entry)
    input_dir = Path(input_value) if input_value else None

    if csv_path and input_dir:
        messagebox.showerror("エラー", "CSVファイルか入力ディレクトリのどちらか一方のみ指定してください。")
        status_var.set("エラー")
        return
    if not csv_path and not input_dir:
        messagebox.showerror("エラー", "CSVファイルまたは入力ディレクトリを指定してください。")
        status_var.set("エラー")
        return

    try:
        status_var.set("実行中...")
        run_button.state(["disabled"])
        run_button.update_idletasks()

        if fmt == "auto":
            kind = detect_csv_kind(csv_path or input_dir)
            if kind == "unknown":
                messagebox.showerror("エラー", "CSV形式を判定できませんでした。フォーマットを指定してください。")
                status_var.set("エラー")
                return
        else:
            kind = fmt

        if kind == "legacy":
            if not csv_path:
                messagebox.showerror("エラー", "従来CSVは CSVファイルを指定してください。")
                status_var.set("エラー")
                return
            setting_value = _get_entry_value(setting_csv_entry)
            setting_csv = Path(setting_value)
            if not setting_csv.exists():
                messagebox.showerror("エラー", f"設定CSV が見つかりません: {setting_csv}")
                status_var.set("エラー")
                return
            out = convert_csv_file_to_txt(
                str(csv_path),
                prefix,
                str(setting_csv),
                str(output_path.parent),
                first_line=first_line,
                output_path=str(output_path),
            )
            messagebox.showinfo("完了", f"従来CSVで出力しました:\n{out}")
        elif kind == "wzyuo":
            if not input_dir or not input_dir.is_dir():
                messagebox.showerror("エラー", "WZYUO は入力ディレクトリを指定してください。")
                status_var.set("エラー")
                return
            setting_excel_value = _get_entry_value(setting_excel_entry)
            setting_excel = Path(setting_excel_value)
            if not setting_excel.exists():
                messagebox.showerror("エラー", f"設定Excel が見つかりません: {setting_excel}")
                status_var.set("エラー")
                return
            out = convert_wzyuo_dir_to_txt(
                str(input_dir),
                str(setting_excel),
                str(output_path.parent),
                prefix,
                first_line,
                output_path=str(output_path),
            )
            messagebox.showinfo("完了", f"WZYUO で出力しました:\n{out}")
        else:
            messagebox.showerror("エラー", "未対応の形式です。")
            status_var.set("エラー")
            return

        status_var.set("完了")
    except Exception as exc:  # noqa: BLE001
        logging.exception("変換中に失敗しました")
        messagebox.showerror("エラー", f"変換中に失敗しました:\n{exc}")
        status_var.set("エラー")
    finally:
        run_button.state(["!disabled"])


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
    root = tk.Tk()
    root.title("CS入力ファイル作成ツール - CSV")
    root.resizable(False, False)

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("TLabel", padding=4)
    style.configure("TEntry", padding=4)
    style.configure("TButton", padding=4)
    style.configure("Help.TButton", padding=4, foreground="#0b5ed7")

    main_frame = ttk.Frame(root, padding=16)
    main_frame.grid(row=0, column=0, sticky="nsew")

    ttk.Label(main_frame, text="CSV -> CS TXT 変換", font=("Segoe UI", 12, "bold")).grid(
        row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
    )
    ttk.Button(main_frame, text="ヘルプ", style="Help.TButton", command=open_help_for_csv).grid(
        row=0, column=2, sticky="e", pady=(0, 8)
    )

    ttk.Label(main_frame, text="フォーマット (auto/legacy/wzyuo)").grid(row=1, column=0, sticky="w", pady=4)
    fmt_var = tk.StringVar(value="")
    ttk.OptionMenu(main_frame, fmt_var, "選択してください", "auto", "legacy", "wzyuo").grid(
        row=1, column=1, sticky="w", pady=4
    )

    ttk.Label(main_frame, text="CSVファイル (従来CSV)").grid(row=2, column=0, sticky="w", pady=4)
    csv_entry = ttk.Entry(main_frame, width=58)
    csv_entry.grid(row=2, column=1, padx=(0, 6), pady=4, sticky="we")
    btn_csv = ttk.Button(
        main_frame,
        text="参照",
        command=lambda: _select_file(csv_entry, [("CSV", "*.csv")]),
    )
    btn_csv.grid(row=2, column=2, pady=4)

    ttk.Label(main_frame, text="入力ディレクトリ (WZYUO)").grid(row=3, column=0, sticky="w", pady=4)
    input_dir_entry = ttk.Entry(main_frame, width=58)
    input_dir_entry.grid(row=3, column=1, padx=(0, 6), pady=4, sticky="we")
    btn_input_dir = ttk.Button(main_frame, text="参照", command=lambda: _select_dir(input_dir_entry))
    btn_input_dir.grid(row=3, column=2, pady=4)

    ttk.Label(main_frame, text="設定CSV (従来CSV)").grid(row=4, column=0, sticky="w", pady=4)
    setting_csv_entry = ttk.Entry(main_frame, width=58)
    setting_csv_entry.grid(row=4, column=1, padx=(0, 6), pady=4, sticky="we")
    btn_setting_csv = ttk.Button(
        main_frame,
        text="参照",
        command=lambda: _select_file(setting_csv_entry, [("CSV", "*.csv")]),
    )
    btn_setting_csv.grid(row=4, column=2, pady=4)

    ttk.Label(main_frame, text="設定Excel (WZYUO)").grid(row=5, column=0, sticky="w", pady=4)
    setting_excel_entry = ttk.Entry(main_frame, width=58)
    setting_excel_entry.grid(row=5, column=1, padx=(0, 6), pady=4, sticky="we")
    btn_setting_excel = ttk.Button(
        main_frame,
        text="参照",
        command=lambda: _select_file(setting_excel_entry, [("Excel", "*.xlsx *.xls *.xlsm *.XLSX *.XLS *.XLSM")]),
    )
    btn_setting_excel.grid(row=5, column=2, pady=4)

    ttk.Label(main_frame, text="出力ファイル").grid(row=6, column=0, sticky="w", pady=4)
    out_entry = ttk.Entry(main_frame, width=58)
    out_entry.grid(row=6, column=1, padx=(0, 6), pady=4, sticky="we")
    ttk.Button(
        main_frame,
        text="保存先",
        command=lambda: _select_save_file(out_entry, [("TXT", "*.txt")]),
    ).grid(row=6, column=2, pady=4)

    ttk.Label(main_frame, text="各ファイル1行目文字列").grid(row=7, column=0, sticky="w", pady=4)
    first_line_entry = ttk.Entry(main_frame, width=58)
    first_line_entry.grid(row=7, column=1, padx=(0, 6), pady=4, sticky="we")

    status_var = tk.StringVar(value="待機中")

    def _toggle_fields(*_):
        fmt = fmt_var.get().lower().strip()
        if fmt == "legacy":
            csv_entry.configure(state="normal")
            btn_csv.state(["!disabled"])
            _clear_placeholder(csv_entry)
            setting_csv_entry.configure(state="normal")
            btn_setting_csv.state(["!disabled"])
            _clear_placeholder(setting_csv_entry)

            _set_placeholder(input_dir_entry, "WZYUO を選択した場合に使用します")
            btn_input_dir.state(["disabled"])
            _set_placeholder(setting_excel_entry, "WZYUO を選択した場合に使用します")
            btn_setting_excel.state(["disabled"])
        elif fmt == "wzyuo":
            input_dir_entry.configure(state="normal")
            btn_input_dir.state(["!disabled"])
            _clear_placeholder(input_dir_entry)
            setting_excel_entry.configure(state="normal")
            btn_setting_excel.state(["!disabled"])
            _clear_placeholder(setting_excel_entry)

            _set_placeholder(csv_entry, "従来CSVを選択した場合に使用します")
            btn_csv.state(["disabled"])
            _set_placeholder(setting_csv_entry, "従来CSVを選択した場合に使用します")
            btn_setting_csv.state(["disabled"])
        elif fmt == "auto":
            csv_entry.configure(state="normal")
            input_dir_entry.configure(state="normal")
            setting_csv_entry.configure(state="normal")
            setting_excel_entry.configure(state="normal")
            btn_csv.state(["!disabled"])
            btn_input_dir.state(["!disabled"])
            btn_setting_csv.state(["!disabled"])
            btn_setting_excel.state(["!disabled"])
            _clear_placeholder(csv_entry)
            _clear_placeholder(input_dir_entry)
            _clear_placeholder(setting_csv_entry)
            _clear_placeholder(setting_excel_entry)
        else:
            _set_placeholder(csv_entry, "フォーマットを選択してください")
            _set_placeholder(input_dir_entry, "フォーマットを選択してください")
            _set_placeholder(setting_csv_entry, "フォーマットを選択してください")
            _set_placeholder(setting_excel_entry, "フォーマットを選択してください")
            btn_csv.state(["disabled"])
            btn_input_dir.state(["disabled"])
            btn_setting_csv.state(["disabled"])
            btn_setting_excel.state(["disabled"])

    fmt_var.trace_add("write", _toggle_fields)
    _toggle_fields()

    run_btn = ttk.Button(
        main_frame,
        text="実行",
        command=lambda: _run_conversion(
            csv_entry,
            input_dir_entry,
            setting_csv_entry,
            setting_excel_entry,
            out_entry,
            first_line_entry,
            fmt_var,
            status_var,
            run_btn,  # type: ignore[name-defined]
        ),
    )
    run_btn.grid(row=8, column=1, pady=(10, 0), sticky="e")

    ttk.Label(main_frame, textvariable=status_var, foreground="#0066cc").grid(
        row=8, column=0, sticky="w", pady=(10, 0)
    )

    ttk.Label(
        main_frame,
        text=(
            "* auto は入力内容から形式を推定します。判定できない場合はフォーマットを指定してください。\n"
            "* 従来CSVは設定CSV、WZYUO は設定Excelが必須です。"
        ),
        foreground="#555",
    ).grid(row=9, column=0, columnspan=3, sticky="w", pady=(8, 0))

    root.mainloop()


if __name__ == "__main__":
    main()
