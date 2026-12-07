"""Adapt ordinary Tk widgets in a themed interpreter without replacing their Tcl commands."""
import tkinter as tk
from tkinter import ttk

from .core import Card
from .tcl_bridge import on_map
from .popups import ChoicePopup


def _field_shell(widget):
    manager = widget.winfo_manager()
    if manager not in ('pack', 'grid', 'place') or hasattr(widget, 'container'):
        return
    info = getattr(widget, manager + '_info')()
    parent = info.get('in', widget.master)
    if manager == 'pack':
        siblings = parent.pack_slaves()
        index = siblings.index(widget)
        if index + 1 < len(siblings):
            info['before'] = siblings[index + 1]
    is_list = isinstance(widget, tk.Listbox)
    shell = ttk.Frame(parent, style='Web.List.TFrame' if is_list else 'RoundedText.TFrame',
                      padding=(6, 4))
    widget.container = shell
    getattr(widget, manager + '_forget')()
    getattr(shell, manager)(**info)
    shell.rowconfigure(0, weight=1)
    shell.columnconfigure(0, weight=1)
    widget.configure(borderwidth=0, highlightthickness=0, relief='flat')
    tk.Grid.grid_configure(widget, in_=shell, sticky='nsew')
    widget.lift(shell)
    for method in ('pack', 'pack_configure', 'pack_info', 'pack_forget',
                   'grid', 'grid_configure', 'grid_info', 'grid_remove', 'grid_forget',
                   'place', 'place_configure', 'place_info', 'place_forget'):
        setattr(widget, method, getattr(shell, method))
    shell.bind('<Button-1>', lambda _: widget.focus_set(), add='+')
    widget.bind('<FocusIn>', lambda _: shell.state(['focus']), add='+')
    widget.bind('<FocusOut>', lambda _: shell.state(['!focus']) if shell.winfo_exists() else None, add='+')
    widget.bind('<Destroy>', lambda _: shell.destroy() if shell.winfo_exists() else None, add='+')


def _combo(widget):
    def post(event):
        if widget.instate(['disabled']):
            return 'break'
        if event.type == tk.EventType.ButtonPress and not widget.instate(['readonly']):
            if 'downarrow' not in widget.identify(event.x, event.y):
                return
        popup = getattr(widget, '_web_dropdown', None)
        if popup is not None and not popup._closed:
            popup.close()
            return 'break'
        command = widget.cget('postcommand')
        if command:
            widget.tk.call('uplevel', '#0', command)
        def choose(index):
            widget.current(index)
            widget.event_generate('<<ComboboxSelected>>', when='tail')
        items = [dict(label=str(value), command=lambda i=i: choose(i))
                 for i, value in enumerate(widget.cget('values'))]
        if items:
            widget._web_dropdown = ChoicePopup(widget, items, widget.winfo_rootx(),
                widget.winfo_rooty() + widget.winfo_height() + 4, above=widget.winfo_rooty(),
                width=widget.winfo_width(), selected=max(0, widget.current()))
        return 'break'
    for sequence in ('<ButtonPress-1>', '<Down>', '<Alt-Down>', '<F4>'):
        widget.bind(sequence, post, add='+')
    def close(event):
        popup = getattr(widget, '_web_dropdown', None)
        if popup is not None and not popup._closed:
            popup.close()
    widget.bind('<Destroy>', close, add='+')


def install_legacy(root):
    install_menu_compatibility(root)
    from .popups import ThemedCombobox

    def attach(widget):
        if isinstance(widget, ttk.Label) and isinstance(widget.master, Card):
            widget.master._sync_label(widget)
            return
        if getattr(widget, '_web_legacy', False):
            return
        if not isinstance(widget, (tk.Text, tk.Listbox, ttk.Combobox)) or isinstance(widget, ThemedCombobox):
            return
        widget._web_legacy = True
        if isinstance(widget, ttk.Combobox):
            _combo(widget)
        elif str(widget.cget('relief')) != 'flat':
            _field_shell(widget)
    on_map(root, attach)
    def visit(parent):
        for child in parent.winfo_children():
            if child.winfo_ismapped():
                attach(child)
            visit(child)
    visit(root)

def install_menu_compatibility(root):
    """Use Tk's original menu model, opening themed popups only on opted-in roots."""
    root._tkwebui_legacy_menus = True
    if getattr(tk.Menu, '_tkwebui_legacy_methods_installed', False):
        return
    from .extras import MenuPopup

    original_popup = tk.Menu.tk_popup
    original_post = tk.Menu.post
    original_unpost = tk.Menu.unpost
    original_release = tk.Menu.grab_release
    original_destroy = tk.Menu.destroy

    def popup(menu, x, y, entry=''):
        if not getattr(menu._root(), '_tkwebui_legacy_menus', False):
            return original_popup(menu, x, y, entry)
        current = getattr(menu, '_web_popup', None)
        if current is not None and not current._closed:
            current.close()
        owner = menu.master
        while isinstance(owner, tk.Menu):
            owner = owner.master
        selected = None if entry == '' else menu.index(entry)
        menu._web_popup = MenuPopup(owner, menu, x, y, selected=selected)

    def post(menu, x, y):
        if not getattr(menu._root(), '_tkwebui_legacy_menus', False):
            return original_post(menu, x, y)
        return popup(menu, x, y)

    def unpost(menu):
        current = getattr(menu, '_web_popup', None)
        if current is None or current._closed:
            return original_unpost(menu)
        current.close()

    def release(menu):
        current = getattr(menu, '_web_popup', None)
        if current is None or current._closed:
            return original_release(menu)

    def destroy(menu):
        current = getattr(menu, '_web_popup', None)
        if current is not None and not current._closed:
            current.close(restore_focus=False)
        return original_destroy(menu)

    tk.Menu.tk_popup = popup
    tk.Menu.post = post
    tk.Menu.unpost = unpost
    tk.Menu.grab_release = release
    tk.Menu.destroy = destroy
    tk.Menu._tkwebui_legacy_methods_installed = True
