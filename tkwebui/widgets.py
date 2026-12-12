"""Reusable standard-library widgets, layout helpers and input focus handling."""
from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from .core import Card, PALETTE, icon
from .scrolling import (_attach_scrollbars, _release_scrollbars, _needs_scrollbar,
                        _save_pack_info, _restore_pack, detach_auto_hide)
from .tcl_bridge import on_map
from .stream import TextStream


def focus_when_mapped(widget, *, when=None):
    """Hand off focus after a page is mapped; optional predicate cancels stale navigation."""
    root = widget._root()
    pending = getattr(root, '_switch_focus_job', None)
    if pending is not None:
        root.after_cancel(pending)
    def restore(attempt=0):
        root._switch_focus_job = None
        if not widget.winfo_exists() or (when is not None and not when()):
            return
        grab = widget.grab_current()
        if grab is not None and grab.winfo_toplevel() is not widget.winfo_toplevel():
            return
        if not widget.winfo_viewable():
            if attempt < 5:
                root._switch_focus_job = root.after(20, lambda: restore(attempt + 1))
            return
        if 'state' not in widget.keys() or str(widget.cget('state')) != 'disabled':
            widget.focus_force()
    root._switch_focus_job = root.after(20, restore)


_INPUT_CLASSES = (tk.Text, tk.Entry, ttk.Entry, ttk.Combobox, ttk.Spinbox)


def install_input_focus(scope):
    """Fix input activation locally, including inputs added to modal windows later."""
    root = scope._root()
    tag = 'TkWebUIInputFocus'
    if not getattr(root, '_switch_focus_installed', False):
        def clicked(event):
            widget = event.widget
            if not widget.winfo_viewable():
                return
            if isinstance(widget, ttk.Widget):
                if widget.instate(['disabled']):
                    return
            elif str(widget.cget('state')) == 'disabled':
                return
            grab = widget.grab_current()
            if grab is None or grab.winfo_toplevel() is widget.winfo_toplevel():
                widget.focus_force()

        def attach_one(widget):
            if isinstance(widget, _INPUT_CLASSES):
                tags = widget.bindtags()
                if tag not in tags:
                    widget.bindtags((tags[0], tag, *tags[1:]))

        root.bind_class(tag, '<ButtonPress-1>', clicked)
        on_map(root, attach_one, once=True)
        root._switch_focus_installed = True
        root._switch_focus_attach = attach_one
    # Only attach to scope itself if it's an input; newly mapped descendants are
    # handled in O(1) by the single root on_map hook.
    if isinstance(scope, _INPUT_CLASSES):
        root._switch_focus_attach(scope)


class _TextContainer(ttk.Frame):
    def destroy(self):
        if getattr(self, '_destroying', False):
            return
        self._destroying = True
        super().destroy()


class RoundedText(tk.Text):
    """A real tk.Text inside a small-radius field; pack/grid/place operate on its shell.

    Text methods, bindings, tags, undo, selection and scroll commands are native.
    `container` exposes the surrounding ttk.Frame when layout inspection is needed.
    """
    def __init__(self, master, *, padding=None, scrollbars=True, **kwargs):
        scale = getattr(master._root(), '_tkwebui_scale', None) or (master.winfo_fpixels('1i') / 96)
        self._want_scrollbars = bool(scrollbars)
        self.container = _TextContainer(master, style='RoundedText.TFrame',
                                        padding=padding if padding is not None else (round(6 * scale), round(4 * scale)))
        self.container.columnconfigure(0, weight=1); self.container.rowconfigure(0, weight=1)
        kwargs.update(borderwidth=0, highlightthickness=0, relief='flat')
        kwargs.setdefault('padx', 0); kwargs.setdefault('pady', 0)
        kwargs.setdefault('background', PALETTE['bg']); kwargs.setdefault('foreground', PALETTE['fg'])
        kwargs.setdefault('insertbackground', PALETTE['fg'])
        kwargs.setdefault('selectbackground', PALETTE['selected']); kwargs.setdefault('selectforeground', PALETTE['fg'])
        super().__init__(self.container, **kwargs)
        tk.Text.grid(self, row=0, column=0, sticky='nsew')
        if scrollbars:
            need_x = str(self.cget('wrap')) == 'none'
            _attach_scrollbars(self, self.container, x=need_x, y=True)
        self.bind('<FocusIn>', lambda _: self.container.state(['focus']), add='+')
        self.bind('<FocusOut>', lambda _: self.container.state(['!focus']), add='+')
        self._sync_shell()
        install_input_focus(self)

    @property
    def stream(self):
        """Lazy output writer shared by all updates to this field."""
        writer = getattr(self, '_stream', None)
        if writer is None or writer.closed:
            self._stream = TextStream(self)
        return self._stream

    def _sync_shell(self):
        disabled = str(self.cget('state')) == 'disabled'
        self.container.state(['disabled' if disabled else '!disabled'])
        # Read-only text remains a white reading surface, not a grey block.
        if disabled:
            self.container.state(['!disabled'])

    def configure(self, cnf=None, **kwargs):
        if isinstance(cnf, str):
            return super().configure(cnf, **kwargs)
        options = dict(cnf or {}, **kwargs)
        if options:
            options.update(borderwidth=0, highlightthickness=0, relief='flat')
            result = super().configure(**options)
            _release_scrollbars(self, options)
            if 'wrap' in options and self._want_scrollbars:
                bars = getattr(self, '_auto_scrollbars', {})
                if str(self.cget('wrap')) == 'none':
                    if 'xscrollcommand' not in bars and not self.cget('xscrollcommand'):
                        _attach_scrollbars(self, self.container, x=True, y=False)
                elif 'xscrollcommand' in bars:
                    tk.Widget.configure(self, xscrollcommand='')
                    _release_scrollbars(self, ('xscrollcommand',))
            self._sync_shell(); return result
        return super().configure()
    config = configure

    def destroy(self):
        if getattr(self.container, '_destroying', False):
            super().destroy()
        else:
            self.container.destroy()

    def pack(self, *args, **kw): return self.container.pack(*args, **kw)
    pack_configure = pack
    def grid(self, *args, **kw): return self.container.grid(*args, **kw)
    grid_configure = grid
    def place(self, *args, **kw): return self.container.place(*args, **kw)
    place_configure = place
    def pack_forget(self): return self.container.pack_forget()
    def grid_forget(self): return self.container.grid_forget()
    def grid_remove(self): return self.container.grid_remove()
    def place_forget(self): return self.container.place_forget()
    def pack_info(self): return self.container.pack_info()
    def grid_info(self): return self.container.grid_info()
    def place_info(self): return self.container.place_info()


def initial_window_bounds(root, width, height):
    """Center the larger default window, leaving room for taskbar and borders."""
    left, top, right, bottom = 0, 0, root.winfo_screenwidth(), root.winfo_screenheight()
    import sys
    if sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes as w
        user = ctypes.WinDLL('user32', use_last_error=True)
        class MonitorInfo(ctypes.Structure):
            _fields_ = [('cbSize', w.DWORD), ('rcMonitor', w.RECT), ('rcWork', w.RECT), ('dwFlags', w.DWORD)]
        user.MonitorFromWindow.argtypes = [w.HWND, w.DWORD]; user.MonitorFromWindow.restype = w.HANDLE
        user.GetMonitorInfoW.argtypes = [w.HANDLE, ctypes.POINTER(MonitorInfo)]
        monitor = user.MonitorFromWindow(root.winfo_id(), 2)
        info = MonitorInfo(); info.cbSize = ctypes.sizeof(info)
        if user.GetMonitorInfoW(monitor, ctypes.byref(info)):
            left, top, right, bottom = info.rcWork.left, info.rcWork.top, info.rcWork.right, info.rcWork.bottom
    width = min(width, max(1, right - left - 80)); height = min(height, max(1, bottom - top - 80))
    return width, height, left + (right - left - width) // 2, top + (bottom - top - height) // 2


def _measure_tree_header_height(tree):
    """Measure ttk.Treeview heading height in ~8 Tcl calls instead of 120."""
    limit = min(tree.winfo_height(), round((getattr(tree._root(), '_tkwebui_scale', None)
                                            or tree.winfo_fpixels('1i') / 96) * 120))
    if limit <= 1:
        return None
    if tree.identify_region(8, 1) not in ('heading', 'separator'):
        return None
    lo, hi = 1, limit - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if tree.identify_region(8, mid) in ('heading', 'separator'):
            lo = mid
        else:
            hi = mid - 1
    return lo + 1


def align_tree_scrollbar(tree):
    """Fit the final visible column and show only genuinely needed scrollbars."""
    if not hasattr(tree, '_responsive_table'):
        tree._responsive_table = ResponsiveTable(tree)
    return tree._responsive_table


def configure_table(tree, *, sortable=True):
    layout = align_tree_scrollbar(tree)
    if sortable:
        from .table import enable_sorting
        enable_sorting(tree)
    return layout


class ResponsiveTable:
    def __init__(self, tree):
        self.tree = tree; self.job = None; self.offset = None; self.visible = ()
        self.preferred = {column: tree.column(column, 'width') for column in tree['columns']}
        self.bars = {}
        self._bar_managers = {}
        self._bar_packs = {}
        for child in tree.master.winfo_children():
            if isinstance(child, ttk.Scrollbar):
                orient = str(child.cget('orient'))
                detach_auto_hide(child, restore=False)
                self.bars[orient] = child
        for orientation, option in [('vertical', 'yscrollcommand'), ('horizontal', 'xscrollcommand')]:
            if orientation in self.bars:
                bar = self.bars[orientation]
                mgr = bar.winfo_manager()
                self._bar_managers[orientation] = mgr if mgr in ('grid', 'pack') else 'grid'
                if mgr == 'pack':
                    self._bar_packs[orientation] = _save_pack_info(bar)
                    bar.pack_forget()
                elif mgr == 'grid':
                    bar.grid_remove()
                def changed(first, last, bar=bar):
                    bar.set(first, last); self.schedule()
                tree.configure(**{option: changed})
        tree.bind('<Map>', self.schedule, add='+')
        tree.bind('<Configure>', self.schedule, add='+')
        tree.bind('<<ThemeChanged>>', self.theme_changed, add='+')
        tree.bind('<Destroy>', self.cleanup, add='+')
        self.refresh()

    def schedule(self, event=None):
        if self.job is None:
            self.job = self.tree.after_idle(self.refresh)

    def theme_changed(self, event):
        self.offset = None; self.schedule()

    def remember_columns(self):
        last = self.visible[-1] if self.visible else None
        for column in self.preferred:
            if column != last:
                self.preferred[column] = self.tree.column(column, 'width')
        return self.preferred.copy()

    def refresh(self):
        self.job = None
        tree = self.tree
        if not tree.winfo_exists():
            return
        columns = tuple(tree['columns'])
        for column in columns:
            self.preferred.setdefault(column, tree.column(column, 'width'))
        self.preferred = {key: value for key, value in self.preferred.items() if key in columns}
        self.visible = tuple(key for key in self.visible if key in columns)
        display = tree['displaycolumns']
        count = len(columns) if '#all' in display else len(display)
        visible = tuple(tree.column(f'#{i + 1}', 'id') for i in range(count))
        if visible != self.visible:
            for column in self.visible:
                if column != self.visible[-1]:
                    self.preferred[column] = tree.column(column, 'width')
            if self.visible:
                old = self.visible[-1]
                tree.column(old, stretch=False, width=self.preferred[old])
            self.visible = visible
            for column in columns:
                tree.column(column, stretch=bool(visible and column == visible[-1]))
            self.schedule(); return
        for column in columns:
            desired = bool(visible and column == visible[-1])
            if bool(tree.column(column, 'stretch')) != desired:
                tree.column(column, stretch=desired)
        if not tree.winfo_ismapped() or tree.winfo_height() <= 1:
            return
        for orientation, view in [('horizontal', tree.xview), ('vertical', tree.yview)]:
            bar = self.bars.get(orientation)
            if bar is None or not bar.winfo_exists():
                continue
            first, last = view()
            needed = _needs_scrollbar(first, last)
            mgr = self._bar_managers.get(orientation, 'grid')
            showing = bool(bar.winfo_manager())
            if needed != showing:
                if mgr == 'grid':
                    if needed: bar.grid()
                    else: bar.grid_remove()
                elif mgr == 'pack':
                    if needed and orientation in self._bar_packs:
                        _restore_pack(bar, self._bar_packs[orientation], bar.pack)
                    elif not needed:
                        self._bar_packs[orientation] = _save_pack_info(bar)
                        bar.pack_forget()
            if orientation == 'vertical' and needed:
                if self.offset is None:
                    self.offset = _measure_tree_header_height(tree)
                if self.offset is not None and getattr(bar, '_header_offset', None) != self.offset:
                    if mgr == 'grid':
                        bar.grid_configure(pady=(self.offset, 0))
                    elif mgr == 'pack':
                        bar.pack_configure(pady=(self.offset, 0))
                    bar._header_offset = self.offset

    def cleanup(self, event):
        if event.widget is self.tree and self.job is not None:
            self.tree.after_cancel(self.job); self.job = None


def auto_hide_text_scrollbar(widget):
    """Use the actual Text viewport, including wrapping, to hide its scrollbar."""
    if getattr(widget, '_auto_bar_installed', False) or not widget.cget('yscrollcommand'):
        return
    outer = getattr(widget, 'container', widget)
    bars = [child for child in outer.master.winfo_children()
            if isinstance(child, ttk.Scrollbar) and str(child.cget('orient')) == 'vertical']
    if len(bars) != 1:
        return
    bar = bars[0]
    detach_auto_hide(bar, restore=False)
    manager = bar.winfo_manager()
    if manager not in ('grid', 'pack'):
        return
    saved_pack = _save_pack_info(bar) if manager == 'pack' else None
    state = {'job': None, 'pack': saved_pack}
    def refresh():
        state['job'] = None
        if not widget.winfo_exists() or not widget.winfo_ismapped() or widget.winfo_height() <= 1:
            return
        first, last = widget.yview(); needed = _needs_scrollbar(first, last)
        showing = bool(bar.winfo_manager())
        if needed == showing:
            return
        if manager == 'grid':
            bar.grid() if needed else bar.grid_remove()
        elif needed and state['pack'] is not None:
            _restore_pack(bar, state['pack'], bar.pack)
        elif not needed:
            state['pack'] = _save_pack_info(bar)
            bar.pack_forget()
    def changed(first, last):
        bar.set(first, last)
        if state['job'] is None:
            state['job'] = widget.after_idle(refresh)
    def cleanup(event):
        if event.widget is widget and state['job'] is not None:
            widget.after_cancel(state['job'])
    widget.configure(yscrollcommand=changed)
    widget.bind('<Destroy>', cleanup, add='+')
    widget.bind('<Map>', lambda _: changed(*widget.yview()), add='+')
    widget._auto_bar_installed = True
    if manager == 'grid':
        bar.grid_remove()
    else:
        bar.pack_forget()


class SectionCard(Card):
    """LabelFrame-compatible container with the reusable rounded card surface."""
    def __init__(self, master, *, text='', padding=14, **kwargs):
        super().__init__(master, padding=padding, **kwargs)
        scale = getattr(self._root(), '_tkwebui_scale', None) or (self.winfo_fpixels('1i') / 96)
        gap = round(14 * scale)
        self.configure(padding=(gap, round(38 * scale), gap, gap))
        self.caption = ttk.Label(self, text=text, style='Strong.TLabel')
        # ttk.Frame's place cavity begins after its padding, unlike Canvas.
        self.caption.place(x=0, y=-round(28 * scale))


def configure_widget_styles(root, style):
    style.layout('RoundedText.TFrame', [('Switch.Entry.field', {'sticky': 'nsew'})])
    style.configure('RoundedText.TFrame', background=PALETTE['bg'])
    scale = getattr(root, '_tkwebui_scale', None) or (root.winfo_fpixels('1i') / 96)
    style.configure('TPanedwindow', background=PALETTE['bg'])
    style.configure('Popup.Quiet.TButton', foreground=PALETTE['fg'])
    style.configure('Checked.Popup.Quiet.TButton', foreground=PALETTE['blue'])
    # The containing Card owns the outer border, including both scrollbars.
    style.layout('Treeview', [('Treeview.padding', {'sticky': 'nsew', 'children': [
        ('Treeview.treearea', {'sticky': 'nsew'})]})])
    # Keep the real editable Combobox API, native popup and selection events.
    style.element_create('TkWebUI.Combobox.downarrow', 'image', icon(root, 'chevrondown', round(12 * scale)),
                         width=round(30 * scale), sticky='')
    style.layout('TCombobox', [('Switch.Entry.field', {'sticky': 'nsew', 'children': [
        ('TkWebUI.Combobox.downarrow', {'side': 'right', 'sticky': 'ns'}),
        ('Combobox.padding', {'sticky': 'nsew', 'children': [('Combobox.textarea', {'sticky': 'nsew'})]})]})])
    style.configure('TCombobox', padding=(round(9 * scale), round(6 * scale)))
    root.option_add('*TCombobox*Listbox.background', PALETTE['bg'])
    root.option_add('*TCombobox*Listbox.selectBackground', PALETTE['selected'])
    root.option_add('*TCombobox*Listbox.selectForeground', PALETTE['fg'])
