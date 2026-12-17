"""Windows client-side title region, using ctypes only.

Keeps a real taskbar window, system menu, resize borders and Windows maximize.
No overrideredirect(), fake minimize window, WebView, or third-party package.
On non-Windows systems the ordinary OS title bar is retained.
"""
from __future__ import annotations
import re
import sys
import tkinter as tk
from tkinter import ttk
from .core import icon, Tooltip, PALETTE
from .tcl_bridge import unbind


class WindowChrome:
    def __init__(self, root, toolbar, drag_widgets=(), on_close=None, sidebar=None, *, erase_background=True):
        self.root = root
        root._window_chrome = self
        self.close_action = on_close or getattr(root, 'close', root.destroy)
        self.erase_background = bool(erase_background)
        self.attached = False
        self._native_paint = False
        self._use_erase_mitigation = False
        self._old_proc = None
        self._client_hwnd = None
        self._client_old_proc = None
        self._bg_brush = None
        self._sidebar_brush = None
        self._bg_color = None
        self._sidebar_width = 0
        self._sidebar_hwnd = None
        self._erase_hooks = {}
        self._erase_guard_active = False
        self._live_resize = False
        self._erase_timer_id = 0x544B
        self._was_iconic = False
        self._cache_job = None
        self._move_poll_job = None
        self._cache_pending = False
        self._drag_rects = []
        self._excluded = []
        self.extra_exclusions = []
        self._drag_anchor = None
        self._drag_job = None
        self._drag_target = None
        self._drag_widget = None
        self._batch_depth = 0
        self._native_moving = False
        self._system_move_pending = False
        self.system_move_count = 0
        self.resize_handles = {}
        self._handle_layout = None
        self._caption_edge_state = {}
        self.toolbar = toolbar
        self.sidebar = sidebar
        self.drag_widgets = list(drag_widgets)
        # resizable() per axis, and the client size a fixed axis must keep.
        self._resize_axes = (True, True)
        self._pending_wrapper_size = None
        self._fixed_size = None
        self._size_job = None
        self._geometry_originals = {}
        self._bindings = []
        if sys.platform != 'win32':
            if root.tk.call('tk', 'windowingsystem') == 'x11':
                from ._x11 import Caption
                self._x11 = Caption(self)
                self._x11.install()
            return
        import ctypes
        from ctypes import wintypes as w
        self.c, self.w = ctypes, w
        self.u = ctypes.WinDLL('user32', use_last_error=True)
        self.g = ctypes.WinDLL('gdi32', use_last_error=True)
        self.u.GetMenu.argtypes = [w.HWND]
        self.u.GetMenu.restype = w.HMENU
        self.u.AdjustWindowRectEx.argtypes = [ctypes.POINTER(w.RECT), w.DWORD, w.BOOL, w.DWORD]
        self.u.AdjustWindowRectEx.restype = w.BOOL
        self.dwm = ctypes.WinDLL('dwmapi', use_last_error=True)
        self.PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        self.ENUMPROC = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        self._client_callback = self.PROC(self._client_window_proc)
        self._client_proc_address = ctypes.cast(self._client_callback, ctypes.c_void_p).value
        self._erase_callback = self.PROC(self._child_window_proc)
        self._erase_proc_address = ctypes.cast(self._erase_callback, ctypes.c_void_p).value
        self.get_long = self.u.GetWindowLongPtrW
        self.get_long.argtypes = [w.HWND, ctypes.c_int]
        self.get_long.restype = ctypes.c_ssize_t
        self.set_long = self.u.SetWindowLongPtrW
        self.set_long.argtypes = [w.HWND, ctypes.c_int, ctypes.c_void_p]
        self.set_long.restype = ctypes.c_void_p
        self.u.CallWindowProcW.argtypes = [ctypes.c_void_p, w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        self.u.CallWindowProcW.restype = ctypes.c_ssize_t
        self.u.GetParent.argtypes = [w.HWND]
        self.u.GetParent.restype = w.HWND
        self.u.SetWindowPos.argtypes = [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT]
        self.u.RedrawWindow.argtypes = [w.HWND, ctypes.c_void_p, w.HANDLE, w.UINT]
        self.u.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
        self.u.GetClientRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
        self.u.GetClientRect.restype = w.BOOL
        self.u.FillRect.argtypes = [w.HDC, ctypes.POINTER(w.RECT), w.HBRUSH]
        self.u.FillRect.restype = ctypes.c_int
        self.u.EnumChildWindows.argtypes = [w.HWND, self.ENUMPROC, w.LPARAM]
        self.u.EnumChildWindows.restype = w.BOOL
        self.u.IsChild.argtypes = [w.HWND, w.HWND]
        self.u.IsChild.restype = w.BOOL
        self.u.SetTimer.argtypes = [w.HWND, ctypes.c_size_t, w.UINT, ctypes.c_void_p]
        self.u.SetTimer.restype = ctypes.c_size_t
        self.u.KillTimer.argtypes = [w.HWND, ctypes.c_size_t]
        self.u.KillTimer.restype = w.BOOL
        self.u.IsZoomed.argtypes = [w.HWND]
        self.u.IsIconic.argtypes = [w.HWND]
        self.u.IsIconic.restype = w.BOOL
        self.u.IsWindow.argtypes = [w.HWND]
        self.u.IsWindow.restype = w.BOOL
        self.u.IsWindowVisible.argtypes = [w.HWND]
        self.u.IsWindowVisible.restype = w.BOOL
        self.u.GetMenu.argtypes = [w.HWND]
        self.u.GetMenu.restype = w.HMENU
        self.u.AdjustWindowRectEx.argtypes = [ctypes.POINTER(w.RECT), w.DWORD, w.BOOL, w.DWORD]
        try:
            self.u.AdjustWindowRectExForDpi.argtypes = [ctypes.POINTER(w.RECT), w.DWORD, w.BOOL, w.DWORD, w.UINT]
        except AttributeError:
            pass  # Windows before 10 1607
        self.u.SendMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        self.u.SendMessageW.restype = ctypes.c_ssize_t
        self.u.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        self.u.PostMessageW.restype = w.BOOL
        self.u.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
        self.u.DefWindowProcW.restype = ctypes.c_ssize_t
        self.u.MonitorFromWindow.argtypes = [w.HWND, w.DWORD]
        self.u.MonitorFromWindow.restype = w.HANDLE
        self.u.GetMonitorInfoW.argtypes = [w.HANDLE, ctypes.c_void_p]
        self.g.CreateSolidBrush.argtypes = [w.COLORREF]
        self.g.CreateSolidBrush.restype = w.HBRUSH
        self.g.DeleteObject.argtypes = [w.HGDIOBJ]
        self.g.DeleteObject.restype = w.BOOL
        self.dwm.DwmSetWindowAttribute.argtypes = [w.HWND, w.DWORD, ctypes.c_void_p, w.DWORD]
        self.dwm.DwmExtendFrameIntoClientArea.argtypes = [w.HWND, ctypes.c_void_p]

        class MonitorInfo(ctypes.Structure):
            _fields_ = [('cbSize', w.DWORD), ('rcMonitor', w.RECT), ('rcWork', w.RECT), ('dwFlags', w.DWORD)]

        class MinMaxInfo(ctypes.Structure):
            _fields_ = [('ptReserved', w.POINT), ('ptMaxSize', w.POINT), ('ptMaxPosition', w.POINT),
                        ('ptMinTrackSize', w.POINT), ('ptMaxTrackSize', w.POINT)]

        class WindowPos(ctypes.Structure):
            _fields_ = [('hwnd', w.HWND), ('hwndInsertAfter', w.HWND), ('x', ctypes.c_int),
                        ('y', ctypes.c_int), ('cx', ctypes.c_int), ('cy', ctypes.c_int), ('flags', w.UINT)]

        self.MonitorInfo, self.MinMaxInfo, self.WindowPos = MonitorInfo, MinMaxInfo, WindowPos
        if isinstance(toolbar, ttk.Frame):
            # The native hit target overlays the top edge of the client area.
            # Keep toolbar contents below it, retaining existing caller padding.
            raw = root.tk.splitlist(toolbar.cget('padding')) or (0,)
            pad = [toolbar.winfo_pixels(str(value)) for value in raw]
            left, top, right, bottom = (pad + [pad[0]] * 3)[:4]
            if len(pad) in (2, 3):
                bottom = top
            top = max(top, round(root.winfo_fpixels('1i') / 96 * 6))
            toolbar.configure(padding=(left, top, right, bottom))
        self.controls = ttk.Frame(toolbar)
        self.controls.pack(side='right', padx=(18, 0))
        self.pinned = False
        self.buttons = {}
        self._drawn_controls = {}
        self.icon_size = round(root.winfo_fpixels('1i') / 96 * 14)
        for key, command, label in [('pin', self.toggle_pin, '窗口置顶'), ('minimize', self.minimize, '最小化'),
                                    ('maximize', self.toggle_maximize, '最大化 / 还原'), ('close', self.close, '关闭')]:
            button = ttk.Button(self.controls, image=icon(root, key, self.icon_size),
                                style='Close.TButton' if key == 'close' else 'Quiet.TButton',
                                command=command, takefocus=False, padding=(12, 9))
            button.pack(side='left', padx=1)
            self.buttons[key] = button
            button.bind('<Enter>', lambda event, k=key: self.paint_control(k, True), add='+')
            button.bind('<Leave>', lambda event, k=key: self.paint_control(k, False), add='+')
            button.bind('<Destroy>', lambda event, k=key: self._clear_control_edges(k), add='+')
            Tooltip(button, (lambda: '取消置顶' if self.pinned else '窗口置顶') if key == 'pin' else label)
        self.max_button = self.buttons['maximize']
        for widget in self.drag_widgets:
            for seq, cb in [('<ButtonPress-1>', self.drag), ('<B1-Motion>', self.drag_motion),
                            ('<ButtonRelease-1>', self.end_drag), ('<Double-Button-1>', self.double_click)]:
                self._bindings.append((widget, seq, widget.bind(seq, cb, add='+')))
        self._bindings.append((root, '<Escape>', root.bind('<Escape>', self.cancel_drag, add='+')))
        # The default toplevel bindtag also receives every child's geometry
        # event. Only root geometry affects the cached native hit-test regions.
        self._host_tag = f'TkWebUIChrome{id(self)}'
        root.bindtags((*root.bindtags(), self._host_tag))
        self._host_bindings = []
        for seq, cb in [('<Configure>', self.schedule_cache), ('<Map>', self.schedule_cache),
                        ('<Destroy>', self._window_destroyed)]:
            command = root.bind_class(self._host_tag, seq, cb)
            self._host_bindings.append((seq, command))
        self._attach_job = root.after_idle(self.attach)

    def attach(self):
        if self.attached:
            return
        self._attach_job = None
        self.root.update_idletasks()
        # Tk creates its native wrapper after the first map. Subclassing the
        # client HWND before then would leave the real OS caption untouched.
        client = self.root.winfo_id()
        wrapper = self.u.GetParent(client)
        if not wrapper:
            self._attach_job = self.root.after(20, self.attach)
            return
        self.hwnd = wrapper
        self._client_hwnd = client
        try:
            self._native_paint = bool(self.root.tk.call('info', 'commands', '::tk::native::stats'))
        except tk.TclError:
            self._native_paint = False
        self._use_erase_mitigation = self.erase_background and not self._native_paint
        self.original_style = self.get_long(self.hwnd, -16)
        self.original_exstyle = self.get_long(self.hwnd, -20)
        self._resize_axes = tuple(bool(value) for value in self.root.resizable())
        # Tk sized the wrapper as client + OS frame. Once WM_NCCALCSIZE hands
        # the whole wrapper to the client, that frame becomes extra content
        # (640x420 opened as 662x476). Remember what the program asked for.
        # Also runs when Tk replaced its wrapper; that one is client + frame again.
        self._fixed_size = self._requested_size()
        self._install_geometry_bridge()
        if self._use_erase_mitigation:
            self.sync_erase_brush()
            self._install_client_erase_hook()
        self._callback = self.PROC(self.window_proc)  # Must stay alive for the window lifetime.
        self._old_proc = self.set_long(self.hwnd, -4, self.c.cast(self._callback, self.c.c_void_p))
        if not self._old_proc:
            self._remove_client_erase_hook()
            return
        self.attached = True
        # Keep standard window capabilities for native Snap/animations. The
        # caption is hidden by WM_NCCALCSIZE, not by stripping capability flags.
        # Resize border / maximize box only where Tk's resizable() allows it.
        style = self._capability_style(self.original_style | 0x00C00000 | 0x00080000 | 0x00020000)
        self.set_long(self.hwnd, -16, self.c.c_void_p(style))
        self.set_long(self.hwnd, -20, self.c.c_void_p((self.original_exstyle | 0x00040000) & ~0x00000080))
        margin = 0
        margins = (self.c.c_int * 4)(margin, margin, margin, margin)
        self.dwm.DwmExtendFrameIntoClientArea(self.hwnd, self.c.byref(margins))
        corner = self.c.c_int(2)
        self.dwm.DwmSetWindowAttribute(self.hwnd, 33, self.c.byref(corner), self.c.sizeof(corner))
        self.u.SetWindowPos(self.hwnd, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
        if not self.u.IsZoomed(self.hwnd) and not self.u.IsIconic(self.hwnd):
            width, height = self._fixed_size
            self.u.SetWindowPos(self.hwnd, None, 0, 0, width, height, 0x0002 | 0x0004 | 0x0010)
        if not self.resize_handles:
            self.install_resize_handles()
        self._handle_layout = None
        self._caption_edge_state.clear()
        self.sync_capabilities()
        self.schedule_cache()

    def _install_client_erase_hook(self):
        hwnd = self._client_hwnd
        if not hwnd or not self.u.IsWindow(hwnd):
            return
        current = self.get_long(hwnd, -4)
        if current and current != self._client_proc_address:
            old = self.set_long(hwnd, -4, self.c.c_void_p(self._client_proc_address))
            if old:
                self._client_old_proc = old

    def _remove_client_erase_hook(self):
        hwnd = self._client_hwnd
        old = self._client_old_proc
        self._client_old_proc = None
        if hwnd and old and self.u.IsWindow(hwnd) and self.get_long(hwnd, -4) == self._client_proc_address:
            self.set_long(hwnd, -4, self.c.c_void_p(old))

    def sync_erase_brush(self):
        if not self._use_erase_mitigation:
            return
        color = self.root.cget('background')
        if color != self._bg_color:
            if self._bg_brush is not None:
                self.g.DeleteObject(self._bg_brush)
            rgb = tuple(value >> 8 for value in self.root.winfo_rgb(color))
            self._bg_brush = self.g.CreateSolidBrush(rgb[0] | (rgb[1] << 8) | (rgb[2] << 16))
            self._bg_color = color
        if self.sidebar is not None and self.sidebar.winfo_exists():
            if self._sidebar_brush is None:
                rgb = tuple(value >> 8 for value in self.root.winfo_rgb(PALETTE['sidebar']))
                self._sidebar_brush = self.g.CreateSolidBrush(rgb[0] | (rgb[1] << 8) | (rgb[2] << 16))
            self._sidebar_width = self.sidebar.winfo_width() if self.sidebar.winfo_ismapped() else 0
            try:
                self._sidebar_hwnd = self.sidebar.winfo_id()
            except tk.TclError:
                self._sidebar_hwnd = None
        else:
            self._sidebar_width = 0
            self._sidebar_hwnd = None

    def _paint_surface_bg(self, hwnd, hdc):
        if self._bg_brush is None:
            return False
        rect = self.w.RECT()
        if not self.u.GetClientRect(hwnd, self.c.byref(rect)):
            return False
        sw = self._sidebar_width if self._sidebar_brush is not None else 0
        if sw > 0 and sw < rect.right:
            left_rect = self.w.RECT(rect.left, rect.top, sw, rect.bottom)
            right_rect = self.w.RECT(sw, rect.top, rect.right, rect.bottom)
            self.u.FillRect(hdc, self.c.byref(left_rect), self._sidebar_brush)
            self.u.FillRect(hdc, self.c.byref(right_rect), self._bg_brush)
        else:
            self.u.FillRect(hdc, self.c.byref(rect), self._bg_brush)
        return True

    def _client_window_proc(self, hwnd, message, wparam, lparam):
        old = self._client_old_proc
        try:
            if message == 0x0014 and self._use_erase_mitigation:  # WM_ERASEBKGND
                if self._paint_surface_bg(hwnd, wparam):
                    return 1
            elif message == 0x0082:  # WM_NCDESTROY
                self._client_old_proc = None
        except Exception:
            pass
        if old:
            return self.u.CallWindowProcW(old, hwnd, message, wparam, lparam)
        return self.u.DefWindowProcW(hwnd, message, wparam, lparam)

    def _child_window_proc(self, hwnd, message, wparam, lparam):
        previous = self._erase_hooks.get(hwnd)
        try:
            if message == 0x0014 and self._bg_brush is not None:
                # Stock Tk repaints at idle. Preserve child contents until
                # then, while the wrapper still paints newly exposed edges.
                if self._live_resize:
                    return 1
                rect = self.w.RECT()
                if self.u.GetClientRect(hwnd, self.c.byref(rect)):
                    sb = self._sidebar_hwnd
                    brush = (self._sidebar_brush if self._sidebar_brush is not None and sb and
                             (hwnd == sb or self.u.IsChild(sb, hwnd)) else self._bg_brush)
                    self.u.FillRect(wparam, self.c.byref(rect), brush)
                    return 1
            elif message == 0x0082:  # WM_NCDESTROY
                self._erase_hooks.pop(hwnd, None)
        except Exception:
            pass
        if previous is not None:
            return self.u.CallWindowProcW(previous, hwnd, message, wparam, lparam)
        return self.u.DefWindowProcW(hwnd, message, wparam, lparam)

    def begin_erase_guard(self, duration=80):
        """Intercept erasure during live resize or a window state transition."""
        if not self.attached or not self._use_erase_mitigation or self._bg_brush is None:
            return
        if not self._erase_guard_active:
            self._erase_guard_active = True
            client = self._client_hwnd

            def hook(child, _):
                if child == client or not self.u.IsWindowVisible(child):
                    return True
                previous = self.get_long(child, -4)
                if previous and previous != self._erase_proc_address and previous != self._client_proc_address:
                    if self.set_long(child, -4, self.c.c_void_p(self._erase_proc_address)):
                        self._erase_hooks[child] = previous
                return True

            callback = self.ENUMPROC(hook)
            self.u.EnumChildWindows(self.hwnd, callback, 0)
        if duration > 0:
            self.u.SetTimer(self.hwnd, self._erase_timer_id, duration, None)
        else:
            self.u.KillTimer(self.hwnd, self._erase_timer_id)

    def end_erase_guard(self):
        self._live_resize = False
        if not self._erase_guard_active and not self._erase_hooks:
            return
        for hwnd, previous in list(self._erase_hooks.items()):
            if self.u.IsWindow(hwnd) and self.get_long(hwnd, -4) == self._erase_proc_address:
                self.set_long(hwnd, -4, self.c.c_void_p(previous))
        self._erase_hooks.clear()
        self._erase_guard_active = False

    def _requested_size(self):
        """Client size the program requested, read before the frame is removed.

        Derived from the native outer rectangle minus the frame Tk added. On a
        monitor whose DPI differs from Tk's startup DPI, winfo_width() already
        contains the frame-size mismatch, so it is only a fallback.
        """
        outer = self.w.RECT()
        self.u.GetWindowRect(self.hwnd, self.c.byref(outer))
        frame = self.w.RECT(0, 0, 0, 0)
        menu = bool(self.u.GetMenu(self.hwnd))
        dpi = round(self.root.winfo_fpixels('1i'))
        try:
            ok = self.u.AdjustWindowRectExForDpi(self.c.byref(frame), self.original_style, menu, self.original_exstyle, dpi)
        except AttributeError:
            ok = self.u.AdjustWindowRectEx(self.c.byref(frame), self.original_style, menu, self.original_exstyle)
        if ok and outer.right > outer.left:
            return (max(1, outer.right - outer.left - (frame.right - frame.left)),
                    max(1, outer.bottom - outer.top - (frame.bottom - frame.top)))
        return (max(1, self.root.winfo_width()), max(1, self.root.winfo_height()))

    def _capability_style(self, style):
        style = style | 0x00040000 if any(self._resize_axes) else style & ~0x00040000     # WS_THICKFRAME
        return style | 0x00010000 if all(self._resize_axes) else style & ~0x00010000    # WS_MAXIMIZEBOX

    def sync_capabilities(self):
        """Follow root.resizable(), including changes made after attach()."""
        if not self.attached:
            return
        previous = self._resize_axes
        self._resize_axes = tuple(bool(value) for value in self.root.resizable())
        if previous != self._resize_axes and not self.u.IsIconic(self.hwnd):
            # An axis that just became fixed keeps its current size.
            size = list(self._fixed_size or (self.root.winfo_width(), self.root.winfo_height()))
            for axis in (0, 1):
                if previous[axis] and not self._resize_axes[axis]:
                    size[axis] = self.root.winfo_width() if axis == 0 else self.root.winfo_height()
            self._fixed_size = tuple(size)
        style = self.get_long(self.hwnd, -16)
        updated = self._capability_style(style)
        if updated != style:
            self.set_long(self.hwnd, -16, self.c.c_void_p(updated))
            self.u.SetWindowPos(self.hwnd, None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
        allowed = all(self._resize_axes) or bool(self.u.IsZoomed(self.hwnd))
        # Custom title bars may destroy the built-in controls. Keep syncing
        # native capabilities and resize handles even when no button remains.
        if self.max_button.winfo_exists():
            self.max_button.state(['!disabled'] if allowed else ['disabled'])
            self.paint_control('maximize')
        if previous != self._resize_axes:
            self._handle_layout = None
            self.layout_resize_handles()

    def _install_geometry_bridge(self):
        """Keep the stable size in step with root.geometry('WxH') at runtime."""
        if self._geometry_originals:
            return
        original = self.root.wm_geometry
        for name in ('geometry', 'wm_geometry'):
            self._geometry_originals[name] = (name in self.root.__dict__, getattr(self.root, name))

        def geometry(value=None):
            match = re.match(r'^\s*(\d+)x(\d+)', str(value)) if value is not None else None
            if match and self.attached:
                lower = self.root.minsize()
                upper = self.root.maxsize()
                self._fixed_size = tuple(max(lower[i], min(upper[i], int(match.group(i + 1)))) for i in (0, 1))
                # Tk adds the non-client frame when sizing its wrapper, although
                # our WM_NCCALCSIZE gives that space to the client. Match only
                # the exact frame-inclusive request made for this geometry().
                self._pending_wrapper_size = None
                if not self.u.GetMenu(self.hwnd) and not self.root.wm_grid():
                    frame = self.w.RECT(0, 0, *self._fixed_size)
                    if self.u.AdjustWindowRectEx(self.c.byref(frame), self.original_style, False,
                                                 self.original_exstyle):
                        self._pending_wrapper_size = (frame.right-frame.left, frame.bottom-frame.top)
            result = original(value)
            if match and self.attached:
                # Tk re-adds its frame size; restore the exact requested size.
                if self._size_job is not None:
                    self.root.after_cancel(self._size_job)
                self._size_job = self.root.after_idle(lambda: self._apply_fixed_size(all_axes=True))
            return result

        self._geometry_bridge = geometry
        self.root.geometry = self.root.wm_geometry = geometry

    def _apply_fixed_size(self, all_axes=False):
        self._pending_wrapper_size = None
        self._size_job = None
        if not self.attached or self._fixed_size is None or self.u.IsIconic(self.hwnd) or self.u.IsZoomed(self.hwnd):
            return
        rect = self.w.RECT()
        self.u.GetWindowRect(self.hwnd, self.c.byref(rect))
        width = rect.right - rect.left if self._resize_axes[0] and not all_axes else self._fixed_size[0]
        height = rect.bottom - rect.top if self._resize_axes[1] and not all_axes else self._fixed_size[1]
        if (width, height) != (rect.right - rect.left, rect.bottom - rect.top):
            self.u.SetWindowPos(self.hwnd, None, 0, 0, width, height, 0x0002 | 0x0004 | 0x0010)

    def install_resize_handles(self):
        # Tk child HWNDs cover the client edges after WM_NCCALCSIZE removes
        # the frame. Wrapper-only WM_NCHITTEST therefore misses real mouse
        # input there. Narrow client hit targets forward to Windows SC_SIZE.
        for name, direction, cursor in [('left', 1, 'size_we'), ('right', 2, 'size_we'),
                                        ('top', 3, 'size_ns'), ('topleft', 4, 'size_nw_se'), ('topright', 5, 'size_ne_sw'),
                                        ('bottom', 6, 'size_ns'), ('bottomleft', 7, 'size_ne_sw'), ('bottomright', 8, 'size_nw_se')]:
            # Only sidebar layouts have a grey left edge. Plain windows must
            # blend all resize targets, including both left corners, into bg.
            color = PALETTE['sidebar'] if self.sidebar is not None and 'left' in name else self.root.cget('background')
            handle = tk.Frame(self.root, bg=color, borderwidth=0, highlightthickness=0, cursor=cursor, takefocus=False)
            handle.bind('<ButtonPress-1>', lambda event, d=direction: self.start_resize(d, event))
            if name in ('top', 'bottom'):
                handle.sidebar_fill = tk.Frame(handle, bg=PALETTE['sidebar'], borderwidth=0, highlightthickness=0, cursor=cursor)
                handle.sidebar_fill.bind('<ButtonPress-1>', lambda event, d=direction: self.start_resize(d, event))
            self.resize_handles[name] = handle
        self._handle_layout = None
        self.layout_resize_handles()

    def layout_resize_handles(self):
        if not self.resize_handles:
            return
        zoomed = bool(self.u.IsZoomed(self.hwnd))
        edge = getattr(self, 'resize_margin', 7)
        sidebar_w = self.sidebar.winfo_width() if self.sidebar is not None and self.sidebar.winfo_exists() else 0
        state = (zoomed, sidebar_w, self._resize_axes, edge)
        if state == self._handle_layout:
            return
        self._handle_layout = state
        if zoomed:
            for handle in self.resize_handles.values():
                handle.place_forget()
            return
        corner = edge * 2
        horizontal_ok, vertical_ok = self._resize_axes
        positions = {
            'left': dict(x=0, y=corner, width=edge, relheight=1, height=-2 * corner),
            'right': dict(relx=1, x=-edge, y=corner, width=edge, relheight=1, height=-2 * corner),
            'top': dict(x=corner, y=0, relwidth=1, width=-2 * corner, height=edge),
            'bottom': dict(x=corner, rely=1, y=-edge, relwidth=1, width=-2 * corner, height=edge),
            'topleft': dict(x=0, y=0, width=corner, height=corner),
            'topright': dict(relx=1, x=-corner, y=0, width=corner, height=corner),
            'bottomleft': dict(x=0, rely=1, y=-corner, width=corner, height=corner),
            'bottomright': dict(relx=1, x=-corner, rely=1, y=-corner, width=corner, height=corner)}
        for name, handle in self.resize_handles.items():
            # No resize targets on an axis the program fixed with resizable().
            if ('left' in name or 'right' in name) and not horizontal_ok or ('top' in name or 'bottom' in name) and not vertical_ok:
                handle.place_forget()
                continue
            handle.place(**positions[name])
            handle.lift()
            if hasattr(handle, 'sidebar_fill'):
                width = max(0, sidebar_w - corner) if self.sidebar is not None else 0
                if width:
                    handle.sidebar_fill.place(x=0, y=0, width=width, relheight=1)
                else:
                    handle.sidebar_fill.place_forget()
        self._sync_caption_edges()

    def _clear_control_edges(self, key):
        # Destroy also runs during root teardown: do not queue Tk callbacks.
        for name, handle in self.resize_handles.items():
            self._caption_edge_state.pop((name, key), None)
            fill = getattr(handle, 'control_fills', {}).get(key)
            if fill is not None and fill.winfo_exists():
                fill.place_forget()

    def _sync_caption_edges(self):
        """Blend resize hit targets only where they overlap caption buttons."""
        for name, direction in (('top', 3), ('right', 2), ('topright', 5)):
            handle = self.resize_handles.get(name)
            if handle is None or not handle.winfo_exists():
                continue
            fills = getattr(handle, 'control_fills', None)
            if fills is None:
                handle.control_fills = fills = {}
            hx, hy = handle.winfo_rootx(), handle.winfo_rooty()
            hw, hh = handle.winfo_width(), handle.winfo_height()
            for key, button in self.buttons.items():
                signature = self._drawn_controls.get(key)
                if not button.winfo_exists() or not button.winfo_ismapped() or signature is None:
                    self._caption_edge_state.pop((name, key), None)
                    if key in fills and fills[key].winfo_exists():
                        fills[key].place_forget()
                    continue
                bx, by = button.winfo_rootx() - hx, button.winfo_rooty() - hy
                x, y = max(0, bx), max(0, by)
                width = min(hw, bx + button.winfo_width()) - x
                height = min(hh, by + button.winfo_height()) - y
                if width <= 0 or height <= 0:
                    self._caption_edge_state.pop((name, key), None)
                    if key in fills and fills[key].winfo_exists():
                        fills[key].place_forget()
                    continue
                color = signature[2]
                edge_state = (x, y, width, height, color)
                if self._caption_edge_state.get((name, key)) == edge_state:
                    continue
                self._caption_edge_state[(name, key)] = edge_state
                if key not in fills or not fills[key].winfo_exists():
                    fill = tk.Frame(handle, borderwidth=0, highlightthickness=0, cursor=handle.cget('cursor'))
                    fill.bind('<ButtonPress-1>', lambda event, d=direction: self.start_resize(d, event))
                    fills[key] = fill
                fills[key].configure(background=color)
                fills[key].place(x=x, y=y, width=width, height=height)

    def start_resize(self, direction, event=None):
        if not self.attached or self.u.IsZoomed(self.hwnd):
            return 'break'
        if direction in (1, 2, 4, 5, 7, 8) and not self._resize_axes[0]:
            return 'break'
        if direction in (3, 4, 5, 6, 7, 8) and not self._resize_axes[1]:
            return 'break'
        if self.root.grab_current() is not None:
            return 'break'
        self.u.ReleaseCapture()
        self._system_move_pending = True
        packed = 0 if event is None else (event.x_root & 0xffff) | ((event.y_root & 0xffff) << 16)
        self.u.PostMessageW(self.hwnd, 0x0112, 0xf000 | direction, packed)
        return 'break'

    def work_area(self):
        info = self.MonitorInfo()
        info.cbSize = self.c.sizeof(info)
        monitor = self.u.MonitorFromWindow(self.hwnd, 2)
        return info if self.u.GetMonitorInfoW(monitor, self.c.byref(info)) else None

    def window_proc(self, hwnd, message, wparam, lparam):
        try:
            if message == 0x0046 and lparam and self._pending_wrapper_size is not None:
                pos = self.c.cast(lparam, self.c.POINTER(self.WindowPos)).contents
                if (not pos.flags & 0x0001 and not self._native_moving
                        and (pos.cx, pos.cy) == self._pending_wrapper_size
                        and not self.u.IsZoomed(hwnd) and not self.u.IsIconic(hwnd)):
                    pos.cx, pos.cy = self._fixed_size
                    self._pending_wrapper_size = None
            if message == 0x0113 and wparam == self._erase_timer_id:  # WM_TIMER
                self.u.KillTimer(hwnd, self._erase_timer_id)
                # A restore timer can already be queued when sizing starts.
                if not self._live_resize:
                    self.end_erase_guard()
                return 0
            if message == 0x0005:  # WM_SIZE
                self._was_iconic = (wparam == 1)  # SIZE_MINIMIZED
            if self._use_erase_mitigation:
                if message == 0x0014:  # WM_ERASEBKGND
                    if self._paint_surface_bg(hwnd, wparam):
                        return 1
                elif message == 0x0214 and not self._live_resize:  # WM_SIZING
                    self._live_resize = True
                    self.begin_erase_guard(duration=0)
                elif message == 0x0046 and lparam:  # WM_WINDOWPOSCHANGING
                    pos = self.c.cast(lparam, self.c.POINTER(self.WindowPos)).contents
                    if (pos.flags & 0x0040) and not (pos.flags & 0x0080) and self._was_iconic:
                        self.begin_erase_guard(duration=80)
            if message == 0x0231:  # WM_ENTERSIZEMOVE
                self._native_moving = True
                self._system_move_pending = False
                self.system_move_count += 1
            elif message == 0x0232:  # WM_EXITSIZEMOVE
                self._native_moving = False
                self._system_move_pending = False
                if self._live_resize:
                    self.end_erase_guard()
            if message == 0x0112:  # WM_SYSCOMMAND
                cmd = wparam & 0xfff0
                if cmd == 0xF030 and not all(self._resize_axes):
                    return 0  # SC_MAXIMIZE: a resizable(False) window never maximizes
                if cmd == 0xF020:  # SC_MINIMIZE
                    self._was_iconic = True
                elif self._use_erase_mitigation and cmd in (0xF030, 0xF120):  # SC_MAXIMIZE / SC_RESTORE
                    self.begin_erase_guard(duration=80)
                if cmd in (0xf000, 0xf010):
                    # Use Windows' caption/move handler, not Tk's translated mouse
                    # bindings. This enables native Snap without synchronous Tcl
                    # callback -> SendMessage -> Tcl callback recursion.
                    result = self.u.DefWindowProcW(hwnd, message, wparam, lparam)
                    self._system_move_pending = False
                    return result
            elif message in (0x00A1, 0x00A3) and (wparam == 2 or 10 <= wparam <= 17):
                result = self.u.DefWindowProcW(hwnd, message, wparam, lparam)
                self._system_move_pending = False
                return result
            # WM_NCCALCSIZE owns the layout. Let Windows/Tk finish normal WM_NCPAINT.
            if message == 0x0086:  # WM_NCACTIVATE: retain client chrome when focus leaves the window.
                return 1
            if message == 0x0083 and wparam:  # WM_NCCALCSIZE: the toolbar owns the top client area.
                if self.u.IsZoomed(hwnd):
                    info = self.work_area()
                    if info:
                        rect = self.c.cast(lparam, self.c.POINTER(self.w.RECT)).contents
                        rect.left, rect.top, rect.right, rect.bottom = (
                            info.rcWork.left, info.rcWork.top, info.rcWork.right, info.rcWork.bottom)
                return 0
            if message == 0x0024:  # WM_GETMINMAXINFO, including multi-monitor taskbar bounds.
                result = self.u.CallWindowProcW(self._old_proc, hwnd, message, wparam, lparam)
                limits = self.c.cast(lparam, self.c.POINTER(self.MinMaxInfo)).contents
                # Tk locks a fixed axis to client + 2 x frame, but the frame is
                # now part of the client. Windows enforced that on every move
                # (+22 px per drag) and from transient minimize/restore sizes.
                # Lock fixed axes to the stable requested size instead.
                if self._fixed_size is not None:
                    if not self._resize_axes[0]:
                        limits.ptMinTrackSize.x = limits.ptMaxTrackSize.x = limits.ptMaxSize.x = self._fixed_size[0]
                    if not self._resize_axes[1]:
                        limits.ptMinTrackSize.y = limits.ptMaxTrackSize.y = limits.ptMaxSize.y = self._fixed_size[1]
                info = self.work_area()
                if info and all(self._resize_axes):
                    limits.ptMaxPosition.x = info.rcWork.left - info.rcMonitor.left
                    limits.ptMaxPosition.y = info.rcWork.top - info.rcMonitor.top
                    limits.ptMaxSize.x = info.rcWork.right - info.rcWork.left
                    limits.ptMaxSize.y = info.rcWork.bottom - info.rcWork.top
                return result
            if message == 0x0084:  # WM_NCHITTEST, all pixel calculations; no Tk re-entry.
                x = self.c.c_short(lparam & 0xffff).value
                y = self.c.c_short((lparam >> 16) & 0xffff).value
                rect = self.w.RECT()
                self.u.GetWindowRect(hwnd, self.c.byref(rect))
                edge = getattr(self, 'resize_margin', 7)
                left = x < rect.left + edge and self._resize_axes[0]
                right = x >= rect.right - edge and self._resize_axes[0]
                top = y < rect.top + edge and self._resize_axes[1]
                bottom = y >= rect.bottom - edge and self._resize_axes[1]
                if not self.u.IsZoomed(hwnd):
                    if top and left:
                        return 13
                    if top and right:
                        return 14
                    if bottom and left:
                        return 16
                    if bottom and right:
                        return 17
                    if left:
                        return 10
                    if right:
                        return 11
                    if top:
                        return 12
                    if bottom:
                        return 15
                for r in self._excluded:
                    if r[0] <= x < r[2] and r[1] <= y < r[3]:
                        return 1
                for r in self._drag_rects:
                    if r[0] <= x < r[2] and r[1] <= y < r[3]:
                        return 2
        except Exception:
            # A platform-specific edge case must not crash the window procedure.
            pass
        return self.u.CallWindowProcW(self._old_proc, hwnd, message, wparam, lparam)

    def schedule_cache(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        if self._native_moving:
            self._cache_pending = True
            if self._move_poll_job is None:
                self._move_poll_job = self.root.after(40, self._poll_move_end)
            return
        if self._cache_job is None:
            self._cache_job = self.root.after_idle(self.refresh_cache)

    def _poll_move_end(self):
        self._move_poll_job = None
        if not self.attached:
            return
        if self._native_moving:
            self._move_poll_job = self.root.after(40, self._poll_move_end)
        elif self._cache_pending:
            self._cache_pending = False
            self.refresh_cache()

    def refresh_cache(self):
        self._cache_job = None
        self._cache_pending = False
        if not self.attached:
            return
        # Tk destroys and recreates its wrapper HWND after wm resizable /
        # transient / attributes changes. Follow it, or the new wrapper shows
        # the native caption again and every Win32 call targets a dead handle.
        client = self.root.winfo_id()
        wrapper = self.u.GetParent(client)
        if wrapper and wrapper != self.hwnd:
            if self.u.IsWindow(self.hwnd):
                self.u.KillTimer(self.hwnd, self._erase_timer_id)
                self.end_erase_guard()
                self.set_long(self.hwnd, -4, self.c.c_void_p(self._old_proc))
            self._remove_client_erase_hook()
            self.attached = False
            self.attach()
            return
        self.sync_capabilities()
        if self._use_erase_mitigation:
            self.sync_erase_brush()
        self.resize_margin = max(5, round(self.root.winfo_fpixels('1i') / 96 * 5))
        self.layout_resize_handles()

        def rect(widget):
            x, y = widget.winfo_rootx(), widget.winfo_rooty()
            return x, y, x + widget.winfo_width(), y + widget.winfo_height()

        self._drag_rects = [rect(widget) for widget in self.drag_widgets if widget.winfo_exists()]
        self._excluded = [rect(widget) for widget in self.toolbar.winfo_children()
                          if widget not in self.drag_widgets and widget.winfo_ismapped()]
        self._excluded.extend(rect(widget) for widget in self.extra_exclusions if widget.winfo_exists() and widget.winfo_ismapped())
        self.paint_control('maximize', False)
        self._sync_caption_edges()

    def paint_control(self, key, hover=False):
        button = self.buttons.get(key)
        if button is None or not button.winfo_exists():
            return
        pinned = key == 'pin' and self.pinned
        disabled = self.buttons[key].instate(['disabled'])
        hover = hover and not disabled
        background = ('#FFE8E8' if key == 'close' else PALETTE['hover']) if hover else PALETTE['selected'] if pinned else PALETTE['bg']
        color = PALETTE['disabled'] if disabled else '#DD3333' if key == 'close' and hover else PALETTE['blue'] if pinned else PALETTE['muted']
        symbol = 'restore' if key == 'maximize' and self.attached and self.u.IsZoomed(self.hwnd) else key
        signature = (symbol, color, background, pinned)
        if self._drawn_controls.get(key) == signature:
            return
        self._drawn_controls[key] = signature
        self.buttons[key].configure(image=icon(self.root, symbol, self.icon_size, color=color, background=background),
                                    style='Close.TButton' if key == 'close' else 'CardIcon.TButton' if pinned else 'Quiet.TButton')
        self._sync_caption_edges()

    def toggle_pin(self):
        self.pinned = not self.pinned
        self.root.attributes('-topmost', self.pinned)
        self.paint_control('pin')

    def drag(self, event):
        if not self.attached:
            return
        if self._native_moving or self._system_move_pending:
            return 'break'
        self._system_move_pending = True
        self.u.ReleaseCapture()
        point = ((int(event.y_root) & 0xffff) << 16) | (int(event.x_root) & 0xffff)
        # Child HWND fallback: post a system command and return to Tk first.
        # Never synchronously send WM_NCLBUTTONDOWN from a Tk mouse callback.
        if not self.u.PostMessageW(self.hwnd, 0x0112, 0xF012, point):
            self._system_move_pending = False
        return 'break'

    def drag_motion(self, event):
        if self._drag_anchor is None:
            return
        x, y, left, top = self._drag_anchor
        self._drag_target = (left + event.x_root - x, top + event.y_root - y)
        if self._drag_job is None:
            self._drag_job = self.root.after(12, self.flush_drag)
        return 'break'

    def flush_drag(self):
        self._drag_job = None
        if self._drag_target is not None and self.attached:
            x, y = self._drag_target
            self._drag_target = None
            self.u.SetWindowPos(self.hwnd, None, round(x), round(y), 0, 0, 0x0001 | 0x0004 | 0x0010)

    def end_drag(self, event=None):
        if self._drag_job is not None:
            self.root.after_cancel(self._drag_job)
            self._drag_job = None
        self.flush_drag()
        self._drag_anchor = None
        if self._drag_widget is not None:
            try:
                self._drag_widget.grab_release()
            except tk.TclError:
                pass
            self._drag_widget = None
        return 'break'

    def cancel_drag(self, event=None):
        if self._native_moving or self._system_move_pending:
            self.u.PostMessageW(self.hwnd, 0x001F, 0, 0)
            self._system_move_pending = False
            return 'break'
        if self._drag_anchor is None and self._drag_job is None:
            return None
        self._drag_target = None
        return self.end_drag(event)

    def double_click(self, event):
        self.end_drag()
        self.toggle_maximize()
        return 'break'

    def toggle_maximize(self):
        # Double-click and the maximize button do nothing for a fixed window.
        if not all(self.root.resizable()) and self.root.state() != 'zoomed':
            return
        if self._use_erase_mitigation:
            self.begin_erase_guard(duration=80)
        # Avoid WM_SETREDRAW(0): under Windows 11 DWM it triggers a classic-frame
        # flash and forces an extra full invalidation after state() finishes.
        self.root.state('normal' if self.root.state() == 'zoomed' else 'zoomed')
        self.schedule_cache()

    def begin_update(self):
        if self.attached:
            if self._batch_depth == 0:
                self.u.SendMessageW(self.hwnd, 0x000B, 0, 0)
            self._batch_depth += 1

    def end_update(self):
        if self.attached and self._batch_depth:
            self._batch_depth -= 1
            if self._batch_depth == 0:
                self.u.SendMessageW(self.hwnd, 0x000B, 1, 0)
                self.u.RedrawWindow(self.hwnd, None, None, 0x0001 | 0x0080 | 0x0100 | 0x0400)

    def minimize(self):
        self._was_iconic = True
        self.root.iconify()

    def close(self):
        if self.close_action == self.root.destroy:
            try:
                self.root.withdraw()
            except tk.TclError:
                pass
            self.detach()
            self.root.destroy()
            return
        return self.close_action()

    def _window_destroyed(self, event):
        if event.widget is self.root:
            self.detach()

    def detach(self):
        if sys.platform != 'win32':
            if hasattr(self,'_x11'):
                self._x11.detach()
            return
        self.cancel_drag()
        for job in (self._cache_job, self._move_poll_job, getattr(self, '_attach_job', None), self._size_job):
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
        self._cache_job = self._move_poll_job = self._attach_job = self._size_job = None
        if getattr(self, 'hwnd', None) and self.u.IsWindow(self.hwnd):
            self.u.KillTimer(self.hwnd, self._erase_timer_id)
        self.end_erase_guard()
        self._remove_client_erase_hook()
        for handle in self.resize_handles.values():
            if handle.winfo_exists():
                handle.destroy()
        self.resize_handles.clear()
        self._caption_edge_state.clear()
        while self._batch_depth:
            self.end_update()
        if self.attached and self._old_proc:
            if self.u.IsWindow(self.hwnd):
                self.set_long(self.hwnd, -4, self.c.c_void_p(self._old_proc))
            self.attached = False
        if self._bg_brush is not None:
            self.g.DeleteObject(self._bg_brush)
            self._bg_brush = None
            self._bg_color = None
        if self._sidebar_brush is not None:
            self.g.DeleteObject(self._sidebar_brush)
            self._sidebar_brush = None
        for seq, command in self._host_bindings:
            # We explicitly delete the root-owned command below.
            self.root.tk.call('bind', self._host_tag, seq, '')
            self.root._root().deletecommand(command)
        self._host_bindings.clear()
        if self.root.winfo_exists():
            self.root.bindtags(tuple(tag for tag in self.root.bindtags() if tag != self._host_tag))
        for widget, seq, funcid in self._bindings:
            if widget.winfo_exists():
                unbind(widget, seq, funcid)
        self._bindings.clear()
        for name, (owned, original) in self._geometry_originals.items():
            if getattr(self.root, name, None) is self._geometry_bridge:
                if owned:
                    setattr(self.root, name, original)
                else:
                    self.root.__dict__.pop(name, None)
        self._geometry_originals.clear()
