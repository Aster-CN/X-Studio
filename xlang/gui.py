"""X Studio: a dark desktop workbench for the X v0.1.1 Beta compiler.

The window, editor, workflow thread and console are written in Python/Tkinter.
The language front end, IR and backend boundary are the real ``xlang``
implementation; no compiler behaviour is simulated here.
"""
from __future__ import annotations

import argparse
import os
import queue
import re
import subprocess
import sys
import threading
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

from . import (M_COMPATIBILITY_GENERATION, RELEASE_LABEL,
               X_GRAMMAR_GENERATION, X_LANGUAGE_VERSION, __version__)
from .dictionary import DictionaryWindow
from .driver import Compiler
from .backends.native import NativeBackend, NativeUnsupported
from .basiclib import resolve_libraries
from . import multilang as ml
from .frozen_host import is_frozen_app
from .modes import comment_spans, header_spans, inspect_source
from .proc import RunCancelled, run_clean


ROOT = Path(__file__).resolve().parents[1]
ICON = ROOT / "assets" / "xstudio.ico"


# ---------------------------------------------------------------------------
# Visual language
# ---------------------------------------------------------------------------
BG = "#07111f"
HEADER = "#0c1a2e"
TOOLBAR = "#0d1b30"
PANEL = "#0c1b2e"
EDITOR = "#07101e"
CONSOLE = "#050b15"
BORDER = "#1c3350"
TEXT = "#e2e8f0"
MUTED = "#8fa5bf"
SUBTLE = "#64748b"
ACCENT = "#2dd4bf"
SKY = "#38bdf8"
GREEN = "#34d399"
GOLD = "#fbbf24"
ROSE = "#fb7185"
PINK = "#f472b6"
UI = "Microsoft YaHei UI"
CODE = "Consolas"
BUILD_DIR = ROOT / ".tmp" / "xstudio-builds"
COMMAND_HINT = "/? 或 help → X 语言字典"
APP_USER_MODEL_ID = "Aster.XStudio"
NEW_SOURCE_TEMPLATE = (
    "#xiflook<>\n"
    "## 新 X 源文件（X-0.1.3）：#xiflook<> 留空默认包含 astdio.xh；删去头即无头\n"
    "## X-0.1.3 已禁用 C 头 #include；其他 X 库必须填写文件名\n"
    "# 多行注释：以单个井号开始，遇到下一个单个井号结束，可以跨行。\n"
    "   单行注释推荐使用双井号。\n"
    "#\n"
    'printif("你好，X！")\n'
)


@dataclass(frozen=True, slots=True)
class Sample:
    key: str
    title: str
    icon: str
    file_name: str
    code: str
    expectation: str

    @property
    def initial(self) -> str:
        """First ASCII letter used by the sidebar's stacked index."""
        return self.key[:1].upper()

    @property
    def has_file(self) -> bool:
        """Whether this sample represents a named source file."""
        return bool(self.file_name)


@dataclass(slots=True)
class EditorDocument:
    """One editor tab. Its Tk Text owns contents, marks, view and undo stack."""

    uid: int
    widget: tk.Text
    title: str
    path: Path | None = None
    language: str = ml.X
    sample_key: str | None = None
    dirty: bool = False
    saved_text: str = ""
    find_visible: bool = False
    find_query: str = ""
    find_index: int = -1
    find_spans: list[tuple[int, int]] = field(default_factory=list)


SAMPLES: tuple[Sample, ...] = (
    Sample(
        "hello",
        "Hello X",
        "◇",
        "hello-x.x",
        r'''#xiflook<>
## 单行注释：从 ## 到行尾。
# 多行注释：以单个井号开始、单个井号结束，
   可以跨行，不参与编译。
#
## Hello X · 字符串、整数与 printif
greeting = "你好，Aster！"
printif(greeting + "  X v0.1.1 已就绪。")
answer = 1 + 2 + 3 + 4
printif("1 + 2 + 3 + 4 = " + str(answer))
''',
        "控制台",
    ),
    Sample(
        "flow",
        "分支与循环",
        "◆",
        "branch-and-loop.x",
        r'''#xiflook<>
## X v0.1.1 · int（±2^32）/ 分支 / 循环 / dif 当前求和体
greeting = "X v0.1.1"
dif add（int/int……）：
    add=a+b+……
i = 0
even_sum = 0
odd_sum = 0
while i < 5:
    ifs i % 2 == 0:
        even_sum = even_sum + i
    else:
        odd_sum = odd_sum + i
    i = i + 1
ifs even_sum == 6:
    summary = "even=" + str(even_sum)
    summary = summary + ", odd=" + str(odd_sum)
    printif(greeting + " · " + summary)
else:
    printif("unexpected")
printif("add=" + str(add(even_sum, odd_sum, 1)))
printif("precedence=" + str(1 + 2 * 3))
''',
        "控制台",
    ),
    Sample(
        "sum",
        "dif 求和 · 无头",
        "∑",
        "bounded-sum.x",
        r'''## 无头示例：不使用 C/X 头。dif 是 X 的定义函数，本片只接入求和体。
## 省略号实参按顺序逐个累加，每一步都检查 ±2^32
dif sum（int/int……）：
    sum=a+b+……
printif("sum(1, 2, 3, 4) = " + str(sum(1, 2, 3, 4)))
printif("sum(4294967294, 2, -1) = " + str(sum(4294967294, 2, -1)))
''',
        "控制台",
    ),
    Sample(
        "window",
        "原生窗口 uibox",
        "▣",
        "first-window.x",
        r'''#xiflook<>
## 由 X 源程序编译并运行的原生 Windows 窗口
dif add（int/int……）：
    add=a+b+……
count = 3
title = "X v0.1.1 · 你的第一个 X 窗口"
message = "你好，Aster！"
message = message + "\n这个窗口由 X 源代码编译并运行。"
message = message + "\n\n1 + 2 + " + str(count) + " = " + str(add(1, 2, count))
uibox(title, message)
''',
        "原生 GUI",
    ),
    Sample(
        "overflow",
        "int 闭环 · 无头",
        "!",
        "bounded-wrap.x",
        r'''## 无头示例：不使用 C/X 头。X-0.1.5 的 int 普通加法在 ±2^32 闭区间首尾环回
total = 4294967295
printif("before wrap: " + str(total))
total = total + 1
printif("at limit: " + str(total))
total = total + 1
printif("after wrap: " + str(total))
''',
        "控制台",
    ),
    Sample(
        "scratch",
        "无文件片段 · Hello",
        "✧",
        "",
        r'''## 无文件示例：保留在编辑器里的临时 X 片段，不需要先建文件。
message = "你好，X！"
printif(message)
printif("这个片段没有文件名，也能按 F5 编译运行。")
''',
        "控制台",
    ),
)
SAMPLE_BY_KEY = {sample.key: sample for sample in SAMPLES}


def _read_source(path: Path) -> str:
    """Read an X source file exactly as UTF-8 (with optional BOM)."""
    return path.read_bytes().decode("utf-8-sig")


def _safe_output(text: str) -> str:
    """Keep native bytes visible in Tk without lossy decoding."""
    return text.replace("\x00", "\\x00").replace("\r\n", "\n")


def _set_windows_app_identity() -> bool:
    """Give the pythonw-hosted workbench its own Windows taskbar identity.

    Without an explicit AppUserModelID every pythonw window can be grouped
    under another Python-hosted application's taskbar button and icon.
    """
    if os.name != "nt":
        return False
    try:
        import ctypes

        function = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        function.argtypes = [ctypes.c_wchar_p]
        function.restype = ctypes.c_long
        return function(APP_USER_MODEL_ID) == 0
    except Exception:
        return False


class XStudio(tk.Tk):
    """The complete single-window workbench."""

    def __init__(
        self,
        initial: str | None = None,
        sample_key: str | None = None,
        auto_run: bool = False,
    ) -> None:
        # Must happen before the first Tk window is created: a distinct
        # Windows AppUserModelID keeps X Studio out of AsterAI/pythonw groups.
        self._app_identity_applied = _set_windows_app_identity()
        super().__init__()
        self.title(f"X Studio · {RELEASE_LABEL}")
        # Give the Tk window (including later Toplevels) the same X mark shown
        # by the desktop shortcut.  Keep startup resilient if the asset is
        # absent in a minimal source-only checkout.
        self._window_icon_applied = False
        try:
            if ICON.is_file():
                self.iconbitmap(default=str(ICON))
                self._window_icon_applied = True
        except tk.TclError:
            pass
        self.geometry("1400x900+100+45")
        self.minsize(1120, 720)
        self.configure(bg=BG)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._apply_dark_titlebar()
        self._configure_scrollbar_style()

        self._events: queue.Queue[tuple[str, object]] = queue.Queue()
        self._busy = False
        self._closing = False
        self._loading = False
        self._highlight_job: str | None = None
        self._poll_job: str | None = None
        self._auto_job: str | None = None
        self._destroyed = False
        self._documents: list[EditorDocument] = []
        self._active_document_index = -1
        self._next_document_uid = 1
        self._tab_widgets: dict[int, tk.Frame] = {}
        self._tab_labels: dict[int, tk.Label] = {}
        self._action_seen_ir = False
        self._build_counter = 0
        self._job_counter = 0
        self._active_job_id: int | None = None
        self._active_job_uid: int | None = None
        self._active_job_text = ""
        self._run_cancel_event: threading.Event | None = None
        self._job_stale_noted = False
        self._dictionary_window: DictionaryWindow | None = None
        self._source_mode = inspect_source("")
        self._completion_popup: tk.Toplevel | None = None
        self._completion_list: tk.Listbox | None = None
        self._completion_values: tuple[str, ...] = ()
        self._completion_prefix = ""
        self._completion_owner_uid: int | None = None
        self._completion_snapshot = ""
        self._sample_expanded: str | None = "F"
        self._find_syncing = False
        # C and Python are borrowed languages, not built-in yet.  Probe for
        # the welcome panel; retry at action time in case the user installs
        # or repairs the host tool without restarting Studio.
        self._host_dependencies = {
            item.language: item for item in ml.host_dependencies()
        }

        self.font_ui = tkfont.Font(family=UI, size=10)
        self.font_ui_bold = tkfont.Font(family=UI, size=10, weight="bold")
        self.font_code = tkfont.Font(family=CODE, size=12)
        self.font_code_bold = tkfont.Font(family=CODE, size=12, weight="bold")
        self.font_code_italic = tkfont.Font(family=CODE, size=12, slant="italic")
        self.font_line = tkfont.Font(family=CODE, size=10)
        self.font_output = tkfont.Font(family=CODE, size=10)

        self._build_ui()
        self._bind_shortcuts()
        # Populate the first document synchronously.  A delayed timer used to
        # overwrite anything the user typed in the first 240 ms after launch.
        self._auto_start(initial, sample_key, auto_run)
        self._poll_job = self.after(60, self._poll_events)

    # The active tab is the single source of truth for these historical
    # attributes, so every existing command follows a tab switch immediately.
    @property
    def _active_document(self) -> EditorDocument:
        return self._documents[self._active_document_index]

    @property
    def _dirty(self) -> bool:
        return self._active_document.dirty

    @_dirty.setter
    def _dirty(self, value: bool) -> None:
        self._active_document.dirty = bool(value)

    @property
    def _current_path(self) -> Path | None:
        return self._active_document.path

    @_current_path.setter
    def _current_path(self, value: Path | None) -> None:
        self._active_document.path = value

    @property
    def _current_title(self) -> str:
        return self._active_document.title

    @_current_title.setter
    def _current_title(self, value: str) -> None:
        self._active_document.title = value

    @property
    def _language(self) -> str:
        return self._active_document.language

    @_language.setter
    def _language(self, value: str) -> None:
        self._active_document.language = value

    @property
    def _active_sample(self) -> str | None:
        return self._active_document.sample_key

    @_active_sample.setter
    def _active_sample(self, value: str | None) -> None:
        self._active_document.sample_key = value

    @property
    def _find_visible(self) -> bool:
        return self._active_document.find_visible

    @_find_visible.setter
    def _find_visible(self, value: bool) -> None:
        self._active_document.find_visible = bool(value)

    @property
    def _find_index(self) -> int:
        return self._active_document.find_index

    @_find_index.setter
    def _find_index(self, value: int) -> None:
        self._active_document.find_index = value

    @property
    def _find_spans(self) -> list[tuple[int, int]]:
        return self._active_document.find_spans

    @_find_spans.setter
    def _find_spans(self, value: list[tuple[int, int]]) -> None:
        self._active_document.find_spans = value

    def destroy(self) -> None:
        """Cancel UI timers and release Tk helpers on the GUI thread.

        Tk fonts and variables have finalizers that call into their owning Tcl
        interpreter. A compiler worker can trigger Python's cyclic GC later;
        finalizing an old window's Tk helpers on that worker either prints
        "main thread is not in main loop" or blocks the worker. Disarm those
        finalizers while the widget is still alive and owned by the GUI
        thread, then destroy the native widgets. This also keeps repeated
        XStudio create/close cycles (including the full test suite) clean.
        """
        if getattr(self, "_destroyed", False):
            return
        self._destroyed = True
        self._closing = True
        for attr in ("_highlight_job", "_poll_job", "_auto_job"):
            job = getattr(self, attr, None)
            if job is not None:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        for attr in (
            "font_ui", "font_ui_bold", "font_code", "font_code_bold",
            "font_code_italic", "font_line", "font_output",
        ):
            font = getattr(self, attr, None)
            if font is not None:
                font.delete_font = False
        for attr in ("command_var", "find_var"):
            var = getattr(self, attr, None)
            if var is not None:
                var._tk = None
                var._tclCommands = None
        super().destroy()

    # ------------------------------------------------------------------ UI
    def _configure_scrollbar_style(self) -> None:
        self._style = ttk.Style(self)
        self._style.theme_use("clam")
        for name, horizontal in (
            ("X.Vertical.TScrollbar", False),
            ("X.Horizontal.TScrollbar", True),
        ):
            self._style.configure(
                name,
                background="#1b3049",
                troughcolor="#081322",
                bordercolor="#081322",
                darkcolor="#1b3049",
                lightcolor="#1b3049",
                arrowcolor="#7c93ad",
                relief="flat",
                gripcount=0,
                arrowsize=11,
            )
            self._style.map(
                name,
                background=[("active", "#2b4e70"), ("pressed", "#2dd4bf")],
                arrowcolor=[("active", "#e2e8f0")],
            )

    def _apply_dark_titlebar(self) -> None:
        if os.name != "nt":
            return
        try:
            import ctypes

            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            value = ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, 20, ctypes.byref(value), ctypes.sizeof(value)
            )
        except Exception:
            pass

    def _button(
        self,
        parent: tk.Misc,
        text: str,
        command,
        *,
        bg: str,
        fg: str,
        active_bg: str | None = None,
        bold: bool = False,
        padx: int = 15,
        pady: int = 8,
    ) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=active_bg or bg,
            activeforeground=fg,
            disabledforeground="#60758f",
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=padx,
            pady=pady,
            cursor="hand2",
            font=(UI, 10, "bold") if bold else (UI, 9),
        )

    def _pill(self, parent: tk.Misc, text: str, fg: str, bg: str) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            font=(UI, 9, "bold"),
            padx=11,
            pady=5,
        )

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # ---- header -----------------------------------------------------
        header = tk.Frame(self, bg=HEADER, height=86)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(1, weight=1)

        logo = tk.Label(
            header,
            text="X",
            bg=ACCENT,
            fg="#052027",
            font=("Segoe UI", 24, "bold"),
            padx=12,
            pady=3,
        )
        logo.grid(row=0, column=0, rowspan=2, padx=(22, 14), pady=13)
        tk.Label(
            header, text="X Studio", bg=HEADER, fg="#f8fafc",
            font=("Segoe UI", 20, "bold"),
        ).grid(row=0, column=1, sticky="sw", pady=(12, 0))
        tk.Label(
            header, text="X 编程语言 · 编译器工作台", bg=HEADER, fg=MUTED,
            font=(UI, 9),
        ).grid(row=1, column=1, sticky="nw", pady=(0, 10))

        pills = tk.Frame(header, bg=HEADER)
        pills.grid(row=0, column=2, rowspan=2, padx=(10, 22), pady=25, sticky="e")
        self._pill(
            pills, f"语法代 {X_GRAMMAR_GENERATION} · 兼容代 {M_COMPATIBILITY_GENERATION}",
            "#a5f3fc", "#123248",
        ).pack(side="left", padx=4)
        self._pill(pills, "自有前端  →  xcf-ir/0.2", "#99f6e4", "#0d3537").pack(
            side="left", padx=4
        )
        self._pill(pills, "原生 x64 后端 · 自有首片", "#bbf7d0", "#123b2b").pack(
            side="left", padx=4
        )

        # ---- toolbar ----------------------------------------------------
        toolbar = tk.Frame(self, bg=TOOLBAR, height=56)
        toolbar.grid(row=1, column=0, sticky="ew")
        toolbar.grid_propagate(False)
        bar = tk.Frame(toolbar, bg=TOOLBAR)
        bar.pack(fill="both", expand=True, padx=18, pady=9)

        self.btn_run = self._button(
            bar, "▶  编译并运行   F5", self._action_run,
            bg="#0ea5b7", fg="#03151d", active_bg="#22d3ee", bold=True, padx=17,
        )
        self.btn_run.pack(side="left", padx=(0, 8))
        self.btn_build = self._button(
            bar, "生成 EXE   Ctrl+B", self._action_build,
            bg="#1b3a5b", fg="#e0f2fe", active_bg="#28527c",
        )
        self.btn_build.pack(side="left", padx=4)
        self.btn_ir = self._button(
            bar, "查看 IR   F6", self._action_ir,
            bg="#16283e", fg="#cbd5e1", active_bg="#203b59",
        )
        self.btn_ir.pack(side="left", padx=4)
        tk.Frame(bar, bg=BORDER, width=1, height=26).pack(side="left", padx=13)
        self.btn_new = self._button(
            bar, "新建", self._action_new, bg=TOOLBAR, fg="#b9cbe0",
            active_bg="#172c45", padx=11,
        )
        self.btn_new.pack(side="left", padx=2)
        self.btn_new_c = self._button(
            bar, "新建 C", lambda: self._action_new(ml.C), bg=TOOLBAR, fg="#b9cbe0",
            active_bg="#172c45", padx=9,
        )
        self.btn_new_c.pack(side="left", padx=2)
        self.btn_new_py = self._button(
            bar, "新建 Python", lambda: self._action_new(ml.PYTHON), bg=TOOLBAR,
            fg="#b9cbe0", active_bg="#172c45", padx=9,
        )
        self.btn_new_py.pack(side="left", padx=2)
        for label, command in (
            ("打开", self._action_open),
            ("保存", self._action_save),
            ("另存为", self._action_save_as),
            ("查找 Ctrl+F", self._open_find),
        ):
            self._button(
                bar, label, command, bg=TOOLBAR, fg="#b9cbe0",
                active_bg="#172c45", padx=11,
            ).pack(side="left", padx=2)
        tk.Label(
            bar, text=f"{RELEASE_LABEL} · {X_GRAMMAR_GENERATION}", bg=TOOLBAR, fg=SUBTLE, font=(UI, 9)
        ).pack(side="right")

        # ---- body -------------------------------------------------------
        body = tk.Frame(self, bg=BG)
        body.grid(row=2, column=0, sticky="nsew", padx=14, pady=(14, 12))
        body.grid_columnconfigure(0, minsize=226)
        body.grid_columnconfigure(1, weight=3, minsize=450)
        body.grid_columnconfigure(2, weight=2, minsize=375)
        body.grid_rowconfigure(0, weight=1)
        self._build_sidebar(body)
        self._build_editor(body)
        self._build_output(body)

        # ---- status bar -------------------------------------------------
        status = tk.Frame(self, bg="#060e19", height=30)
        status.grid(row=3, column=0, sticky="ew")
        status.grid_propagate(False)
        tk.Label(
            status, text="●", bg="#060e19", fg=ACCENT, font=(UI, 8)
        ).pack(side="left", padx=(16, 5))
        self.status_path = tk.Label(
            status, text="未打开文件", bg="#060e19", fg=MUTED, font=(UI, 9)
        )
        self.status_path.pack(side="left")
        self.status_cursor = tk.Label(
            status, text="行 1，列 1", bg="#060e19", fg=MUTED, font=(UI, 9)
        )
        self.status_cursor.pack(side="right", padx=(16, 18))
        tk.Label(
            status, text="UTF-8", bg="#060e19", fg=SUBTLE, font=(UI, 9)
        ).pack(side="right", padx=10)

    def _build_sidebar(self, body: tk.Frame) -> None:
        side = tk.Frame(
            body, width=226, bg=PANEL, highlightbackground=BORDER, highlightthickness=1
        )
        side.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        side.grid_propagate(False)

        tk.Label(
            side, text="示例程序", bg=PANEL, fg=SKY,
            font=(UI, 10, "bold"), anchor="w",
        ).pack(fill="x", padx=15, pady=(15, 1))
        tk.Label(
            side, text="带文件 / 无文件 · 点字母开合 · F5 运行", bg=PANEL, fg=SUBTLE,
            font=(UI, 8), anchor="w",
        ).pack(fill="x", padx=15, pady=(0, 10))

        self.sample_buttons: dict[str, tk.Button] = {}
        self._sample_group_headers: dict[str, tk.Button] = {}
        self._sample_group_bodies: dict[str, list[tk.Button]] = {}
        self._sample_group_frames: dict[str, tk.Frame] = {}
        groups: dict[str, list[Sample]] = {}
        for sample in SAMPLES:
            groups.setdefault(sample.initial, []).append(sample)
        for initial in sorted(groups):
            header = tk.Button(
                side,
                text="",
                anchor="w",
                command=lambda letter=initial: self._toggle_sample_group(letter),
                bg="#0c1b2e",
                fg=GOLD,
                activebackground="#17324f",
                activeforeground="#fef3c7",
                relief="flat",
                bd=0,
                highlightthickness=0,
                padx=15,
                pady=5,
                cursor="hand2",
                font=(UI, 9, "bold"),
            )
            header.pack(fill="x", pady=(2, 0))
            self._sample_group_headers[initial] = header
            group_frame = tk.Frame(side, bg=PANEL)
            group_frame.pack(fill="x")
            self._sample_group_frames[initial] = group_frame
            buttons: list[tk.Button] = []
            for sample in sorted(groups[initial], key=lambda item: item.key):
                btn = tk.Button(
                    group_frame,
                    text=f"  {sample.icon}   {sample.title}",
                    anchor="w",
                    command=lambda key=sample.key: self._choose_sample(key),
                    bg="#10243d",
                    fg="#d7e5f5",
                    activebackground="#183a60",
                    activeforeground="#ffffff",
                    relief="flat",
                    bd=0,
                    highlightthickness=0,
                    padx=8,
                    pady=8,
                    cursor="hand2",
                    font=(UI, 9),
                )
                buttons.append(btn)
                self.sample_buttons[sample.key] = btn
            self._sample_group_bodies[initial] = buttons
            # Packing order is established here; _apply_sample_groups only
            # packs/forgets these same child buttons within each group.
        self._apply_sample_groups()

        tk.Frame(side, bg=BORDER, height=1).pack(fill="x", padx=15, pady=(15, 12))
        tk.Label(
            side, text="语言速览", bg=PANEL, fg=SKY,
            font=(UI, 10, "bold"), anchor="w",
        ).pack(fill="x", padx=15, pady=(0, 6))
        for token, description in (
              ("dif", "定义函数 · 求和体 / 值返回体"),
              ("if / ifs", "elif / else · 条件分支"),
              ("while", "有界循环"),
              ("for", "0..max · 闭区间循环"),
              ("逻辑", "&& || ! / and or not · 短路"),
              ("list", "异构列表 · 索引 / append"),
              ("printif", "UTF-8 控制台输出"),
              ("uibox", "原生窗口（原型内建）"),
        ):
            row = tk.Frame(side, bg=PANEL)
            row.pack(fill="x", padx=15, pady=2)
            tk.Label(
                row, text=token, bg=PANEL, fg=ACCENT,
                font=(CODE, 9, "bold"), anchor="w",
            ).pack(side="left")
            tk.Label(
                row, text="  " + description, bg=PANEL, fg="#9fb3c8",
                font=(UI, 8), anchor="w",
            ).pack(side="left")
        tk.Label(
            side,
        text=f"{RELEASE_LABEL}\n自有前端 / 语义 / IR\n自有原生 x64 后端首片\nC / Python：原生兼容首片 + 借用回退",
            bg=PANEL, fg=SUBTLE, font=(UI, 8), justify="left",
        ).pack(side="bottom", anchor="w", padx=15, pady=14)

    def _create_editor_widget(self, code: tk.Frame) -> tk.Text:
        """Create one document-owned editor with its own undo and view state."""
        widget = tk.Text(
            code,
            bg=EDITOR,
            fg=TEXT,
            insertbackground=ACCENT,
            insertwidth=2,
            selectbackground="#155e75",
            selectforeground="#f8fafc",
            inactiveselectbackground="#164e63",
            relief="flat",
            bd=0,
            highlightthickness=0,
            wrap="none",
            undo=True,
            maxundo=-1,
            padx=14,
            pady=12,
            font=self.font_code,
            spacing1=1,
            spacing3=1,
            tabs=(self.font_code.measure(" " * 4),),
        )
        widget.grid(row=0, column=1, sticky="nsew")
        widget.tag_configure(
            "comment", foreground="#6f88a6", font=self.font_code_italic
        )
        # C #include and X #xiflook are both preprocessor-style directives.
        # Use one ordinary syntax colour and weight for both -- no background
        # chip. Raise them above comments so a valid header never looks like
        # the muted italic comment style.
        widget.tag_configure(
            "mode_header", foreground=SKY, font=self.font_code_bold
        )
        widget.tag_configure("string", foreground=GOLD)
        widget.tag_configure("keyword", foreground="#7dd3fc", font=self.font_code_bold)
        widget.tag_configure("builtin", foreground=ACCENT)
        widget.tag_configure("number", foreground=PINK)
        widget.tag_configure("operator", foreground="#a7b7cc")
        widget.tag_configure("find_hit", background="#b45309", foreground="#fff7ed")
        for tag in ("operator", "number", "builtin", "keyword", "string",
                    "comment", "mode_header", "find_hit"):
            widget.tag_raise(tag)
        # Bind the concrete widget rather than whichever tab happens to be
        # active later. Switching tabs therefore cannot attach callbacks twice.
        widget.bind("<<Modified>>", self._on_modified)
        widget.bind("<KeyRelease>", self._on_key_release)
        widget.bind("<ButtonRelease-1>", self._on_text_click)
        widget.bind("<Tab>", self._insert_tab)
        widget.bind("<Return>", self._insert_newline_indent)
        widget.bind("<KP_Enter>", self._insert_newline_indent)
        widget.bind("<Down>", self._completion_move_down)
        widget.bind("<Up>", self._completion_move_up)
        widget.bind("<Escape>", lambda _e: (self._hide_completions(), "break")[1])
        widget.bind("<Configure>", lambda _e: self._draw_line_numbers())
        return widget

    # --------------------------------------------------------------- tabs
    def _on_tab_row_configure(self, _event=None) -> None:
        if not hasattr(self, "tab_canvas"):
            return
        box = self.tab_canvas.bbox("all")
        if box is not None:
            self.tab_canvas.configure(scrollregion=box)

    def _on_tab_canvas_configure(self, event) -> None:
        self.tab_canvas.itemconfigure(self._tab_window, height=event.height)
        self._on_tab_row_configure()
        self._reveal_active_tab()

    def _scroll_tab_strip(self, event_or_direction) -> str:
        if isinstance(event_or_direction, int):
            step = event_or_direction
        else:
            step = -1 if event_or_direction.delta > 0 else 1
        self.tab_canvas.xview_scroll(step, "units")
        return "break"

    @staticmethod
    def _display_tab_title(title: str, limit: int = 26) -> str:
        title = " ".join(title.splitlines()) or "未命名.x"
        return title if len(title) <= limit else title[: limit - 1] + "…"

    def _refresh_tab_bar(self) -> None:
        if not hasattr(self, "tab_row") or not self.tab_row.winfo_exists():
            return
        for child in self.tab_row.winfo_children():
            child.destroy()
        self._tab_widgets.clear()
        self._tab_labels.clear()
        for index, doc in enumerate(self._documents):
            active = index == self._active_document_index
            pending = doc.dirty or (doc.path is None and doc.sample_key is None)
            bg = "#12324c" if active else "#0a192b"
            fg = GOLD if pending else ("#e6f7ff" if active else "#9fb8d1")
            tab = tk.Frame(
                self.tab_row, bg=bg, highlightthickness=1,
                highlightbackground=ACCENT if active else "#18314e",
                highlightcolor=ACCENT, cursor="hand2",
            )
            tab.pack(side="left", fill="y", padx=(0, 1), pady=(4, 0))
            label = tk.Label(
                tab,
                text=("● " if pending else "") + self._display_tab_title(doc.title),
                bg=bg, fg=fg, font=(UI, 9, "bold" if active else "normal"),
                padx=9, pady=6, cursor="hand2", anchor="w",
            )
            label.pack(side="left")
            close = tk.Label(
                tab, text="×", bg=bg, fg="#9fb8d1" if active else SUBTLE,
                font=(UI, 10, "bold"), padx=7, pady=6, cursor="hand2",
            )
            close.pack(side="left")
            if pending:
                close.configure(fg=GOLD)
            label.bind("<Button-1>", lambda _e, i=index: self._activate_document(i))
            close.bind("<Button-1>", lambda _e, i=index: self._action_close_tab(i))
            tab.bind("<Button-1>", lambda _e, i=index: self._activate_document(i))
            self._tab_widgets[doc.uid] = tab
            self._tab_labels[doc.uid] = label
        self.tab_row.update_idletasks()
        self._on_tab_row_configure()
        self._reveal_active_tab()

    def _reveal_active_tab(self) -> None:
        if not hasattr(self, "tab_canvas"):
            return
        try:
            frame = self._tab_widgets.get(self._active_document.uid)
            width = self.tab_canvas.winfo_width()
            if frame is None or width <= 1:
                return
            self.tab_row.update_idletasks()
            box = self.tab_canvas.bbox("all")
            total = box[2] - box[0] if box is not None else 0
            if total <= width:
                self.tab_canvas.xview_moveto(0.0)
                return
            left = frame.winfo_x()
            right = left + frame.winfo_width()
            visible = self.tab_canvas.canvasx(0)
            if left < visible:
                self.tab_canvas.xview_moveto(left / total)
            elif right > visible + width:
                self.tab_canvas.xview_moveto((right - width) / total)
        except tk.TclError:
            pass

    def _document_status(self, doc: EditorDocument) -> str:
        if doc.path is not None:
            return str(doc.path)
        if doc.sample_key in SAMPLE_BY_KEY:
            sample = SAMPLE_BY_KEY[doc.sample_key]
            kind = f"带文件 {sample.file_name}" if sample.has_file else "无文件"
            return f"示例 · {kind}    ·    {sample.expectation}"
        return f"新文件 · {doc.title} · 尚未保存"

    def _activate_document(self, index: int, force: bool = False) -> bool:
        if not 0 <= index < len(self._documents):
            return False
        if self._busy and not force and index != self._active_document_index:
            # A single active worker is deliberately tied to its source
            # snapshot and owner.  Clicking another tab must not make its
            # diagnostic appear to belong to the new document.
            return False
        if index != self._active_document_index:
            if 0 <= self._active_document_index < len(self._documents):
                self._documents[self._active_document_index].find_query = self.find_var.get()
            self._hide_completions()
            if self._highlight_job is not None:
                try:
                    self.after_cancel(self._highlight_job)
                except tk.TclError:
                    pass
                self._highlight_job = None
            old = self.text
            doc = self._documents[index]
            self._active_document_index = index
            old.grid_remove()
            self.text = doc.widget
            self.text.grid()
        doc = self._active_document
        # The title, dirty state, find bar and buttons all follow the active
        # widget.  Tk keeps each inactive Text's selection/view/undo intact.
        self._set_active_sample(doc.sample_key)
        self.file_title.configure(text=doc.title)
        self._refresh_mode_label()
        self._update_dirty_badge()
        self._highlight_all()
        self._find_syncing = True
        try:
            self.find_var.set(doc.find_query)
        finally:
            self._find_syncing = False
        if doc.find_visible:
            self.find_bar.pack(fill="x")
            self._find_refresh(None, navigate=False)
        else:
            self.find_bar.pack_forget()
        self._draw_line_numbers()
        self._update_cursor()
        self.status_path.configure(text=self._document_status(doc))
        self._refresh_tab_bar()
        return True

    def _register_document(
        self, *, title: str, text: str, path: Path | None, language: str,
        sample_key: str | None = None, activate: bool = True,
    ) -> EditorDocument:
        widget = self._create_editor_widget(self._editor_body)
        doc = EditorDocument(
            uid=self._next_document_uid,
            widget=widget,
            title=title,
            path=path,
            language=language,
            sample_key=sample_key,
        )
        self._next_document_uid += 1
        self._documents.append(doc)
        # Populate before showing, so no Modified event can mark a new tab dirty.
        self._loading = True
        try:
            widget.insert("1.0", text)
            widget.edit_reset()
            widget.edit_modified(False)
        finally:
            self._loading = False
        if activate:
            self.text.grid_remove()
            self._active_document_index = len(self._documents) - 1
            self.text = widget
            widget.grid()
            doc.saved_text = widget.get("1.0", "end-1c")
            self._activate_document(self._active_document_index)
        else:
            doc.saved_text = widget.get("1.0", "end-1c")
            widget.grid_remove()
            self._refresh_tab_bar()
        return doc

    def _build_editor(self, body: tk.Frame) -> None:
        card = tk.Frame(
            body, bg=PANEL, highlightbackground=BORDER, highlightthickness=1
        )
        card.grid(row=0, column=1, sticky="nsew", padx=(0, 12))

        # A compact browser/VSCode-like document strip. Each tab is a real
        # lightweight control backed by a separate Tk Text widget, while the
        # title bar below continues to show the active document's full state.
        self.tab_strip = tk.Frame(card, bg="#081322", height=38)
        self.tab_strip.pack(fill="x")
        self.tab_strip.pack_propagate(False)
        self.tab_canvas = tk.Canvas(
            self.tab_strip, bg="#081322", height=37, highlightthickness=0, bd=0,
        )
        self.tab_canvas.pack(fill="both", expand=True)
        self.tab_row = tk.Frame(self.tab_canvas, bg="#081322")
        self._tab_window = self.tab_canvas.create_window(
            (0, 0), window=self.tab_row, anchor="nw"
        )
        self.tab_canvas.bind("<Configure>", self._on_tab_canvas_configure)
        self.tab_canvas.bind("<MouseWheel>", self._scroll_tab_strip)
        self.tab_canvas.bind("<Button-4>", lambda _e: self._scroll_tab_strip(-1))
        self.tab_canvas.bind("<Button-5>", lambda _e: self._scroll_tab_strip(1))
        self.tab_row.bind("<Configure>", self._on_tab_row_configure)

        head = tk.Frame(card, bg=PANEL, height=44)
        head.pack(fill="x")
        head.pack_propagate(False)
        self.file_title = tk.Label(
            head, text="未命名.x", bg=PANEL, fg="#f1f5f9", font=(UI, 10, "bold")
        )
        self.file_title.pack(side="left", padx=(15, 8), pady=11)
        self.dirty_label = tk.Label(
            head, text="", bg=PANEL, fg=GOLD, font=(UI, 8)
        )
        self.dirty_label.pack(side="left")
        self.mode_label = tk.Label(
            head, text="● 识别模式中…", bg=PANEL, fg=ACCENT,
            font=(UI, 8, "bold"),
        )
        self.mode_label.pack(side="right", padx=15)

        code = tk.Frame(card, bg=EDITOR)
        code.pack(fill="both", expand=True)
        code.grid_rowconfigure(0, weight=1)
        code.grid_columnconfigure(1, weight=1)

        self.lineno = tk.Canvas(
            code, width=50, bg="#081322", highlightthickness=0, bd=0
        )
        self.lineno.grid(row=0, column=0, sticky="ns")

        self._editor_body = code
        self.text = self._create_editor_widget(code)
        self._documents.append(
            EditorDocument(
                uid=self._next_document_uid,
                widget=self.text,
                title="未命名.x",
                language=ml.X,
            )
        )
        self._next_document_uid += 1
        self._active_document_index = 0
        self._refresh_tab_bar()
        self._refresh_mode_label("")

        self.vscroll = ttk.Scrollbar(
            code, orient="vertical", command=self._yview,
            style="X.Vertical.TScrollbar",
        )
        self.vscroll.grid(row=0, column=2, sticky="ns")
        self.hscroll = ttk.Scrollbar(
            code, orient="horizontal", command=self.text.xview,
            style="X.Horizontal.TScrollbar",
        )
        self.hscroll.grid(row=1, column=1, sticky="ew")
        self.text.configure(
            yscrollcommand=self._on_yscroll, xscrollcommand=self._on_xscroll
        )

        # Hidden until Ctrl+F or the toolbar button opens it.  Packed after
        # ``code`` so it sits below the editor/horizontal scrollbar.
        self.find_bar = tk.Frame(card, bg="#0b1b2e")
        tk.Label(
            self.find_bar, text="查找", bg="#0b1b2e", fg=SKY,
            font=(UI, 9, "bold"),
        ).pack(side="left", padx=(12, 6), pady=5)
        self.find_var = tk.StringVar(self, value="")
        self.find_entry = tk.Entry(
            self.find_bar, textvariable=self.find_var, bg="#081322", fg="#e2e8f0",
            insertbackground=ACCENT, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=ACCENT, font=(UI, 10),
        )
        self.find_entry.pack(side="left", fill="x", expand=True, ipady=3)
        for label, step in (("↑ 上一个", -1), ("↓ 下一个", 1)):
            self._button(
                self.find_bar, label, lambda n=step: self._find_refresh(n),
                bg="#17304b", fg="#cfe3f5", active_bg="#26496b", padx=8, pady=4,
            ).pack(side="left", padx=(6, 0))
        self.find_count = tk.Label(
            self.find_bar, text="输入关键词", bg="#0b1b2e", fg=GOLD,
            font=(UI, 8), width=11,
        )
        self.find_count.pack(side="left", padx=4)
        self._button(
            self.find_bar, "关闭 Esc", self._close_find,
            bg="#17304b", fg="#cfe3f5", active_bg="#26496b", padx=8, pady=4,
        ).pack(side="left", padx=(0, 8))
        self.find_entry.bind("<Return>", lambda _e: self._find_shortcut(1))
        self.find_entry.bind("<Shift-Return>", lambda _e: self._find_shortcut(-1))
        self.find_entry.bind("<Escape>", lambda _e: self._find_shortcut(0))
        self.find_var.trace_add("write", lambda *_args: self._find_query_changed())

    def _build_output(self, body: tk.Frame) -> None:
        card = tk.Frame(
            body, bg=PANEL, highlightbackground=BORDER, highlightthickness=1
        )
        card.grid(row=0, column=2, sticky="nsew")

        head = tk.Frame(card, bg=PANEL, height=44)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(
            head, text="输出与诊断", bg=PANEL, fg="#f1f5f9", font=(UI, 10, "bold")
        ).pack(side="left", padx=15, pady=11)
        self.status_badge = tk.Label(
            head, text="● 就绪", bg="#14273d", fg="#a9bdd3",
            font=(UI, 8, "bold"), padx=10, pady=4,
        )
        self.status_badge.pack(side="right", padx=12, pady=10)

        wrap = tk.Frame(card, bg=CONSOLE)
        wrap.pack(fill="both", expand=True)
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)
        self.output = tk.Text(
            wrap,
            bg=CONSOLE,
            fg="#cbd5e1",
            insertbackground=ACCENT,
            selectbackground="#155e75",
            selectforeground="#ffffff",
            relief="flat",
            bd=0,
            highlightthickness=0,
            wrap="word",
            padx=15,
            pady=13,
            font=self.font_output,
            spacing1=2,
            spacing3=2,
            cursor="arrow",
        )
        self.output.grid(row=0, column=0, sticky="nsew")
        oscr = ttk.Scrollbar(
            wrap, orient="vertical", command=self.output.yview,
            style="X.Vertical.TScrollbar",
        )
        oscr.grid(row=0, column=1, sticky="ns")
        self.output.configure(yscrollcommand=oscr.set, state="disabled")
        self.output.tag_configure("muted", foreground=SUBTLE)
        self.output.tag_configure("line", foreground="#233a52")
        self.output.tag_configure("accent", foreground=SKY)
        self.output.tag_configure("teal", foreground=ACCENT)
        self.output.tag_configure("ok", foreground=GREEN)
        self.output.tag_configure("warn", foreground=GOLD)
        self.output.tag_configure("error", foreground=ROSE)
        self.output.tag_configure("stdout", foreground="#e2e8f0")
        self.output.tag_configure("ir", foreground="#93c5fd")

        footer = tk.Frame(card, bg="#0a1829", height=40)
        footer.pack(fill="x")
        footer.pack_propagate(False)
        tk.Label(
            footer,
            text="命令",
            bg="#0a1829", fg=ACCENT, font=(UI, 9, "bold"),
        ).pack(side="left", padx=(13, 8), pady=10)
        self.command_var = tk.StringVar(value=COMMAND_HINT)
        self.command_entry = tk.Entry(
            footer,
            textvariable=self.command_var,
            bg="#10243d",
            fg=SUBTLE,
            insertbackground=ACCENT,
            selectbackground="#155e75",
            selectforeground="#ffffff",
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#1c3350",
            highlightcolor=ACCENT,
            font=(CODE, 10),
        )
        self.command_entry.pack(side="left", fill="x", expand=True, pady=8, ipady=3)
        self.command_entry.bind("<FocusIn>", self._on_command_focus_in)
        self.command_entry.bind("<FocusOut>", self._on_command_focus_out)
        self.command_entry.bind("<Return>", self._submit_command)
        self.command_entry.bind("<KP_Enter>", self._submit_command)
        tk.Label(
            footer, text="↵", bg="#0a1829", fg=SUBTLE, font=(UI, 10),
        ).pack(side="right", padx=(6, 12), pady=10)

        self._output_clear()
        self._output_write("X Studio", "accent")
        self._output_write(f"  ·  {RELEASE_LABEL} 编译器工作台\n", "muted")
        self._output_write("\nX / C / Python 三语言工作台已就绪；X 走自有前端与原生 x64 后端首片；C/Python 支持限域原生兼容首片（共用自有 native-x64），子集外可回退借用宿主。", "stdout")
        self._output_write("\n\nF5", "teal")
        self._output_write(" 编译并运行     ", "muted")
        self._output_write("Ctrl+B", "teal")
        self._output_write(" 生成 EXE     ", "muted")
        self._output_write("F6", "teal")
        self._output_write(" 查看结构化 IR\n", "muted")
        self._output_write("\nCtrl+/", "teal")
        self._output_write(" 切换 ## 行注释     ", "muted")
        self._output_write("Enter", "teal")
        self._output_write(" 自动续写缩进\n", "muted")
        self._output_write("\n/?", "teal")
        self._output_write(" 或 ", "muted")
        self._output_write("help", "teal")
        self._output_write(" 调出 X 语言字典（在下方的命令栏输入并回车）\n", "muted")
        for dependency in self._host_dependencies.values():
            if dependency.available:
                runtime_note = (
                    "随便携包附带，仍是借用宿主"
                    if dependency.language == ml.PYTHON and is_frozen_app()
                    else "借用，未内置"
                )
                self._output_write(
                    f"\n{dependency.language} 兼容依赖 · ✓ {dependency.tool} {dependency.version}（{runtime_note}）",
                    "muted",
                )
            else:
                self._output_write(
                    f"\n{dependency.language} 兼容依赖 · ✕ {dependency.tool} 不可用；仅可编写，不能调试或编译",
                    "warn",
                )
        self._output_write("\nX-0.1.3：C 头 #include 不再能编译 X；#xiflook<> 留空默认 astdio.xh，其他 X 库必须填名。\n", "muted")
        self._output_write("Ctrl+Space 可手动补全；输入标识符前缀也会弹出候选。\n", "muted")
        self._output_write("Ctrl+F 可在当前编辑器中查找；Enter 下一处，Shift+Enter 上一处，Esc 关闭。\n", "muted")
        self._output_write("Alt+C 可取消正在运行的 X 控制台程序：终止整棵进程树，并保留已显示输出。\n", "muted")
        self._output_write(f"\n提示：当前仅实现 {RELEASE_LABEL} 工程小切片；这不是完整 X。\n", "muted")

    # ----------------------------------------------------------- bindings
    def _bind_shortcuts(self) -> None:
        self.bind_all("<Control-s>", lambda _e: self._shortcut(self._action_save))
        self.bind_all("<Control-S>", lambda _e: self._shortcut(self._action_save_as))
        self.bind_all("<Control-n>", lambda _e: self._shortcut(self._action_new))
        self.bind_all("<Control-o>", lambda _e: self._shortcut(self._action_open))
        self.bind_all("<Control-b>", lambda _e: self._shortcut(self._action_build))
        self.bind_all("<F5>", lambda _e: self._shortcut(self._action_run))
        self.bind_all("<F6>", lambda _e: self._shortcut(self._action_ir))
        self.bind_all("<Control-slash>", self._toggle_line_comment)
        self.bind_all("<Control-space>", lambda _e: (self._show_completions(True), "break")[1])
        self.bind_all("<Control-f>", lambda _e: self._shortcut(self._open_find))
        self.bind_all("<Alt-c>", lambda _e: self._shortcut(self._action_cancel))
        self.bind_all("<Alt-C>", lambda _e: self._shortcut(self._action_cancel))
        self.bind_all("<Control-t>", lambda _e: self._shortcut(self._action_new))
        self.bind_all("<Control-w>", lambda _e: self._shortcut(self._action_close_tab))
        self.bind_all("<Control-Tab>", lambda _e: self._switch_tab(1))
        self.bind_all("<Control-Shift-Tab>", lambda _e: self._switch_tab(-1))

    def _switch_tab(self, delta: int) -> str:
        if len(self._documents) > 1 and not self._busy:
            self._activate_document(
                (self._active_document_index + delta) % len(self._documents)
            )
            self.text.focus_set()
        return "break"

    @staticmethod
    def _shortcut(callback) -> str:
        callback()
        return "break"

    # ------------------------------------------------------------ editor
    def _auto_start(
        self, initial: str | None, sample_key: str | None, auto_run: bool
    ) -> None:
        if initial:
            try:
                self.load_path(Path(initial))
            except Exception as exc:
                self._show_error("无法打开源文件", str(exc))
                self._load_sample(SAMPLE_BY_KEY.get("flow", SAMPLES[0]))
        else:
            self._load_sample(SAMPLE_BY_KEY.get(sample_key or "flow", SAMPLES[1]))
        if auto_run:
            self._action_run()

    def _set_active_sample(self, key: str | None) -> None:
        self._active_sample = key
        if key in SAMPLE_BY_KEY and hasattr(self, "_sample_group_headers"):
            self._sample_expanded = SAMPLE_BY_KEY[key].initial
            self._apply_sample_groups()
        for sample_key, button in self.sample_buttons.items():
            if sample_key == key:
                button.configure(bg="#0e7490", fg="#ffffff", activebackground="#1093b3")
            else:
                button.configure(bg="#10243d", fg="#d7e5f5", activebackground="#183a60")

    def _load_sample(self, sample: Sample) -> None:
        self._set_active_sample(sample.key)
        title = sample.file_name or "无文件片段"
        self._load_text(sample.code, title, None)
        kind = f"带文件 {sample.file_name}" if sample.has_file else "无文件"
        self.status_path.configure(text=f"示例 · {kind}    ·    {sample.expectation}")

    def _apply_sample_groups(self) -> None:
        """Keep a compact accordion: one expanded first-letter stack at a time."""
        for initial, header in self._sample_group_headers.items():
            expanded = self._sample_expanded == initial
            arrow = "▼" if expanded else "▶"
            buttons = self._sample_group_bodies[initial]
            frame = self._sample_group_frames[initial]
            header.configure(text=f" {arrow}  {initial}  ·  {len(buttons)} 个示例")
            for button in buttons:
                if expanded:
                    button.pack(fill="x", padx=12, pady=3)
                else:
                    button.pack_forget()
            if expanded:
                # Tk retains a frame's old geometry after its last packed child
                # is forgotten.  Hide and re-pack the whole body, anchored back
                # after its header, so a collapsed section really gives its
                # rows back to the following headers.
                frame.pack(fill="x", after=header)
            else:
                frame.pack_forget()

    def _toggle_sample_group(self, initial: str) -> str:
        self._sample_expanded = None if self._sample_expanded == initial else initial
        self._apply_sample_groups()
        return "break"

    def _choose_sample(self, key: str) -> None:
        if self._busy:
            return
        if not self._confirm_discard():
            return
        self._load_sample(SAMPLE_BY_KEY[key])

    def _load_text(self, text: str, title: str, path: Path | None) -> None:
        self._loading = True
        try:
            self.text.delete("1.0", "end")
            self.text.insert("1.0", text)
            self.text.mark_set("insert", "1.0")
            self.text.see("insert")
            self.text.edit_reset()
            self.text.edit_modified(False)
        finally:
            self._loading = False
        self._current_path = path
        self._current_title = title
        self._language = ml.language_for_name(path.name if path is not None else title)
        self._active_document.saved_text = self.text.get("1.0", "end-1c")
        self._active_document.find_index = -1
        self._dirty = False
        self._hide_completions()
        self._refresh_mode_label(text)
        self.file_title.configure(text=title)
        self._update_dirty_badge()
        self._highlight_all()
        if self._find_visible:
            self._find_refresh(None)
        self._draw_line_numbers()
        self._update_cursor()
        self.status_path.configure(text=self._document_status(self._active_document))
        self._refresh_tab_bar()

    def _refresh_mode_label(self, text: str | None = None) -> None:
        """Show X mode / language toolchain without pretending C is X."""
        if text is None:
            text = self.text.get("1.0", "end-1c")
        if self._language != ml.X:
            if ml.native_compatible(self._language, text):
                self.mode_label.configure(
                    text=ml.native_badge(self._language), fg=ACCENT
                )
                return
            dependency = self._host_dependencies.get(self._language)
            if dependency is not None and not dependency.available:
                self.mode_label.configure(
                    text=f"✕ {dependency.tool} 不可用 · 仅可编写", fg=ROSE
                )
            else:
                self.mode_label.configure(text=ml.badge(self._language), fg=ACCENT)
            return
        info = inspect_source(text)
        self._source_mode = info
        color = ACCENT if info.headed else SKY
        label = info.badge
        if info.c_header_lines:
            color = ROSE
        else:
            try:
                resolve_libraries(text, self._current_title or "<editor>")
            except Exception as exc:
                color = ROSE
                label = f"✕ {getattr(exc, 'code', 'XV')} · {getattr(exc, 'diagnostic', exc)}"
        self.mode_label.configure(
            text=label, fg=color
        )

    def load_path(self, path: Path) -> None:
        path = path.resolve()
        text = _read_source(path)
        self._set_active_sample(None)
        self._load_text(text, path.name, path)
        self.status_path.configure(text=str(path))

    def _insert_tab(self, _event=None) -> str:
        if self._completion_popup is not None and self._completion_is_current():
            return self._accept_completion()
        self._hide_completions()
        self._delete_selection_for_edit()
        self.text.insert("insert", " " * 4)
        return "break"

    def _insert_newline_indent(self, _event=None) -> str:
        """VS Code-style Enter: keep indentation and open a block after ':'."""
        if self._completion_popup is not None and self._completion_is_current():
            return self._accept_completion()
        self._hide_completions()
        self._delete_selection_for_edit()
        line = self.text.get("insert linestart", "insert lineend")
        before = self.text.get("insert linestart", "insert")
        indent = re.match(r"[ \t]*", line).group(0)
        opens = before.rstrip().endswith(":")
        if self._language == ml.C:
            opens = before.rstrip().endswith("{")
        extra = "    " if opens else ""
        self.text.insert("insert", "\n" + indent + extra)
        self.text.see("insert")
        return "break"

    def _delete_selection_for_edit(self) -> None:
        """Replace/delete an active selection instead of inserting inside it."""
        if self.text.tag_ranges("sel"):
            start = self.text.index("sel.first")
            self.text.delete("sel.first", "sel.last")
            self.text.mark_set("insert", start)

    def _toggle_line_comment(self, _event=None) -> str:
        """Ctrl+/: toggle X's recommended ``##`` line comments.

        The active line is used when there is no selection.  Blank lines are
        skipped; if every non-blank selected line is already a ``##`` line,
        one marker (and its optional following space) is removed from each.
        The edit is one native Tk undo group.
        """
        try:
            first = self.text.index("sel.first")
            last = self.text.index("sel.last")
        except tk.TclError:
            first = self.text.index("insert linestart")
            last = self.text.index("insert lineend")
        first_line = int(first.split(".")[0])
        last_line = int(last.split(".")[0])
        if last.split(".")[1] == "0" and last_line > first_line:
            last_line -= 1
        lines = [
            self.text.get(f"{line}.0", f"{line}.end")
            for line in range(first_line, last_line + 1)
        ]
        def protected(line: str) -> bool:
            # Python's shebang is executable syntax, not a comment we own.
            return self._language == ml.PYTHON and line.lstrip().startswith("#!")

        active = [line for line in lines if line.strip() and not protected(line)]
        if not active:
            return "break"
        marker = "##" if self._language == ml.X else ("//" if self._language == ml.C else "#")
        escaped = re.escape(marker)
        all_commented = all(line.lstrip().startswith(marker) for line in active)
        changed = False
        self.text.edit_separator()
        for offset, old in enumerate(lines):
            if not old.strip() or protected(old):
                continue
            if all_commented:
                new = re.sub(r"^([ \t]*)" + escaped + r"[ \t]?", r"\1", old, count=1)
            elif old.lstrip().startswith(marker):
                continue
            else:
                new = re.sub(r"^([ \t]*)", lambda m: m.group(1) + marker + " ", old, count=1)
            if new != old:
                number = first_line + offset
                self.text.delete(f"{number}.0", f"{number}.end")
                self.text.insert(f"{number}.0", new)
                changed = True
        self.text.edit_separator()
        if changed:
            self.text.tag_remove("sel", "1.0", "end")
            self.text.mark_set("insert", f"{first_line}.0")
            self.text.see("insert")
            self._update_cursor()
        return "break"

    def _on_modified(self, _event=None) -> None:
        widget = getattr(_event, "widget", None) or self.text
        if not widget.edit_modified():
            return
        widget.edit_modified(False)
        if self._loading:
            return
        doc = next((item for item in self._documents if item.widget is widget), None)
        if doc is None:
            return
        is_dirty = widget.get("1.0", "end-1c") != doc.saved_text
        if is_dirty != doc.dirty:
            doc.dirty = is_dirty
            if doc.uid == self._active_document.uid:
                self._update_dirty_badge()
        if widget is not self.text:
            # A delayed Modified event belongs to the document that produced
            # it, never to the newly selected tab.
            return
        if self._completion_popup is not None and not self._completion_is_current():
            self._hide_completions()
        self._refresh_mode_label()
        self._schedule_highlight()
        if self._find_visible:
            self._find_refresh(None, navigate=False)
        self._update_cursor()

    def _update_dirty_badge(self) -> None:
        if self._dirty:
            self.dirty_label.configure(text="●  未保存", fg=GOLD)
        elif self._current_path is None:
            if self._active_sample is not None:
                self.dirty_label.configure(text="内置示例", fg=SUBTLE)
            else:
                self.dirty_label.configure(text="新文件 · 未保存", fg=GOLD)
        else:
            self.dirty_label.configure(text="✓  已保存", fg=GREEN)
        self._refresh_tab_bar()

    def _schedule_highlight(self) -> None:
        if self._highlight_job is not None:
            try:
                self.after_cancel(self._highlight_job)
            except tk.TclError:
                pass
        self._highlight_job = self.after(110, self._highlight_all)

    def _highlight_all(self) -> None:
        pending_job = self._highlight_job
        self._highlight_job = None
        if pending_job is not None:
            try:
                self.after_cancel(pending_job)
            except tk.TclError:
                pass
        if not self.text.winfo_exists():
            return
        for tag in (
            "comment", "mode_header", "string", "keyword", "builtin",
            "number", "operator",
        ):
            self.text.tag_remove(tag, "1.0", "end")
        content = self.text.get("1.0", "end-1c")
        if self._language != ml.X:
            for tag, start, end in ml.highlight_spans(content, self._language):
                self.text.tag_add(tag, f"1.0+{start}c", f"1.0+{end}c")
            for tag in (
                "operator", "number", "builtin", "keyword", "string", "comment",
                "mode_header", "find_hit",
            ):
                self.text.tag_raise(tag)
            return
        patterns = (
            # Triple-delimited strings are allowed to span physical lines;
            # ordinary quote forms remain single-line.  Header/comment
            # spans are raised above strings afterwards.
            ("string", r'"""(?:\\[\s\S]|[^"\\])*"""|\'\'\'(?:\\[\s\S]|[^\'\\])*\'\'\''
                       r'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''),
            ("keyword", r"\b(?:dif|ifs|if|elif|else|while|for|break|continue|ruturn|len|true|True|false|False|and|or|not)\b"),
            ("builtin", r"\b(?:printif|uibox|int|str)\b"),
            ("number", r"\b\d+\b"),
            ("operator", r"&&|=&=|\|\||<==|==>|===|==|!=|<=|>=|[+\-*/%=<>!&]"),
        )
        for tag, pattern in patterns:
            for match in re.finditer(pattern, content):
                self.text.tag_add(
                    tag,
                    f"1.0+{match.start()}c",
                    f"1.0+{match.end()}c",
                )
        for span in header_spans(content):
            if span.kind == "xiflook":
                self.text.tag_add(
                    "mode_header",
                    f"1.0+{span.start}c",
                    f"1.0+{span.end}c",
                )
        for span in comment_spans(content):
            self.text.tag_add(
                "comment",
                f"1.0+{span.start}c",
                f"1.0+{span.end}c",
            )
        self.text.tag_raise("operator")
        self.text.tag_raise("number")
        self.text.tag_raise("builtin")
        self.text.tag_raise("keyword")
        self.text.tag_raise("string")
        self.text.tag_raise("comment")
        self.text.tag_raise("mode_header")
        self.text.tag_raise("find_hit")

    def _open_find(self) -> str:
        """Open the in-editor find bar and seed it with a single-line selection."""
        self._hide_completions()
        try:
            selected = self.text.get("sel.first", "sel.last")
        except tk.TclError:
            selected = ""
        if selected and "\n" not in selected and len(selected) <= 80:
            self.find_var.set(selected)
        self.find_bar.pack(fill="x")
        self._find_visible = True
        self.find_entry.focus_set()
        self.find_entry.selection_range(0, "end")
        self._find_refresh(None)
        self.text.focus_set()
        self.find_entry.focus_set()
        return "break"

    def _close_find(self) -> str:
        self.find_bar.pack_forget()
        self._find_visible = False
        self._find_index = -1
        self._find_spans = []
        self.text.tag_remove("find_hit", "1.0", "end")
        self.text.tag_remove("sel", "1.0", "end")
        self.text.focus_set()
        return "break"

    def _find_query_changed(self) -> None:
        if getattr(self, "_find_syncing", False):
            return
        if getattr(self, "_find_visible", False):
            self._find_refresh(None)

    def _find_shortcut(self, step: int | None) -> str:
        if step == 0:
            return self._close_find()
        self._find_refresh(step)
        return "break"

    def _find_refresh(self, step: int | None, *, navigate: bool = True) -> None:
        """Literal, case-insensitive search over the visible source text.

        All hits get a non-intrusive amber tag; the current hit is also the
        editor selection and is scrolled into view.  ``None`` restarts at the
        first hit, +1/-1 wraps through hits, so the find bar stays responsive.
        """
        if not self._find_visible:
            return
        anchor: int | None = None
        if not navigate:
            try:
                ranges = self.text.tag_ranges("sel")
                if len(ranges) == 2 and self.text.compare(ranges[0], "<", ranges[1]):
                    anchor = len(self.text.get("1.0", ranges[0]))
            except tk.TclError:
                anchor = None
        self.text.tag_remove("find_hit", "1.0", "end")
        query = self.find_var.get()
        self._active_document.find_query = query
        content = self.text.get("1.0", "end-1c")
        spans = [
            (m.start(), m.end())
            for m in re.finditer(re.escape(query), content, re.IGNORECASE)
        ] if query else []
        self._find_spans = spans
        if not query:
            self._find_index = -1
            self.find_count.configure(text="输入关键词")
            if navigate:
                self.text.tag_remove("sel", "1.0", "end")
            return
        if not spans:
            self._find_index = -1
            self.find_count.configure(text="无匹配")
            if navigate:
                self.text.tag_remove("sel", "1.0", "end")
            return
        if not navigate:
            # Typing changes only the hit decoration/count.  Never select the
            # first match or move insert while the user is editing, otherwise
            # the next keystroke lands in the wrong line.
            index = -1
            if anchor is not None:
                for number, (start, end) in enumerate(spans):
                    if start <= anchor < end or start >= anchor:
                        index = number
                        break
            if index < 0:
                index = self._find_index if 0 <= self._find_index < len(spans) else 0
            self._find_index = index
            for start, end in spans:
                self.text.tag_add("find_hit", f"1.0+{start}c", f"1.0+{end}c")
            self.text.tag_raise("find_hit")
            self.find_count.configure(text=f"{index + 1} / {len(spans)}")
            return
        if step is None or not 0 <= self._find_index < len(spans):
            index = 0
        else:
            index = (self._find_index + step) % len(spans)
        self._find_index = index
        for start, end in spans:
            self.text.tag_add("find_hit", f"1.0+{start}c", f"1.0+{end}c")
        self.text.tag_raise("find_hit")
        start, end = spans[index]
        first, last = f"1.0+{start}c", f"1.0+{end}c"
        self.text.tag_remove("sel", "1.0", "end")
        self.text.tag_add("sel", first, last)
        self.text.mark_set("insert", last)
        self.text.see(first)
        self.find_count.configure(text=f"{index + 1} / {len(spans)}")

    def _on_cursor_event(self, _event=None) -> None:
        self._update_cursor()
        self._draw_line_numbers()

    def _on_text_click(self, _event=None) -> None:
        # A popup anchored to the old caret must not accept into the new one.
        self._hide_completions()
        self._on_cursor_event()

    def _on_key_release(self, event=None) -> None:
        self._on_cursor_event(event)
        if event is None or event.keysym in {"Up", "Down", "Return", "Tab", "Escape"}:
            return
        if getattr(event, "char", "") and re.match(r"[A-Za-z_0-9]", event.char):
            self._show_completions(False)
        elif self._completion_popup is not None:
            self._hide_completions()

    def _hide_completions(self) -> None:
        popup = getattr(self, "_completion_popup", None)
        if popup is not None:
            try:
                popup.destroy()
            except tk.TclError:
                pass
        self._completion_popup = None
        self._completion_list = None
        self._completion_values = ()
        self._completion_prefix = ""
        self._completion_owner_uid = None
        self._completion_snapshot = ""

    def _show_completions(self, manual: bool = False) -> None:
        if self._language == ml.X and self._source_mode.c_header_lines and manual:
            self._set_output_hint("X-0.1.3 已禁用 C 头；请改用 #xiflook<> 或 .c 文件。")
        line = self.text.get("insert linestart", "insert")
        match = re.search(r"[A-Za-z_][A-Za-z0-9_]*$", line)
        prefix = match.group(0) if match else ""
        if not prefix:
            self._hide_completions()
            return
        source = self.text.get("1.0", "end-1c")
        values = tuple(v for v in ml.completion_candidates(self._language, prefix, source) if v != prefix)
        if not values:
            self._hide_completions()
            return
        self._hide_completions()
        self._completion_prefix = prefix
        self._completion_values = values[:12]
        self._completion_owner_uid = self._active_document.uid
        self._completion_snapshot = source
        popup = tk.Toplevel(self)
        popup.overrideredirect(True)
        popup.configure(bg=ACCENT)
        try:
            popup.attributes("-topmost", True)
        except tk.TclError:
            pass
        self._completion_popup = popup
        box = tk.Listbox(
            popup, height=min(8, len(self._completion_values)), width=36,
            bg="#10243d", fg="#e2e8f0", selectbackground="#0e7490",
            selectforeground="#ffffff", relief="flat", bd=0,
            highlightthickness=0, font=(CODE, 10), activestyle="none",
        )
        box.pack(padx=1, pady=1)
        self._completion_list = box
        for value in self._completion_values:
            box.insert("end", value)
        box.selection_set(0)
        box.bind("<ButtonRelease-1>", lambda _e: self._accept_completion())
        bbox = self.text.bbox("insert")
        if bbox is not None:
            x = self.text.winfo_rootx() + bbox[0]
            y = self.text.winfo_rooty() + bbox[1] + bbox[3] + 2
            popup.geometry(f"+{x}+{y}")

    def _completion_move(self, delta: int) -> str:
        box = self._completion_list
        if box is None:
            return ""
        size = len(self._completion_values)
        if not size:
            return "break"
        selected = box.curselection()
        index = (selected[0] if selected else 0) + delta
        index = max(0, min(size - 1, index))
        box.selection_clear(0, "end")
        box.selection_set(index)
        box.activate(index)
        box.see(index)
        return "break"

    def _completion_move_down(self, _event=None) -> str:
        return self._completion_move(1)

    def _completion_move_up(self, _event=None) -> str:
        return self._completion_move(-1)

    def _completion_is_current(self) -> bool:
        """Whether the caret still ends with the prefix that opened popup."""
        prefix = getattr(self, "_completion_prefix", "")
        if not prefix or getattr(self, "_completion_list", None) is None:
            return False
        if getattr(self, "_completion_owner_uid", None) != self._active_document.uid:
            return False
        try:
            insert = self.text.index("insert")
            start = f"{insert}-{len(prefix)}c"
            return (self.text.get("1.0", "end-1c") == self._completion_snapshot
                    and self.text.compare(start, ">=", "insert linestart") and (
                self.text.get(start, insert) == prefix
            ))
        except tk.TclError:
            return False

    def _accept_completion(self) -> str:
        box = self._completion_list
        if box is None or not self._completion_values:
            return "break"
        if not self._completion_is_current():
            self._hide_completions()
            return "break"
        selected = box.curselection()
        value = self._completion_values[selected[0] if selected else 0]
        prefix = self._completion_prefix
        insert = self.text.index("insert")
        # Resolve the start to a concrete line.column index *before* deleting.
        # Keeping the relative expression "line.n-Nc" would make Tk clamp the
        # shifted column after the delete and insert the completion inside
        # leading whitespace (the reported mis-positioned completion).
        start = self.text.index(f"{insert}-{len(prefix)}c")
        self.text.delete(start, insert)
        self.text.insert(start, value)
        self.text.mark_set("insert", f"{start}+{len(value)}c")
        self._hide_completions()
        self.text.focus_set()
        self._update_cursor()
        return "break"

    def _update_cursor(self) -> None:
        index = self.text.index("insert")
        line, column = (int(part) for part in index.split("."))
        self.status_cursor.configure(text=f"行 {line}，列 {column + 1}")

    def _on_yscroll(self, first: str, last: str) -> None:
        self.vscroll.set(first, last)
        self._draw_line_numbers()

    def _on_xscroll(self, first: str, last: str) -> None:
        self.hscroll.set(first, last)
        if float(first) <= 0.0 and float(last) >= 1.0:
            self.hscroll.grid_remove()
        else:
            self.hscroll.grid()

    def _yview(self, *args) -> None:
        self.text.yview(*args)
        self._draw_line_numbers()

    def _draw_line_numbers(self) -> None:
        if not hasattr(self, "lineno"):
            return
        self.lineno.delete("all")
        top = int(self.text.index("@0,0").split(".")[0])
        total = int(self.text.index("end-1c").split(".")[0])
        line = max(1, top)
        while line <= total:
            info = self.text.dlineinfo(f"{line}.0")
            if info is None:
                if line > top + 2:
                    break
                line += 1
                continue
            y = info[1] + info[3] // 2
            color = ACCENT if line == int(self.text.index("insert").split(".")[0]) else "#526b88"
            self.lineno.create_text(
                37, y, anchor="e", text=str(line), fill=color, font=self.font_line
            )
            line += 1

    # -------------------------------------------------------------- files
    def _confirm_discard(self, allow_busy: bool = False) -> bool:
        if not self._dirty:
            return True
        choice = messagebox.askyesnocancel(
            "X Studio", f"“{self._current_title}”有未保存的修改。\n\n是否先保存？"
        )
        if choice is None:
            return False
        if choice:
            return self._action_save(allow_busy=allow_busy)
        return True

    def _next_untitled_title(self, language: str) -> str:
        ext = ml.extension(language)
        used = {doc.title.casefold() for doc in self._documents if doc.path is None}
        candidate = f"untitled{ext}"
        counter = 2
        while candidate.casefold() in used:
            candidate = f"untitled-{counter}{ext}"
            counter += 1
        return candidate

    def _document_index_for_path(self, path: Path) -> int | None:
        target = os.path.normcase(os.path.abspath(str(path)))
        for index, doc in enumerate(self._documents):
            if doc.path is not None and os.path.normcase(
                os.path.abspath(str(doc.path))
            ) == target:
                return index
        return None

    def _action_new(self, language: str = ml.X) -> bool:
        """Open a fresh X / C / Python source tab without disturbing others."""
        if language not in ml.LANGUAGES:
            language = ml.X
        if self._busy:
            return False
        title = self._next_untitled_title(language)
        template = NEW_SOURCE_TEMPLATE if language == ml.X else ml.template(language)
        self._register_document(
            title=title, text=template, path=None, language=language,
            sample_key=None, activate=True,
        )
        self.text.mark_set("insert", "end-1c")
        self.text.see("insert")
        self._update_cursor()
        self._draw_line_numbers()
        if language == ml.X:
            message = ("已新建有头模式 X 源文件（X-0.1.3）：#xiflook<> 留空默认 astdio.xh；删去头即无头。\n"
                       "C 头 #include 已不能编译 X；其他 X 库必须在 X 头中填写。")
        elif language == ml.C:
            message = ("已新建 C 源文件。C 由 GCC 借用工具链编译；C++ 兼容性未实践、不保证。\n"
                       "这是宿主 C 语言，不是 X 的有头模式。")
        else:
            message = ("已新建 Python 源文件。Python 由借用解释器运行；这不是 X 的无头模式。\n"
                       "F5 运行；Ctrl+B 检查并生成字节码。")
        self._set_output_hint(message + "\n编写完成后按 Ctrl+S 或“另存为”选择保存位置。")
        return True

    def _open_paths(self, selected_paths: Iterable[str | Path]) -> bool:
        """Open one or more paths as tabs; reuse tabs for already-open files."""
        if self._busy:
            return False
        paths = [Path(item) for item in selected_paths if str(item)]
        if not paths:
            return False
        opened = 0
        failures: list[str] = []
        for raw_path in paths:
            path = raw_path.resolve()
            existing = self._document_index_for_path(path)
            if existing is not None:
                self._activate_document(existing)
                opened += 1
                continue
            try:
                text = _read_source(path)
            except Exception as exc:
                failures.append(f"{path}: {exc}")
                continue
            # The startup sample/blank placeholder behaves like VS Code's
            # pristine welcome tab: the first opened file reuses it. Later
            # opens always create another tab and never discard unsaved text.
            reuse_placeholder = (
                len(self._documents) == 1
                and self._active_document.path is None
                and self._active_document.sample_key is not None
                and not self._dirty
            )
            if reuse_placeholder:
                self._set_active_sample(None)
                self._load_text(text, path.name, path)
            else:
                self._register_document(
                    title=path.name, text=text, path=path,
                    language=ml.language_for_name(path.name),
                    sample_key=None, activate=True,
                )
            opened += 1
        if opened:
            active = self._active_document
            suffix = f"（共打开/定位 {opened} 个文件）" if len(paths) > 1 else ""
            self._set_output_hint(f"已打开 {active.path or active.title}{suffix}")
        if failures:
            self._show_error("无法打开部分源文件", "\n".join(failures))
        return opened > 0

    def _action_open(self) -> None:
        if self._busy:
            return
        start_dir = (
            self._current_path.parent
            if self._current_path is not None
            else ROOT / "examples"
        )
        selected = filedialog.askopenfilenames(
            parent=self,
            title="打开源文件（X / C / Python，可多选）",
            initialdir=str(start_dir if start_dir.is_dir() else ROOT),
            filetypes=[("源文件（X / C / Python）", "*.x *.c *.py"),
                       ("X 源文件", "*.x"), ("C 源文件", "*.c"), ("Python 源文件", "*.py"),
                       ("文本文件", "*.txt"), ("所有文件", "*.*")],
        )
        if not selected:
            return
        if isinstance(selected, (str, Path)):
            selected = (selected,)
        self._open_paths(selected)

    def _action_save(self, allow_busy: bool = False) -> bool:
        if self._busy and not allow_busy:
            return False
        if self._current_path is None:
            return self._action_save_as(allow_busy=allow_busy)
        doc = self._active_document
        path = doc.path
        try:
            data = doc.widget.get("1.0", "end-1c")
            path.write_text(data, encoding="utf-8", newline="\n")
        except Exception as exc:
            self._show_error("保存失败", str(exc))
            return False
        doc.saved_text = data
        doc.dirty = False
        self._update_dirty_badge()
        self._set_active_sample(None)
        self.status_path.configure(text=str(path))
        self._set_output_hint(f"已保存 {path}")
        return True

    def _action_save_as(self, allow_busy: bool = False) -> bool:
        if self._busy and not allow_busy:
            return False
        doc = self._active_document
        start_dir = ROOT / "examples" if doc.path is None else doc.path.parent
        ext = ml.extension(doc.language)
        name = doc.title or f"untitled{ext}"
        if not name.lower().endswith(ext):
            name += ext
        selected = filedialog.asksaveasfilename(
            parent=self,
            title=f"另存为 {self._language} 源文件",
            initialdir=str(start_dir if start_dir.is_dir() else ROOT),
            initialfile=name,
            filetypes=[(f"{self._language} 源文件", f"*{ext}"), ("所有文件", "*.*")],
            defaultextension=ext,
        )
        if not selected:
            return False
        target = Path(selected)
        if target.suffix == "":
            target = target.with_suffix(ext)
        target = target.resolve()
        other = self._document_index_for_path(target)
        if other is not None and other != self._active_document_index:
            self._show_error(
                "无法另存为",
                f"{target}\n已在本窗口的其它标签页中打开。\n"
                "请先切换或关闭那个标签页，以免两个编辑器写入同一文件。",
            )
            return False
        # Never mutate the document's path/language/labels until the bytes
        # have really been written.  A failed Save-As is a no-op.
        data = doc.widget.get("1.0", "end-1c")
        try:
            target.write_text(data, encoding="utf-8", newline="\n")
        except Exception as exc:
            self._show_error("保存失败", str(exc))
            return False
        language = ml.language_for_name(target.name)
        old_language = doc.language
        if language != old_language:
            # Save-as can change how the file is interpreted (e.g. .py).
            # Keep status, coloring and toolchain dispatch on the same truth.
            self._hide_completions()
        doc.path = target
        doc.title = target.name
        doc.sample_key = None
        doc.language = language
        doc.saved_text = data
        doc.dirty = False
        self.file_title.configure(text=target.name)
        if language != old_language:
            self._highlight_all()
            self._refresh_mode_label()
            self._update_cursor()
        self._update_dirty_badge()
        self.status_path.configure(text=str(target))
        self._set_output_hint(f"已保存 {target}")
        return True

    def _action_close_tab(self, index: int | None = None) -> bool:
        """Close a tab, preserving the rest of the workspace."""
        if self._busy or not self._documents:
            return False
        if index is None:
            index = self._active_document_index
        if not 0 <= index < len(self._documents):
            return False
        doc = self._documents[index]
        if doc.dirty:
            self._activate_document(index)
            if not self._confirm_discard():
                return False
        closing_active = index == self._active_document_index
        removed_widget = doc.widget
        if closing_active:
            removed_widget.grid_remove()
            self._active_document_index = -1
        del self._documents[index]
        if not self._documents:
            self._register_document(
                title="untitled.x", text=NEW_SOURCE_TEMPLATE, path=None,
                language=ml.X, sample_key=None, activate=True,
            )
            self.text.mark_set("insert", "end-1c")
            self._set_output_hint("已关闭最后一个标签页；已打开新的 untitled.x。")
        elif closing_active:
            self._activate_document(min(index, len(self._documents) - 1))
        else:
            self._refresh_tab_bar()
        try:
            removed_widget.destroy()
        except tk.TclError:
            pass
        return True

    def _show_error(self, title: str, message: str) -> None:
        messagebox.showerror(title, message, parent=self)

    def _on_close(self) -> None:
        if self._busy:
            keep = messagebox.askyesno(
                "X Studio", "编译器仍在工作。仍要退出吗？", parent=self
            )
            if not keep:
                return
        # Ask once per modified document, activating it first so the user can
        # see exactly what is about to be saved or discarded.
        for index, doc in enumerate(list(self._documents)):
            if not doc.dirty:
                continue
            # Closing must still inspect every dirty tab while a worker is
            # busy; normal tab clicks stay guarded, but this confirmation path
            # explicitly activates the document whose save/discard is asked.
            if not self._activate_document(index, force=True):
                return
            if not self._confirm_discard(allow_busy=True):
                return
        self._closing = True
        self.destroy()

    # ------------------------------------------------------------ output
    def _output_clear(self) -> None:
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")

    def _output_write(self, text: str, tag: str = "stdout") -> None:
        self.output.configure(state="normal")
        self.output.insert("end", text, tag)
        self.output.configure(state="disabled")
        self.output.see("end")

    def _set_output_hint(self, message: str) -> None:
        self._output_clear()
        self._output_write("X Studio", "accent")
        self._output_write(f"  ·  {RELEASE_LABEL}\n\n", "muted")
        self._output_write(message + "\n", "stdout")
        self._set_status("ready", "● 就绪")

    def _set_status(self, kind: str, label: str) -> None:
        styles = {
            "ready": ("#14273d", "#a9bdd3"),
            "working": ("#3a2d12", GOLD),
            "ok": ("#0d332c", GREEN),
            "error": ("#3d1723", ROSE),
            "gui": ("#123248", "#7dd3fc"),
        }
        bg, fg = styles[kind]
        self.status_badge.configure(text=label, bg=bg, fg=fg)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        for button in (self.btn_run, self.btn_build, self.btn_ir):
            button.configure(state=state)

    # ------------------------------------------------------ UI commands
    def _on_command_focus_in(self, _event=None) -> None:
        if self.command_var.get() == COMMAND_HINT:
            self.command_var.set("")
        self.command_entry.configure(fg=TEXT)

    def _on_command_focus_out(self, _event=None) -> None:
        if not self.command_var.get().strip():
            self.command_var.set(COMMAND_HINT)
            self.command_entry.configure(fg=SUBTLE)

    def _open_dictionary(self, topic: str | None = None) -> DictionaryWindow:
        window = self._dictionary_window
        try:
            alive = window is not None and bool(window.winfo_exists())
        except tk.TclError:
            alive = False
        if not alive:
            window = DictionaryWindow(self, RELEASE_LABEL)
            self._dictionary_window = window
        assert window is not None
        window.show(topic)
        return window

    def _submit_command(self, _event=None) -> str:
        raw = self.command_var.get().strip()
        self.command_var.set("")
        self.command_entry.configure(fg=TEXT)
        if not raw or raw == COMMAND_HINT:
            return "break"
        command = raw.casefold()
        shown = raw[:80]
        self._output_write("\n› ", "muted")
        self._output_write(shown, "accent")
        if command in {"/?", "help"}:
            self._open_dictionary()
            self._output_write("  →  已调出 X 语言字典（独立窗口）\n", "teal")
            self._output_write("   提示：在字典顶部搜索函数；Esc 关闭后回到编辑器。\n", "muted")
        else:
            self._output_write("  →  未知命令。可用：", "warn")
            self._output_write("/?", "teal")
            self._output_write(" 或 ", "muted")
            self._output_write("help", "teal")
            self._output_write(" 调出 X 语言字典。\n", "muted")
        return "break"

    # ----------------------------------------------------------- actions
    def _action_run(self) -> None:
        self._start_action("run")

    def _action_build(self) -> None:
        self._start_action("build")

    def _action_ir(self) -> None:
        self._start_action("ir")

    def _action_cancel(self) -> None:
        event = self._run_cancel_event
        if not self._busy or event is None:
            return
        if not event.is_set():
            event.set()
            self._set_status("working", "◌ 正在终止 X 控制台运行")
            self._output_write("\n■ 已请求终止当前 X 控制台运行；正在回收进程树并保留已写输出。\n", "warn")

    def _start_action(self, action: str) -> None:
        if self._busy:
            return
        text = self.text.get("1.0", "end-1c")
        if not text.strip():
            self._set_output_hint("没有可编译的源代码。")
            return
        language = self._language
        native_preferred = False
        if language != ml.X and action == "ir":
            self._set_output_hint(f"{language} 不是 X 源语言；原生兼容首片直接生成 PE，按 F5 或 Ctrl+B。")
            return
        if language != ml.X:
            native_preferred = ml.native_compatible(language, text)
            if not native_preferred:
                dependency = ml.check_host_dependency(language)
                self._host_dependencies[language] = dependency
                self._refresh_mode_label(text)
                if not dependency.available:
                    self._output_clear()
                    self._output_write("X Studio", "accent")
                    self._output_write(f"  /  {__version__}\n", "muted")
                    self._output_write("────────────────────────────────────────\n", "line")
                    self._output_write(
                        f"✕ {language} 宿主兼容依赖不可用 · 当前仅可编写\n", "error"
                    )
                    self._output_write(f"  {dependency.tool}：{dependency.detail}\n", "warn")
                    self._output_write(
                        "  该源码不在原生 C/Python 兼容首片子集内；源文件仍可编辑、打开与保存。\n",
                        "warn",
                    )
                    self._output_write(
                        f"  {language} 暂为借用宿主，当前缺少可用依赖时不能调试或编译。\n",
                        "muted",
                    )
                    self._set_status("error", "✕ 宿主依赖不可用 · 仅编写")
                    return
            else:
                self._host_dependencies[language] = ml.HostDependency(
                    language, "native-x64", True,
                    detail="该源码位于原生兼容首片内，无需借用宿主生成。",
                )
                self._refresh_mode_label(text)
        self._run_cancel_event = (
            threading.Event() if language == ml.X and action == "run" else None
        )
        self._set_busy(True)
        self._job_counter += 1
        job_id = self._job_counter
        self._active_job_id = job_id
        self._active_job_uid = self._active_document.uid
        self._active_job_text = text
        self._job_stale_noted = False
        self._action_seen_ir = False
        self._output_clear()
        self._output_write("X Studio", "accent")
        self._output_write(f"  /  {__version__}\n", "muted")
        self._output_write("────────────────────────────────────────\n", "line")
        if language != ml.X:
            if native_preferred:
                self._set_status("working", f"◌ {language} 原生兼容编译中")
                self._output_write(
                    f"原生兼容首片 · {language} → 类型化 IR → 自有 native-x64 → Windows PE\n",
                    "ok",
                )
                self._output_write(
                    "边界：只接受已公开的限域子集；不调用 GCC 生成 C、不借 CPython 运行 Python 产物。\n",
                    "muted",
                )
            else:
                self._set_status("working", f"◌ {language} 编译中")
                self._output_write(f"借用宿主语言 · {ml.badge(language)} · 不经过 X 前端/IR\n", "warn")
                self._output_write("说明：C++ 兼容性未实践，不保证兼容开发；X 的 C 头本代已禁用。\n", "muted")
        elif action == "ir":
            self._set_status("working", "◌ 检查中")
            self._output_write("自有前端 · 词法 → 语法 → 静态检查 → 类型化 IR\n\n", "muted")
        else:
            self._set_status("working", "◌ 编译中")
            self._output_write("自有前端 · 词法 → 语法 → 静态检查\n", "muted")
        source_label = (
            str(self._current_path)
            if self._current_path is not None
            else self._current_title or "<editor>"
        )
        base_dir = (
            self._current_path.parent if self._current_path is not None else ROOT
        )
        if language != ml.X:
            thread = threading.Thread(
                target=self._host_worker,
                args=(job_id, language, action, text, source_label, str(base_dir)),
                daemon=True,
                name=f"xstudio-host-{action}",
            )
        else:
            thread = threading.Thread(
                target=self._worker,
                args=(job_id, action, text, source_label, str(base_dir), self._run_cancel_event),
                daemon=True,
                name=f"xstudio-{action}",
            )
        thread.start()

    def _emit_job(self, job_id: int, kind: str, payload: object = None) -> None:
        self._events.put((kind, payload, job_id))

    def _host_worker(self, job_id: int, language: str, action: str, text: str, label: str, base_dir: str) -> None:
        try:
            outcome = ml.run_language_action(language, action, text, label, base_dir, BUILD_DIR)
            if action == "build":
                self._emit_job(job_id, "host_built", outcome)
            else:
                self._emit_job(job_id, "host_info", outcome)
                self._emit_job(job_id, "run_done", (
                    outcome.returncode, outcome.stdout, outcome.stderr, outcome.total_seconds,
                ))
        except Exception as exc:
            self._emit_job(job_id, "host_error", (
                language, action, exc, traceback.format_exc(limit=8),
            ))
        finally:
            self._emit_job(job_id, "idle", None)

    def _worker(
        self,
        job_id: int,
        action: str,
        text: str,
        label: str,
        base_dir: str,
        cancel_event: threading.Event | None = None,
    ) -> None:
        start = time.perf_counter()
        try:
            # X language builds use the project's own x86-64 encoder and
            # PE/runtime backend.  This path never invokes g++/gcc or a host
            # C compiler; C and Python have their own host-mode path above.
            compiler = Compiler(NativeBackend())
            module = compiler.frontend(text, label)
            self._emit_job(job_id, "ir_ok", (len(module.statements), module.uses_gui))
            if action == "ir":
                self._emit_job(job_id, "ir_done", (module.to_json(), time.perf_counter() - start))
                return
            image = compiler.emit(module)
            image_bytes = len(image.splitlines()[-1]) // 2 if image else 0
            self._emit_job(job_id, "native_ok", image_bytes)
            BUILD_DIR.mkdir(parents=True, exist_ok=True)
            self._build_counter += 1
            stem = Path(label).stem if label and label != "<editor>" else "program"
            if stem.startswith("<"):
                stem = "program"
            safe_stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", stem) or "program"
            exe = BUILD_DIR / f"{safe_stem}-{os.getpid()}-{time.time_ns()}.exe"
            built = compiler.build_ir(module, exe)
            build_elapsed = time.perf_counter() - start
            self._emit_job(job_id, "built", (built, build_elapsed))
            if action == "run":
                if module.uses_gui:
                    process = subprocess.Popen(
                        [str(built)],
                        cwd=base_dir,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    self._emit_job(job_id, "gui_launched", (process.pid, built))
                else:
                    try:
                        completed = run_clean(
                            [str(built)],
                            cwd=base_dir,
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE,
                            timeout=12,
                            cancel_event=cancel_event,
                        )
                        self._emit_job(
                            job_id, "run_done",
                            (
                                completed.returncode,
                                completed.stdout,
                                completed.stderr,
                                time.perf_counter() - start,
                            ),
                        )
                    except subprocess.TimeoutExpired as exc:
                        self._emit_job(job_id, "run_timeout", (exc.stdout or b"", exc.stderr or b""))
                    except RunCancelled as exc:
                        self._emit_job(
                            job_id, "run_cancelled",
                            (exc.stdout or b"", exc.stderr or b"", time.perf_counter() - start),
                        )
            else:
                self._emit_job(job_id, "build_done", time.perf_counter() - start)
        except Exception as exc:
            # Format in the worker thread: format_exc() is only meaningful
            # where the exception is active.  The GUI thread receives text.
            self._emit_job(job_id, "failure", (exc, traceback.format_exc(limit=8)))
        finally:
            self._emit_job(job_id, "idle", None)

    def _poll_events(self) -> None:
        self._poll_job = None
        if self._closing:
            return
        try:
            while True:
                entry = self._events.get_nowait()
                if len(entry) == 3:
                    kind, payload, job_id = entry
                    self._handle_event(kind, payload, job_id)
                else:
                    kind, payload = entry
                    self._handle_event(kind, payload)
        except queue.Empty:
            pass
        if not self._closing:
            self._poll_job = self.after(45, self._poll_events)

    def _handle_event(self, kind: str, payload: object, job_id: int | None = None) -> None:
        if job_id is not None and job_id != self._active_job_id:
            return
        if kind == "idle":
            self._run_cancel_event = None
            self._set_busy(False)
            return
        stale = False
        if job_id is not None:
            stale = (
                self._active_job_uid != self._active_document.uid
                or self.text.get("1.0", "end-1c") != self._active_job_text
            )
            if stale and not self._job_stale_noted:
                self._output_write(
                    "\n⚠ 当前编辑内容已在本次任务开始后改变；以下结果只属于提交时的快照，"
                    "不代表当前文本编译成功。\n",
                    "warn",
                )
                self._job_stale_noted = True
        if kind == "host_info":
            outcome = payload
            if outcome.native:
                if outcome.language == ml.C:
                    self._output_write("  ✓ C11 兼容首片编译成功 · 自有原生 x64\n", "ok")
                else:
                    self._output_write("  ✓ Python 兼容首片编译成功 · 自有原生 x64\n", "ok")
                self._output_write("    未调用 GCC 或 CPython 宿主编译器生成此 PE\n", "ok")
                self._output_write(
                    f"    编译 {outcome.compile_seconds:.2f} s · 临时原生 PE {outcome.path.stat().st_size:,} bytes\n",
                    "muted",
                )
            elif outcome.language == ml.C:
                self._output_write("  ✓ C11 编译成功", "ok")
                self._output_write("  ·  GCC 借用后端\n", "muted")
                self._output_write(f"    编译 {outcome.compile_seconds:.2f} s · 临时原生 PE {outcome.path.stat().st_size:,} bytes\n", "muted")
            else:
                self._output_write("  ✓ 语法检查通过 · 交给 CPython 借用解释器运行\n", "ok")
            self._output_write("────────────────────────────────────────\n", "line")
        elif kind == "host_built":
            outcome = payload
            if outcome.native:
                self._output_write(f"  ✓ 已生成 {outcome.language} 兼容首片原生 PE", "ok")
                self._output_write("  ·  自有 native-x64 后端 · 不借用 GCC/CPython 生成\n", "ok")
                self._output_write(f"    {outcome.path.stat().st_size:,} bytes\n", "muted")
                self._output_write(f"    临时产物 · {outcome.path}\n", "muted")
                self._set_status("ok", f"✓ {outcome.language} 原生 EXE 已生成")
            elif outcome.language == ml.C:
                self._output_write("  ✓ 已生成 C 可执行文件（Windows PE）", "ok")
                self._output_write("  ·  借用 GCC\n", "warn")
                self._output_write(f"    {outcome.path.stat().st_size:,} bytes\n", "muted")
                self._output_write(f"    临时产物 · {outcome.path}\n", "muted")
                self._set_status("ok", "✓ C EXE 已生成")
            else:
                exists = outcome.path.exists()
                size = outcome.path.stat().st_size if exists else 0
                self._output_write("  ✓ Python 字节码已生成（借用 CPython）", "ok")
                self._output_write(f"    {size:,} bytes · {outcome.path}\n" if exists else f"    {outcome.path}\n", "muted")
                self._set_status("ok", "✓ Python 字节码已生成")
            self._output_write("────────────────────────────────────────\n", "line")
            self._output_write(f"生成完成  ·  {outcome.total_seconds:.2f} s\n", "ok")
        elif kind == "host_error":
            if len(payload) == 4:
                language, action, exc, trace = payload
            else:
                language, action, exc = payload
                trace = f"{type(exc).__name__}: {exc}"
            verb = "编译" if action in {"build", "run"} else "检查"
            self._output_write(f"✕ {language} {verb}失败\n", "error")
            self._output_write("────────────────────────────────────────\n", "line")
            self._output_write(_safe_output(trace) + "\n", "error")
            self._set_status("error", f"✕ {language} 工具链失败")
        elif kind == "ir_ok":
            statements, uses_gui = payload  # type: ignore[misc]
            self._output_write("  ✓ 通过", "ok")
            self._output_write(
                f"    {statements} 条顶层语句 · {'原生 GUI 程序' if uses_gui else '控制台程序'}\n",
                "muted",
            )
        elif kind == "native_ok":
            self._output_write("自有原生后端边界 · IR → x86-64 机器码 → PE64\n", "muted")
            self._output_write("  ✓ 完成", "ok")
            self._output_write(f"    约 {int(payload):,} bytes 的待封装原生映像\n", "muted")
            self._output_write("未调用 g++、GCC 或 Python 宿主编译 X\n", "ok")
        elif kind == "ir_done":
            ir_json, elapsed = payload  # type: ignore[misc]
            self._output_write("\n结构化 IR · xcf-ir/0.2\n", "accent")
            self._output_write("────────────────────────────────────────\n", "line")
            self._output_write(str(ir_json) + "\n", "ir")
            self._output_write(
                f"────────────────────────────────────────\n前端完成  ·  {elapsed:.3f} s  ·  未调用外部编译器\n",
                "muted",
            )
            self._set_status("ok", "✓ IR 就绪")
        elif kind == "built":
            built, elapsed = payload  # type: ignore[misc]
            built_bytes = built.stat().st_size
            self._output_write("  ✓ 已生成原生 PE", "ok")
            self._output_write(f"    {built_bytes:,} bytes\n", "muted")
            self._output_write("      临时预览 · .tmp\\xstudio-builds\\\n", "muted")
            self._output_write("────────────────────────────────────────\n", "line")
            self._build_elapsed = elapsed
        elif kind == "build_done":
            self._output_write(
                f"生成完成  ·  {float(payload):.2f} s\n", "ok"
            )
            self._set_status("ok", "✓ EXE 已生成")
        elif kind == "gui_launched":
            pid, built = payload  # type: ignore[misc]
            self._output_write("▶ 原生窗口已启动\n", "accent")
            self._output_write(
                "  uibox → Win32 MessageBoxW（原型内建，非正式标准库）\n",
                "muted",
            )
            self._output_write(f"  进程 PID {pid} · 独立窗口 · 关闭后退出\n", "muted")
            self._set_status("gui", "● GUI 已启动")
        elif kind == "run_done":
            code, stdout, stderr, elapsed = payload  # type: ignore[misc]
            self._output_write("▶ 运行输出\n", "accent")
            self._output_write("────────────────────────────────────────\n", "line")
            stdout_text = _safe_output(bytes(stdout).decode("utf-8", errors="replace"))
            stderr_text = _safe_output(bytes(stderr).decode("utf-8", errors="replace"))
            if stdout_text:
                self._output_write(stdout_text, "stdout")
                if not stdout_text.endswith("\n"):
                    self._output_write("\n", "stdout")
            if stderr_text:
                self._output_write(stderr_text, "error")
                if not stderr_text.endswith("\n"):
                    self._output_write("\n", "error")
            if not stdout_text and not stderr_text:
                self._output_write("（无输出）\n", "muted")
            self._output_write("────────────────────────────────────────\n", "line")
            if int(code) == 0:
                self._output_write(f"进程退出码 {code}  ·  {elapsed:.2f} s\n", "ok")
                self._set_status("ok", "✓ 运行成功")
            else:
                self._output_write(f"进程退出码 {code}  ·  {elapsed:.2f} s\n", "error")
                self._set_status("error", f"✕ 退出码 {code}")
        elif kind == "run_timeout":
            stdout_bytes, stderr_bytes = payload
            self._output_write("运行超时（12 s），子进程树已终止。\n", "error")
            stdout_text = _safe_output(bytes(stdout_bytes).decode("utf-8", errors="replace"))
            stderr_text = _safe_output(bytes(stderr_bytes).decode("utf-8", errors="replace"))
            if stdout_text or stderr_text:
                self._output_write("已捕获超时前的部分输出：\n", "warn")
                if stdout_text:
                    self._output_write(stdout_text, "stdout")
                    if not stdout_text.endswith("\n"):
                        self._output_write("\n", "stdout")
                if stderr_text:
                    self._output_write(stderr_text, "error")
                    if not stderr_text.endswith("\n"):
                        self._output_write("\n", "error")
            else:
                self._output_write("（超时前未捕获到输出）\n", "muted")
            self._set_status("error", "✕ 运行超时")
        elif kind == "run_cancelled":
            stdout_bytes, stderr_bytes, elapsed = payload  # type: ignore[misc]
            self._output_write("运行已取消（Alt+C），整棵子进程树已终止。\n", "warn")
            stdout_text = _safe_output(bytes(stdout_bytes).decode("utf-8", errors="replace"))
            stderr_text = _safe_output(bytes(stderr_bytes).decode("utf-8", errors="replace"))
            if stdout_text or stderr_text:
                self._output_write("已保留取消前的部分输出：\n", "warn")
                if stdout_text:
                    self._output_write(stdout_text, "stdout")
                    if not stdout_text.endswith("\n"):
                        self._output_write("\n", "stdout")
                if stderr_text:
                    self._output_write(stderr_text, "error")
                    if not stderr_text.endswith("\n"):
                        self._output_write("\n", "error")
            else:
                self._output_write("（取消前未捕获到输出）\n", "muted")
            self._output_write(f"取消耗时 {elapsed:.2f} s\n", "muted")
            self._set_status("ok", "■ 已取消运行")
        elif kind == "failure":
            if isinstance(payload, tuple) and len(payload) == 2 and isinstance(payload[0], BaseException):
                exc, trace_text = payload
            else:
                exc = payload
                trace_text = f"{type(exc).__name__}: {exc}\n"
            from xcf.diagnostics import BackendError, DiagnosticError

            if isinstance(exc, DiagnosticError):
                self._output_write("✕ 编译失败\n", "error")
                self._output_write("────────────────────────────────────────\n", "line")
                self._output_write(exc.render() + "\n", "error")
                self._set_status("error", f"✕ {exc.code}")
            elif isinstance(exc, NativeUnsupported):
                self._output_write("✕ 原生后端暂不支持此特性（未回退宿主）\n", "error")
                self._output_write("────────────────────────────────────────\n", "line")
                self._output_write(exc.render() + "\n", "error")
                self._set_status("error", f"✕ {exc.code}")
            elif isinstance(exc, BackendError):
                self._output_write("✕ 借用后端失败\n", "error")
                self._output_write("────────────────────────────────────────\n", "line")
                self._output_write(exc.render() + "\n", "error")
                self._set_status("error", f"✕ {exc.code}")
            else:
                self._output_write("✕ 工作台内部错误\n", "error")
                self._output_write(str(trace_text), "error")
                self._set_status("error", "✕ 内部错误")
        if stale:
            if kind in {"build_done", "host_built", "ir_done", "gui_launched"}:
                self._set_status("working", "● 快照完成 · 当前文本已修改")
            elif kind in {"run_done"}:
                code = payload[0]  # type: ignore[index]
                if int(code) == 0:
                    self._set_status("working", "● 快照运行成功 · 当前文本已修改")
                else:
                    self._set_status("working", f"● 快照退出码 {code} · 当前文本已修改")
            elif kind in {"failure", "host_error", "run_timeout"}:
                self._set_status("working", "● 快照未通过 · 当前文本已修改")


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="xstudio",
        description=f"X Studio — {RELEASE_LABEL} compiler desktop workbench",
    )
    parser.add_argument("--file", "-f", help="open an existing .x source file")
    parser.add_argument("--sample", choices=[sample.key for sample in SAMPLES],
                        help="start with a built-in sample")
    parser.add_argument("--auto-run", action="store_true",
                        help="compile and run the starting sample after startup")
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        app = XStudio(initial=args.file, sample_key=args.sample, auto_run=args.auto_run)
        app.mainloop()
        return 0
    except Exception as exc:
        try:
            messagebox.showerror(
                "X Studio",
                f"X Studio 无法启动：\n{exc}",
            )
        except Exception:
            print(f"X Studio failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
