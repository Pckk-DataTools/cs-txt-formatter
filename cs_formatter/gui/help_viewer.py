"""HTMLヘルプを簡易プレビューするGUI。"""

from __future__ import annotations

from pathlib import Path
from tkinterweb import HtmlFrame

def show_html(html_path: str | Path, title: str | None = None):
    """HTMLファイルを簡易表示する。"""
    html_path = Path(html_path)
    if not html_path.exists():
        raise FileNotFoundError(f"ヘルプが見つかりません: {html_path}")

    import tkinter as tk
    from tkinter import ttk

    win = tk.Toplevel()
    win.title(title or html_path.stem)
    win.geometry("820x600")
    win.resizable(True, True)
    win.rowconfigure(0, weight=1)
    win.columnconfigure(0, weight=1)

    frame = ttk.Frame(win, padding=6)
    frame.grid(row=0, column=0, sticky="nsew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)

    viewer = HtmlFrame(frame, horizontal_scrollbar="auto", messages_enabled=False)
    viewer.grid(row=0, column=0, sticky="nsew")
    html_text = html_path.read_text(encoding="utf-8")
    base_url = html_path.parent.resolve().as_uri() + "/"
    if hasattr(viewer, "load_html"):
        viewer.load_html(html_text, base_url=base_url)
    else:
        viewer.load_file(str(html_path.resolve()))


def open_help_for_excel():
    base = Path(__file__).resolve().parent.parent / "assets" / "docs"
    show_html(base / "excel_gui_help.html", "Excel ヘルプ")


def open_help_for_csv():
    base = Path(__file__).resolve().parent.parent / "assets" / "docs"
    show_html(base / "csv_gui_help.html", "CSV ヘルプ")
