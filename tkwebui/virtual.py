"""Scrollable lists of real, reusable Tk controls."""
from tkinter import ttk

from .core import ScrollArea


class _HeightIndex:
    """Sparse Fenwick tree of deviations from an estimated row height.

    Unseen rows cost no storage. Prefix sums, lookup and changing one
    measured row all take O(log count), even near the start of a long list.
    """
    def __init__(self, count, estimate):
        self.estimate = estimate
        self.sizes = {}
        self.tree = {}
        self.count = count
        self.capacity = 1 << max(0, (count - 1).bit_length())

    def resize(self, count):
        if count < self.count:
            for index in tuple(self.sizes):
                if index >= count:
                    self.set(index, self.estimate)
        while self.capacity < count:
            total = self.tree.get(self.capacity, 0)
            self.capacity *= 2
            if total:
                self.tree[self.capacity] = total
        self.count = count

    def height(self, index):
        return self.sizes.get(index, self.estimate)

    def set(self, index, height):
        delta = height - self.height(index)
        if not delta:
            return False
        if height == self.estimate:
            self.sizes.pop(index, None)
        else:
            self.sizes[index] = height
        i = index + 1
        while i <= self.capacity:
            value = self.tree.get(i, 0) + delta
            if value:
                self.tree[i] = value
            else:
                self.tree.pop(i, None)
            i += i & -i
        return True

    def offset(self, index):
        y = index * self.estimate
        while index > 0:
            y += self.tree.get(index, 0)
            index &= index - 1
        return y

    def at(self, y):
        """Index containing pixel y, or count at/past the end."""
        i = 0
        step = self.capacity
        while step:
            j = i + step
            if j <= self.count:
                span = step * self.estimate + self.tree.get(j, 0)
                if span <= y:
                    i = j
                    y -= span
            step >>= 1
        return i


class VirtualRows(ScrollArea):
    """Display a long list with a viewport-sized pool of real Tk widgets.

    create_row(parent) returns an unmanaged child. bind_row(widget, index)
    must set all per-record state, including variables and actions. Store
    edits in the model. With variable_height=True, row_height is an initial
    estimate in pixels and each displayed row uses its requested height.
    """
    def __init__(self, master, *, count, row_height, create_row, bind_row,
                 overscan=2, variable_height=False, **kwargs):
        if int(count) < 0 or int(row_height) <= 0 or int(overscan) < 0:
            raise ValueError('Expected nonnegative count/overscan and positive row_height')
        self._variable = bool(variable_height)
        super().__init__(master, **kwargs)
        self.count = int(count)
        self.row_height = int(row_height)
        self._overscan = int(overscan)
        self._create_row = create_row
        self._bind_row = bind_row
        self._rows = {}
        self._dirty = False
        self._changed = set()
        self._first = None
        self._block = None
        self._seek = None
        self._anchor = None
        self._measured_width = None
        self._viewport = None
        self._standby = None
        self._swapping = False
        self._heights = _HeightIndex(self.count, self.row_height) if variable_height else None
        self._settling = False
        self._layer = self._make_layer() if variable_height else self.body
        self.canvas.configure(yscrollcommand=self._scrolled, yscrollincrement=1)
        self.bar.configure(command=self.yview)

    def _mount_body(self):
        if not self._variable:
            return super()._mount_body()
        # Let Canvas track the logical range only. A content jump must not
        # unmap the outer clip before the next group is ready to be raised.
        self.body.place(x=0, y=0, relwidth=1, relheight=1)
        return None

    def _scrolled(self, first, last):
        self.bar.set(first, last)
        self.schedule()

    def _offset(self, index):
        return self._heights.offset(index) if self._heights else index * self.row_height

    def _at(self, pixel):
        y = max(0, int(pixel))
        return self._heights.at(y) if self._heights else min(self.count, y // self.row_height)

    def visible_range(self):
        """Return the range of visible indices, excluding overscan rows."""
        if not self.winfo_ismapped() or not self.count:
            return range(0)
        top = self.canvas.canvasy(0)
        stop = self._at(top + self.canvas.winfo_height() - 1) + 1
        return range(self._at(top), min(self.count, stop))

    def _remember(self):
        if self._anchor is None and self.count:
            top = max(0, int(self.canvas.canvasy(0)))
            index = min(self.count - 1, self._at(top))
            self._anchor = index, top - self._offset(index)

    def set_count(self, count):
        """Append or truncate at the end without rebinding unchanged records."""
        count = int(count)
        if count < 0:
            raise ValueError('count must be nonnegative')
        if count == self.count:
            return
        self._remember()
        if self._heights:
            self._heights.resize(count)
        self.count = count
        if self._seek is not None and self._seek >= count:
            self._seek = None
        self.schedule()

    def reload(self, count=None):
        """Rebind the visible records after replacing or reordering the model."""
        if count is not None:
            self.set_count(count)
        if self._heights:
            self._remember()
            self._heights = _HeightIndex(self.count, self.row_height)
        self._dirty = True
        self.schedule()

    def invalidate(self, index):
        """Refresh one record. Offscreen records are rebound on demand."""
        if not 0 <= index < self.count:
            raise IndexError(index)
        if index in self._rows:
            self._changed.add(index)
            self.schedule()
        elif self._heights and index in self._heights.sizes:
            self._remember()
            self._heights.set(index, self.row_height)
            self.schedule()

    def _flush_layout(self):
        if self._job is not None:
            self.after_cancel(self._job)
        self.refresh()

    def yview(self, *args):
        """Bind incoming rows before Canvas paints the new region."""
        if not args:
            return self.canvas.yview()
        self._seek = self._anchor = None
        self.canvas.yview(*args)
        self._flush_layout()

    def _scroll_units(self, steps):
        self.yview('scroll', steps * self.row_height, 'units')

    def see(self, index):
        """Reveal a record, including before the first map or after a resize."""
        if not 0 <= index < self.count:
            raise IndexError(index)
        self._seek = index
        self._flush_layout()

    def _measure(self):
        heights = self._heights
        if not heights:
            return False
        changed = self._measured_width != self._width
        if changed:
            if self._measured_width is not None:
                self._remember()
                self._heights = heights = _HeightIndex(self.count, self.row_height)
            self._measured_width = self._width
        # Visible rows already have measured heights. Keep those while
        # wrap-sensitive children negotiate the new width, then refine only
        # the rows whose requested height has actually changed.
        if not self._dirty:
            for i, row in self._rows.items():
                if i >= self.count or i in self._changed:
                    continue
                h = row.winfo_reqheight()
                if h > 1 and h != heights.height(i):
                    self._remember()
                    heights.set(i, h)
                    changed = True
        return changed

    def _position(self, height, total):
        c = self.canvas
        top = int(c.canvasy(0))
        target = top
        if self._anchor is not None:
            i, dy = self._anchor
            self._anchor = None
            if i < self.count:
                target = min(self._offset(i) + dy, self._offset(i + 1) - 1)
            else:
                target = total - height
        if self._seek is not None:
            start, end = self._offset(self._seek), self._offset(self._seek + 1)
            if start < target or end - start > height:
                target = start
            elif end > target + height:
                target = end - height
        target = max(0, min(target, total - height))
        if top != target:
            c.yview_moveto(target / max(1, total))
        return target

    def _release_focus(self, spare):
        # Do not redirect subsequent keystrokes to a recycled editor.
        try:
            focus = self.focus_get()
        except KeyError:  # a Tcl-only widget such as a native popup
            return
        while focus is not None and focus is not self:
            if focus in spare:
                self.canvas.focus_set()
                return
            focus = focus.master

    def _make_layer(self):
        layer = ttk.Frame(self.body)
        layer.bind('<Map>', self.schedule, add='+')
        return layer

    def _stage(self):
        # Rebinding live, differently sized widgets in place exposes an old
        # label beside a new one while Tk is negotiating requested heights.
        # Keep at most two working sets and only allocate the second on jumps.
        old = self._layer
        self._release_focus(list(self._rows.values()))
        if self._standby:
            layer, spare = self._standby
        else:
            layer, spare = self._make_layer(), []
        self._standby = old, [self._rows[i] for i in sorted(self._rows, reverse=True)]
        self._rows.clear()
        self._layer = layer
        layer.lower(old)
        self._swapping = True
        self._block = None
        return spare

    def _present(self):
        if not self._swapping or self._settling or not self._layer.winfo_ismapped():
            return
        # Tk maps a row frame before gridded/packed descendants. Drain
        # geometry work while the outgoing live layer is still on top.
        # Nested size notifications may refine the layout but never commit it.
        self._settling = True
        try:
            self.update_idletasks()
        finally:
            self._settling = False
        if self.winfo_exists() and self._swapping and self._layer.winfo_ismapped():
            self._layer.lift()
            self._standby[0].place_forget()
            self._swapping = False

    def refresh(self):
        self._job = None
        c = self.canvas
        if not self.winfo_ismapped() or self._width < 2:
            return
        h = c.winfo_height()
        if h < 2:
            return
        measured = self._measure()
        total = self._offset(self.count)
        region = (0, 0, self._width, max(h, total))
        if region != self._last_region:
            self._last_region = region
            c.configure(scrollregion=region)
            self._set_scrollbar(total > h)
        top = self._position(h, total)
        first = max(0, self._at(top) - self._overscan)
        if self._heights:
            stop = min(self.count, self._at(top + h - 1) + 1 + self._overscan)
        else:
            # A stable pool avoids creating a widget at partial-row boundaries.
            capacity = min(self.count, (h + self.row_height - 1) // self.row_height
                           + 1 + 2 * self._overscan)
            first = min(first, self.count - capacity)
            stop = first + capacity
        wanted = range(first, stop)
        changed = self._dirty or bool(self._changed)
        same = first == self._first and len(self._rows) == len(wanted)
        stage = (self._heights and not self._swapping and self._rows and wanted
                 and self._rows.keys().isdisjoint(wanted))
        if self._heights and self._viewport != top:
            if self._block and not stage:
                self._layer.place_configure(y=self._block[0] - top)
            self._viewport = top
        if not measured and not changed and same:
            self._seek = None
            self._present()
            return

        if stage:
            spare = self._stage()
        else:
            spare = [self._rows.pop(i) for i in sorted(self._rows, reverse=True) if i not in wanted]
            if spare:
                self._release_focus(spare)
        # Keep the native window small, even when total is millions of pixels.
        start, end = self._offset(first), self._offset(stop)
        span = max(16384, 3 * (end - start))
        origin = self._block[0] if self._block else 0
        if not (origin <= start and end <= origin + span):
            origin = max(0, start - span // 3)
        block = (origin, max(1, min(total - origin, span)))
        shifted = not self._block or origin != self._block[0]
        if block != self._block:
            if self._heights:
                self._layer.place(x=0, y=origin-top, relwidth=1, height=block[1])
            else:
                c.itemconfigure(self.window, height=block[1])
                c.coords(self.window, 0, origin)
            self._block = block
        dirty, updates = self._dirty, self._changed
        self._dirty, self._changed = False, set()
        for i in wanted:
            new = i not in self._rows
            if new:
                if spare:
                    row = spare.pop()
                else:
                    row = self._create_row(self._layer)
                    if row.master is not self._layer:
                        raise ValueError('create_row must return a child of the supplied parent')
                    if self._heights:
                        row.bind('<Configure>', self.schedule, add='+')
                self._rows[i] = row
            row = self._rows[i]
            if new or dirty or i in updates:
                self._bind_row(row, i)
            if new or shifted or measured:
                options = {} if self._heights else {'height': self.row_height}
                row.place(x=0, y=self._offset(i) - origin, relwidth=1, **options)
        for row in spare:
            row.destroy()
        self._first = first
        if not self.count and self._standby:
            self._standby[0].destroy()
            self._standby = None
            self._swapping = False
        if self._heights and (not same or changed or measured):
            # Reused widgets of the same height may not emit Configure.
            self.schedule()
        else:
            self._seek = None
