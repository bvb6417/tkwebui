# TkWebUI

Modern Web-style themes and widgets for Python's `tkinter` / `ttk`.
给 Python 自带的 Tkinter / ttk 换上现代 Web 应用风格的外观，并补齐常用控件。

## 控件 Gallery

从 [GitHub 源码](https://github.com/bvb6417/tkwebui) 或 PyPI 源码包运行 `python gallery.py`，即可浏览 39 个无动画控件页面。`python gallery.py --page cardlist` 直接打开 240 行卡片列表；`python gallery.py --page dpi` 可查看缩放与切页基准数据。

## Installation / 安装

```bash
python -m pip install --upgrade tkwebui
```

Requires Python 3.8+ with Tkinter available. Developed and tested on Windows 11
with Python 3.11. On Windows x64 (Python 3.8–3.13, Tk 8.6), the platform wheel
includes the verified patched Tcl/Tk 8.6 runtime (`tkwebui/_runtime`) and
activates automatically when `tkwebui` is imported before `tkinter` (set
`TKWEBUI_NO_NATIVE=1` to disable). Other platforms and Python 3.14+ (Tcl 9.0)
fall back silently to system Tk. On Linux, install your distribution's Tkinter
package (often `python3-tk`) if needed.

Core widgets use only the Python standard library. No external theme images
or browser engine are required. `ImageViewer` can optionally use Pillow for
JPEG, WebP and additional image formats.

## Quick start / 快速开始

```python
import tkwebui as ui        # Import before tkinter to activate the Windows native runtime
import tkinter as tk
from tkinter import ttk

ui.enable_dpi_awareness()
root = tk.Tk()
root.withdraw()
root.title("TkWebUI example")
ui.apply_theme(root)        # Themes ttk + classic Text/Listbox/Combobox/Menu; auto-hides ttk.Scrollbar
ttk.Entry(root).pack(padx=24, pady=12)
ttk.Button(root, text="Save", style="Primary.TButton").pack(padx=24, pady=12)
ui.reveal_window(root)      # DWM-cloaked reveal on Windows to avoid startup flash
root.mainloop()
```

Call `enable_dpi_awareness()` before creating the Tk root, and `apply_theme(root)`
before creating widgets. To disable automatic hiding on standard `ttk.Scrollbar`
widgets, pass `apply_theme(root, auto_hide_scrollbars=False)` or call
`ui.detach_auto_hide(bar)` on individual scrollbars.

## Fixes in 0.6.1

- On Windows with system Tk, resizing a window with `WindowChrome` keeps child controls visible between repaints.
- In a `ScrollArea`, the mouse wheel changes the selection in an enabled combobox without scrolling the page.
- `FontPicker` keeps multiple search matches available after selection and lets you scroll beyond the first 80 fonts.

## New in 0.6.0

Linux users can install `python3-tk`, `python3-cairo` and `python3-xlib` on Ubuntu
or use `python -m pip install "tkwebui[linux]"` with the Cairo development
headers available. Use the same interpreter for dependencies and TkWebUI.
This release adds Cairo rendering, X11 wheel support, improved Chinese typography,
and integrated window controls for XFCE with xfwm4. Other window managers
keep their native decorations. See the [Linux guide](https://github.com/bvb6417/tkwebui/blob/v0.6.0/docs/linux.md).

## New in 0.5.0

- `VirtualRows` reuses real widgets for fixed or variable-height lists. Try the [100,000-row example](https://github.com/bvb6417/tkwebui/blob/v0.5.0/examples/live_updates.py).
- `TextStream` and `RoundedText.stream` coalesce plain-text updates and preserve the reader's position.
- `ScrollArea.show()` prepares the next page before switching. `preserve_view()` keeps an anchor in place during layout edits.
- `DataTable.extend_rows()` supports batch inserts. Incremental updates reduce work in `DataTable`, `Spreadsheet` and `CardList`.
- The Windows x64 runtime reduces duplicate painting and improves restoration of Text widgets with embedded controls and images.
- Classic input fields, buttons and selection controls inherit theme defaults. Pass `classic_defaults=False` on the first `apply_theme()` call to keep their legacy defaults.

[实时更新与变高行](https://github.com/bvb6417/tkwebui/blob/v0.5.0/docs/live-updates.md) · [页面切换与长表单](https://github.com/bvb6417/tkwebui/blob/v0.5.0/docs/steady-pages.md)

## Packaging with PyInstaller (avoiding duplicate `tk86t.dll`)

By default, PyInstaller bundles both Python's stock `tcl86t.dll` / `tk86t.dll`
and a second copy from `tk_native_win`'s hook. To ship **only one** patched
Tcl/Tk runtime (keeping `--onefile` / `--onedir` size almost identical to stock
Tk), exclude `tk_native_win` and replace `tcl86t.dll`, `tk86t.dll`, `_tcl_data`,
and `_tk_data` in place inside your `.spec` file. See the full tested `.spec`
template and verification steps in the [GitHub README](https://github.com/bvb6417/tkwebui#打包说明pyinstaller-与单份原生-tk-瘦身).

## Demo and documentation

Download the [GitHub source](https://github.com/bvb6417/tkwebui) or source
distribution, then run `python gallery.py` (39-page control gallery) or
`python demo.py` (12-page compact showcase).

- [Full documentation & screenshots](https://github.com/bvb6417/tkwebui#readme)
- [Examples](https://github.com/bvb6417/tkwebui/tree/main/examples)
- [Changelog](https://github.com/bvb6417/tkwebui/blob/main/CHANGELOG.md)
- [Issue tracker](https://github.com/bvb6417/tkwebui/issues)
- [TkWin11](https://github.com/bvb6417/tkwin11), a related Windows 11 Fluent-style library

Do not mix TkWebUI and TkWin11 in the same Tk interpreter. MIT license.
