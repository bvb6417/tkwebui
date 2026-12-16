"""Real Tk lifetime tests; compatibility mode emulates CPython's binding cleanup.

Run: python -m unittest discover -s tests -p test_choice_popup_lifetime.py -v
The compatibility tests are NOT evidence of reproduction on a newer Python.
"""
import re
import sys
import unittest
from unittest.mock import patch

import tkwebui as ui
import tkinter as tk
from tkinter import ttk


def auto_deleting_unbind_class(self, class_name, sequence):
    """CPython main's _unbind/_delete_bind_commands semantics on older Python.

    https://github.com/python/cpython/blob/main/Lib/tkinter/__init__.py
    Delete bind-script callbacks through the receiver, then clear the binding.
    This deliberately preserves its ownership behavior, including root dispatch.
    """
    self = self._root()
    what = ('bind', class_name, sequence)
    for line in self.tk.call(what).split('\n'):
        match = re.fullmatch(r'if \{"\[([^ ]+) .*\]" == "break"\} break', line)
        if match:
            try:
                self.deletecommand(match[1])
            except tk.TclError:
                pass
    self.tk.call(*what, '')



class PopupLifetimeTests(unittest.TestCase):
    emulate_new_cleanup = False

    def setUp(self):
        if self.emulate_new_cleanup:
            shim = patch.object(tk.Misc, 'unbind_class', auto_deleting_unbind_class)
            shim.start()
            self.addCleanup(shim.stop)
        self.root = tk.Tk()
        self.root.geometry('600x400+20+20')
        self.errors = []
        self.root.report_callback_exception = lambda *args: self.errors.append(args[1])
        ui.apply_theme(self.root)
        self.combo = ui.ThemedCombobox(self.root, values=('one', 'two'), state='readonly')
        self.combo.pack()
        self.root.update()
        self.addCleanup(lambda: self.root.destroy())

    def open(self, widget=None):
        widget = widget or self.combo
        widget.event_generate('<ButtonPress-1>', x=5, y=5)
        self.root.update()
        popup = self.root._choice_popup
        self.assertIsNotNone(popup)
        self.assertTrue(popup.winfo_exists())
        return popup

    def outside(self, popup):
        popup.event_generate('<ButtonPress-1>', x=-10, y=-10)
        self.root.update()

    def assert_closed(self, popup, commands):
        self.assertEqual(self.errors, [])
        self.assertFalse(popup.winfo_exists())
        self.assertIsNone(self.root._choice_popup)
        self.assertIsNone(self.root.grab_current())
        for command in commands:
            self.assertFalse(self.root.tk.call('info', 'commands', command), command)

    def commands(self, widget):
        return list(widget._tclCommands or ()) + [c for child in widget.children.values() for c in self.commands(child)]

    def test_outside_repeat_and_host_binding(self):
        seen = []
        binding = self.root.bind('<Configure>', lambda event: seen.append(event.widget), add='+')
        original = self.root.bind('<Configure>')
        for _ in range(10):
            popup = self.open()
            commands = self.commands(popup)
            popup.defer_focus_check(None)
            self.outside(popup)
            self.assert_closed(popup, commands)
            popup.close()  # idempotent
            self.assertEqual(self.root.bind('<Configure>').strip(), original.strip())
            self.assertTrue(self.root.tk.call('info', 'commands', binding))

    def test_selection(self):
        selected = []
        self.combo.bind('<<ComboboxSelected>>', lambda _: selected.append(self.combo.get()))
        popup = self.open()
        commands = self.commands(popup)
        popup.rows[1].invoke()
        self.root.update()
        self.assertEqual(selected, ['two'])
        self.assert_closed(popup, commands)

    def test_escape(self):
        popup = self.open()
        commands = self.commands(popup)
        popup.event_generate('<Escape>')
        self.root.update()
        self.assert_closed(popup, commands)

    def test_plain_ttk_combobox(self):
        combo = ttk.Combobox(self.root, values=('a', 'b'), state='readonly')
        combo.pack()
        self.root.update()
        popup = self.open(combo)
        commands = self.commands(popup)
        self.outside(popup)
        self.assert_closed(popup, commands)

    def test_dropdown(self):
        dropdown = ui.Dropdown(self.root, ('a', 'b'))
        dropdown.pack()
        self.root.update()
        dropdown.invoke()
        popup = self.root._choice_popup
        commands = self.commands(popup)
        self.outside(popup)
        self.assert_closed(popup, commands)

    def test_destroy_parent(self):
        popup = self.open()
        commands = self.commands(popup)
        self.root.destroy()
        self.root.destroy = lambda: None
        self.assertEqual(self.errors, [])
        for command in commands:
            self.assertFalse(self.root.tk.call('info', 'commands', command), command)
        self.root.destroy = lambda: None


    def test_placeholder_owner_destroy(self):
        entry = ui.PlaceholderEntry(self.root, placeholder='hint')
        entry.pack()
        self.root.update()
        commands = self.commands(entry)
        entry.destroy()
        self.assertEqual(self.errors, [])
        for command in commands:
            self.assertFalse(self.root.tk.call('info', 'commands', command))

    def test_tooltip_toplevel_destroy(self):
        host = tk.Toplevel(self.root)
        button = ttk.Button(host, text='tip')
        button.pack()
        ui.Tooltip(button, 'tip')
        self.root.update()
        commands = self.commands(host)
        host.destroy()
        self.assertEqual(self.errors, [])
        for command in commands:
            self.assertFalse(self.root.tk.call('info', 'commands', command))

    @unittest.skipUnless(sys.platform == 'win32', 'Windows chrome')
    def test_chrome_detach(self):
        toolbar = ttk.Frame(self.root)
        toolbar.pack()
        chrome = ui.WindowChrome(self.root, toolbar)
        self.root.update()
        commands = [command for _, command in chrome._host_bindings]
        chrome.detach()
        chrome.detach()
        self.assertEqual(self.errors, [])
        for command in commands:
            self.assertFalse(self.root.tk.call('info', 'commands', command))


class AutoDeletingBindingTests(PopupLifetimeTests):
    emulate_new_cleanup = True


if __name__ == '__main__':
    unittest.main()
