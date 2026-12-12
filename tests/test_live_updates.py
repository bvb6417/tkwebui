"""Cross-application regressions: no workbench code or data required."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tkwebui as ui
from tkwebui.virtual import _HeightIndex
import tkinter as tk
from tkinter import ttk


class IndexTests(unittest.TestCase):
    def test_sparse_prefixes_and_lookup(self):
        rng = random.Random(82)
        sizes = []
        index = _HeightIndex(0, 50)
        for n in (1, 40, 90, 1024, 511, 513, 24, 0, 64):
            sizes = sizes[:n] + [50] * max(0, n-len(sizes))
            index.resize(n)
            for _ in range(n // 3 + bool(n)):
                i = rng.randrange(n)
                sizes[i] = rng.randrange(2, 146)
                index.set(i, sizes[i])
            y = 0
            for i, h in enumerate(sizes):
                self.assertEqual(index.offset(i), y)
                self.assertEqual(index.at(y), i)
                self.assertEqual(index.at(y+h-1), i)
                y += h
            self.assertEqual(index.offset(n), y)
            self.assertEqual(index.at(y), n)


class WidgetTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.geometry('820x510+100+100')
        self.errors = []
        self.root.report_callback_exception = lambda _, exc, tb: self.errors.append(exc)
        ui.apply_theme(self.root)
        self.root.update()
        self.addCleanup(self.root.destroy)

    def tearDown(self):
        self.root.update()
        self.assertFalse(self.errors, self.errors)

    def mount(self, widget):
        widget.pack(fill='both', expand=True)
        self.root.update()
        return widget

    def test_rows_jump_resize_append_and_invalidate(self):
        calls = []
        edits = {}
        def make(parent):
            return ttk.Frame(parent)
        def bind(row, i):
            row.configure(height=edits.get(i, 28 + 13*(i%6)))
            row.record = i
            calls.append(i)
        view = ui.VirtualRows(self.root, row_height=54, count=100000, variable_height=True,
                              create_row=make, bind_row=bind)
        view.see(99999)
        self.mount(view)
        self.assertIn(99999, view.visible_range())
        for i in [0, 55042, 199, 99999, 42]:
            view.see(i)
            self.root.update()
            self.assertIn(i, view.visible_range())
            for j in view.visible_range():
                row = view._rows[j]
                self.assertEqual(row.record, j)
                self.assertEqual(row.winfo_height(), 28 + 13*(j%6))
                self.assertEqual(row.winfo_rooty()-view.canvas.winfo_rooty(),
                                 view._heights.offset(j)-view.canvas.canvasy(0))
        self.assertLess(len(view.body.winfo_children()), 30)
        self.assertLess(len(calls), 160)
        self.assertLess(len(view._heights.sizes), 160)
        top = view.visible_range().start
        y = view._rows[top].winfo_rooty()
        calls.clear()
        edits[top-1] = 147
        view.invalidate(top-1)
        self.root.update()
        self.assertEqual(calls, [top-1])
        self.assertEqual(view._rows[top].winfo_rooty(), y)
        calls.clear()
        view.set_count(120000)
        self.root.update()
        self.assertFalse(calls)
        self.assertEqual(view.visible_range().start, top)
        self.root.geometry('660x400')
        self.root.update()
        self.assertEqual(view.visible_range().start, top)
        view.set_count(0)
        self.root.update()
        self.assertEqual(len(view.visible_range()), 0)
        self.assertFalse(view.bar.winfo_manager())
        view.reload(3)
        self.root.update()
        self.assertEqual(list(view.visible_range()), [0,1,2])
        with self.assertRaises(IndexError):
            view.invalidate(3)

    def test_rapid_jumps_reuse_two_layers_and_latest_request_wins(self):
        def bind(row, i):
            row.configure(text=f'记录 {i}' + '\n附注' * (i%4))
        area = self.mount(ui.VirtualRows(self.root, count=100000, row_height=68,
                           variable_height=True, create_row=lambda p: ttk.Label(p), bind_row=bind))
        for index in (99999, 30, 88000, 2000, 0, 77, 83000):
            area.see(index)
            self.root.update()
            self.assertFalse(area._swapping)
            self.assertIn(index, area.visible_range())
            self.assertLessEqual(len(area.body.winfo_children()),2)
            self.assertEqual(sum(bool(w.winfo_ismapped()) for w in area.body.winfo_children()),1)
            self.assertLess(sum(len(w.winfo_children()) for w in area.body.winfo_children()),70)
        area.see(15)
        area.see(1080)
        area.see(4040)
        self.root.update()
        self.assertIn(4040, area.visible_range())
        self.assertFalse(area._swapping)
        area.set_count(0)
        self.root.update()
        area.set_count(12000)
        area.see(4000)
        self.root.update()
        self.assertIn(4000,area.visible_range())

    def test_nested_children_ready_before_revealing_rows(self):
        exposed = []
        def make(parent):
            row = ttk.Frame(parent)
            body = ttk.Frame(row)
            body.grid(row=0, column=0)
            row.title = ttk.Label(body, text='标题')
            row.title.pack()
            row.detail = ttk.Label(body)
            row.detail.pack()
            return row
        def bind(row, i):
            row.detail.configure(text='第 %d 条' % i + '\n详细信息' * (i % 3))
        area = self.mount(ui.VirtualRows(self.root, count=5000, row_height=70,
                          variable_height=True, create_row=make, bind_row=bind))
        def track(layer):
            lift = layer.lift
            def show(*args):
                exposed.append(all(r.title.winfo_ismapped() and r.detail.winfo_ismapped()
                                   for r in area._rows.values()))
                return lift(*args)
            layer.lift = show
        track(area._layer)
        area.see(4999)
        self.root.update()
        track(area._layer)
        for i in [0, 4999, 0, 4999]:
            area.see(i)
            self.root.update()
        self.assertEqual(exposed, [True]*4)

    def test_wrapped_rows_keep_reading_position(self):
        def make(parent):
            label = ttk.Label(parent, padding=5)
            def wrap(event):
                width = max(50, event.width-14)
                if str(label['wraplength']) != str(width):
                    label.configure(wraplength=width)
            label.bind('<Configure>', wrap)
            return label
        def bind(label, i):
            label.configure(text=f'{i} ' + ('可变高度 ' * (4 + (i % 4) * 12)))
        area = self.mount(ui.VirtualRows(self.root, count=8000, row_height=70,
                          variable_height=True, create_row=make, bind_row=bind))
        area.see(399)
        self.root.update()
        first = area.visible_range().start
        self.root.geometry('405x480')
        self.root.update()
        self.assertEqual(first, area.visible_range().start)
        indices = list(area.visible_range())
        for i in indices[1:]:
            prev = area._rows[i-1]
            self.assertEqual(prev.winfo_rooty() + prev.winfo_height(), area._rows[i].winfo_rooty())

    def test_scrollarea_prepend_preserves_pixel(self):
        area = ui.ScrollArea(self.root)
        items = []
        for i in range(32):
            w = ttk.Frame(area.body, height=52)
            w.pack(fill='x')
            items.append(w)
        self.mount(area)
        area.canvas.yview_moveto(.45)
        self.root.update()
        y = items[15].winfo_rooty()
        with area.preserve_view(items[15]):
            ttk.Frame(area.body, height=220).pack(fill='x', before=items[0])
        self.root.update()
        self.assertEqual(items[15].winfo_rooty(), y)
        with self.assertRaises(ValueError):
            with area.preserve_view(self.root):
                pass

    def test_stream_coalescing_selection_readonly_and_follow(self):
        for cls in (tk.Text, ui.RoundedText):
            field = self.mount(cls(self.root, state='disabled', wrap='none'))
            stream = field.stream if cls is ui.RoundedText else ui.TextStream(field)
            stream.set('首行内容\n')
            for i in range(250):
                stream.write(f'{i}\n')
            self.assertEqual(field.get('1.0', 'end-1c'), '')
            stream.flush()
            self.root.update()
            self.assertEqual(str(field['state']), 'disabled')
            self.assertEqual(field.get('1.0', '1.end'), '首行内容')
            field.tag_add('sel', '1.0','1.2')
            field.yview_moveto(.35)
            self.root.update()
            top = field.index('@0,0')
            stream.follow = True
            stream.write('追加行\n'*50)
            self.root.update()
            self.assertEqual(field.index('@0,0'),top)
            self.assertEqual(field.get('sel.first','sel.last'),'首行')
            field.yview_moveto(1)
            self.root.update()
            stream.write('末尾\n'*10)
            self.root.update()
            self.assertAlmostEqual(field.yview()[1], 1.0)
            stream.write('丢弃')
            stream.set('首行内容\n新正文')
            stream.write('追加')
            self.root.update()
            self.assertEqual(field.get('1.0','end-1c'),'首行内容\n新正文追加')
            self.assertEqual(field.get('sel.first','sel.last'),'首行')
            stream.close()
            with self.assertRaises(ValueError):
                stream.write('结束')
            field.destroy()

    def test_stream_corrections_unicode_embeds_destroy(self):
        field = self.mount(ui.RoundedText(self.root))
        stream = field.stream
        stream.set('测试🚲甲')
        stream.flush()
        stream.set('测试🚲乙')
        stream.flush()
        self.assertEqual(field.get('1.0','end-1c'), '测试🚲乙')
        stream.set('')
        stream.flush()
        self.assertEqual(field.get('1.0','end-1c'), '')
        child = ttk.Label(field, text='嵌入')
        field.window_create('end', window=child)
        with self.assertRaises(ValueError):
            stream.set('拒绝覆盖控件')
        stream.write('追加')
        stream.flush()
        self.assertTrue(child.winfo_exists())
        stream.write('销毁时取消')
        field.destroy()
        self.root.update()
        self.assertTrue(stream.closed)

    def test_incremental_table_matches_full_refresh(self):
        table = self.mount(ui.DataTable(self.root, columns=['名称','分组'], page_size=4,
                          rows=[('9','A'), ('2','B'), ('','A'), ('7','A'), ('7','A')]))
        table.tree.selection_set('3')
        table.tree.focus('3')
        table.tree.item('3', tags=('custom',))
        table.insert_row(('11','B'))
        self.assertEqual(table.tree.focus(), '3')
        self.assertEqual(table.tree.item('3', 'tags'), ('custom',))
        for reverse in (False, True):
            table.sort_by('0',reverse)
            table.goto_page(1)
            for text in ('7','3','20','','abc','xx2'):
                table.insert_row((text,'A'))
                order = list(table.tree.get_children())
                ids = [r['id'] for r in table.filtered]
                table.refresh()
                self.assertEqual(order,list(table.tree.get_children()))
                self.assertEqual(ids,[r['id'] for r in table.filtered])
                self.assertEqual(table.selected,{'3'})
        table.filter_column('1','A')
        table.query.set('z')
        table.extend_rows([('z','B'),('Z','A')])
        self.assertEqual(table.get_rows('filtered'),[['Z','A']])
        n = len(table.records)
        with self.assertRaises(ValueError):
            table.extend_rows([('ok','A'),('not ok',)])
        self.assertEqual(len(table.records), n)
        self.assertEqual(table.extend_rows([]), [])

    def test_spreadsheet_visible_dirty_cells_selection_and_undo(self):
        sheet=self.mount(ui.Spreadsheet(self.root, rows=2500, columns=10))
        sheet.select_all()
        sheet.set_cell(0,0,'一')
        sheet.set_cell(2400,1,'二')
        self.root.update()
        def visible_text(i,j):
            item=sheet._cell_pool[sheet._cell_map[i,j]][1]
            return sheet.canvas.itemcget(item,'text')
        self.assertEqual(visible_text(0,0),'一')
        self.assertLessEqual(len(sheet._drawn_selection),len(sheet._cell_map))
        sheet.see(2400,1)
        self.root.update()
        self.assertEqual(visible_text(2400,1),'二')
        sheet.undo()
        self.root.update()
        self.assertEqual(visible_text(2400,1),'')
        sheet.redo()
        self.root.update()
        self.assertEqual(visible_text(2400,1),'二')
        sheet.set_cell(2505,11,'扩容')
        sheet.see(2505,11)
        self.root.update()
        self.assertEqual(visible_text(2505,11),'扩容')

    def test_card_model_update_keeps_position_and_hits(self):
        rows=[dict(id=i, name=f'行{i}', detail='信息',mark='行',color='#164dc0') for i in range(2000)]
        cards=self.mount(ui.CardList(self.root,lambda *args:None))
        cards.set_rows(rows, 1)
        self.root.update()
        cards.yview('moveto',.45)
        self.root.update()
        c=cards.canvas
        i=int(c.canvasy(0)//(cards.row_height+cards.gap))
        y=c.canvasy(0) - i*(cards.row_height+cards.gap)
        old_items=set(c.find_all())
        rows[i].update(name='新数据',mark='新',color='#229955')
        cards.set_rows([dict(rows[0],id=-1)]+rows, i)
        self.root.update()
        self.assertAlmostEqual(y, c.canvasy(0)-(i+1)*(cards.row_height+cards.gap),delta=1)
        self.assertEqual(set(c.find_all()),old_items)
        g=cards.items[i+1]
        self.assertEqual(c.itemcget(g['name'],'text'),'新数据')
        self.assertEqual(c.itemcget(g['mark'],'text'),'新')
        self.assertEqual(c.itemcget(g['mark'],'fill'),'#229955')
        self.assertIn(f'row:{i+1}', c.gettags(g['actions'][0]))
        cards.set_rows([],None)
        self.root.update()
        self.assertFalse(cards.items)


if __name__ == '__main__':
    unittest.main()
