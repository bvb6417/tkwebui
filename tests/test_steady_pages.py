"""Regressions for page lifetime, row reuse, visual state and legacy Tk."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import tkwebui as ui
import tkinter as tk
from tkinter import ttk

from tkwebui.tcl_bridge import on_map


class PageTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.geometry('810x455+80+80')
        self.errors = []
        self.root.report_callback_exception = lambda kind, exc, tb: self.errors.append(exc)
        self.addCleanup(self.root.destroy)

    def tearDown(self):
        self.root.update_idletasks()
        self.assertEqual(self.errors, [])

    def theme(self):
        ui.apply_theme(self.root)
        self.root.update()

    def test_revisit_hide_resize_and_reuse_path(self):
        self.theme()
        page = ui.ScrollArea(self.root)
        other = ui.ScrollArea(self.root)
        seen = []
        on_map(self.root, lambda w: seen.append(w), once=True)
        entry = ttk.Entry(page.body, name='field')
        entry.pack(fill='x')
        entry.insert(0, '保留')
        ttk.Frame(page.body, height=2000).pack(fill='x')
        page.show()
        self.root.update()
        page.canvas.yview_moveto(.3)
        self.root.update()
        saved = page.canvas.canvasy(0)
        other.show(page)
        self.root.update()
        self.assertFalse(entry.winfo_viewable())
        self.root.geometry('720x400')
        self.root.update()
        page.show(other)
        self.assertTrue(page.body.winfo_ismapped())
        self.root.update()
        self.assertEqual(entry.get(), '保留')
        self.assertAlmostEqual(page.canvas.canvasy(0), saved, delta=1)
        self.assertEqual(page.body.winfo_width(), page.canvas.winfo_width())
        self.assertEqual(seen.count(entry), 1)
        entry.destroy()
        replacement = ttk.Entry(page.body, name='field')
        replacement.pack()
        self.root.update()
        self.assertIn(replacement, seen)
        self.assertIn('TkWebUIInputFocus', replacement.bindtags())

    def test_prepare_geometry_no_duplicate_resize(self):
        self.theme()
        area = ui.ScrollArea(self.root)
        label = ttk.Label(area.body, text='中文说明 ' * 40)
        calls = []
        def wrap(e):
            calls.append(e.width)
            label.configure(wraplength=e.width)
        label.bind('<Configure>', wrap)
        label.pack(fill='x')
        area.prepare(810, 455)
        area.pack(fill='both', expand=True)
        self.root.update()
        self.assertTrue(calls)
        self.assertEqual(calls[-1], area.canvas.winfo_width())
        self.assertLessEqual(len(calls), 3)
        label.pack_forget()
        self.root.update()
        self.assertFalse(area.bar.winfo_manager())

    def test_cleanup_does_not_retain_binding_commands(self):
        self.theme()
        area = ui.ScrollArea(self.root)
        entry = ui.PlaceholderEntry(area.body, placeholder='名称')
        entry.pack()
        area.show()
        self.root.update()
        before = len(self.root._tclCommands)
        for _ in range(5):
            tmp = ui.ScrollArea(self.root)
            ui.PlaceholderEntry(tmp.body, placeholder='搜索').pack()
            tmp.destroy()
        self.assertEqual(len(self.root._tclCommands), before)

    def test_row_pool_large_jump_edit_reload(self):
        self.theme()
        values = {}
        def make(parent):
            return ttk.Entry(parent)
        def attach(row, index):
            if index not in values:
                values[index] = tk.StringVar(self.root, str(index))
            row.configure(textvariable=values[index])
        area = ui.VirtualRows(self.root, count=10000, row_height=52, create_row=make, bind_row=attach)
        area.show()
        self.root.update()
        pool = set(area._rows.values())
        self.assertLess(len(pool), 20)
        editor = area._rows[0]
        editor.focus_force()
        editor.insert('end', '已编辑')
        self.root.update()
        area.see(9999)
        self.root.update()
        self.assertEqual(pool, set(area._rows.values()))
        self.assertIsNot(self.root.focus_get(), editor)
        self.assertEqual(area._rows[9999].get(), '9999')
        self.assertTrue(area._rows[9999].winfo_viewable())
        area.see(0)
        self.root.update()
        self.assertEqual(area._rows[0].get(), '0已编辑')
        area.reload(0)
        self.root.update()
        self.assertFalse(area._rows)
        self.assertFalse(area.bar.winfo_manager())
        area.reload(3)
        self.root.update()
        self.assertEqual(list(area._rows), [0, 1, 2])
        with self.assertRaises(IndexError):
            area.see(3)

    def test_card_recycles_tags_text_hit_and_selection(self):
        self.theme()
        hits = []
        card = ui.CardList(self.root, lambda key, action, *xy: hits.append((key, action)))
        card.pack(fill='both', expand=True)
        rows = [dict(id=i, name=f'名称{i}', tag='标签'*80, detail='说明'*120,
                     mark=str(i%10), color='#123456') for i in range(1000)]
        card.set_rows(rows, 0)
        self.root.update()
        c = card.canvas
        original = set(c.find_all())
        card._hover_target = (0, 1)
        card.paint_hover()
        c.yview_moveto(.5)
        self.root.update()
        self.assertGreater(len(original.intersection(c.find_all())), 50)
        i = int(c.canvasy(0) // (card.row_height + card.gap)) + 1
        card.set_active(i)
        self.root.update()
        g = card.items[i]
        self.assertEqual(c.itemcget(g['name'], 'text'), f'名称{i}')
        self.assertIn('使用中', c.itemcget(g['status'], 'text'))
        self.assertIn(f'row:{i}', c.gettags(g['actions'][1]))
        self.assertNotIn('row:0', c.gettags(g['actions'][1]))
        self.assertLess(c.bbox(g['detail'])[2], c.bbox(g['status'])[0])
        x, y = c.coords(g['actions'][1])
        xy = dict(x=round(x), y=round(y - c.canvasy(0)))
        c.event_generate('<Motion>', **xy)
        c.event_generate('<ButtonPress-1>', **xy)
        c.event_generate('<ButtonRelease-1>', **xy)
        self.root.update()
        self.assertEqual(hits, [(i, 'edit')])
        card.set_rows([], None)
        self.root.update()
        self.assertFalse(card.items)
        self.assertFalse(card.bar.winfo_manager())

    def test_table_filter_and_page_selection(self):
        self.theme()
        table = ui.DataTable(self.root, columns=['名称', '省份'], page_size=2,
                             rows=[('a', '江苏'), ('b', '上海'), ('c', '江苏'), ('d', '上海')])
        table.pack(fill='both', expand=True)
        self.root.update()
        table._select_page(None)
        table.goto_page(1)
        table.tree.selection_add('2')
        table.filter_column('1', '江苏')
        table.search('C')
        self.root.update()
        self.assertEqual(table.get_rows('filtered'), [['c', '江苏']])
        self.assertEqual(len(table.get_rows('selected')), 3)
        table.set_rows([('a', '江苏')])
        self.assertEqual(table.get_rows('selected'), [])

    def test_classic_existing_future_and_opt_in_options(self):
        root = self.root
        entry = tk.Entry(root, foreground='#123456')
        entry.insert(0, '保留')
        entry.pack()
        root.update()
        self.theme()
        self.assertEqual(entry.get(), '保留')
        self.assertEqual(str(entry['foreground']), '#123456')
        self.assertEqual(str(entry['highlightcolor']), ui.PALETTE['accent'])
        val = tk.IntVar(root, 0)
        check = tk.Checkbutton(root, text='启用', variable=val)
        check.pack()
        radio = tk.Radiobutton(root, variable=val, value=3)
        radio.pack()
        custom = tk.Checkbutton(root, width=14, text='宽度')
        custom.pack()
        button = tk.Button(root, background='#aabbcc')
        button.pack()
        spin = tk.Spinbox(root, from_=1, to=5)
        spin.pack()
        root.update()
        check.invoke()
        self.assertEqual(val.get(), 1)
        radio.invoke()
        self.assertEqual(val.get(), 3)
        self.assertTrue(str(check.cget('selectimage')))
        self.assertFalse(str(custom.cget('image')))
        self.assertEqual(str(button.cget('background')), '#aabbcc')
        self.assertEqual(str(spin.cget('relief')), 'flat')

    def test_classic_defaults_can_be_disabled(self):
        before = tk.Checkbutton(self.root)
        ui.apply_theme(self.root, classic_defaults=False)
        after = tk.Checkbutton(self.root)
        after.pack()
        self.root.update()
        self.assertEqual(str(before['background']), str(after['background']))
        self.assertFalse(str(after['image']))

    def test_progress_gradient_and_image_first_layout(self):
        self.theme()
        progress = ui.TextProgress(self.root, maximum=200, value=100)
        progress.pack(fill='x')
        slider = ui.ProgressSlider(self.root, state='disabled')
        slider.pack(fill='x')
        picker = ui.ColorPicker(self.root)
        picker.pack(fill='x')
        self.root.update_idletasks()
        self.assertEqual(progress.canvas.itemcget(progress._label, 'text'), '50%')
        slider._key_set(100)
        self.assertEqual(slider.get(), 0)
        photo = picker._gradient
        self.assertIsNotNone(photo)
        picker.set_color('#ff0000')
        self.root.update_idletasks()
        self.assertIs(picker._gradient, photo)
        self.assertEqual(photo.get(photo.width()-1, 0), (255, 0, 0))
        self.assertEqual(photo.get(0, photo.height()-1), (0, 0, 0))
        picker.destroy()
        viewer = ui.ImageViewer(self.root, height=120)
        viewer.pack(fill='x')
        source = tk.PhotoImage(master=self.root, width=10, height=10)
        source.put('#123456', to=(0, 0, 10, 10))
        viewer.set_image(source)
        self.root.update_idletasks()
        self.assertIsNotNone(viewer._display)
        viewer.set_zoom(1)
        done = tk.BooleanVar(self.root)
        self.root.after(60, done.set, True)
        self.root.wait_variable(done)
        self.assertEqual(viewer._display.get(2, 2), (18, 52, 86))
        self.assertIs(viewer._source, viewer._display)
        viewer.clear()
        self.assertIsNone(viewer._rendered_size)

    @unittest.skipUnless(sys.platform == 'win32' and ui.native_active(), 'bundled Tk required')
    def test_rich_text_restore_and_embedded_widget_lifetime(self):
        import ctypes
        self.theme()
        text = tk.Text(self.root, relief='flat', height=10, padx=4, pady=3)
        text.pack(fill='both', expand=True)
        photo = tk.PhotoImage(master=self.root, width=14, height=14)
        photo.put('#087dff', to=(0, 0, 14, 14))
        text.insert('end', '标题')
        text.image_create('end', image=photo)
        child = ttk.Label(text, text='内嵌表格')
        text.window_create('end', window=child)
        text.insert('end', '正文')
        self.root.update()
        before = ui.native_stats(self.root)
        self.root.iconify()
        self.root.update()
        self.root.deiconify()
        self.root.update()
        after = ui.native_stats(self.root)
        self.assertGreater(after['rich_text_paint']['count'], before['rich_text_paint']['count'])
        self.assertEqual(after['restore_staged'], after['restore_presented'])
        self.assertTrue(child.winfo_viewable())
        self.root.iconify()
        self.root.update()
        photo.put('#159576', to=(0, 0, 14, 14))
        text.insert('end', '追加')
        child.configure(text='新表格')
        self.root.deiconify()
        self.root.update()
        self.assertTrue(text.get('1.0', 'end-1c').endswith('正文追加'))
        self.assertEqual(child.cget('text'), '新表格')
        self.assertTrue(child.winfo_viewable())
        flag = ctypes.c_uint(0)
        hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
        hr = ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(flag), 4)
        if hr == 0:
            self.assertEqual(flag.value & 1, 0)

    def test_card_surfaces_bounded_and_reused(self):
        self.theme()
        card = ui.CardList(self.root, lambda *args: None)
        card.pack(fill='both', expand=True)
        rows = [dict(id=i, name=f'条目{i}', tag='归档', detail=f'备注{i}',
                     mark='示', color='#123456') for i in range(100)]
        card.set_rows(rows, 0)
        for width in range(670, 885, 27):
            self.root.geometry(f'{width}x445')
            self.root.update()
            self.assertLessEqual(len(card._surfaces), 4)
            self.assertIs(card.items[1]['image'], card.items[2]['image'])
            self.assertIsNot(card.items[0]['image'], card.items[1]['image'])
            self.assertEqual(card.items[0]['image'].width(), card.canvas.winfo_width()-2)
        card.set_active(2)
        self.root.update()
        self.assertIs(card.items[0]['image'], card.items[1]['image'])
        self.assertNotEqual(card.items[2]['image'].get(28, 28), card.items[0]['image'].get(28, 28))

    def test_tooltip_only_reacts_to_its_host_geometry(self):
        self.theme()
        button = ttk.Button(self.root, text='提示')
        button.pack()
        tip = ui.Tooltip(button, '说明', delay=2000)
        self.root.update()
        tip.schedule()
        button.event_generate('<Configure>', width=200, height=42)
        self.assertIsNotNone(tip.job)
        self.root.event_generate('<Configure>', width=800, height=400)
        self.assertIsNone(tip.job)

    @unittest.skipUnless(sys.platform == 'win32' and ui.native_active(), 'bundled Tk required')
    def test_move_expose_selection_and_state(self):
        self.theme()
        area = ui.ScrollArea(self.root)
        area.pack(fill='both', expand=True)
        value = tk.StringVar(self.root, '初始值')
        field = ttk.Entry(area.body, textvariable=value)
        field.pack(fill='x')
        ttk.Frame(area.body, height=2000).pack(fill='x')
        events = []
        field.bind('<Expose>', lambda e: events.append(e.serial), add='+')
        self.root.update()
        events.clear()
        area.canvas.yview_moveto(.65)
        self.root.update()
        value.set('离屏更新')
        field.state(['disabled'])
        self.root.update()
        area.canvas.yview_moveto(0)
        self.root.update()
        self.assertTrue(events)
        self.assertTrue(field.instate(['disabled']))
        self.assertEqual(field.get(), '离屏更新')
        field.state(['!disabled'])
        field.selection_range(0, 2)
        field.event_generate('<Expose>')
        self.root.update()
        self.assertTrue(field.selection_present())

    def test_catalogue_icons_are_not_blank(self):
        self.theme()
        import gallery
        for name in {v[2] for v in gallery.NAVIGATION + gallery.BOTTOM}:
            image = ui.icon(self.root, name)
            self.assertTrue(any(not image.transparency_get(x, y)
                                for x in range(20) for y in range(20)), name)


if __name__ == '__main__':
    unittest.main()
