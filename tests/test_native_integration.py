"""Integration test for tkwebui pure mode, optional tk-native-win mode, and fallback."""
import os
from pathlib import Path
import subprocess
import sys

TKWEBUI_ROOT = Path(__file__).resolve().parents[1]
NATIVE_SIBLING = TKWEBUI_ROOT.parent / 'tk_native_win'


def run_child(code: str, *, include_native: bool, extra_env: dict[str, str] | None = None) -> str:
    env = os.environ.copy()
    paths = [str(TKWEBUI_ROOT)]
    if include_native and NATIVE_SIBLING.is_dir():
        paths.append(str(NATIVE_SIBLING))
    if env.get('PYTHONPATH'):
        paths.append(env['PYTHONPATH'])
    env['PYTHONPATH'] = os.pathsep.join(paths)
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError(f'Child failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}')
    return proc.stdout.strip()


def main():
    # 1. Pure Python mode (tk-native-win disabled via env)
    out = run_child(r"""
import time
import tkwebui as ui
import tkinter as tk
from tkinter import ttk

assert not ui.native_active()
assert ui.native_info()['status'] in ('disabled_by_env', 'not_installed')
root = tk.Tk(); root.geometry('480x320+80+80')
ui.apply_theme(root)
tb = ttk.Frame(root, height=40); tb.pack(fill='x'); tb.pack_propagate(False)
chrome = ui.WindowChrome(root, tb, drag_widgets=(tb,))
end = time.monotonic() + 0.25
while time.monotonic() < end and not chrome.attached:
    root.update(); time.sleep(0.01)
root.update()
assert chrome.attached
assert chrome._native_paint is False
assert chrome._use_erase_mitigation is True
# #10: keep existing child content through a live resize, including a
# pending timer from a restore. Exercise real HWNDs with a private memory DC.
import ctypes as c
from ctypes import wintypes as w
g = chrome.g
g.CreateCompatibleDC.argtypes = [w.HDC]
g.CreateCompatibleDC.restype = w.HDC
g.CreateBitmap.argtypes = [c.c_int, c.c_int, w.UINT, w.UINT, c.c_void_p]
g.CreateBitmap.restype = w.HBITMAP
g.SelectObject.argtypes = [w.HDC, w.HGDIOBJ]
g.SelectObject.restype = w.HGDIOBJ
g.GetPixel.argtypes = [w.HDC, c.c_int, c.c_int]
g.GetPixel.restype = w.DWORD
g.DeleteDC.argtypes = [w.HDC]
dc = g.CreateCompatibleDC(None)
bitmap = g.CreateBitmap(1, 1, 1, 32, c.byref(w.DWORD(0)))
assert dc and bitmap
old = g.SelectObject(dc, bitmap)
try:
    assert g.GetPixel(dc, 0, 0) == 0
    send = chrome.u.SendMessageW
    bounds = w.RECT()
    chrome.u.GetWindowRect(chrome.hwnd, c.byref(bounds))
    chrome.begin_erase_guard()
    send(chrome.hwnd, 0x0231, 0, 0)  # WM_ENTERSIZEMOVE
    send(chrome.hwnd, 0x0214, 8, c.addressof(bounds))  # WM_SIZING
    send(chrome.hwnd, 0x0113, chrome._erase_timer_id, 0)
    assert tb.winfo_id() in chrome._erase_hooks
    assert send(tb.winfo_id(), 0x0014, dc, 0) == 1
    assert g.GetPixel(dc, 0, 0) == 0
    send(chrome.hwnd, 0x0232, 0, 0)  # WM_EXITSIZEMOVE
    assert not chrome._erase_hooks and not chrome._erase_guard_active
    chrome.begin_erase_guard()
    send(tb.winfo_id(), 0x0014, dc, 0)
    assert g.GetPixel(dc, 0, 0) == 0xffffff
finally:
    g.SelectObject(dc, old)
    g.DeleteObject(bitmap)
    g.DeleteDC(dc)
chrome.detach(); root.destroy()
print('PURE_OK', ui.native_info()['status'])
""", include_native=False, extra_env={'TKWEBUI_NO_NATIVE': '1'})
    assert out.startswith('PURE_OK'), out
    print('PASS 1:', out)

    if not NATIVE_SIBLING.is_dir():
        print('SKIP 2-3: sibling tk_native_win not present')
        return

    # 2. Native mode (import tkwebui BEFORE tkinter)
    out = run_child(r"""
import time
import tkwebui as ui
import tkinter as tk
from tkinter import ttk

assert ui.native_active(), f'Expected native active, info={ui.native_info()}'
root = tk.Tk(); root.geometry('480x320+80+80')
ui.apply_theme(root)
tb = ttk.Frame(root, height=40); tb.pack(fill='x'); tb.pack_propagate(False)
chrome = ui.WindowChrome(root, tb, drag_widgets=(tb,))
ttk.Button(root, text='Native Paint Test', style='Primary.TButton').pack(padx=16, pady=16)
end = time.monotonic() + 0.25
while time.monotonic() < end and not chrome.attached:
    root.update(); time.sleep(0.01)
root.update()
assert chrome.attached
assert chrome._native_paint is True, 'WindowChrome should detect ::tk::native::stats'
assert chrome._use_erase_mitigation is False, 'WindowChrome should defer erasing to native Tk'
st = ui.native_stats(root)
assert st is not None and len(st) > 0, f'Expected native stats, got {st}'
chrome.detach(); root.destroy()
print('NATIVE_OK', ui.native_info()['paths']['tk86t.dll'], 'stats_keys=', len(st))
""", include_native=True)
    assert out.startswith('NATIVE_OK'), out
    print('PASS 2:', out)

    # 3. Late-import graceful fallback (import tkinter BEFORE tkwebui)
    out = run_child(r"""
import tkinter as tk
import tkwebui as ui

assert not ui.native_active()
assert ui.native_info()['status'] == 'tkinter_already_imported'
root = tk.Tk(); root.withdraw()
ui.apply_theme(root)
assert ui.native_stats(root) is None
root.destroy()
print('FALLBACK_OK', ui.native_info()['status'])
""", include_native=True)
    assert out.startswith('FALLBACK_OK'), out
    print('PASS 3:', out)


if __name__ == '__main__':
    main()
