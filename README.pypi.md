# TkWebUI

Modern Web-style themes and widgets for Python's `tkinter` / `ttk`.
给 Python 自带的 Tkinter / ttk 换上现代 Web 应用风格的外观，并补齐常用控件。

## 控件 Gallery

从 [GitHub 源码](https://github.com/bvb6417/tkwebui) 或 PyPI 源码包运行 `python gallery.py`，即可浏览 38 个无动画控件页面。`python gallery.py --page cardlist` 直接打开 240 行卡片列表。窗口与系统分组的“性能对照”页列出了基准条件及结果。


## Installation / 安装

```bash
# Pure Python (standard library only) / 纯标准库版本
python -m pip install tkwebui

# Optional: Windows x64 (Python 3.8–3.13) native-paint Tcl/Tk runtime
# 可选：Windows x64 原生绘制加速运行时，消除缩放/恢复黑闪
python -m pip install "tkwebui[native]"
```

Requires Python 3.8+ with Tkinter available. Developed and tested on Windows 11
with Python 3.11. Other platforms use pure-Python fallbacks and have not been
fully tested. On Linux, install your distribution's Tkinter package (often
`python3-tk`) if needed; Tkinter is not installed by pip.

Core widgets use only the Python standard library. No external theme images
or browser engine are required. `ImageViewer` can optionally use Pillow for
JPEG, WebP and additional image formats.

## Quick start / 快速开始

```python
import tkwebui as ui        # Import before tkinter to auto-activate tkwebui[native]
import tkinter as tk
from tkinter import ttk

ui.enable_dpi_awareness()
root = tk.Tk()
root.withdraw()
root.title("TkWebUI example")
ui.apply_theme(root)        # Standard ttk.Scrollbar auto-hides when content fits
ttk.Entry(root).pack(padx=24, pady=12)
ttk.Button(root, text="Save", style="Primary.TButton").pack(padx=24, pady=12)
ui.reveal_window(root)      # DWM-cloaked reveal on Windows to avoid startup flash
root.mainloop()
```

Call `enable_dpi_awareness()` before creating the Tk root, and `apply_theme(root)`
before creating widgets. To disable automatic hiding on standard `ttk.Scrollbar`
widgets, pass `apply_theme(root, auto_hide_scrollbars=False)` or call
`ui.detach_auto_hide(bar)` on individual scrollbars.

## What's new in 0.4.0

- **Performance**: faster `apply_theme` startup, native 9-slice `Card` frames (no extra child `Canvas` HWND), lazy `<<ThemeChanged>>` delivery, retained Canvas item pools in `Spreadsheet`, incremental `CardList` updates, persistent day cells in `CalendarPopup`, and raw PPM rendering for opaque `DonutChart`, `Meter`, `ColorPicker`, and `ImageViewer` surfaces.
- **On-demand scrollbars & defaults**: standard `ttk.Scrollbar` (`grid` and `pack`) auto-hides until content overflows; `AutoScrollbar` preserves `pack` sibling order; `RoundedText` creates a horizontal bar only when `wrap="none"`; `DataTable` aligns its scrollbar below the heading; dotted focus rings disabled across controls; `reveal_window(root)` added.
- **Optional native Win32 runtime (`tkwebui[native]`)**: automatically activates `tk-native-win` when `tkwebui` is imported before `tkinter` on Windows x64 Python 3.8–3.13, with silent fallback elsewhere; `WindowChrome` adds lightweight theme-background `WM_ERASEBKGND` mitigation on stock Tk and auto-cooperates with `::tk::native::stats` when active.

## Demo and documentation

Download the [GitHub source](https://github.com/bvb6417/tkwebui) or source
distribution, then run `python demo.py` to open the 12-page widget gallery.
The wheel installs the library; the demo stays in the source distribution.

- [Full documentation](https://github.com/bvb6417/tkwebui#readme)
- [Examples](https://github.com/bvb6417/tkwebui/tree/main/examples)
- [Changelog](https://github.com/bvb6417/tkwebui/blob/main/CHANGELOG.md)
- [Issue tracker](https://github.com/bvb6417/tkwebui/issues)
- [TkWin11](https://github.com/bvb6417/tkwin11), a related Windows 11 Fluent-style library

Do not mix TkWebUI and TkWin11 in the same Tk interpreter. MIT license.
