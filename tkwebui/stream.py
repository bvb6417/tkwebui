"""Buffered output for ordinary Tk Text and TkWebUI RoundedText widgets."""
import os
import tkinter as tk

from .tcl_bridge import unbind


class TextStream:
    """Coalesce plain text updates at Tk idle, without taking keyboard focus.

    Use write() for fragments or set() for complete snapshots. Methods run
    on the Tk thread. Reading the widget immediately requires flush().
    When follow is true, only a reader already at the end follows new output.
    """
    def __init__(self, widget, *, follow=False):
        if not isinstance(widget, tk.Text):
            raise TypeError('TextStream requires a tkinter.Text widget')
        self.widget = widget
        self.follow = bool(follow)
        self._parts = []
        self._snapshot = False
        self._job = None
        self.closed = False
        self._destroy = widget.bind('<Destroy>', self._destroyed, add='+')

    def _queue(self, text, snapshot):
        if self.closed:
            raise ValueError('closed TextStream')
        if not isinstance(text, str):
            raise TypeError('expected str')
        if snapshot:
            if self.widget.image_names() or self.widget.window_names():
                raise ValueError('set() requires plain text; use write() to append to rich text')
            self._parts.clear()
            self._snapshot = True
        elif not text:
            return
        self._parts.append(text)
        if self._job is None:
            self._job = self.widget.after_idle(self._commit)

    def write(self, text):
        """Append a fragment, returning the number of characters accepted."""
        self._queue(text, False)
        return len(text)

    def set(self, text):
        """Replace pending output with a full plain-text snapshot."""
        self._queue(text, True)

    def flush(self):
        if self._job is not None:
            self.widget.after_cancel(self._job)
            self._commit()

    def _commit(self):
        self._job = None
        target = self.widget
        snapshot, self._snapshot = self._snapshot, False
        value = ''.join(self._parts)
        self._parts.clear()
        start = None
        if snapshot:
            if target.image_names() or target.window_names():
                raise ValueError('embedded content changed before flush')
            previous = target.get('1.0', 'end-1c')
            if previous == value:
                return
            if value.startswith(previous):
                value = value[len(previous):]
            else:
                # Keep unchanged lines and any native selection or tags
                # within them. An arbitrary correction can split a line.
                common = os.path.commonprefix((previous, value))
                start = '1.0 + %d chars' % len(common)
                value = value[len(common):]
        follow = self.follow and target.yview()[1] >= 1.0
        readonly = str(target.cget('state')) == 'disabled'
        if readonly:
            tk.Widget.configure(target, state='normal')
        try:
            if start is None:
                target.insert('end', value)
            else:
                target.replace(start, 'end-1c', value)
        finally:
            if readonly:
                tk.Widget.configure(target, state='disabled')
        if follow:
            target.yview_moveto(1.0)

    def close(self):
        """Flush and detach this writer. The Text itself remains usable."""
        if not self.closed:
            self.flush()
            self.closed = True
            unbind(self.widget, '<Destroy>', self._destroy)

    def _destroyed(self, event):
        if event.widget is self.widget:
            self.closed = True
            if self._job is not None:
                self.widget.after_cancel(self._job)
                self._job = None
            self._parts.clear()
