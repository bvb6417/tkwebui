"""Windows regression: resize hit targets must match caption hover colors."""
import sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tkinter as tk
from tkinter import ttk
import tkwebui as ui
ui.enable_dpi_awareness()
root=tk.Tk();root.geometry('720x440+180+180');ui.apply_theme(root)
toolbar=ttk.Frame(root,height=55);toolbar.pack(fill='x');toolbar.pack_propagate(False)
ttk.Label(toolbar,text='WindowChrome').pack(side='left',padx=20)
ttk.Entry(root).pack(fill='x',padx=20,pady=20)
chrome=ui.WindowChrome(root,toolbar,drag_widgets=(toolbar,))
def pump():
    until=time.monotonic()+.3
    while time.monotonic()<until:root.update();time.sleep(.01)
try:
    pump()
    button=chrome.buttons['close']
    button.state(['active']);button.event_generate('<Enter>');pump()
    print('corner',chrome.resize_handles['topright'].cget('background'),'fills',[(n,list(getattr(h,'control_fills',{}))) for n,h in chrome.resize_handles.items()])
    fill=chrome.resize_handles['topright'].control_fills['close']
    assert fill.winfo_ismapped()
    assert fill.cget('background')=='#FFE8E8'
    button.state(['!active']);button.event_generate('<Leave>');pump()
    assert fill.cget('background')==ui.PALETTE['bg']
    chrome.controls.destroy();pump()
    assert not fill.winfo_ismapped()
    print('PASS hover, leave, destroyed controls')
finally:chrome.detach();root.destroy()
