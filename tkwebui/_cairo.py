"""Optional Linux renderer. Only integer pixel data crosses the Tk boundary."""

import math
import sys

try:
    import cairo
except (ImportError, OSError):
    cairo = None


class Surface:
    def __init__(self, width, height, color, background):
        self.color = color
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        self.ctx = cairo.Context(self.surface)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        if background is not None:
            self.source(background)
            self.ctx.paint()

    def source(self, color):
        r, g, b = self.color(color)
        self.ctx.set_source_rgb(r / 255, g / 255, b / 255)

    def stroke(self, color, width):
        self.source(color)
        self.ctx.set_line_width(width)
        self.ctx.stroke()

    def line(self, points, color, width=1):
        if len(points) < 4:
            return
        self.ctx.move_to(*points[:2])
        for x, y in zip(points[2::2], points[3::2]):
            self.ctx.line_to(x, y)
        self.stroke(color, width)

    def curve(self, bounds, start, sweep, sector=False):
        l, t, r, b = bounds
        if sweep <= 0 or r <= l or b <= t:
            return False
        c = self.ctx
        c.save()
        c.translate((l + r) / 2, (t + b) / 2)
        c.scale((r - l) / 2, (b - t) / 2)
        c.new_sub_path()
        if sector and sweep < 360:
            c.move_to(0, 0)
        c.arc(0, 0, 1, math.radians(start), math.radians(start + min(sweep, 360)))
        if sector or sweep >= 360:
            c.close_path()
        c.restore()
        return True

    def arc(self, bounds, start, sweep, color, width=1):
        if self.curve(bounds, start, sweep):
            self.stroke(color, width)

    def ellipse(self, bounds, *, fill=None, outline=None, width=1):
        if not self.curve(bounds, 0, 360):
            return
        if fill:
            self.source(fill)
            self.ctx.fill_preserve()
        if outline:
            self.stroke(outline, width)
        else:
            self.ctx.new_path()

    def pie(self, bounds, start, sweep, color):
        if self.curve(bounds, start, sweep, True):
            self.source(color)
            self.ctx.fill()

    def rectangle(self, bounds, color):
        l, t, r, b = bounds
        self.source(color)
        self.ctx.rectangle(l, t, r - l, b - t)
        self.ctx.fill()

    def pixels(self, alpha):
        self.surface.flush()
        data = bytes(self.surface.get_data())
        offsets = (2, 1, 0, 3) if sys.byteorder == "little" else (1, 2, 3, 0)
        n = 4 if alpha else 3
        out = bytearray(len(data) // 4 * n)
        for ch in range(n):
            out[ch::n] = data[offsets[ch] :: 4]
        if alpha:
            # Cairo stores premultiplied color. Tk PNG expects straight alpha.
            for i, a in enumerate(out[3::4]):
                if 0 < a < 255:
                    for j in range(4 * i, 4 * i + 3):
                        out[j] = min(255, (out[j] * 255 + a // 2) // a)
        return out

    def close(self):
        self.surface.finish()
        self.ctx = self.color = None
