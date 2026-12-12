"""TkWebUI: modern Web-style theme and widgets for standard tkinter/ttk.

Import ``tkwebui`` before ``tkinter`` to activate the bundled runtime on
supported Windows x64 installations:

    import tkwebui as ui
    import tkinter as tk

    ui.enable_dpi_awareness()
    root = tk.Tk()
    ui.apply_theme(root)

Every component can also be imported from its own module, e.g.
``from tkwebui.charts import LineChart``.
"""
from __future__ import annotations

import os as _os
import sys as _sys

__version__ = '0.5.0'

_native_module = None
_native_status = 'not_installed'


def _load_native_module():
    global _native_module
    if _native_module is not None:
        return _native_module
    try:
        import tk_native_win as module
    except ImportError:
        return None
    _native_module = module
    return module


def activate_native(runtime_path=None, *, strict=False):
    """Activate the optional ``tk-native-win`` Tcl/Tk 8.6 runtime if installed.

    Must run before ``tkinter`` / ``_tkinter`` is imported. When ``strict=False``
    (the default), unsupported platforms, Tcl/Tk 9.0 builds, or calls after
    ``import tkinter`` return ``None`` and fall back cleanly to stock Tk.
    """
    global _native_status
    if _os.environ.get('TKWEBUI_NO_NATIVE', '').strip().lower() in ('1', 'true', 'yes'):
        _native_status = 'disabled_by_env'
        if strict:
            raise RuntimeError('Native Tk runtime disabled via TKWEBUI_NO_NATIVE')
        return None
    module = _load_native_module()
    if module is None:
        _native_status = 'not_installed'
        if strict:
            raise RuntimeError('tk-native-win is not installed; install with: pip install "tkwebui[native]"')
        return None
    if runtime_path is None and module.is_active():
        runtime_path = module.info()['runtime_dir']
    if runtime_path is None and not _os.environ.get('TK_NATIVE_WIN_DIR'):
        from pathlib import Path
        bundled = Path(__file__).resolve().parent / '_runtime'
        if not bundled.is_dir():
            checkout = Path(__file__).resolve().parents[1]
            if (checkout / 'hatch_build.py').is_file():
                bundled = checkout / 'native' / 'windows' / 'runtime'
        if (bundled / 'bin' / 'tk86t.dll').is_file():
            runtime_path = bundled
    result = module.activate(runtime_path, strict=strict)
    _native_status = module.last_status()
    return result


def native_active() -> bool:
    """Return True when the isolated patched Tcl/Tk runtime is active."""
    module = _load_native_module()
    return bool(module is not None and module.is_active())


def native_info() -> dict[str, object]:
    """Return diagnostic details about the optional native Tk runtime."""
    module = _load_native_module()
    if module is not None:
        data = module.info()
        if _native_status == 'disabled_by_env' and not data.get('active'):
            data['status'] = 'disabled_by_env'
        return data
    return {'version': None, 'active': False, 'status': _native_status, 'runtime_dir': None, 'paths': {}}


def native_stats(root):
    """Return ``::tk::native::stats`` counters from a live widget, or None."""
    module = _load_native_module()
    if module is not None:
        return module.stats(root)
    return None


# Auto-activate BEFORE any submodule imports tkinter.
if _sys.platform == 'win32':
    activate_native(strict=False)

from .scrolling import AutoScrollbar, install_auto_hide_scrollbars, detach_auto_hide
from .placeholder import set_placeholder, PlaceholderEntry
from .core import (PALETTE, THEME, enable_dpi_awareness, reveal_window, icon, apply_theme, Card, SegmentedControl,
                   Sidebar, ScrollArea, Tooltip, Dropdown, Accordion, SettingRow, BarChart, CardList,
                   ProgressSlider, Modal)
from .virtual import VirtualRows
from .stream import TextStream
from .widgets import (RoundedText, SectionCard, ResponsiveTable, configure_table, auto_hide_text_scrollbar,
                      focus_when_mapped, initial_window_bounds, align_tree_scrollbar)
from .popups import ChoicePopup, ThemedCombobox, ThemedMenu
from .extras import SquareSwitch, ToggleButton, ToolButton, MenuButton, OptionMenu, RoundedListbox
from .table import SortableTreeview, enable_sorting, Spreadsheet
from .charts import LineChart, ColumnChart, ScatterChart, DonutChart, PieChart
from .forms import (Badge, ValidatedEntry, ResultDialog, MessageDialog, InputDialog, Dialogs, DateEntry,
                    CalendarPopup, ValueSlider)
from .feedback import ToastNotification, notify, TextProgress, Meter
from .dataview import DataTable
from .media import ColorPicker, ColorDialog, FontPicker, FontDialog, ImageViewer
from .window_chrome import WindowChrome

__all__ = [
    '__version__', 'activate_native', 'native_active', 'native_info', 'native_stats',
    'AutoScrollbar', 'install_auto_hide_scrollbars', 'detach_auto_hide',
    'set_placeholder', 'PlaceholderEntry',
    'PALETTE', 'THEME', 'enable_dpi_awareness', 'reveal_window', 'icon', 'apply_theme',
    'Card', 'SegmentedControl', 'Sidebar', 'ScrollArea', 'VirtualRows', 'Tooltip', 'Dropdown', 'Accordion', 'SettingRow',
    'BarChart', 'CardList', 'ProgressSlider', 'Modal',
    'RoundedText', 'TextStream', 'SectionCard', 'ResponsiveTable', 'configure_table', 'auto_hide_text_scrollbar',
    'focus_when_mapped', 'initial_window_bounds', 'align_tree_scrollbar',
    'ChoicePopup', 'ThemedCombobox', 'ThemedMenu',
    'SquareSwitch', 'ToggleButton', 'ToolButton', 'MenuButton', 'OptionMenu', 'RoundedListbox',
    'SortableTreeview', 'enable_sorting', 'Spreadsheet',
    'LineChart', 'ColumnChart', 'ScatterChart', 'DonutChart', 'PieChart',
    'Badge', 'ValidatedEntry', 'ResultDialog', 'MessageDialog', 'InputDialog', 'Dialogs', 'DateEntry',
    'CalendarPopup', 'ValueSlider',
    'ToastNotification', 'notify', 'TextProgress', 'Meter',
    'DataTable',
    'ColorPicker', 'ColorDialog', 'FontPicker', 'FontDialog', 'ImageViewer',
    'WindowChrome',
]
