"""Exercise native ttk selection bindings and real ScrollArea dispatch (#11, #12)."""
import unittest

import tkwebui as ui
import tkinter as tk
from tkinter import font as tkfont, ttk


class ChoiceWheelTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda typ, exc, tb: self.errors.append(exc)
        self.root.geometry('540x300+100+100')
        ui.apply_theme(self.root)
        self.area = ui.ScrollArea(self.root)
        self.area.pack(fill='both', expand=True)

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def overflow(self):
        ttk.Frame(self.area.body, height=1200).pack()
        self.root.update()
        self.assertLess(self.area.canvas.yview()[1], 1)

    def wheel(self, widget, step):
        system = widget.tk.call('tk', 'windowingsystem')
        if system == 'x11':
            widget.event_generate('<Button-5>' if step > 0 else '<Button-4>')
        else:
            widget.event_generate('<MouseWheel>', delta=-step * (1 if system == 'aqua' else 120))
        self.root.update()

    def test_native_and_themed_combo_keep_wheel_inside_nested_areas(self):
        inner = ui.ScrollArea(self.area.body)
        inner.pack(fill='x')
        inner.canvas.configure(height=180)
        combos = []
        for cls in (ttk.Combobox, ui.ThemedCombobox):
            for state in ('normal', 'readonly'):
                combo = cls(inner.body, state=state, values=('a', 'b', 'c'))
                combo.pack()
                combos.append(combo)
        spacer = ttk.Frame(inner.body, height=900)
        spacer.pack()
        self.overflow()
        self.assertLess(inner.canvas.yview()[1], 1)
        for combo in combos:
            with self.subTest(combo=combo):
                combo.current(1)
                seen = []
                combo.bind('<<ComboboxSelected>>', lambda e: seen.append(e.widget.get()))
                for step in (1, 1, -1, -1, -1):
                    self.wheel(combo, step)
                self.assertEqual(seen, ['c', 'b', 'a'])
                self.assertEqual(inner.canvas.yview()[0], 0)
                self.assertEqual(self.area.canvas.yview()[0], 0)
        self.wheel(spacer, 1)
        self.assertGreater(inner.canvas.yview()[0], 0)

    def test_font_wheel_preserves_search_candidates_and_preview(self):
        self.root._tkwebui_font_families = ['Alpha', 'Beta', 'Beta Mono', 'Beta Sans', 'Gamma']
        picker = ui.FontPicker(self.area.body)
        picker.pack(fill='x')
        self.overflow()
        combo = picker.combo
        combo.set('bet')
        self.root.update()
        self.assertEqual(tuple(combo['values']), ('Beta', 'Beta Mono', 'Beta Sans'))
        combo.open_popup()
        combo.popup.choose(0)
        self.root.update()
        for step, name in [(1, 'Beta Mono'), (1, 'Beta Sans'), (-1, 'Beta Mono')]:
            self.wheel(combo, step)
            self.assertEqual(picker.family.get(), name)
            self.assertEqual(picker.preview_font.cget('family'), name)
            self.assertEqual(self.area.canvas.yview()[0], 0)
        combo.set('')
        self.assertEqual(tuple(combo['values']), tuple(picker.families))
        combo.set('mono')
        self.assertEqual(tuple(combo['values']), ('Beta Mono',))
        combo.current(0)
        self.wheel(combo, -1)
        self.assertEqual(picker.family.get(), 'Beta')

    def test_wheel_can_pass_first_eighty_fonts(self):
        families = [f'Font {i:03d}' for i in range(125)]
        families[95] = tkfont.nametofont('TkDefaultFont', root=self.root).actual('family')
        self.root._tkwebui_font_families = families
        picker = ui.FontPicker(self.root)
        picker.pack()
        self.root.update()
        self.assertIn(families[95], picker.combo['values'])
        self.assertLessEqual(len(picker.combo['values']), 80)
        self.wheel(picker.combo, -1)
        self.assertEqual(picker.family.get(), families[94])
        picker.family.set(families[78])
        for index in range(79, 83):
            self.wheel(picker.combo, 1)
            self.assertEqual(picker.family.get(), families[index])
        self.wheel(picker.combo, -1)
        self.assertEqual(picker.family.get(), families[81])


if __name__ == '__main__':
    unittest.main()
