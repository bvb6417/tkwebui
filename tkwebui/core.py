"""Lightweight sidebar/card UI for standard tkinter.ttk; no third-party imports.

Call enable_dpi_awareness() before Tk(), then apply_theme(root) before widgets.
Reusable pieces: Card, Sidebar, SegmentedControl, ScrollArea, icon, reveal_window.
"""
from __future__ import annotations

import math
import sys
import tkinter as tk
from functools import lru_cache
from tkinter import font as tkfont, ttk
from .tcl_bridge import additive_styles, install_lazy_theme_changed, on_map, unbind

PALETTE = dict(bg='#FFFFFF', sidebar='#F5F5F7', fg='#16181D', muted='#697180',
               border='#E1E2E8', hover='#F1F1F4', active='#E5E5EB',
               accent='#087DFF', accent_hover='#066BDB', blue='#087DFF',
               selected='#EAF3FF', disabled='#B5BAC4')
THEME = 'switch-lite'

_WIN32_CACHE = None


def _win32_api():
    """Private Win32 DLL handles so argtypes never pollute ctypes.windll."""
    global _WIN32_CACHE
    if _WIN32_CACHE is None and sys.platform == 'win32':
        import ctypes
        from ctypes import wintypes as w
        from types import SimpleNamespace
        user = ctypes.WinDLL('user32', use_last_error=True)
        gdi = ctypes.WinDLL('gdi32', use_last_error=True)
        dwm = ctypes.WinDLL('dwmapi', use_last_error=True)
        user.GetParent.argtypes = [w.HWND]; user.GetParent.restype = w.HWND
        user.GetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int]; user.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        user.SetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int, ctypes.c_ssize_t]; user.SetWindowLongPtrW.restype = ctypes.c_ssize_t
        user.SetWindowRgn.argtypes = [w.HWND, w.HANDLE, w.BOOL]; user.SetWindowRgn.restype = ctypes.c_int
        gdi.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6; gdi.CreateRoundRectRgn.restype = w.HANDLE
        gdi.DeleteObject.argtypes = [w.HANDLE]; gdi.DeleteObject.restype = w.BOOL
        dwm.DwmSetWindowAttribute.argtypes = [w.HWND, w.DWORD, ctypes.c_void_p, w.DWORD]; dwm.DwmSetWindowAttribute.restype = ctypes.c_long
        _WIN32_CACHE = SimpleNamespace(ctypes=ctypes, w=w, user=user, gdi=gdi, dwm=dwm)
    return _WIN32_CACHE


def enable_dpi_awareness():
    if sys.platform == 'win32':
        import ctypes
        try:
            ctypes.WinDLL('user32').SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError):
            try:
                ctypes.WinDLL('shcore').SetProcessDpiAwareness(2)
            except (AttributeError, OSError):
                pass


def reveal_window(root, callback=None):
    """Show ``root`` after layout settles, DWM-cloaked on Windows to avoid startup flash.

    ``root`` should start withdrawn (``root.withdraw()``) with geometry already set.
    If ``callback`` is provided it runs after the real window size is established
    and before the window is uncloaked.
    """
    cloak = None
    if sys.platform == 'win32':
        api = _win32_api()
        root.update_idletasks()
        hwnd = api.user.GetParent(root.winfo_id()) or root.winfo_id()
        if hwnd:
            def cloak(on):
                value = api.ctypes.c_int(1 if on else 0)
                api.dwm.DwmSetWindowAttribute(hwnd, 13, api.ctypes.byref(value), 4)  # DWMWA_CLOAK
            cloak(True)
    try:
        root.deiconify()
        root.update()
        if callback is not None:
            callback()
            root.update()
    finally:
        if cloak is not None:
            cloak(False)


@lru_cache(maxsize=256)
def _rgb(color):
    # Raster samplers call this once per subsample with a handful of colors.
    return tuple(int(color[i:i+2], 16) for i in (1, 3, 5))


@lru_cache(maxsize=64)
def _corner_weights(radius):
    """Precomputed 2x2 sample counts (fill, border, surrounding) for one corner."""
    rows = []
    for y in range(radius):
        row = []
        for x in range(radius):
            nf = nb = ns = 0
            for dx, dy in ((.25, .25), (.75, .25), (.25, .75), (.75, .75)):
                d = math.hypot(x + dx - radius, y + dy - radius)
                if d <= radius - 1:
                    nf += 1
                elif d <= radius:
                    nb += 1
                else:
                    ns += 1
            row.append((nf, nb, ns))
        rows.append(tuple(row))
    return tuple(rows)


def _patch(root, fill, border, surrounding, radius, height=36, width=48):
    # Compact patches minimize Tk element_create pixel-copy work on startup;
    # large containers (Card) pass wider dimensions explicitly.
    width, height = max(width, radius*2+4), max(height, radius*2+4)
    image = tk.PhotoImage(master=root, width=width, height=height)
    image.put(fill, to=(0, 0, width, height))
    for rect in ((radius,0,width-radius,1), (radius,height-1,width-radius,height),
                 (0,radius,1,height-radius), (width-1,radius,width,height-radius)):
        image.put(border, to=rect)
    if radius:
        rf, gf, bf = _rgb(fill)
        rb, gb, bb = _rgb(border)
        rs, gs, bs = _rgb(surrounding)
        corner = []
        for wrow in _corner_weights(radius):
            row = []
            for nf, nb, ns in wrow:
                if nf == 4:
                    row.append(fill)
                elif nb == 4:
                    row.append(border)
                elif ns == 4:
                    row.append(surrounding)
                else:
                    r = (nf * rf + nb * rb + ns * rs + 2) >> 2
                    g = (nf * gf + nb * gb + ns * gs + 2) >> 2
                    b = (nf * bf + nb * bb + ns * bs + 2) >> 2
                    row.append(f'#{r:02x}{g:02x}{b:02x}')
            corner.append(row)
        for right, bottom in ((False, False), (True, False), (False, True), (True, True)):
            rows = list(reversed(corner)) if bottom else corner
            data = ' '.join('{' + ' '.join(reversed(row) if right else row) + '}' for row in rows)
            image.put(data, to=(width - radius if right else 0, height - radius if bottom else 0))
    return image


def _cached_patch(root, fill, border, surrounding, radius, height=36, width=48):
    """Per-root shared rounded-patch cache used across core, extras and forms."""
    root = root._root()
    cache = getattr(root, '_tkwebui_patch_cache', None)
    if cache is None:
        cache = root._tkwebui_patch_cache = {}
    key = (fill, border, surrounding, radius, height, width)
    image = cache.get(key)
    if image is None:
        image = _patch(root, fill, border, surrounding, radius, height, width)
        cache[key] = image
        images = getattr(root, '_tkwebui_images', None)
        if images is not None:
            images.append(image)
    return image


def _pill_image(root, width, height, fg_color, bg_color, *, radius=None, inset=0.0, transparent=False):
    """Fast RGBA PNG rasterizer for horizontal or vertical rounded pills.

    Computes only one rounded endcap with 2x2 supersampling, mirrors the other
    endcap, and replicates the uniform middle span in bytes.
    """
    from .render import _png
    fg = _rgb(fg_color)
    bg = _rgb(bg_color)
    horizontal = width >= height
    long_dim = width if horizontal else height
    short_dim = height if horizontal else width
    r = (short_dim / 2.0) if radius is None else float(radius)
    end_center = max(r, inset + r)
    cap = min(long_dim // 2, int(math.ceil(end_center)) + 1)
    mid_count = long_dim - 2 * cap

    lut = []
    for k in range(5):
        if k == 4:
            px_rgb = fg
        elif k == 0:
            px_rgb = bg
        else:
            px_rgb = (round((k * fg[0] + (4 - k) * bg[0]) / 4),
                      round((k * fg[1] + (4 - k) * bg[1]) / 4),
                      round((k * fg[2] + (4 - k) * bg[2]) / 4))
        lut.append(bytes(px_rgb) + (b'\x00' if transparent and px_rgb == bg else b'\xff'))

    half_short = short_dim / 2.0
    offsets = ((.25, .25), (.75, .25), (.25, .75), (.75, .75))

    def cell(u, v):
        hits = 0
        for du, dv in offsets:
            cu = end_center if (u + du) < end_center else (u + du)
            if math.hypot(u + du - cu, v + dv - half_short) <= r:
                hits += 1
        return lut[hits]

    if horizontal:
        rows = []
        for y in range(height):
            left_px = [cell(x, y) for x in range(cap)]
            mid_px = cell(cap, y) if mid_count > 0 else b''
            rows.append(b''.join(left_px) + mid_px * mid_count + b''.join(reversed(left_px)))
        rgba = b''.join(rows)
    else:
        top_rows = [b''.join(cell(y, x) for x in range(width)) for y in range(cap)]
        mid_row = b''.join(cell(cap, x) for x in range(width)) if mid_count > 0 else b''
        rgba = b''.join(top_rows) + mid_row * mid_count + b''.join(reversed(top_rows))
    return tk.PhotoImage(master=root, data=_png(width, height, rgba), format='png')


def _raster(root, width, height, sample, transparent=None, outside=None):
    from .render import _png
    # One RGBA PNG instead of a hex-string put plus a transparency_set call per
    # background pixel; uniform 2x2 samples (most pixels) skip the averaging.
    # ``outside(x, y)`` optionally marks further pixels as fully transparent.
    transparent = tuple(transparent) if transparent is not None else None
    rgba = bytearray()
    for y in range(height):
        for x in range(width):
            a, b, c, d = [sample(x+dx, y+dy) for dx, dy in ((.25, .25), (.75, .25), (.25, .75), (.75, .75))]
            pixel = tuple(a) if a == b == c == d else tuple(round((a[i]+b[i]+c[i]+d[i])/4) for i in range(3))
            rgba.extend(pixel)
            rgba.append(0 if pixel == transparent or (outside and outside(x, y)) else 255)
    return tk.PhotoImage(master=root, data=_png(width, height, rgba), format='png')


@lru_cache(maxsize=16)
def _toggle_weights(w, h, on):
    """Precomputed (knob, fill, bg) 2x2 sample counts for rounded Switch.toggle."""
    knob_cx = 24.0 if on else 10.0
    sx, sy = 34.0 / w, 20.0 / h
    offsets = ((.25, .25), (.75, .25), (.25, .75), (.75, .75))
    out = []
    for y in range(h):
        for x in range(w):
            nk = nf = nb = 0
            for dx, dy in offsets:
                ux, uy = (x + dx) * sx, (y + dy) * sy
                cx = 10.0 if ux < 10.0 else (24.0 if ux > 24.0 else ux)
                if math.hypot(ux - cx, uy - 10.0) > 9.0:
                    nb += 1
                elif math.hypot(ux - knob_cx, uy - 10.0) < 7.0:
                    nk += 1
                else:
                    nf += 1
            out.append((nk, nf, nb))
    return tuple(out)


def _toggle_image(root, w, h, on, fill_color, bg_color, knob_color='#FFFFFF'):
    from .render import _png
    rf, gf, bf = _rgb(fill_color)
    rb, gb, bb = _rgb(bg_color)
    rk, gk, bk = _rgb(knob_color)
    pf = bytes((rf, gf, bf, 255))
    pb = bytes((rb, gb, bb, 255))
    pk = bytes((rk, gk, bk, 255))
    rgba = bytearray()
    for nk, nf, nb in _toggle_weights(w, h, on):
        if nb == 4:
            rgba.extend(pb)
        elif nk == 4:
            rgba.extend(pk)
        elif nf == 4:
            rgba.extend(pf)
        else:
            rgba.extend((round((nk * rk + nf * rf + nb * rb) / 4),
                         round((nk * gk + nf * gf + nb * gb) / 4),
                         round((nk * bk + nf * bf + nb * bb) / 4), 255))
    return tk.PhotoImage(master=root, data=_png(w, h, rgba), format='png')


_ICON_HITS = {}  # (name, size) -> per-pixel count of 2x2 samples on a stroke


def _icon_hits(shapes, size):
    """2x2 supersampled stroke hits of a 20-unit line icon at ``size`` pixels.

    Same per-sample test as before, but each stroke only tests the samples
    within its reach; samples elsewhere cannot hit it.
    """
    segments, circles, dots = shapes
    hit = bytearray(size*size*4)
    offsets = ((.25, .25), (.75, .25), (.25, .75), (.75, .75))
    def visit(left, top, right, bottom, inside):
        for y in range(max(0, int(top*size/20)-1), min(size, int(bottom*size/20)+2)):
            for x in range(max(0, int(left*size/20)-1), min(size, int(right*size/20)+2)):
                base = (y*size+x)*4
                for i, (dx, dy) in enumerate(offsets):
                    if not hit[base+i] and inside((x+dx)*20/size, (y+dy)*20/size):
                        hit[base+i] = 1
    for (ax, ay), (bx, by) in segments:
        vx, vy = bx-ax, by-ay; length = vx*vx+vy*vy or 1
        def segment(x, y, ax=ax, ay=ay, vx=vx, vy=vy, length=length):
            t = max(0, min(1, ((x-ax)*vx+(y-ay)*vy)/length))
            return math.hypot(x-ax-t*vx, y-ay-t*vy) < .8
        visit(min(ax, bx)-.8, min(ay, by)-.8, max(ax, bx)+.8, max(ay, by)+.8, segment)
    for cx, cy, r in circles:
        visit(cx-r-.8, cy-r-.8, cx+r+.8, cy+r+.8, lambda x, y, cx=cx, cy=cy, r=r: abs(math.hypot(x-cx, y-cy)-r) < .8)
    for cx, cy in dots:
        visit(cx-1.25, cy-1.25, cx+1.25, cy+1.25, lambda x, y, cx=cx, cy=cy: math.hypot(x-cx, y-cy) < 1.25)
    return bytes(sum(hit[i:i+4]) for i in range(0, len(hit), 4))


def icon(root, name, size=20, color=None, background=None):
    root = root._root()
    color, background = color or PALETTE['muted'], background or PALETTE['bg']
    key = (name, size, color, background)
    cache = getattr(root, '_switch_icon_cache', None)
    if cache is None:
        cache = root._switch_icon_cache = {}
    if key in cache:
        return cache[key]
    paths = {
        'plus': [[(10,3),(10,17)],[(3,10),(17,10)]],
        'search': [[(13,13),(18,18)]],
        'edit': [[(4,12),(13,3),(17,7),(8,16),(3,17),(4,12)],[(11,5),(15,9)]],
        'play': [[(6,3),(16,10),(6,17),(6,3)]],
        'check': [[(4,10),(8,14),(16,5)]],
        'library': [[(3,4),(8,4),(10,6),(12,4),(17,4),(17,16),(12,16),(10,18),(8,16),(3,16),(3,4)],[(10,6),(10,18)]],
        'sources': [[(5,6),(5,14),(15,14)],[(5,6),(15,6)]],
        'settings': [[(3,5),(17,5)],[(3,10),(17,10)],[(3,15),(17,15)]],
        'controls': [[(3,4),(17,4),(17,16),(3,16),(3,4)],[(3,8),(17,8)],[(8,8),(8,16)]],
        'folder': [[(2,5),(8,5),(10,7),(18,7),(16,16),(2,16),(2,5)]],
        'download': [[(10,2),(10,12)],[(6,8),(10,12),(14,8)],[(3,13),(3,17),(17,17),(17,13)]],
        'back': [[(12,4),(6,10),(12,16)]],
        'speed': [[(3,15),(3,10)],[(7,15),(7,7)],[(11,15),(11,4)],[(15,15),(15,9)]],
        'minimize': [[(4,10),(16,10)]],
        'maximize': [[(4,4),(16,4),(16,16),(4,16),(4,4)]],
        'restore': [[(7,6),(7,3),(17,3),(17,13),(14,13)],[(3,7),(13,7),(13,17),(3,17),(3,7)]],
        'close': [[(5,5),(15,15)],[(15,5),(5,15)]],
        'pin': [[(7,3),(13,3),(12,8),(15,12),(5,12),(8,8),(7,3)],[(10,12),(10,18)]],
        'chevrondown': [[(5,7),(10,12),(15,7)]],
        'chevronup': [[(5,12),(10,7),(15,12)]],
        'chevronright': [[(7,4),(13,10),(7,16)]],
        'collapse': [[(11,5),(6,10),(11,15)],[(16,5),(11,10),(16,15)]],
        'expand': [[(4,5),(9,10),(4,15)],[(9,5),(14,10),(9,15)]],
    }
    circles = {'search':[(8,8,5)],'sources':[(5,6,2),(15,6,2),(15,14,2)],
               'settings':[(7,5,2),(13,10,2),(8,15,2)],'info':[(10,10,8)]}
    dots = {'more':[(4,10),(10,10),(16,10)],'info':[(10,6)]}
    if name == 'info':
        paths['info'] = [[(10,9),(10,14)]]
    from .render import _png
    foreground, bg = map(_rgb, (color, background))
    hits = _ICON_HITS.get((name, size))
    if hits is None:
        shapes = ([(a, b) for path in paths.get(name, []) for a, b in zip(path, path[1:])],
                  circles.get(name, []), dots.get(name, []))
        hits = _ICON_HITS[(name, size)] = _icon_hits(shapes, size)
    table = []
    for k in range(5):
        pixel = foreground if k == 4 else bg if k == 0 else tuple(round((k*f+(4-k)*b)/4) for f, b in zip(foreground, bg))
        table.append(bytes(pixel) + (b'\0' if pixel == bg else b'\xff'))
    cache[key] = tk.PhotoImage(master=root, data=_png(size, size, b''.join(table[k] for k in hits)), format='png')
    return cache[key]


def apply_theme(root, *, font_family='Microsoft YaHei UI', font_size=10, accent=None, accent_hover=None,
                auto_hide_scrollbars=True):
    root = root._root()
    if getattr(root, '_tkwebui_ready', False):
        current = ttk.Style(root)
        if current.theme_use() != THEME:
            current.theme_use(THEME)
        if auto_hide_scrollbars:
            from .scrolling import install_auto_hide_scrollbars
            install_auto_hide_scrollbars(root)
        return PALETTE.copy()
    if accent is not None:
        PALETTE['accent'] = accent
    if accent_hover is not None:
        PALETTE['accent_hover'] = accent_hover
    scale = root.winfo_fpixels('1i') / 96
    root._tkwebui_scale = scale
    px = lambda n: max(1, round(n * scale))
    root.tk.call('tk', 'scaling', root.winfo_fpixels('1i') / 72)
    install_lazy_theme_changed(root.tk)
    # Resolving one font is instant; tkfont.families() enumerates every
    # installed font (up to ~1 s on a cold Windows start).
    if tkfont.Font(root=root, family=font_family).actual('family') != font_family:
        font_family = tkfont.nametofont('TkDefaultFont').actual('family')
    for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont', 'TkCaptionFont', 'TkTooltipFont'):
        tkfont.nametofont(name, root=root).configure(family=font_family, size=font_size)
    normal = (font_family, font_size)
    bold = (font_family, font_size, 'bold')
    small = (font_family, max(9, font_size - 1))
    c = PALETTE
    style = ttk.Style(root)
    if THEME not in style.theme_names():
        style.theme_create(THEME, parent='clam')
    style.theme_use(THEME)
    style.configure('.', background=c['bg'], foreground=c['fg'], font=normal, bordercolor=c['border'],
                    lightcolor=c['bg'], darkcolor=c['bg'], troughcolor=c['hover'])
    style.map('.', foreground=[('disabled', c['disabled'])])
    root.configure(background=c['bg'])
    for widget in ('Label', 'Button', 'Checkbutton', 'Radiobutton', 'Menubutton', 'Message', 'Labelframe',
                   'Scale', 'Text', 'Entry', 'Spinbox', 'Listbox'):
        root.option_add(f'*{widget}.Font', 'TkDefaultFont')
    for widget in ('Text', 'Listbox', 'Canvas', 'Menu'):
        root.option_add(f'*{widget}.background', c['bg'])
    for widget in ('Text', 'Listbox', 'Menu'):
        root.option_add(f'*{widget}.foreground', c['fg'])
        root.option_add(f'*{widget}.selectBackground', c['selected'])
        root.option_add(f'*{widget}.selectForeground', c['fg'])
    root._tkwebui_images = []
    root._tkwebui_patch_cache = {}
    root._tkwebui_custom_cards = {}

    def face(fill, border, background, radius=4, height=36, width=48):
        return _cached_patch(root, fill, border, background, px(radius), height, width)

    def element(name, normal_image, states=(), radius=4, content_padding=0):
        style.element_create(name, 'image', normal_image, *states, border=px(radius) + 1,
                             width=px(radius) * 2 + 2, height=px(radius) * 2 + 2,
                             sticky='nsew', padding=content_padding)

    for name, fill in [('TFrame', c['bg']), ('Sidebar.TFrame', c['sidebar']),
                       ('Segment.TFrame', c['hover']), ('Selected.TFrame', c['selected'])]:
        style.configure(name, background=fill)
    for prefix, bg in [('', c['bg']), ('Sidebar.', c['sidebar']), ('Selected.', c['selected'])]:
        for suffix, fg, font in [('TLabel', c['fg'], normal), ('Muted.TLabel', c['muted'], small), ('Strong.TLabel', c['fg'], bold)]:
            style.configure(prefix + suffix, background=bg, foreground=fg, font=font)
    style.configure('Blue.TLabel', foreground=c['blue'], background=c['selected'])
    card_pad = px(5) + 1
    for name, fill, border in [('Card.TFrame', c['bg'], c['border']),
                               ('Selected.Card.TFrame', c['selected'], c['blue']),
                               ('Segment.Card.TFrame', c['hover'], c['hover'])]:
        elem = name + '.surface'
        # Broad 256x160 centers minimize tile blits during resize; padding lives
        # on the style rather than the image element so Card(padding=...) sets
        # the exact inset without double-padding.
        element(elem, face(fill, border, c['bg'], 5, 128, 192), radius=5, content_padding=0)
        style.layout(name, [(elem, {'sticky': 'nsew'})])
        style.configure(name, background=fill, padding=card_pad)
    element('Selected.Logo.surface', face(c['bg'], c['border'], c['selected'], 5, 48, 48), radius=5)
    style.layout('Selected.Logo.TFrame', [('Selected.Logo.surface', {'sticky': 'nsew'})])
    definitions = [
        ('TButton', c['bg'], c['border'], c['hover'], c['fg'], c['bg']),
        ('Primary.TButton', c['accent'], c['accent'], c['accent_hover'], '#FFFFFF', c['bg']),
        ('Quiet.TButton', c['bg'], c['bg'], c['hover'], c['muted'], c['bg']),
        ('Close.TButton', c['bg'], c['bg'], '#FFE8E8', c['muted'], c['bg']),
        ('CardIcon.TButton', c['selected'], c['selected'], '#DCEBFE', c['muted'], c['selected']),
        ('Nav.TButton', c['sidebar'], c['sidebar'], c['active'], c['fg'], c['sidebar']),
        ('Selected.Nav.TButton', c['active'], c['active'], c['active'], c['fg'], c['sidebar']),
        ('Segment.TButton', c['hover'], c['hover'], c['active'], c['muted'], c['hover']),
        ('Selected.Segment.TButton', c['bg'], c['bg'], c['bg'], c['blue'], c['hover']),
    ]
    for name, fill, border, hover, fg, surround in definitions:
        elem = name + '.surface'
        element(elem, face(fill, border, surround), [
            ('disabled', face(surround if name == 'Quiet.TButton' else c['hover'],
                              surround if name == 'Quiet.TButton' else c['border'], surround)),
            ('pressed', face(hover, hover, surround)),
            ('active', face(hover, hover, surround))])
        style.layout(name, [(elem, {'sticky': 'nsew', 'children': [
            ('Button.padding', {'sticky': 'nsew', 'children': [('Button.label', {'sticky': 'nsew'})]})]})])
        style.configure(name, foreground=fg, padding=(px(12), px(6)), font=normal, anchor='center', focusthickness=0)
        style.map(name, foreground=[('disabled', c['disabled'])])
    for name in ('Nav.TButton', 'Selected.Nav.TButton'):
        style.configure(name, anchor='w', padding=(px(10), px(8)))
    for name in ('Quiet.TButton', 'CardIcon.TButton', 'Close.TButton'):
        style.configure(name, padding=px(5))
    style.configure('Dropdown.TButton', anchor='w')
    style.element_create('Switch.Dropdown.arrow', 'image', icon(root, 'chevrondown', px(13)),
                         ('disabled', icon(root, 'chevrondown', px(13), color=c['disabled'])),
                         width=px(13) + px(8), sticky='e')
    style.layout('Dropdown.TButton', [('TButton.surface', {'sticky': 'nsew', 'children': [
        ('Button.padding', {'sticky': 'nsew', 'children': [
            ('Switch.Dropdown.arrow', {'side': 'right', 'sticky': ''}),
            ('Button.label', {'side': 'left', 'sticky': 'nsew', 'expand': True})]})]})])
    style.configure('Popup.Quiet.TButton', anchor='w', padding=(px(12), px(8)))
    for selected in (False, True):
        source = 'Selected.Nav.TButton' if selected else 'Nav.TButton'
        name = 'Selected.Icon.Nav.TButton' if selected else 'Icon.Nav.TButton'
        style.layout(name, style.layout(source))
        style.configure(name, anchor='center', padding=(px(4), px(8)))
    entry_face = 'Switch.Entry.field'
    element(entry_face, face(c['bg'], c['border'], c['bg'], 3), [
        ('disabled', face(c['sidebar'], c['border'], c['bg'], 3)),
        ('invalid', face(c['bg'], '#DD5555', c['bg'], 3)),
        ('focus', face(c['bg'], c['blue'], c['bg'], 3))], radius=3)
    style.layout('TEntry', [(entry_face, {'sticky': 'nsew', 'children': [
        ('Entry.padding', {'sticky': 'nsew', 'children': [('Entry.textarea', {'sticky': 'nsew'})]})]})])
    style.configure('TEntry', padding=(px(9), px(6)), fieldbackground=c['bg'], insertcolor=c['fg'])
    style.map('TEntry', fieldbackground=[('readonly', c['sidebar']), ('disabled', c['sidebar'])])
    for name in ('TCombobox', 'TSpinbox'):
        style.configure(name, padding=px(6), fieldbackground=c['bg'], background=c['bg'],
                        arrowcolor=c['muted'], arrowsize=px(12), borderwidth=1)
        style.map(name, fieldbackground=[('readonly', c['bg'])], bordercolor=[('focus', c['blue'])])
    style.element_create('Web.Combo.downarrow', 'image', icon(root, 'chevrondown', px(12)),
                         width=px(26), sticky='')
    style.layout('TCombobox', [(entry_face, {'sticky':'nsew', 'children':[
        ('Web.Combo.downarrow', {'side':'right', 'sticky':'ns'}),
        ('Combobox.padding', {'sticky':'nsew', 'children':[('Combobox.textarea', {'sticky':'nsew'})]})]})])
    for direction, symbol in [('up', 'chevronup'), ('down', 'chevrondown')]:
        style.element_create('Switch.Spinbox.' + direction + 'arrow', 'image', icon(root, symbol, px(9)),
                             ('disabled', icon(root, symbol, px(9), color=c['disabled'])),
                             width=px(22), height=px(14), sticky='')
    style.layout('TSpinbox', [(entry_face, {'sticky': 'nsew', 'children': [
        ('null', {'side': 'right', 'sticky': 'ns', 'children': [
            ('Switch.Spinbox.uparrow', {'side': 'top', 'sticky': 'e'}),
            ('Switch.Spinbox.downarrow', {'side': 'bottom', 'sticky': 'e'})]}),
        ('Spinbox.padding', {'sticky': 'nsew', 'children': [('Spinbox.textarea', {'sticky': 'nsew'})]})]})])
    for widget in ('Checkbutton', 'Radiobutton'):
        if 'vista' in style.theme_names():
            indicator = 'Switch.' + widget + '.indicator'
            style.element_create(indicator, 'from', 'vista', widget + '.indicator')
            style.layout('T' + widget, [(widget + '.padding', {'sticky': 'nsew', 'children': [
                (indicator, {'side': 'left'}), (widget + '.label', {'side': 'left', 'sticky': 'nsew'})]})])
        style.configure('T' + widget, background=c['bg'], padding=(0, px(3)), focusthickness=0)
        style.map('T' + widget, background=[('active', c['bg'])])
    w_sw, h_sw = px(34), px(20)
    switch_images = [
        _toggle_image(root, w_sw, h_sw, on, c['disabled'] if disabled else (c['accent'] if on else '#9B9DA7'), c['bg'])
        for on, disabled in [(False, False), (True, False), (False, True), (True, True)]
    ]
    root._tkwebui_images.extend(switch_images)
    style.element_create('Switch.toggle', 'image', switch_images[0], ('disabled selected', switch_images[3]),
                         ('disabled', switch_images[2]), ('selected', switch_images[1]))
    style.layout('Switch.TCheckbutton', [('Checkbutton.padding', {'sticky': 'nsew', 'children': [
        ('Switch.toggle', {'side': 'left'}), ('Checkbutton.label', {'side': 'left', 'sticky': 'w'})]})])
    style.configure('Switch.TCheckbutton', padding=(0, px(2)), background=c['bg'], focusthickness=0)
    style.configure('Treeview', background=c['bg'], fieldbackground=c['bg'], borderwidth=0,
                    rowheight=tkfont.nametofont('TkDefaultFont').metrics('linespace') + px(14))
    style.map('Treeview', background=[('selected', c['selected'])], foreground=[('selected', c['fg'])])
    style.configure('Treeview.Heading', background=c['sidebar'], font=normal, relief='flat', padding=(px(10), px(10)))
    style.map('Treeview.Heading', background=[('active', c['hover'])])
    for orient in ('Horizontal', 'Vertical'):
        direction = 'ew' if orient == 'Horizontal' else 'ns'
        thickness = px(6)
        width, height = (96, thickness) if orient == 'Horizontal' else (thickness, 96)
        thumb_images = [_pill_image(root, width, height, color, c['bg'], transparent=True)
                        for color in ('#C6C8D0', '#A8ADB8', '#888F9F')]
        root._tkwebui_images.extend(thumb_images)
        track = 'Switch.' + orient + '.Scrollbar.trough'
        thumb = 'Switch.' + orient + '.Scrollbar.thumb'
        style.element_create(track, 'from', 'default', orient + '.Scrollbar.trough')
        style.element_create(thumb, 'image', thumb_images[0], ('pressed', thumb_images[2]), ('active', thumb_images[1]),
                             border=max(1, thickness // 2), width=thickness if orient == 'Vertical' else thickness * 2,
                             height=thickness if orient == 'Horizontal' else thickness * 2, sticky='nsew')
        style.configure(orient + '.TScrollbar', background=c['bg'], troughcolor=c['bg'],
                        borderwidth=0, relief='flat', gripcount=0, width=thickness, arrowsize=thickness)
        style.layout(orient + '.TScrollbar', [(track, {'sticky': 'nsew', 'children': [
            (thumb, {'expand': True, 'sticky': direction})]})])
    style.configure('TSeparator', background=c['border'])
    for orientation, width, height in [('Horizontal', 256, 1), ('Vertical', 1, 256)]:
        image = tk.PhotoImage(master=root, width=width, height=height)
        image.put(c['border'], to=(0, 0, width, height))
        root._tkwebui_images.append(image)
        element_name = 'Switch.' + orientation + '.hairline'
        style.element_create(element_name, 'image', image, width=1, height=1, sticky='nsew')
        style.layout(orientation + '.TSeparator', [(element_name, {'sticky': 'nsew'})])
    style.configure('TPanedwindow', background=c['border'])
    from .widgets import configure_widget_styles, install_input_focus
    configure_widget_styles(root, style)
    from .extras import configure_extra_styles
    configure_extra_styles(root, style)
    from .forms import configure_form_styles
    configure_form_styles(root, style)
    from .legacy import install_legacy
    install_legacy(root)
    install_input_focus(root)
    if auto_hide_scrollbars:
        from .scrolling import install_auto_hide_scrollbars
        install_auto_hide_scrollbars(root)
    root._tkwebui_ready = True
    return c.copy()


def _custom_card_style(root, fill, border):
    root = root._root()
    cards = getattr(root, '_tkwebui_custom_cards', None)
    if cards is None:
        cards = root._tkwebui_custom_cards = {}
    key = (fill, border)
    if key in cards:
        return cards[key]
    scale = getattr(root, '_tkwebui_scale', None) or (root.winfo_fpixels('1i') / 96)
    radius = max(1, round(5 * scale))
    name = f'TkWebUI.Card{len(cards)}.TFrame'
    elem = name + '.surface'
    style = ttk.Style(root)
    image = _cached_patch(root, fill, border, PALETTE['bg'], radius, 128, 192)
    with additive_styles(root):
        style.element_create(elem, 'image', image, border=radius + 1,
                             width=radius * 2 + 2, height=radius * 2 + 2,
                             sticky='nsew', padding=0)
        style.layout(name, [(elem, {'sticky': 'nsew'})])
        style.configure(name, background=fill, padding=radius + 1)
    cards[key] = name
    return name


class Card(ttk.Frame):
    """Native C-drawn rounded card frame (no extra child Canvas HWND)."""
    def __init__(self, master, *, selected=False, padding=18, border_color=None, **kwargs):
        self._selected = selected
        self._border_color = border_color
        root = master._root()
        scale = getattr(root, '_tkwebui_scale', None) or (master.winfo_fpixels('1i') / 96)
        minimum = round(scale * 5) + 1
        padding = (tuple(max(minimum, value) for value in padding)
                   if isinstance(padding, (tuple, list)) else max(minimum, padding))
        style_name = self._resolve_style(root, selected, border_color)
        kwargs.setdefault('style', style_name)
        super().__init__(master, padding=padding, **kwargs)

    @staticmethod
    def _resolve_style(root, selected, border_color):
        if border_color is None:
            return 'Selected.Card.TFrame' if selected else 'Card.TFrame'
        fill = PALETTE['selected'] if selected else PALETTE['bg']
        return _custom_card_style(root, fill, border_color)

    def _sync_label(self, label):
        old = getattr(label, '_tkwebui_inherited_fill', None)
        current = str(label.cget('background'))
        if current and current != old:
            return
        fill = PALETTE['selected'] if self._selected else ''
        if current != fill:
            label.configure(background=fill)
        label._tkwebui_inherited_fill = fill

    def configure(self, cnf=None, **kwargs):
        if isinstance(cnf, dict):
            kwargs = {**cnf, **kwargs}
            cnf = None
        if kwargs.get('style') in ('Card.TFrame', 'Selected.Card.TFrame'):
            self._selected = kwargs['style'].startswith('Selected.')
            if self._border_color is not None:
                kwargs['style'] = self._resolve_style(self._root(), self._selected, self._border_color)
        result = super().configure(cnf, **kwargs)
        if 'style' in kwargs:
            for child in self.winfo_children():
                if isinstance(child, ttk.Label):
                    self._sync_label(child)
        return result
    config = configure


class SegmentedControl(ttk.Frame):
    def __init__(self, master, items, variable, command=None, **kwargs):
        super().__init__(master, style='Segment.Card.TFrame', padding=4, **kwargs)
        self.variable, self.command = variable, command
        self.buttons = {}
        for value, label in items:
            button = ttk.Button(self, text=label, style='Segment.TButton', command=lambda v=value: self.select(v))
            button.pack(side='left', padx=2)
            self.buttons[value] = button
        self._trace = variable.trace_add('write', self.sync)
        self.bind('<Destroy>', self.cleanup, add='+')
        self.sync()
    def sync(self, *_):
        current = self.variable.get()
        for value, button in self.buttons.items():
            target = 'Selected.Segment.TButton' if value == current else 'Segment.TButton'
            if str(button.cget('style')) != target:
                button.configure(style=target)
    def select(self, value):
        self.variable.set(value)
        if self.command:
            self.command(value)
    def cleanup(self, event):
        if event.widget is self:
            self.variable.trace_remove('write', self._trace)


class Sidebar(ttk.Frame):
    def __init__(self, master, items, command, *, width=230):
        super().__init__(master, style='Sidebar.TFrame', width=width)
        self.pack_propagate(False)
        self.buttons = {}
        self.labels = {}
        self.collapsed = False
        self.selected_key = None
        self.command = command
        for key, label, symbol in items:
            button = ttk.Button(self, text='  ' + label, image=icon(self, symbol, background=PALETTE['sidebar']),
                                compound='left', style='Nav.TButton', command=lambda k=key: self.select(k))
            button.pack(fill='x', padx=12, pady=3)
            self.buttons[key] = (button, symbol)
            self.labels[key] = label
            Tooltip(button, label)
            button.bind('<Enter>', lambda event, k=key: self.hover(k, True), add='+')
            button.bind('<Leave>', lambda event, k=key: self.hover(k, False), add='+')
    def select(self, key, notify=True):
        self.selected_key = key
        for name, (button, symbol) in self.buttons.items():
            selected = name == key
            if getattr(button, '_nav_visual', None) == (selected, self.collapsed):
                continue
            button._nav_visual = (selected, self.collapsed)
            style = ('Selected.' if selected else '') + ('Icon.Nav.TButton' if self.collapsed else 'Nav.TButton')
            button.configure(style=style, text='' if self.collapsed else '  ' + self.labels[name],
                             image=icon(self, symbol, background=PALETTE['active'] if selected else PALETTE['sidebar']))
        if notify:
            self.command(key)
    def set_collapsed(self, collapsed):
        self.collapsed = bool(collapsed)
        self.select(self.selected_key, notify=False)
    def hover(self, key, active):
        button, symbol = self.buttons[key]
        background = PALETTE['active'] if active or key == self.selected_key else PALETTE['sidebar']
        button.configure(image=icon(self, symbol, background=background))


def _install_scroll_dispatch(root):
    """Single <Map> hook attaches ScrollArea wheel tags without O(N) walks."""
    root = root._root()
    if getattr(root, '_tkwebui_scroll_dispatch', False):
        return
    root._tkwebui_scroll_dispatch = True

    def attach(widget):
        if not isinstance(widget, tk.Misc):
            return
        areas = []
        node = widget.master
        while node is not None:
            area = getattr(node, '_tkwebui_scroll_area', None)
            if area is not None:
                areas.append(area)
            node = node.master
        for area in reversed(areas):
            tags = widget.bindtags()
            if area._wheel_tag not in tags:
                widget.bindtags((tags[0], area._wheel_tag, *tags[1:]))

    on_map(root, attach)


class ScrollArea(ttk.Frame):
    """A scrollable native widget container. Coalesces geometry work at idle."""
    def __init__(self, master, *, reserve_scrollbar=True, **kwargs):
        super().__init__(master, **kwargs)
        self.gutter = None
        if reserve_scrollbar:
            self.gutter = ttk.Frame(self, width=max(10, round(self.winfo_fpixels('1i') * 12 / 96)))
            self.gutter.pack(side='right', fill='y')
            self.gutter.pack_propagate(False)
        self.canvas = tk.Canvas(self, background=PALETTE['bg'], highlightthickness=0, borderwidth=0)
        self.bar = ttk.Scrollbar(self.gutter or self, command=self.canvas.yview)
        self.bar._tkwebui_auto_hide = False
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        self.body = ttk.Frame(self.canvas)
        self.window = self.canvas.create_window((0, 0), window=self.body, anchor='nw')
        self.canvas._tkwebui_scroll_area = self
        self._job = None
        self._width = 0
        self._last_region = None
        self._preparing = False
        self.bind('<Map>', self._shown, add='+')
        self.bind('<Unmap>', self._hidden, add='+')
        self.canvas.bind('<Configure>', self.resize)
        self.body.bind('<Configure>', self.schedule)
        self.bind('<Destroy>', self.cleanup, add='+')
        # A per-container bindtag prevents wheel handlers leaking to other pages.
        self._wheel_tag = 'ScrollArea' + str(id(self))
        self.bind_class(self._wheel_tag, '<MouseWheel>', self.wheel)
        self.bind_class(self._wheel_tag, '<Destroy>', self.schedule)
        self.bind_class(self._wheel_tag, '<Unmap>', self.schedule)
        _install_scroll_dispatch(self)
        self._attach_wheel_tag(self.canvas)
        self._attach_wheel_tag(self.body)

    def _attach_wheel_tag(self, widget):
        tags = widget.bindtags()
        if self._wheel_tag not in tags:
            widget.bindtags((tags[0], self._wheel_tag, *tags[1:]))

    def _hidden(self, event):
        if event.widget is self and not self._preparing:
            self.canvas.itemconfigure(self.window, state='hidden')

    def _shown(self, event):
        if event.widget is self:
            if str(self.canvas.itemcget(self.window, 'state')) == 'hidden':
                self.canvas.itemconfigure(self.window, state='normal')
            self.schedule()

    def resize(self, event):
        width = self.canvas.winfo_width()
        if width > 1 and self._width != width:
            self._width = width
            self.canvas.itemconfigure(self.window, width=width)
        self.schedule()

    def prepare(self, width, height):
        """Settle the layout at its final size before the area is first shown."""
        self._preparing = True
        try:
            self.canvas.itemconfigure(self.window, state='normal')
            self.place(x=width + 8, y=0, width=width, height=height, relwidth=0, relheight=0)
            # Gather layout and binding information inside Tcl, in one bridge
            # call per pass. Deliver the same synthetic events through Tk.
            query = "::tkwebui::bound_geometry"
            if not self.tk.call("info", "commands", query):
                self.tk.eval("""
                    namespace eval ::tkwebui {}
                    proc ::tkwebui::bound_geometry {node} {
                        set result {}
                        if {[bind $node <Configure>] ne ""} {
                            lappend result $node [winfo width $node] [winfo height $node]
                        }
                        foreach child [winfo children $node] {
                            if {[winfo toplevel $child] ne $child} {
                                lappend result {*}[::tkwebui::bound_geometry $child]
                            }
                        }
                        return $result
                    }
                """)
            sizes = {}
            for _ in range(8):
                self.update_idletasks()
                values = iter(self.tk.splitlist(self.tk.call(query, self._w)))
                changed = [(str(path), w, h) for path, w, h in zip(values, values, values)
                           if sizes.get(str(path)) != (w, h)]
                if not changed:
                    break
                for path, w, h in changed:
                    if self.tk.getboolean(self.tk.call('winfo', 'exists', path)):
                        sizes[path] = (w, h)
                        self.tk.call('event', 'generate', path, '<Configure>',
                                     '-x', self.tk.call('winfo', 'x', path),
                                     '-y', self.tk.call('winfo', 'y', path),
                                     '-width', w, '-height', h)
            self.refresh()
        finally:
            self._preparing = False

    def schedule(self, *_):
        if self._job is None:
            self._job = self.after_idle(self.refresh)

    def refresh(self):
        self._job = None
        if not self.winfo_exists():
            return
        if str(self.canvas.itemcget(self.window, 'state')) == 'hidden':
            return
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_h <= 1 or (not self.winfo_ismapped() and not self._preparing):
            if self.bar.winfo_manager():
                self.bar.pack_forget()
            return
        empty = not any(child.winfo_manager() for child in self.body.winfo_children())
        if empty and self.body.winfo_reqheight() > max(1, self.body.winfo_pixels(self.body.cget('height'))):
            self.body.configure(height=max(1, self.body.winfo_pixels(self.body.cget('height'))))
            self.schedule()
        bounds = self.canvas.bbox('all') or (0, 0, 0, 0)
        content_w = max(0, bounds[2] - bounds[0])
        content_h = max(0, bounds[3] - bounds[1])
        region = (0, 0, max(content_w, canvas_w), max(content_h, canvas_h))
        if region != self._last_region:
            self._last_region = region
            self.canvas.configure(scrollregion=region)
        if content_h <= canvas_h + 1 or self.canvas.canvasy(0) < 0:
            self.canvas.yview_moveto(0)
        need = content_h > canvas_h + 1
        if need and not self.bar.winfo_manager():
            self.bar.pack(side='right', fill='y')
        elif not need and self.bar.winfo_manager():
            self.bar.pack_forget()

    def install_wheel(self, widget):
        self._attach_wheel_tag(widget)
        for child in widget.winfo_children():
            self.install_wheel(child)

    def wheel(self, event):
        if not event.delta:
            return
        direction = -1 if event.delta > 0 else 1
        if isinstance(event.widget, (tk.Text, tk.Listbox, ttk.Treeview)):
            first, last = event.widget.yview()
            if (direction < 0 and first > 1e-5) or (direction > 0 and last < 1 - 1e-5):
                return None
        bounds = self.canvas.bbox('all')
        content_h = max(0, bounds[3] - bounds[1]) if bounds else self.body.winfo_reqheight()
        if content_h > self.canvas.winfo_height() + 1:
            self.canvas.yview_scroll(-int(event.delta / 120), 'units')
            return 'break'

    def cleanup(self, event):
        if event.widget is self:
            if self._job is not None:
                try:
                    self.after_cancel(self._job)
                except tk.TclError:
                    pass
                self._job = None
            self.unbind_class(self._wheel_tag, '<MouseWheel>')
            self.unbind_class(self._wheel_tag, '<Destroy>')
            self.unbind_class(self._wheel_tag, '<Unmap>')


def _install_tooltip_host_hooks(host):
    if getattr(host, '_tkwebui_tooltip_hooks', False):
        return
    host._tkwebui_tooltip_hooks = True
    def hide_active(event=None):
        tip = getattr(host, '_tkwebui_active_tooltip', None)
        if tip is not None:
            tip.hide()
    host.bind('<Configure>', lambda e: hide_active() if e.widget is host else None, add='+')
    for seq in ('<KeyPress-Escape>', '<KeyPress-Control_L>', '<KeyPress-Control_R>'):
        host.bind(seq, hide_active, add='+')


class Tooltip:
    def __init__(self, widget, text, delay=450):
        self.widget, self.text, self.delay = widget, text, delay
        self.host = widget.winfo_toplevel()
        self.job = None; self.timeout = None; self.window = None
        widget.bind('<Enter>', self.schedule, add='+')
        widget.bind('<Leave>', self.hide, add='+')
        widget.bind('<FocusOut>', self.hide, add='+')
        widget.bind('<Unmap>', self.hide, add='+')
        widget.bind('<ButtonPress>', self.hide, add='+')
        widget.bind('<Destroy>', self.hide, add='+')
        _install_tooltip_host_hooks(self.host)
    def schedule(self, event=None):
        self.hide()
        active = getattr(self.host, '_tkwebui_active_tooltip', None)
        if active is not None and active is not self:
            active.hide()
        self.host._tkwebui_active_tooltip = self
        self.job = self.widget.after(self.delay, self.show)
    def show(self):
        self.job = None
        if not self.widget.winfo_exists() or not self.widget.winfo_viewable():
            return
        content = self.text() if callable(self.text) else self.text
        if not content:
            return
        from .extras import MenuPopup
        wx, wy = self.widget.winfo_rootx(), self.widget.winfo_rooty()
        mx, my = self.widget.winfo_pointerxy()
        hovered = wx <= mx < wx+self.widget.winfo_width() and wy <= my < wy+self.widget.winfo_height()
        x, anchor_y = (mx, my) if hovered else (wx, wy)
        left, top, right, bottom = MenuPopup.work_area(x, anchor_y)
        self.window = tk.Toplevel(self.widget)
        self.host._tkwebui_active_tooltip = self
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.attributes('-topmost', True)
        ttk.Label(self.window, text=content, padding=(10, 6), background='#252831', foreground='#FFFFFF',
                  wraplength=max(1, right - left - 36)).pack()
        self.window.update_idletasks()
        width = self.window.winfo_reqwidth(); height = self.window.winfo_reqheight()
        gap = max(10, round(self.widget.winfo_fpixels('1i') / 8))
        y = anchor_y - height - gap
        if y < top + 8:
            y = anchor_y + 2 * gap
        if hovered:
            x += gap
        x = max(left + 8, min(x, right - width - 8)); y = max(top + 8, min(y, bottom - height - 8))
        self.window.geometry(f'+{int(x)}+{int(y)}')
        if sys.platform == 'win32':
            api = _win32_api()
            hwnd = api.user.GetParent(self.window.winfo_id()) or self.window.winfo_id()
            if hwnd:
                ex = api.user.GetWindowLongPtrW(hwnd, -20)
                api.user.SetWindowLongPtrW(hwnd, -20, ex | 0x08000000 | 0x00000080)
        self.window.deiconify()
        self.timeout = self.widget.after(5000, self.hide)
    def hide(self, event=None):
        for attr in ('job', 'timeout'):
            job = getattr(self, attr)
            if job is not None:
                try:
                    self.widget.after_cancel(job)
                except tk.TclError:
                    pass
                setattr(self, attr, None)
        if self.window is not None:
            win = self.window; self.window = None
            if win.winfo_exists():
                win.destroy()
        if getattr(self.host, '_tkwebui_active_tooltip', None) is self:
            self.host._tkwebui_active_tooltip = None


class Dropdown(ttk.Button):
    """Keyboard-operable, selected-mark popup for readonly choices."""
    def __init__(self, master, values, variable=None, command=None, **kwargs):
        self.values = tuple(values)
        self.variable = variable or tk.StringVar(value=self.values[0] if self.values else '')
        self.on_change = command
        self.popup = None; self._return_focus = None
        kwargs.setdefault('style', 'Dropdown.TButton')
        super().__init__(master, text=self.variable.get(), command=self.open, **kwargs)
        self._trace = self.variable.trace_add('write', self.sync)
        self.bind('<Down>', lambda _: self.open())
        self.bind('<Return>', lambda _: self.open())
        self.bind('<Destroy>', self.cleanup, add='+')
    def sync(self, *_):
        self.configure(text=self.variable.get())
    def open(self):
        if self.instate(['disabled']) or not self.values:
            return 'break'
        if self.popup is not None and not self.popup._closed:
            return self.dismiss()
        from .popups import ChoicePopup
        self.cursor = self.values.index(self.variable.get()) if self.variable.get() in self.values else 0
        choices = [dict(label=value, checked=value == self.variable.get(), command=lambda v=value: self.choose(v))
                   for value in self.values]
        self.popup = ChoicePopup(self, choices, self.winfo_rootx(), self.winfo_rooty() + self.winfo_height() + 4,
                                 width=self.winfo_width(), selected=self.cursor, above=self.winfo_rooty())
        self.rows = self.popup.rows
        return 'break'
    def move(self, delta):
        if self.popup is not None and not self.popup._closed:
            self.popup.move(delta); self.cursor = self.popup.cursor
        return 'break'
    def choose(self, value):
        self.variable.set(value); self.dismiss()
        if self.on_change:
            self.on_change(value)
        self.event_generate('<<DropdownSelected>>')
    def outside(self, event):
        if self.popup is not None and not self.popup._closed:
            self.popup.outside(event)
    def dismiss(self):
        if self.popup is not None:
            popup = self.popup; self.popup = None; popup.close()
        return 'break'
    def cleanup(self, event):
        if event.widget is self:
            self.dismiss(); self.variable.trace_remove('write', self._trace)


class Accordion(Card):
    def __init__(self, master, title, *, opened=False, **kwargs):
        super().__init__(master, **kwargs)
        self.opened = opened
        self.header = ttk.Button(self, text='  ' + title, compound='left', style='Quiet.TButton', command=self.toggle)
        self.header.pack(fill='x')
        self.body = ttk.Frame(self, padding=(12, 10))
        self.sync()
    def toggle(self):
        self.opened = not self.opened; self.sync()
    def sync(self):
        self.header.configure(image=icon(self, 'chevrondown' if self.opened else 'chevronright'))
        if self.opened:
            self.body.pack(fill='x')
        else:
            self.body.pack_forget()


class SettingRow(ttk.Frame):
    def __init__(self, master, title, description='', *, help_text=None):
        super().__init__(master, padding=(18, 14))
        self.columnconfigure(0, weight=1)
        text = ttk.Frame(self); text.grid(row=0, column=0, sticky='w')
        header = ttk.Frame(text); header.pack(anchor='w')
        ttk.Label(header, text=title).pack(side='left')
        if help_text:
            helper = ttk.Label(header, image=icon(self, 'info', 16))
            helper.pack(side='left', padx=8); Tooltip(helper, help_text)
        if description:
            ttk.Label(text, text=description, style='Muted.TLabel').pack(anchor='w', pady=(5, 0))
        self.action = ttk.Frame(self); self.action.grid(row=0, column=1, sticky='e', padx=(20, 0))


class BarChart(ttk.Frame):
    """Small native Canvas chart with persistent items and no plotting library."""
    def __init__(self, master, values, labels, **kwargs):
        super().__init__(master, **kwargs)
        self.canvas = tk.Canvas(self, height=220, background=PALETTE['bg'], highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.values = list(values); self.labels = list(labels)
        self.bars = []; self.captions = []; self._job = None
        self.lines = [self.canvas.create_line(0, 0, 0, 0, fill=PALETTE['border']) for _ in range(3)]
        self.ticks = [self.canvas.create_text(0, 0, anchor='e', fill=PALETTE['muted'], font='TkDefaultFont') for _ in range(3)]
        self.hint = tk.StringVar(value='将鼠标移到柱形上查看数值')
        ttk.Label(self, textvariable=self.hint, style='Muted.TLabel').pack(anchor='w')
        self.canvas.bind('<Configure>', self.schedule)
        self.bind('<Destroy>', self.cleanup, add='+')
        self.set_data(values, labels)
    def set_data(self, values, labels):
        self.values = list(values); self.labels = list(labels)
        while len(self.bars) < len(values):
            index = len(self.bars)
            bar = self.canvas.create_rectangle(0, 0, 0, 0, fill='#179BB4', outline='')
            self.canvas.tag_bind(bar, '<Enter>', lambda event, i=index: self.hint.set(f'{self.labels[i]} · {self.values[i]} 篇'))
            self.canvas.tag_bind(bar, '<Leave>', lambda event: self.hint.set('将鼠标移到柱形上查看数值'))
            self.bars.append(bar)
            self.captions.append(self.canvas.create_text(0, 0, fill=PALETTE['muted'], font='TkDefaultFont'))
        for i in range(len(self.bars)):
            self.canvas.itemconfigure(self.bars[i], state='normal' if i < len(values) else 'hidden')
            self.canvas.itemconfigure(self.captions[i], state='normal' if i < len(values) else 'hidden')
        self.schedule()
    def schedule(self, event=None):
        if self._job is None:
            self._job = self.after_idle(self.draw)
    def draw(self):
        self._job = None
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        left, right, top, bottom = 48, w - 12, 14, h - 34
        maximum = max(1, max(self.values, default=1))
        for i in range(3):
            y = bottom - (bottom - top) * i / 2
            self.canvas.coords(self.lines[i], left, y, right, y)
            self.canvas.coords(self.ticks[i], left - 10, y)
            self.canvas.itemconfigure(self.ticks[i], text=f'{maximum * i / 2:g}')
        step = (right - left) / max(1, len(self.values))
        for i, value in enumerate(self.values):
            x = left + step * (i + .5); barwidth = max(3, step * .48)
            self.canvas.coords(self.bars[i], x - barwidth / 2, bottom - (bottom - top) * value / maximum, x + barwidth / 2, bottom)
            self.canvas.coords(self.captions[i], x, bottom + 20)
            self.canvas.itemconfigure(self.captions[i], text=self.labels[i])
    def cleanup(self, event):
        if event.widget is self and self._job is not None:
            self.after_cancel(self._job)


class CardList(ttk.Frame):
    """Retained Canvas card list: one native window instead of many per row.

    Rows: id/name/detail/tag/mark/color. Callback: (id, action, screen_x, screen_y).
    Up/Down changes focused row; Left/Right chooses action; Enter invokes it.
    """
    def __init__(self, master, on_action, **kwargs):
        super().__init__(master, **kwargs)
        self.on_action = on_action; self.rows = []; self.items = {}; self.active_id = None
        self.row_index = 0; self.action_index = 0; self.job = None
        self._hover_target = None; self._painted_hover = None
        self._elide_cache = {}; self._laid_out_width = None; self._row_selected = {}
        self._row_indices = {}; self._dirty_rows = set(); self._full_dirty = True
        self._last_region = None
        self.scale = getattr(self._root(), '_tkwebui_scale', None) or (self.winfo_fpixels('1i') / 96)
        self._title_font = tkfont.Font(root=self, family='Microsoft YaHei UI', size=10, weight='bold')
        self._body_font = tkfont.Font(root=self, family='Microsoft YaHei UI', size=10)
        self.px = lambda n: max(1, round(n * self.scale))
        self.row_height = self.px(68); self.gap = self.px(8)
        self.canvas = tk.Canvas(self, background=PALETTE['bg'], highlightthickness=0, takefocus=True)
        self.bar = ttk.Scrollbar(self, command=self.canvas.yview)
        self.bar._tkwebui_auto_hide = False
        self.canvas.configure(yscrollcommand=self._view_changed)
        self.canvas.pack(side='left', fill='both', expand=True)
        self.canvas.bind('<Configure>', self._configured)
        self.canvas.bind('<MouseWheel>', self.wheel)
        self.canvas.bind('<Button-1>', self.click)
        self.canvas.bind('<Motion>', self.hover)
        self.canvas.bind('<Leave>', self.clear_hover)
        self.canvas.bind('<Up>', lambda _: self.navigate(-1, 0))
        self.canvas.bind('<Down>', lambda _: self.navigate(1, 0))
        self.canvas.bind('<Left>', lambda _: self.navigate(0, -1))
        self.canvas.bind('<Right>', lambda _: self.navigate(0, 1))
        self.canvas.bind('<Return>', self.invoke)
        self.canvas.bind('<space>', self.invoke)
        self.canvas.bind('<Shift-F10>', lambda _: self.invoke(action='menu'))
        self.bind('<Destroy>', self.cleanup, add='+')
        self.faces = {}
        root = self._root()
        for selected in (False, True):
            fill = PALETTE['selected'] if selected else PALETTE['bg']
            edge = PALETTE['blue'] if selected else PALETTE['border']
            source = _cached_patch(root, fill, edge, PALETTE['bg'], self.px(5))
            size = self.px(5) + 1; w, h = source.width(), source.height(); corners = []
            for x, y in ((0, 0), (w - size, 0), (0, h - size), (w - size, h - size)):
                image = tk.PhotoImage(master=self, width=size, height=size)
                self.tk.call(image, 'copy', source, '-from', x, y, x + size, y + size, '-to', 0, 0)
                corners.append(image)
            logo = _cached_patch(root, PALETTE['bg'], PALETTE['border'], fill, self.px(4), height=self.px(34), width=self.px(34))
            actions = [icon(self, symbol, self.px(16), background=fill) for symbol in ('play', 'edit', 'more')]
            hover_face = _cached_patch(root, PALETTE['hover'], PALETTE['hover'], fill, self.px(3), height=self.px(30), width=self.px(30))
            hover_actions = [icon(self, symbol, self.px(16), background=PALETTE['hover']) for symbol in ('play', 'edit', 'more')]
            self.faces[selected] = (fill, edge, corners, logo, actions, hover_face, hover_actions)
        self.hover_box = self.canvas.create_image(0, 0, state='hidden')

    def _configured(self, event=None):
        self.schedule()

    def _view_changed(self, first, last):
        self.bar.set(first, last)
        self.schedule()

    def set_rows(self, rows, active_id, *, addresses=True, density='标准'):
        self.rows = list(rows); self.active_id = active_id; self.addresses = addresses
        self._row_indices = {row['id']: i for i, row in enumerate(self.rows)}
        self._hover_target = None; self._painted_hover = None
        self.canvas.itemconfigure(self.hover_box, state='hidden', tags=())
        self.row_height = self.px({'紧凑': 60, '标准': 68, '宽松': 80}[density])
        for index in self.items:
            self.canvas.delete(f'row:{index}')
        self.items.clear()
        self._row_selected.clear()
        self._full_dirty = True
        self._dirty_rows.clear()
        self.row_index = min(self.row_index, max(0, len(self.rows) - 1))
        self.schedule()

    def _create_group(self, index):
        row = self.rows[index]
        tags = (f'row:{index}',)
        group = {'fills': [self.canvas.create_rectangle(0, 0, 0, 0, width=0, tags=tags) for _ in range(2)],
                 'edges': [self.canvas.create_line(0, 0, 0, 0, tags=tags) for _ in range(4)],
                 'corners': [self.canvas.create_image(0, 0, anchor='nw', tags=tags) for _ in range(4)],
                 'logo': self.canvas.create_image(0, 0, anchor='nw', tags=tags)}
        for key, font, foreground, anchor in [('mark', ('Microsoft YaHei UI', 12, 'bold'), row['color'], 'center'),
            ('name', ('Microsoft YaHei UI', 10, 'bold'), PALETTE['fg'], 'w'),
            ('tag', ('Microsoft YaHei UI', 9), PALETTE['muted'], 'w'),
            ('detail', ('Microsoft YaHei UI', 10), PALETTE['muted'], 'w'),
            ('status', ('Microsoft YaHei UI', 10), PALETTE['blue'], 'e')]:
            group[key] = self.canvas.create_text(0, 0, text=row.get(key, ''), font=font, fill=foreground, anchor=anchor, tags=tags)
        group['hits'] = [self.canvas.create_rectangle(0, 0, 0, 0, outline='', tags=(*tags, 'action:' + action))
                         for action in ('use', 'edit', 'menu')]
        group['actions'] = [self.canvas.create_image(0, 0, tags=(*tags, 'action:' + action))
                            for action in ('use', 'edit', 'menu')]
        self.items[index] = group

    def set_active(self, key):
        if key == self.active_id:
            return
        old = self.active_id
        self.active_id = key
        if old in self._row_indices:
            self._dirty_rows.add(self._row_indices[old])
        if key in self._row_indices:
            self._dirty_rows.add(self._row_indices[key])
        self.schedule()

    @staticmethod
    def elide(text, font, width):
        if font.measure(text) <= width:
            return text
        low, high = 0, len(text)
        while low < high:
            middle = (low + high + 1) // 2
            if font.measure(text[:middle] + '…') <= width:
                low = middle
            else:
                high = middle - 1
        return text[:low] + '…'

    def _elide_cached(self, text, font, font_id, width):
        key = (font_id, width, text)
        cached = self._elide_cache.get(key)
        if cached is not None:
            return cached
        if len(self._elide_cache) > 2048:
            self._elide_cache.clear()
        result = self.elide(text, font, width)
        self._elide_cache[key] = result
        return result

    def schedule(self, event=None):
        if self.job is None:
            self.job = self.after_idle(self.draw)

    def _paint_row(self, i, w, h, r, *, geometry=True):
        row = self.rows[i]; group = self.items[i]
        y = i * (h + self.gap)
        selected = row['id'] == self.active_id
        state_changed = self._row_selected.get(i) != selected
        self._row_selected[i] = selected
        fill, edge, corners, logo, actions, _, _ = self.faces[selected]
        c = self.canvas
        if geometry:
            for item, coords in zip(group['fills'], ((r, y, w - r, y + h), (0, y + r, w, y + h - r))):
                c.coords(item, *coords)
            for item, coords in zip(group['edges'], ((r, y, w - r, y), (r, y + h - 1, w - r, y + h - 1),
                                                     (0, y + r, 0, y + h - r), (w - 1, y + r, w - 1, y + h - r))):
                c.coords(item, *coords)
            for item, point in zip(group['corners'], ((0, y), (w - r, y), (0, y + h - r), (w - r, y + h - r))):
                c.coords(item, *point)
            lx = self.px(16); ly = y + (h - self.px(34)) / 2
            c.coords(group['logo'], lx, ly)
            c.coords(group['mark'], lx + self.px(17), y + h / 2)
            tx = self.px(66)
            c.coords(group['name'], tx, y + h / 2 - self.px(10))
            elided_name = self._elide_cached(row['name'], self._title_font, 0, max(80, w - tx - self.px(280)))
            c.itemconfigure(group['name'], text=elided_name)
            name_w = self._title_font.measure(elided_name)
            c.coords(group['tag'], tx + name_w + self.px(10), y + h / 2 - self.px(10))
            detail_text = self._elide_cached(row['detail'], self._body_font, 1, max(80, w - tx - self.px(24))) if self.addresses else ''
            c.itemconfigure(group['detail'], text=detail_text)
            c.coords(group['detail'], tx, y + h / 2 + self.px(14))
            c.coords(group['status'], w - self.px(152), y + h / 2)
            pad = self.px(15); action_y = y + h / 2
            for j in range(3):
                action_x = w - self.px(110 - j * 40)
                c.coords(group['hits'][j], action_x - pad, action_y - pad, action_x + pad, action_y + pad)
                c.coords(group['actions'][j], action_x, action_y)
        if state_changed or geometry:
            for item in group['fills']:
                c.itemconfigure(item, fill=fill)
            for item in group['edges']:
                c.itemconfigure(item, fill=edge)
            for item, image in zip(group['corners'], corners):
                c.itemconfigure(item, image=image)
            c.itemconfigure(group['logo'], image=logo)
            c.itemconfigure(group['status'], text='● 使用中' if selected else '')
            for j, (item, image) in enumerate(zip(group['actions'], actions)):
                c.itemconfigure(group['hits'][j], fill=fill)
                c.itemconfigure(item, image=image)

    def _sync_scrollbar(self):
        ch = self.canvas.winfo_height()
        if ch <= 1:
            return
        total = max(1, len(self.rows) * (self.row_height + self.gap) - self.gap)
        needs = total > ch + 1
        if needs and not self.bar.winfo_manager():
            self.bar.pack(side='right', fill='y')
        elif not needs and self.bar.winfo_manager():
            self.bar.pack_forget()

    def draw(self):
        self.job = None
        if not self.winfo_exists():
            return
        w = max(50, self.canvas.winfo_width() - 2); h = self.row_height; r = self.px(5) + 1
        stride = h + self.gap
        region = (0, 0, w, max(1, len(self.rows) * stride - self.gap))
        if region != self._last_region:
            self._last_region = region
            self.canvas.configure(scrollregion=region)
        top = self.canvas.canvasy(0)
        first = max(0, int(top // stride) - 1)
        stop = min(len(self.rows), int((top + self.canvas.winfo_height()) // stride) + 2)
        visible = range(first, stop)
        for index in tuple(self.items):
            if index not in visible:
                if self._painted_hover and self._painted_hover[0] == index:
                    self.canvas.itemconfigure(self.hover_box, state='hidden', tags=())
                    self._painted_hover = None
                self.canvas.delete(f'row:{index}')
                del self.items[index]
                self._row_selected.pop(index, None)
        resized = self._full_dirty or w != self._laid_out_width
        for index in visible:
            fresh = index not in self.items
            if fresh:
                self._create_group(index)
            if fresh or resized or index in self._dirty_rows:
                self._paint_row(index, w, h, r, geometry=fresh or resized)
        self._dirty_rows.clear()
        self._full_dirty = False
        self._laid_out_width = w
        self._sync_scrollbar()
        self.paint_hover()

    def target(self, event):
        items = self.canvas.find_withtag('current')
        tags = self.canvas.gettags(items[-1]) if items else ()
        row = next((int(t.split(':')[1]) for t in tags if t.startswith('row:')), None)
        action = next((t.split(':')[1] for t in tags if t.startswith('action:')), None)
        return row, action
    def click(self, event):
        row, action = self.target(event)
        if row is None:
            return
        self.canvas.focus_set(); self.row_index = row
        self.action_index = ('use', 'edit', 'menu').index(action or 'use')
        self.on_action(self.rows[row]['id'], action or 'use', event.x_root, event.y_root)
    def hover(self, event):
        row, action = self.target(event)
        cursor = 'hand2' if row is not None else ''
        if getattr(self, '_cursor', None) != cursor:
            self._cursor = cursor; self.canvas.configure(cursor=cursor)
        target = (row, ('use', 'edit', 'menu').index(action)) if row is not None and action else None
        if target != self._hover_target:
            self._hover_target = target; self.paint_hover()
    def clear_hover(self, event=None):
        if getattr(self, '_cursor', '') != '':
            self._cursor = ''; self.canvas.configure(cursor='')
        if self._hover_target is not None or self._painted_hover is not None:
            self._hover_target = None; self.paint_hover()
    def paint_hover(self):
        previous = self._painted_hover
        if previous is not None and previous[0] in self.items:
            i, j = previous; selected = self.rows[i]['id'] == self.active_id
            self.canvas.itemconfigure(self.items[i]['actions'][j], image=self.faces[selected][4][j])
        self._painted_hover = self._hover_target
        if self._hover_target is None:
            self.canvas.itemconfigure(self.hover_box, state='hidden', tags=()); return
        i, j = self._hover_target
        if i not in self.items:
            self.canvas.itemconfigure(self.hover_box, state='hidden', tags=())
            self._painted_hover = None
            return
        selected = self.rows[i]['id'] == self.active_id
        fill, edge, corners, logo, actions, hover_face, hover_actions = self.faces[selected]
        w = max(50, self.canvas.winfo_width() - 2)
        x = w - self.px(110 - j * 40); y = i * (self.row_height + self.gap) + self.row_height / 2
        self.canvas.coords(self.hover_box, x, y)
        self.canvas.itemconfigure(self.hover_box, image=hover_face, state='normal',
                                  tags=(f'row:{i}', 'action:' + ('use', 'edit', 'menu')[j]))
        self.canvas.tag_raise(self.hover_box)
        item = self.items[i]['actions'][j]
        self.canvas.itemconfigure(item, image=hover_actions[j]); self.canvas.tag_raise(item)
    def navigate(self, rows, actions):
        if not self.rows:
            return 'break'
        self.row_index = max(0, min(len(self.rows) - 1, self.row_index + rows))
        self.action_index = (self.action_index + actions) % 3
        self._hover_target = (self.row_index, self.action_index)
        top = self.row_index * (self.row_height + self.gap); total = max(1, len(self.rows) * (self.row_height + self.gap))
        visible_top = self.canvas.canvasy(0); visible_bottom = visible_top + self.canvas.winfo_height()
        if top < visible_top:
            self.canvas.yview_moveto(top / total)
        elif top + self.row_height > visible_bottom:
            self.canvas.yview_moveto((top + self.row_height - self.canvas.winfo_height()) / total)
        self.paint_hover(); return 'break'
    def invoke(self, event=None, action=None):
        if self.rows:
            self.on_action(self.rows[self.row_index]['id'], action or ('use', 'edit', 'menu')[self.action_index],
                           self.canvas.winfo_rootx() + self.canvas.winfo_width() - 100, self.canvas.winfo_rooty() + 80)
        return 'break'
    def wheel(self, event):
        if len(self.rows) * (self.row_height + self.gap) > self.canvas.winfo_height() + 1:
            self.canvas.yview_scroll(-int(event.delta / 120), 'units')
        return 'break'
    def cleanup(self, event):
        if event.widget is self and self.job is not None:
            self.after_cancel(self.job)


def _round_thumb(root, size):
    """Generate and cache a tiny RGBA PNG with stdlib only; Tk handles alpha."""
    root = root._root()
    cache = getattr(root, '_tkwebui_thumb_cache', None)
    if cache is None:
        cache = root._tkwebui_thumb_cache = {}
    if size in cache:
        return cache[size]
    from .render import _png
    rgba = bytearray(); center = size / 2; radius = size * .36
    for y in range(size):
        for x in range(size):
            d = math.hypot(x + .5 - center, y + .5 - center)
            shadow_d = math.hypot(x + .5 - center, y - .5 - center)
            shadow = max(0, min(.13, (radius + 2 - shadow_d) * .065))
            coverage = max(0, min(1, radius + .5 - d))
            color = (255, 255, 255) if d < radius - 1 else (218, 222, 230)
            alpha = coverage + shadow * (1 - coverage)
            rgba.extend([round(channel * coverage / alpha) if alpha else 0 for channel in color])
            rgba.append(round(alpha * 255))
    image = tk.PhotoImage(master=root, data=_png(size, size, rgba), format='png')
    cache[size] = image
    return image


class ProgressSlider(tk.Canvas):
    """Tick-free rounded progress selector. Mouse, arrows, Home and End work."""
    def __init__(self, master, *, variable=None, from_=0, to=100, step=1, command=None, **kwargs):
        self.scale = getattr(master._root(), '_tkwebui_scale', None) or (master.winfo_fpixels('1i') / 96)
        self.px = lambda n: max(1, round(n * self.scale))
        super().__init__(master, height=self.px(34), background=PALETTE['bg'], highlightthickness=0,
                         takefocus=True, cursor='hand2', **kwargs)
        self.variable = variable or tk.DoubleVar(value=from_)
        self.from_, self.to, self.step = from_, to, step
        self.command = command
        self._last_notified = self.get()
        self._previous_grab = None
        self.thumb_image = _round_thumb(self._root(), self.px(28))
        self.track = self.create_line(0, 0, 0, 0, width=self.px(7), capstyle='butt', fill=PALETTE['hover'])
        self.fill = self.create_line(0, 0, 0, 0, width=self.px(7), capstyle='butt', fill=PALETTE['accent'])
        self.thumb = self.create_image(0, 0, image=self.thumb_image)
        self._trace = self.variable.trace_add('write', self.changed)
        self.bind('<Configure>', self.changed)
        self.bind('<Button-1>', self.press)
        self.bind('<B1-Motion>', self.motion)
        self.bind('<ButtonRelease-1>', self.release)
        self.bind('<Left>', lambda _: self.nudge(-1)); self.bind('<Right>', lambda _: self.nudge(1))
        self.bind('<Down>', lambda _: self.nudge(-1)); self.bind('<Up>', lambda _: self.nudge(1))
        self.bind('<Home>', lambda _: self.set(self.from_)); self.bind('<End>', lambda _: self.set(self.to))
        self.bind('<Destroy>', self.cleanup, add='+')
        self.changed()
    def get(self):
        return float(self.variable.get())
    def set(self, value):
        value = max(min(self.from_, self.to), min(max(self.from_, self.to), float(value)))
        if self.step:
            value = self.from_ + round((value - self.from_) / self.step) * self.step
        self.variable.set(max(min(self.from_, self.to), min(max(self.from_, self.to), value)))
        return 'break'
    def changed(self, *_):
        left = self.px(14); right = max(left, self.winfo_width() - left); y = self.winfo_height() / 2
        val = self.get()
        fraction = max(0, min(1, (val - self.from_) / (self.to - self.from_ or 1)))
        x = left + (right - left) * fraction
        self.coords(self.track, left, y, right, y); self.coords(self.fill, left, y, x, y)
        self.itemconfigure(self.fill, state='hidden' if fraction == 0 else 'normal')
        self.coords(self.thumb, x, y)
        if val != self._last_notified:
            self._last_notified = val
            if self.command:
                self.command(val)
    def at(self, x):
        margin = self.px(14); length = max(1, self.winfo_width() - 2 * margin)
        self.set(self.from_ + (x - margin) / length * (self.to - self.from_))
    def press(self, event):
        if str(self.cget('state')) == 'disabled':
            return
        if self.grab_current() is not self:
            self._previous_grab = self.grab_current()
        self.focus_set(); self.grab_set(); self.at(event.x)
    def motion(self, event):
        if str(self.cget('state')) != 'disabled':
            self.at(event.x)
    def release(self, event):
        if self.grab_current() == self:
            self.grab_release()
            previous = self._previous_grab
            if previous is not None and previous.winfo_exists():
                previous.grab_set()
        self._previous_grab = None
    def nudge(self, direction):
        if str(self.cget('state')) != 'disabled':
            self.set(self.get() + direction * self.step * (1 if self.to >= self.from_ else -1))
        return 'break'
    def cleanup(self, event):
        if event.widget is self:
            self.variable.trace_remove('write', self._trace)


class Modal(tk.Toplevel):
    """Rounded, dimmed application modal with fixed header/footer and scroll body."""
    def __init__(self, master, title, *, width=560, height=460):
        self.host = master.winfo_toplevel()
        existing = getattr(self.host, '_active_modal', None)
        if existing is not None and not existing._closed:
            existing.close()
        self.previous_focus = self.host.focus_get()
        self.previous_grab = self.host.grab_current()
        self.scale = getattr(self.host._root(), '_tkwebui_scale', None) or (self.host.winfo_fpixels('1i') / 96)
        self.target_width = round(width * self.scale); self.target_height = round(height * self.scale)
        self.mask = tk.Toplevel(self.host)
        self.mask.withdraw(); self.mask.overrideredirect(True); self.mask.configure(background='#000000')
        self.mask.attributes('-alpha', .30); self.mask.transient(self.host)
        super().__init__(self.host)
        self.withdraw(); self.overrideredirect(True); self.transient(self.host)
        self.title(title); self.configure(background=PALETTE['bg'])
        self._closed = False; self._position_job = None; self._round_job = None; self._region_size = None
        self._ready_job = None; self._ready_attempts = 0; self._shown = False
        self._host_topmost = bool(self.host.attributes('-topmost'))
        self.shell = ttk.Frame(self, padding=round(22 * self.scale)); self.shell.pack(fill='both', expand=True)
        header = ttk.Frame(self.shell); header.pack(fill='x', pady=(0, round(18 * self.scale)))
        self.title_var = tk.StringVar(value=title)
        ttk.Label(header, textvariable=self.title_var, font=('Microsoft YaHei UI', 12, 'bold')).pack(side='left')
        close = ttk.Button(header, image=icon(self, 'close', round(15 * self.scale)), style='Quiet.TButton', command=self.close)
        close.pack(side='right'); Tooltip(close, '关闭')
        self.actions = ttk.Frame(self.shell); self.actions.pack(side='bottom', fill='x', pady=(round(18 * self.scale), 0))
        self.primary = ttk.Button(self.actions, text='知道了', style='Primary.TButton', command=self.close)
        self.primary.bind('<Return>', self.confirm)
        self.primary.pack(side='right')
        self.secondary = ttk.Button(self.actions, text='取消', command=self.close)
        self.secondary.bind('<Return>', lambda _: self.close())
        self.area = ScrollArea(self.shell); self.area.pack(fill='both', expand=True)
        self.body = self.area.body
        self.bind('<Escape>', lambda _: self.close()); self.bind('<Alt-F4>', lambda _: self.close())
        self.bind('<Button-1>', self.outside, add='+')
        self.mask.bind('<Button-1>', lambda _: self.close())
        self._host_binding = self.host.bind('<Configure>', self.schedule_position, add='+')
        self._escape_binding = self.host.bind('<Escape>', lambda _: self.close(), add='+')
        self._show_job = self.after_idle(self.show)
        self.host._active_modal = self
        from .widgets import install_input_focus
        install_input_focus(self)
    def show(self):
        self._show_job = None
        if self._closed:
            return
        try:
            self.position()
            self.mask.attributes('-topmost', True); self.attributes('-topmost', True)
            self.mask.deiconify(); self.deiconify(); self.lift()
            self.update_idletasks()
            self.focus_force()
            getattr(self, 'initial_focus', self.primary).focus_force()
            self._ready_job = self.after(20, self.finish_show)
        except tk.TclError:
            self.close()
            raise
    def finish_show(self):
        self._ready_job = None
        if self._closed:
            return
        if not self.winfo_viewable() or self.winfo_width() < 20 or self.winfo_height() < 20:
            self._ready_attempts += 1
            if self._ready_attempts < 10:
                self._ready_job = self.after(20, self.finish_show)
            else:
                self.close()
            return
        try:
            self.round_corners()
            self.lift(); getattr(self, 'initial_focus', self.primary).focus_force()
            self.grab_set(); self._shown = True
            if not self._host_topmost:
                self.mask.attributes('-topmost', False)
                self.attributes('-topmost', False)
                self.lift(); getattr(self, 'initial_focus', self.primary).focus_force()
        except tk.TclError:
            self.close()
            raise
    def title(self, string=None):
        if string is not None and hasattr(self, 'title_var'):
            self.title_var.set(string)
        return super().title(string)
    def confirm(self, event=None):
        self.primary.invoke()
        return 'break'
    def outside(self, event):
        if self._closed:
            return
        if not (self.winfo_rootx() <= event.x_root < self.winfo_rootx() + self.winfo_width() and
                self.winfo_rooty() <= event.y_root < self.winfo_rooty() + self.winfo_height()):
            self.close()
    def schedule_position(self, event):
        if event.widget is self.host and self._position_job is None:
            self._position_job = self.after_idle(self.position)
    def position(self):
        self._position_job = None
        if self._closed:
            return
        x, y = self.host.winfo_rootx(), self.host.winfo_rooty()
        w, h = self.host.winfo_width(), self.host.winfo_height()
        self.mask.geometry(f'{w}x{h}+{x}+{y}')
        width = min(self.target_width, max(300, w - 60)); height = min(self.target_height, max(220, h - 60))
        self.geometry(f'{width}x{height}+{x + (w - width) // 2}+{y + (h - height) // 2}')
        self.round_corners()
    def round_corners(self):
        self._round_job = None
        if self._closed or sys.platform != 'win32':
            return
        if not self.winfo_ismapped():
            return
        api = _win32_api()
        hwnd = api.user.GetParent(self.winfo_id())
        if not hwnd:
            return
        size = (self.winfo_width(), self.winfo_height())
        if size == self._region_size:
            return
        self._region_size = size
        radius = round(2 * getattr(self, 'corner_radius', 6) * self.scale)
        region = api.gdi.CreateRoundRectRgn(0, 0, size[0] + 1, size[1] + 1, radius, radius)
        if not api.user.SetWindowRgn(hwnd, region, True):
            api.gdi.DeleteObject(region)
    def close(self):
        if self._closed:
            return 'break'
        self._closed = True
        if getattr(self.host, '_active_modal', None) is self:
            self.host._active_modal = None
        for job in (self._show_job, self._position_job, self._round_job, self._ready_job):
            if job is not None:
                self.after_cancel(job)
        unbind(self.host, '<Configure>', self._host_binding)
        unbind(self.host, '<Escape>', self._escape_binding)
        self.grab_release(); self.mask.destroy()
        super().destroy()
        if self.previous_grab is not None and self.previous_grab.winfo_exists():
            self.previous_grab.grab_set()
        if self.previous_focus is not None and self.previous_focus.winfo_exists() and self.previous_focus.winfo_viewable():
            self.previous_focus.focus_force()
        elif self.host.winfo_exists():
            self.host.focus_force()
        return 'break'
    def destroy(self):
        self.close()
