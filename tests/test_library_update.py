"""Integration checks for applications that import the installed library directly."""
import hashlib
import sys
import unittest
from pathlib import Path

import tkwebui as ui
import tkinter as tk
from tkinter import ttk


class LibraryUpdateTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.geometry('640x600')
        self.errors = []
        self.root.report_callback_exception = lambda kind, exc, tb: self.errors.append(exc)

    def tearDown(self):
        self.root.update_idletasks()
        self.assertEqual(self.errors, [])

    def test_existing_and_new_classic_controls(self):
        root = self.root
        text = tk.Text(root, height=2)
        text.pack(fill='x')
        text.insert('1.0', 'existing text')
        root.update()
        ui.apply_theme(root)

        class ApplicationList(tk.Listbox):
            pass

        items = ApplicationList(root, height=2)
        items.pack(fill='x')
        combo = ttk.Combobox(root, values=['first', 'second'])
        combo.pack()
        root.update()
        self.assertTrue(text.container.winfo_ismapped())
        self.assertEqual(text.get('1.0', 'end-1c'), 'existing text')
        self.assertTrue(items.container.winfo_ismapped())
        items.pack_forget()
        items.pack()
        items.insert('end', 'item')
        items.selection_set(0)
        self.assertEqual(items.curselection(), (0,))
        combo.set('editable')
        combo.focus_force()
        root.update()
        combo.event_generate('<F4>')
        root.update()
        self.assertTrue(combo._web_dropdown.winfo_ismapped())
        combo._web_dropdown.close()
        self.assertEqual(combo.get(), 'editable')
        menu = tk.Menu(root, tearoff=False)
        menu.add_command(label='Select')
        menu.tk_popup(root.winfo_rootx()+30, root.winfo_rooty()+30)
        root.update()
        self.assertTrue(menu._web_popup.winfo_ismapped())
        menu.unpost()
        menu.destroy()

    def test_generic_controls_share_layout(self):
        root = self.root
        ui.apply_theme(root)
        card = ui.Card(root, selected=True)
        card.pack()
        label = ttk.Label(card, text='Selected')
        label.pack()
        field = ui.PlaceholderEntry(root, placeholder='Search')
        field.pack()
        value = tk.DoubleVar(root, 50)
        progress = ui.TextProgress(root, variable=value)
        slider = ui.ProgressSlider(root, variable=value)
        progress.pack(fill='x')
        slider.pack(fill='x')
        root.update()
        self.assertEqual(str(label.cget('background')), ui.PALETTE['selected'])
        field.focus_force()
        root.update()
        self.assertFalse(field._placeholder.label.winfo_ismapped())
        for level in (0, 50, 100):
            value.set(level)
            root.update()
            self.assertAlmostEqual(progress.canvas.coords(progress._fill)[2],
                                   slider.coords(slider.thumb)[0], delta=1)

    @unittest.skipUnless(sys.platform == 'win32' and ui.native_active(), 'native Tk required')
    def test_active_runtime_is_reusable(self):
        ui.activate_native(strict=True)
        dll = Path(ui.native_info()['paths']['tk86t.dll'])
        self.assertEqual(hashlib.sha256(dll.read_bytes()).hexdigest(),
                         '265e96934f141397e102c336c3a40bab8c563451b167a1fe3cd763904281cff3')


if __name__ == '__main__':
    unittest.main()
