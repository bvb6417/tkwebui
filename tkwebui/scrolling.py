"""Scrollbars that occupy layout space only while their viewport overflows."""
import tkinter as tk
from tkinter import ttk
from .tcl_bridge import delete_callback, install_proxy, on_map

_EPS = 1e-5


def _needs_scrollbar(first, last):
    try:
        return float(first) > _EPS or float(last) < 1.0 - _EPS
    except (TypeError, ValueError):
        return False


def _save_pack_info(widget):
    info = dict(widget.pack_info())
    info.pop('in', None)
    master = widget.master
    slaves = list(master.pack_slaves()) if master is not None else []
    if widget in slaves:
        idx = slaves.index(widget)
        prev_siblings = tuple(slaves[:idx])
        next_siblings = tuple(slaves[idx + 1:])
    else:
        prev_siblings = ()
        next_siblings = ()
    return info, prev_siblings, next_siblings


def _restore_pack(widget, saved, pack_fn):
    info, prev_siblings, next_siblings = saved
    options = dict(info)
    for sib in next_siblings:
        if sib.winfo_exists() and sib.winfo_manager() == 'pack':
            options['before'] = sib
            break
    else:
        for sib in reversed(prev_siblings):
            if sib.winfo_exists() and sib.winfo_manager() == 'pack':
                options['after'] = sib
                break
        else:
            if not prev_siblings and widget.master is not None and widget.master.winfo_exists():
                current = widget.master.pack_slaves()
                if current and current[0] is not widget:
                    options['before'] = current[0]
    pack_fn(**options)


class AutoScrollbar(ttk.Scrollbar):
    """Use with grid() or pack() and a widget's x/yscrollcommand, just like ttk.Scrollbar.

    Starts hidden. Tk's viewport fractions determine visibility after content
    changes, scrolling and resizing. Preserves grid options and pack order.
    """
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self._tkwebui_auto_hide = False
        self._needed = False
        self._manager = None
        self._pack_saved = None
        self._visibility_job = None
        self.bind('<Destroy>', self._cleanup, add='+')

    def grid(self, *args, **kwargs):
        super().grid(*args, **kwargs)
        self._manager = 'grid'
        self._pack_saved = None
        if not self._needed or not self._host_ready():
            super().grid_remove()
    grid_configure = grid

    def pack(self, *args, **kwargs):
        super().pack(*args, **kwargs)
        self._manager = 'pack'
        self._pack_saved = _save_pack_info(self)
        if not self._needed or not self._host_ready():
            super().pack_forget()
    pack_configure = pack

    def place(self, *args, **kwargs):
        raise tk.TclError('AutoScrollbar uses grid() or pack(); place() is not managed automatically.')
    place_configure = place

    def _host_ready(self):
        master = self.master
        if master is None or not master.winfo_exists():
            return False
        return master.winfo_width() > 1 and master.winfo_height() > 1

    def set(self, first, last):
        super().set(first, last)
        self._needed = _needs_scrollbar(first, last)
        if self._visibility_job is None and self._needed != bool(self.winfo_manager()):
            self._visibility_job = self.after_idle(self._sync)

    def _sync(self):
        self._visibility_job = None
        if not self.winfo_exists() or self._manager is None:
            return
        want = self._needed and self._host_ready()
        showing = bool(self.winfo_manager())
        if want == showing:
            return
        if self._manager == 'grid':
            if want:
                super().grid()
            else:
                super().grid_remove()
        elif self._manager == 'pack':
            if want and self._pack_saved is not None:
                _restore_pack(self, self._pack_saved, super().pack)
            elif not want:
                self._pack_saved = _save_pack_info(self)
                super().pack_forget()

    def _cleanup(self, event):
        if event.widget is self and self._visibility_job is not None:
            try:
                self.after_cancel(self._visibility_job)
            except tk.TclError:
                pass
            self._visibility_job = None


class _AutoHideController:
    """Attach on-demand visibility to a standard ttk.Scrollbar (grid or pack)."""
    def __init__(self, bar):
        self.bar = bar
        self.tk = bar.tk
        self.path = bar._w
        self.native = self.path + '__tkwebui_sb'
        self.manager = bar.winfo_manager()
        self.pack_saved = _save_pack_info(bar) if self.manager == 'pack' else None
        self.needed = False
        self.job = None
        self.closed = False
        self.dispatch = None
        if self.tk.call('info', 'commands', self.native):
            return
        self.tk.call('rename', self.path, self.native)
        self.dispatch = install_proxy(self.tk, self.path, self._command, self.native, routed=('set',))
        bar._tkwebui_auto_hide_ctrl = self
        bar.bind('<Destroy>', self._destroyed, add='+')
        try:
            current = self.tk.splitlist(self.tk.call(self.native, 'get'))
            if len(current) == 2:
                self.needed = _needs_scrollbar(current[0], current[1])
        except tk.TclError:
            self.needed = False
        if not self.needed:
            self._apply(False)

    def _command(self, *args):
        result = self.tk.call(self.native, *args)
        if len(args) >= 3 and args[0] == 'set':
            self.needed = _needs_scrollbar(args[1], args[2])
            if not self.closed and self.job is None and self.needed != bool(self.bar.winfo_manager()):
                self.job = self.bar.after_idle(self._sync)
        return result

    def _host_ready(self):
        master = self.bar.master
        return master is not None and master.winfo_exists() and master.winfo_width() > 1 and master.winfo_height() > 1

    def _apply(self, want):
        bar = self.bar
        if not bar.winfo_exists():
            return
        showing = bool(bar.winfo_manager())
        if want == showing:
            return
        if self.manager == 'grid':
            if want:
                bar.grid()
            else:
                bar.grid_remove()
        elif self.manager == 'pack':
            if want and self.pack_saved is not None:
                _restore_pack(bar, self.pack_saved, bar.pack)
            elif not want:
                self.pack_saved = _save_pack_info(bar)
                bar.pack_forget()

    def _sync(self):
        self.job = None
        if self.closed or not self.bar.winfo_exists():
            return
        self._apply(self.needed and self._host_ready())

    def detach(self, *, restore=False):
        if self.closed:
            return
        self.closed = True
        if self.job is not None:
            try:
                self.bar.after_cancel(self.job)
            except tk.TclError:
                pass
            self.job = None
        if restore and self.bar.winfo_exists():
            self._apply(True)
        try:
            if self.tk.call('info', 'commands', self.native):
                self.tk.call('rename', self.path, '')
                self.tk.call('rename', self.native, self.path)
            elif self.tk.call('info', 'procs', self.path):
                self.tk.call('rename', self.path, '')
        except tk.TclError:
            pass
        if self.dispatch:
            delete_callback(self.tk, self.dispatch)
            self.dispatch = None
        if getattr(self.bar, '_tkwebui_auto_hide_ctrl', None) is self:
            self.bar._tkwebui_auto_hide_ctrl = None

    def _destroyed(self, event):
        if event.widget is self.bar:
            self.detach(restore=False)


def detach_auto_hide(bar, *, restore=False):
    """Disable automatic hiding on a ttk.Scrollbar (e.g. when managed externally)."""
    bar._tkwebui_auto_hide = False
    ctrl = getattr(bar, '_tkwebui_auto_hide_ctrl', None)
    if ctrl is not None:
        ctrl.detach(restore=restore)


def install_auto_hide_scrollbars(root):
    """Make standard ttk.Scrollbar instances auto-hide when content fits."""
    root = root._root()
    if getattr(root, '_tkwebui_auto_sb_installed', False):
        return
    root._tkwebui_auto_sb_installed = True

    def on_widget_mapped(widget):
        if not isinstance(widget, ttk.Scrollbar) or isinstance(widget, AutoScrollbar):
            return
        if getattr(widget, '_tkwebui_auto_hide', True) is False:
            return
        if getattr(widget, '_tkwebui_auto_hide_ctrl', None) is not None:
            return
        if widget.winfo_manager() not in ('grid', 'pack'):
            return
        _AutoHideController(widget)

    on_map(root, on_widget_mapped, once=True)


def _attach_scrollbars(widget, container, *, x=True, y=True):
    """Add internal bars without taking over caller-supplied scroll commands."""
    bars = getattr(widget, '_auto_scrollbars', None)
    if bars is None:
        bars = widget._auto_scrollbars = {}
    specs = []
    if y:
        specs.append(('y', dict(row=0, column=1, sticky='ns')))
    if x:
        specs.append(('x', dict(row=1, column=0, sticky='ew')))
    for axis, options in specs:
        option = axis + 'scrollcommand'
        if option in bars or widget.cget(option):
            continue
        bar = AutoScrollbar(container, orient='vertical' if axis == 'y' else 'horizontal',
                            command=getattr(widget, axis + 'view'))
        bar.grid(**options)
        # Bypass subclass configure: this installs, rather than replaces, bars.
        tk.Widget.configure(widget, **{option: bar.set})
        bars[option] = bar


def _release_scrollbars(widget, options):
    # Existing applications can still connect their own external scrollbar.
    for option in options:
        bar = getattr(widget, '_auto_scrollbars', {}).pop(option, None)
        if bar is not None:
            bar.destroy()
