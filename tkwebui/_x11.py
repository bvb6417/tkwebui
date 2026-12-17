"""Tk 8.6 X11 support, scoped to TkWebUI widgets and their private bindtags."""

import os
from tkinter import TclError, ttk


def _display_errors():
    """Xlib is optional. Avoid importing it on non-X11 desktops."""
    try:
        from Xlib.error import ConnectionClosedError, DisplayError, XError
    except ImportError:
        return (ImportError, OSError, TclError)
    return (ImportError, OSError, TclError, ConnectionClosedError, DisplayError, XError)


def wheel(widget, tag):
    """Mirror existing wheel scripts for Tk/X11 buttons, including shifted scrolling."""
    if widget.tk.call("tk", "windowingsystem") != "x11":
        return
    for modifier in ("", "Shift-"):
        script = widget.tk.call("bind", tag, "<" + modifier + "MouseWheel>")
        if script:
            for button, delta in ((4, "120"), (5, "-120")):
                widget.tk.call(
                    "bind",
                    tag,
                    f"<{modifier}Button-{button}>",
                    str(script).replace("%D", delta),
                )


def indicator(root, style, widget, px, colors):
    from .render import SmoothImage

    name = "Linux." + widget + ".indicator"
    radio = widget == "Radiobutton"

    def draw(state, disabled=False, hover=False):
        d = px(19)
        edge = colors["disabled"] if disabled else colors["accent"] if state or hover else "#818795"
        inside = edge if state else "#F6F7FA" if disabled else colors["bg"]
        with SmoothImage(root, d + px(6), d + px(2)) as im:
            if radio:
                im.ellipse((1, 1, d - 1, d - 1), fill=inside, outline=edge, width=px(1))
                if state:
                    im.ellipse((d * 0.29, d * 0.29, d * 0.71, d * 0.71), fill="white")
            else:

                def box(x, y, fill):
                    r = px(3)
                    im.rectangle((x + r, x, y - r, y), fill)
                    im.rectangle((x, x + r, y, y - r), fill)
                    for cx in (x + r, y - r):
                        for cy in (x + r, y - r):
                            im.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)

                box(0, d, edge)
                box(px(1), d - px(1), inside)
                if state == 1:
                    im.line(
                        [d * 0.23, d * 0.50, d * 0.43, d * 0.70, d * 0.78, d * 0.29],
                        "#ffffff",
                        max(1.65, d * 0.108),
                    )
                elif state:
                    im.line([d * 0.25, d * 0.5, d * 0.75, d * 0.5], "#ffffff", px(2))
            image = im.photo()
        root._tkwebui_images.append(image)
        return image

    style.element_create(
        name,
        "image",
        draw(0),
        ("disabled selected", draw(1, True)),
        ("disabled alternate", draw(2, True)),
        ("disabled", draw(0, True)),
        ("selected", draw(1)),
        ("alternate", draw(2)),
        ("active", draw(0, hover=True)),
    )
    style.layout(
        "T" + widget,
        [
            (
                widget + ".padding",
                {
                    "sticky": "nsew",
                    "children": [
                        (name, {"side": "left"}),
                        (widget + ".label", {"side": "left", "sticky": "nsew"}),
                    ],
                },
            )
        ],
    )


class Caption:
    """Use client-side controls with normal xfwm4 taskbar semantics."""

    def __init__(self, owner):
        self.owner = owner
        self.root = owner.root
        self.link = None
        self.bindings = []
        self.controls = None
        self.anchor = None
        self.refresh_job = None

    def install(self):
        if os.environ.get("TKWEBUI_SYSTEM_TITLEBAR") == "1":
            return False
        try:
            from Xlib.display import Display

            self.root.update_idletasks()
            self.link = Display(self.root.winfo_screen())
            d = self.link
            wm = d.screen().root.get_full_property(d.intern_atom("_NET_SUPPORTING_WM_CHECK"), 0)
            if (
                not wm
                or (d.create_resource_object("window", wm.value[0]).get_wm_name() or "").lower()
                != "xfwm4"
            ):
                self.link.close()
                self.link = None
                return False
            self.window = (
                d.create_resource_object("window", self.root.winfo_id()).query_tree().parent
            )
            self.atom = d.intern_atom("_MOTIF_WM_HINTS")
            self.original = self.window.get_full_property(self.atom, 0)
            # MWM_HINTS_DECORATIONS: XFWM otherwise adds the whole title bar.
            self.window.change_property(self.atom, self.atom, 32, [2, 0, 0, 0, 0])
            d.sync()
        except _display_errors():
            self.detach()
            return False
        from .core import Tooltip

        o = self.owner
        scale = self.root.winfo_fpixels("1i") / 96
        if isinstance(o.toolbar, ttk.Frame):
            pad = [
                o.toolbar.winfo_pixels(str(v))
                for v in self.root.tk.splitlist(o.toolbar.cget("padding"))
            ] or [0]
            left, top, right, bottom = (pad * 4)[:4]
            o.toolbar.configure(
                padding=(left, max(top, round(6 * scale)), right, top if len(pad) == 3 else bottom)
            )
        self.controls = ttk.Frame(o.toolbar)
        self.controls.pack(side="right", padx=(18, 0))
        self.buttons = {}
        self.pin = False
        self.size = round(scale * 14)
        for key, cmd, tip in [
            ("pin", self.toggle_pin, "窗口置顶"),
            ("minimize", self.root.iconify, "最小化"),
            ("maximize", self.maximize, "最大化 / 还原"),
            ("close", o.close, "关闭"),
        ]:
            btn = ttk.Button(
                self.controls,
                command=cmd,
                takefocus=False,
                padding=(12, 9),
                style="Close.TButton" if key == "close" else "Quiet.TButton",
            )
            btn.pack(side="left", padx=1)
            self.buttons[key] = btn
            self.paint(key)
            btn.bind("<Enter>", lambda e, k=key: self.paint(k, True))
            btn.bind("<Leave>", lambda e, k=key: self.paint(k))
            Tooltip(btn, tip)
        o.buttons = self.buttons
        for w in o.drag_widgets:
            for seq, cb in [
                ("<ButtonPress-1>", self.press),
                ("<B1-Motion>", self.move),
                ("<Double-Button-1>", self.maximize),
            ]:
                self.bindings.append((w, seq, w.bind(seq, cb, add="+")))
        self.bindings.append(
            (self.root, "<Destroy>", self.root.bind("<Destroy>", self.destroyed, add="+"))
        )
        self.host_tag = "TkWebUICaption" + str(id(self))
        self.root.bindtags((*self.root.bindtags(), self.host_tag))
        self.root._bind(("bind", self.host_tag), "<Configure>", self.queue_refresh, None)
        self.install_edges()
        self.refresh()
        return True

    def queue_refresh(self, event=None):
        if event is not None and event.widget is not self.root:
            return
        if not self.refresh_job:
            self.refresh_job = self.root.after(60, self.refresh)

    def refresh(self, event=None):
        self.refresh_job = None
        if event is not None and event.widget is not self.root:
            return
        zoom = self.root.attributes("-zoomed")
        resize = all(self.root.resizable())
        if (zoom, resize) != getattr(self, "last", None):
            self.last = (zoom, resize)
            self.layout_edges(zoom)
            self.buttons["maximize"].state(["!disabled" if resize or zoom else "disabled"])
            self.paint("maximize")

    def paint(self, key, hover=False):
        from .core import PALETTE as c
        from .core import icon

        symbol = "restore" if key == "maximize" and self.root.attributes("-zoomed") else key
        color = (
            "#D12C40"
            if hover and key == "close"
            else c["blue"]
            if self.pin and key == "pin"
            else c["muted"]
        )
        self.buttons[key].configure(
            image=icon(self.root, symbol, self.size, color=color, background=c["bg"])
        )

    def toggle_pin(self):
        self.pin = not self.pin
        self.root.attributes("-topmost", self.pin)
        self.paint("pin")

    def maximize(self, event=None):
        self.anchor = None
        zoom = self.root.attributes("-zoomed")
        if zoom or all(self.root.resizable()):
            from Xlib import X, protocol

            atom = self.link.intern_atom
            msg = protocol.event.ClientMessage(
                window=self.window,
                client_type=atom("_NET_WM_STATE"),
                data=(
                    32,
                    [
                        int(not zoom),
                        atom("_NET_WM_STATE_MAXIMIZED_VERT"),
                        atom("_NET_WM_STATE_MAXIMIZED_HORZ"),
                        1,
                        0,
                    ],
                ),
            )
            self.link.screen().root.send_event(
                msg, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask
            )
            self.link.flush()
            self.queue_refresh()
        return "break"

    def press(self, e):
        self.anchor = e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y()

    def move(self, e):
        if self.anchor and not self.root.attributes("-zoomed"):
            x, y = self.anchor
            self.root.geometry(f"+{max(0, e.x_root - x)}+{max(0, e.y_root - y)}")

    def install_edges(self):
        import tkinter as tk

        self.edges = []
        thick = max(3, round(self.root.winfo_fpixels("1i") / 24))
        self.thick = thick
        for side, cursor in [
            ("w", "left_side"),
            ("e", "right_side"),
            ("n", "top_side"),
            ("s", "bottom_side"),
            ("nw", "top_left_corner"),
            ("ne", "top_right_corner"),
            ("se", "bottom_right_corner"),
            ("sw", "bottom_left_corner"),
        ]:
            edge = tk.Frame(
                self.root,
                bg=self.root.cget("background"),
                borderwidth=0,
                highlightthickness=0,
                cursor=cursor,
                takefocus=False,
            )
            edge.bind("<ButtonPress-1>", lambda e, s=side: self.begin_size(e, s))
            edge.bind("<B1-Motion>", self.resize)
            self.edges.append((edge, side))

    def layout_edges(self, zoom):
        rw, rh = self.root.resizable()
        for edge, side in self.edges:
            if (
                zoom
                or (not rw and ("w" in side or "e" in side))
                or (not rh and ("n" in side or "s" in side))
            ):
                edge.place_forget()
                continue
            size = self.thick * (2 if len(side) == 2 else 1)
            edge.place(
                relx=int("e" in side),
                rely=int("s" in side),
                anchor=side
                if len(side) > 1
                else {"s": "sw", "e": "ne", "w": "nw", "n": "nw"}[side],
                relwidth=int(side in ("n", "s")),
                relheight=int(side in ("w", "e")),
                width=0 if side in ("n", "s") else size,
                height=0 if side in ("e", "w") else size,
            )
            edge.lift()

    def begin_size(self, e, side):
        w = self.root
        self.size_start = (
            side,
            e.x_root,
            e.y_root,
            w.winfo_x(),
            w.winfo_y(),
            w.winfo_width(),
            w.winfo_height(),
        )

    def resize(self, e):
        key, rx, ry, x, y, w, h = self.size_start
        dx, dy = e.x_root - rx, e.y_root - ry
        lo = self.root.minsize()
        hi = self.root.maxsize()
        width = max(lo[0], min(hi[0], w + dx * ("e" in key) - dx * ("w" in key)))
        height = max(lo[1], min(hi[1], h + dy * ("s" in key) - dy * ("n" in key)))
        if "w" in key:
            x += w - width
        if "n" in key:
            y += h - height
        self.root.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")

    def destroyed(self, e):
        if e.widget is self.root:
            self.detach(True)

    def detach(self, destroyed=False):
        if self.link is None:
            return
        if self.refresh_job:
            self.root.after_cancel(self.refresh_job)
            self.refresh_job = None
        if hasattr(self, "host_tag"):
            self.root.tk.call("bind", self.host_tag, "<Configure>", "")
        if not destroyed:
            if hasattr(self, "host_tag"):
                self.root.bindtags(
                    tuple(tag for tag in self.root.bindtags() if tag != self.host_tag)
                )
            for widget, seq, func in self.bindings:
                if widget.winfo_exists():
                    widget.unbind(seq, func)
            for edge, _ in getattr(self, "edges", []):
                edge.destroy()
            if self.controls is not None and self.controls.winfo_exists():
                self.controls.destroy()
            if hasattr(self, "original"):
                if self.original:
                    self.window.change_property(
                        self.atom,
                        self.original.property_type,
                        self.original.format,
                        self.original.value,
                    )
                else:
                    self.window.delete_property(self.atom)
                self.link.sync()
        self.link.close()
        self.link = None


def modal_frame(modal):
    """Non-composited desktops cannot blend alpha windows. Use a shaped outline."""
    try:
        from Xlib.display import Display

        display = Display(modal.winfo_screen())
        try:
            return not display.get_selection_owner(
                display.intern_atom(f"_NET_WM_CM_S{display.get_default_screen()}")
            )
        finally:
            display.close()
    except _display_errors():
        return True


def round_modal(modal):
    import math

    size = modal.winfo_width(), modal.winfo_height()
    if min(size) < 30 or size == modal._region_size:
        return
    from Xlib.display import Display
    from Xlib.ext import shape

    display = Display(modal.winfo_screen())
    try:
        if not display.has_extension("SHAPE"):
            return
        # Menus, date pickers and notifications reuse Modal.round_corners
        # without creating a Modal or a separate backdrop.
        windows = [(modal, 0)]
        if getattr(modal, "_outline", False):
            windows.append((modal.mask, 1))
        for obj, offset in windows:
            win = display.create_resource_object("window", obj.winfo_id()).query_tree().parent
            w, h = size[0] + 2 * offset, size[1] + 2 * offset
            r = max(3, round(10 * modal.scale)) + offset
            rows = []
            for y in range(r):
                dx = round(r - math.sqrt(r * r - (r - y - 0.5) ** 2))
                rows.extend([(dx, y, w - 2 * dx, 1), (dx, h - y - 1, w - 2 * dx, 1)])
            rows.append((0, r, w, h - 2 * r))
            win.shape_rectangles(shape.SO.Set, shape.SK.Bounding, 0, 0, 0, rows)
        display.sync()
        modal._region_size = size
    finally:
        display.close()
