"""Adapt ordinary Tk widgets in a themed interpreter without replacing their Tcl commands."""
import tkinter as tk
from tkinter import ttk

from .core import Card, PALETTE, _cached_patch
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


def _classic_defaults(root):
    """Apply low-priority Tk resources before geometry is negotiated.

    Explicit widget options and application resource files take precedence.
    Existing widgets retain any option differing from its Tk default.
    """
    c = PALETTE
    px = lambda n: max(1, round(n * root._tkwebui_scale))
    text = dict(background=c['bg'], foreground=c['fg'])
    choice = dict(text, activeBackground=c['bg'], activeForeground=c['accent'],
                  disabledForeground=c['disabled'], highlightThickness=0)
    action = dict(choice, background=c['selected'], foreground=c['accent_hover'],
                  activeBackground=c['active'], relief='flat', borderWidth=0,
                  padX=px(12), padY=px(6))
    field = dict(text, relief='flat', borderWidth=px(5), highlightThickness=1,
                 highlightColor=c['accent'], highlightBackground=c['border'],
                 insertBackground=c['fg'], selectBackground=c['selected'],
                 selectForeground=c['fg'], disabledBackground=c['sidebar'],
                 disabledForeground=c['muted'], readonlyBackground=c['sidebar'])
    resources = {
        'Frame': dict(background=c['bg']),
        'Label': text, 'Message': text, 'Labelframe': text,
        'Button': action, 'Menubutton': action,
        'Checkbutton': choice, 'Radiobutton': choice,
        'Entry': field, 'Spinbox': dict(field, buttonBackground=c['sidebar'],
                                       buttonUpRelief='flat', buttonDownRelief='flat'),
        'Scale': dict(text, activeBackground=c['selected'], troughColor=c['active'],
                      highlightThickness=0, sliderRelief='flat', borderWidth=1),
        'Panedwindow': dict(background=c['border'], borderWidth=0, sashWidth=px(4)),
    }
    for cls, options in resources.items():
        for key, value in options.items():
            root.option_add(f'*{cls}.{key}', value, 'widgetDefault')

    def adapt(widget):
        if isinstance(widget, ttk.Widget):
            return
        options = resources.get(widget.winfo_class())
        if options is None:
            return
        updates = {}
        for key, spec in widget.configure().items():
            if len(spec) != 5:
                continue
            _, resource, _, default, current = spec
            if resource in options and str(default) == str(current):
                updates[key] = options[resource]
        if updates:
            widget.configure(**updates)
    return adapt


def _choice_images(root, radio):
    from .render import SmoothImage
    cache = root.__dict__.setdefault('_tkwebui_choice_images', {})
    if radio not in cache:
        scale = root._tkwebui_scale
        size = max(14, round(16 * scale))
        edge = max(1, round(scale))
        images = []
        for state in ('off', 'on', 'mixed'):
            color = PALETTE['accent'] if state != 'off' else '#939BA8'
            with SmoothImage(root, size, size) as surface:
                if radio:
                    margin = 1 + edge / 2
                    surface.ellipse((margin, margin, size-margin, size-margin), outline=color, width=edge)
                    if state == 'on':
                        surface.ellipse((size*.28, size*.28, size*.72, size*.72), fill=color)
                    elif state == 'mixed':
                        surface.line([size*.3, size*.5, size*.7, size*.5], color, edge)
                    image = surface.photo()
                else:
                    fill = PALETTE['bg'] if state == 'off' else color
                    image = _cached_patch(root, fill, color, PALETTE['bg'], round(3*scale),
                                          height=size, width=size)
                    if state != 'off':
                        path = (.23, .51, .43, .7, .77, .3) if state == 'on' else (.25, .5, .75, .5)
                        surface.line([v*size for v in path], '#FFFFFF', max(1, 1.7*scale))
                        image = image.copy()
                        overlay = surface.photo()
                        root.tk.call(image, 'copy', overlay)
                images.append(image)
        cache[radio] = images
    return cache[radio]


def _classic_choice(widget):
    # Keep indicatorless buttons, custom artwork, explicit dimensions (which
    # use character units without an image), and custom fills as supplied.
    if not widget.tk.getboolean(widget.cget('indicatoron')) or any(
            str(widget.cget(k)) for k in ('image', 'bitmap', 'selectimage', 'tristateimage')):
        return
    if (int(widget.cget('width')) or int(widget.cget('height')) or
            str(widget.cget('background')) != PALETTE['bg'] or
            str(widget.cget('compound')) != 'none' or
            str(widget.cget('selectcolor')) != str(widget.configure('selectcolor')[-2])):
        return
    root = widget._root()
    off, on, mixed = _choice_images(root, isinstance(widget, tk.Radiobutton))
    widget.configure(image=off, selectimage=on, tristateimage=mixed, indicatoron=False,
                     compound='left', relief='flat', offrelief='flat', borderwidth=0,
                     padx=max(2, round(4 * root._tkwebui_scale)), selectcolor=PALETTE['bg'])


def install_legacy(root, *, classic_defaults=True):
    install_menu_compatibility(root)
    adapt = _classic_defaults(root) if classic_defaults else None
    from .popups import ThemedCombobox

    def attach(widget):
        if isinstance(widget, ttk.Label) and isinstance(widget.master, Card):
            widget.master._sync_label(widget)
            return
        if getattr(widget, '_web_legacy', False):
            return
        if classic_defaults and isinstance(widget, (tk.Checkbutton, tk.Radiobutton)):
            _classic_choice(widget)
            return
        if not isinstance(widget, (tk.Text, tk.Listbox, ttk.Combobox)) or isinstance(widget, ThemedCombobox):
            return
        widget._web_legacy = True
        if isinstance(widget, ttk.Combobox):
            _combo(widget)
        elif str(widget.cget('relief')) != 'flat':
            _field_shell(widget)
    on_map(root, attach, once=True)
    def visit(parent):
        for child in parent.winfo_children():
            if adapt is not None:
                adapt(child)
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
