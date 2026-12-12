"""Tcl binding, proxy, and lazy-theme helpers shared across TkWebUI."""
from contextlib import contextmanager
import sys
import tkinter as tk


def install_proxy(interpreter, path, callback, native, *, scoped=(), routed=None):
    """Replace Tcl command ``path`` with a proc that forwards to ``callback``.

    When ``routed`` is given, only those subcommands enter Python; every other
    subcommand is a native Tcl tailcall with zero Python overhead.
    """
    dispatch = native + '__bridge'

    def call(*args):
        try:
            return (0, callback(*args), ())
        except tk.TclError as error:
            info = interpreter.call('set', '::errorInfo')
            code = interpreter.call('set', '::errorCode')
            return (1, str(error), ('-code', 1, '-level', 0,
                                    '-errorinfo', info, '-errorcode', code))

    interpreter.createcommand(dispatch, call)
    words = lambda values: '[list ' + ' '.join(tk._stringify(value) for value in values) + ']'
    body = ''
    if routed is not None:
        body = 'if {[lindex $args 0] ni ' + words(routed) + '} {tailcall ' + tk._stringify(native) + ' {*}$args}\n'
    elif scoped:
        body = 'if {[lindex $args 0] in ' + words(scoped) + '} {tailcall ' + tk._stringify(native) + ' {*}$args}\n'
    body += ('lassign [' + tk._stringify(dispatch) + ' {*}$args] failed result options\n'
             'if {$failed} {return -options $options $result}\nreturn $result')
    interpreter.call('proc', path, 'args', body)
    return dispatch


def delete_callback(interpreter, dispatch):
    try:
        if interpreter.call('info', 'commands', dispatch):
            interpreter.deletecommand(dispatch)
    except tk.TclError:
        pass


_LAZY_THEME_CHANGED = r'''
namespace eval ::tkwebui {variable stale; array set stale {}; variable additive 0; variable other 0}
proc ::tkwebui::Deliver {root sweep} {
    variable stale
    set queue [list $root]
    while {[llength $queue]} {
        set next [list]
        foreach w $queue {
            if {![winfo exists $w]} {unset -nocomplain stale($w); continue}
            if {[winfo viewable $w]} {
                if {$sweep || [info exists stale($w)]} {
                    unset -nocomplain stale($w)
                    event generate $w <<ThemeChanged>>
                    if {![winfo exists $w]} continue
                }
            } elseif {$sweep} {
                set stale($w) 1
            }
            lappend next {*}[winfo children $w]
        }
        set queue $next
    }
}
proc ::ttk::ThemeChanged {} {
    set skip [expr {$::tkwebui::additive && !$::tkwebui::other}]
    set ::tkwebui::additive 0
    set ::tkwebui::other 0
    if {!$skip} {::tkwebui::Deliver . 1}
}
bind all <Map> {+if {[info exists ::tkwebui::stale(%W)]} {::tkwebui::Deliver %W 0}}
bind all <Destroy> {+unset -nocomplain ::tkwebui::stale(%W)}
'''


def install_lazy_theme_changed(interpreter):
    """Send ttk's <<ThemeChanged>> only to currently viewable widgets.

    Hidden cached pages, unselected tabs and withdrawn dialogs are marked stale
    and receive <<ThemeChanged>> lazily when mapped again. Additive-only style
    writes (new custom Card styles, etc.) skip the tree broadcast altogether.
    """
    if not interpreter.call('info', 'procs', '::tkwebui::Deliver'):
        interpreter.eval(_LAZY_THEME_CHANGED)


@contextmanager
def additive_styles(root):
    """Mark style creations in this block as additive-only (no tree broadcast)."""
    root = root._root()
    tk_interp = root.tk
    has_lazy = bool(tk_interp.call('info', 'procs', '::tkwebui::Deliver'))
    depth = getattr(root, '_tkwebui_additive_depth', 0)
    root._tkwebui_additive_depth = depth + 1
    try:
        yield
        if has_lazy and depth == 0:
            tk_interp.call('set', '::tkwebui::additive', 1)
    finally:
        root._tkwebui_additive_depth = max(0, getattr(root, '_tkwebui_additive_depth', 1) - 1)


def on_map(root, callback, *, once=False):
    """Call ``callback(widget)`` whenever any widget is mapped.

    With once=True only the first mapping of each widget runs the hook.
    All hooks share a single Tcl binding passing only the window path ``%W``,
    avoiding constructing a full 19-field tkinter Event object per hook per map.
    """
    root = root._root()
    hooks = getattr(root, '_tkwebui_map_hooks', None)
    if hooks is None:
        hooks = root._tkwebui_map_hooks = []

        def mapped(path):
            try:
                widget = root.nametowidget(path)
            except KeyError:  # Tcl-internal widget (e.g. combobox popdown)
                return
            attached = getattr(widget, '_tkwebui_attached', 0)
            widget._tkwebui_attached = len(hooks)
            for index, (hook, first_only) in enumerate(tuple(hooks)):
                if first_only and index < attached:
                    continue
                try:
                    hook(widget)
                except Exception:
                    root.report_callback_exception(*sys.exc_info())

        # Avoid a Python round trip on every remap of a cached page. Destroy
        # invalidates paths, including explicitly named and recreated children.
        root.tk.eval("""
            namespace eval ::tkwebui {variable seen; array set seen {}; variable every 0}
            proc ::tkwebui::mapped {callback w} {
                variable seen
                variable every
                if {$every || ![info exists seen($w)]} {
                    set seen($w) 1
                    $callback $w
                }
            }
            bind all <Destroy> {+unset -nocomplain ::tkwebui::seen(%W)}
        """)
        root.tk.call('bind', 'all', '<Map>', '+::tkwebui::mapped ' + root.register(mapped) + ' %W')
    if (callback, once) not in hooks:
        hooks.append((callback, once))
        if not once:
            root.tk.call('set', '::tkwebui::every', 1)
        root.tk.call('array', 'unset', '::tkwebui::seen')


def unbind(widget, sequence, funcid):
    """Remove one ``bind(..., add='+')`` handler and keep the others.

    Before Python 3.13, ``Misc.unbind(sequence, funcid)`` clears every script
    bound to ``sequence`` on that widget, silently breaking other components.
    """
    if not funcid:
        return
    try:
        script = str(widget.tk.call('bind', widget._w, sequence))
        prefix = 'if {"[' + funcid + ' '
        kept = [line for line in script.split('\n') if line.strip() and not line.startswith(prefix)]
        widget.tk.call('bind', widget._w, sequence, '\n'.join(kept))
    except tk.TclError:
        pass
    try:
        widget.deletecommand(funcid)
    except (tk.TclError, ValueError):
        pass
