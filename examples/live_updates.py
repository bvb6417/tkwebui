"""A standalone 100,000-record view. All data is generated in memory."""
from pathlib import Path
import sys

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tkwebui as ui
import tkinter as tk
from tkinter import ttk


class Activity(tk.Tk):
    def __init__(self, count=100_000):
        super().__init__()
        self.withdraw()
        self.title('运行记录')
        ui.apply_theme(self)
        scale = self.winfo_fpixels('1i') / 96
        self.px = lambda n: round(n * scale)
        size = ui.initial_window_bounds(self, self.px(1120), self.px(690))
        self.geometry('%dx%d%+d%+d' % size)
        self.minsize(self.px(780), self.px(470))
        self.expanded = set()
        self.number = tk.StringVar(self, '50000')
        self.count = tk.StringVar(self)
        self._batches = 0
        px = self.px
        bar = ttk.Frame(self, padding=(px(17), px(6)))
        bar.pack(fill='x')
        title = ttk.Label(bar, text='运行记录', style='Strong.TLabel')
        title.pack(side='left')
        ttk.Label(bar, textvariable=self.count, style='Muted.TLabel').pack(side='left', padx=px(14))
        self.chrome = ui.WindowChrome(self, bar, drag_widgets=(bar, title))
        ttk.Separator(self).pack(fill='x')
        controls = ttk.Frame(self, padding=(px(17), px(12)))
        controls.pack(fill='x')
        self.first = ttk.Button(controls, text='首条', command=lambda: self.go(1))
        self.first.pack(side='left')
        self.last = ttk.Button(controls, text='末条', command=lambda: self.go(self.listing.count))
        self.last.pack(side='left', padx=(px(6), px(18)))
        self.field = ttk.Entry(controls, textvariable=self.number, justify='center', width=9)
        self.field.pack(side='left')
        self.field.bind('<Return>', lambda _: self.go())
        self.jump = ttk.Button(controls, text='定位', command=self.go)
        self.jump.pack(side='left', padx=px(6))
        self.add = ttk.Button(controls, text='追加 100 条', style='Primary.TButton', command=self.append_batch)
        self.add.pack(side='right')
        ttk.Separator(self).pack(fill='x')
        panel = ttk.Frame(self, padding=(px(17), px(9), px(17), px(12)))
        panel.pack(side='bottom', fill='x')
        head = ttk.Frame(panel)
        head.pack(fill='x', pady=(0, px(5)))
        ttk.Label(head, text='操作日志', style='Strong.TLabel').pack(side='left')
        self.log = ui.RoundedText(panel, height=4, state='disabled', wrap='none')
        self.log.pack(fill='x')
        self.log.stream.follow = True
        ttk.Button(head, text='清空', style='Quiet.TButton',
                   command=lambda: self.log.stream.set('')).pack(side='right')
        ttk.Separator(self).pack(side='bottom', fill='x')
        self.listing = ui.VirtualRows(self, count=count, row_height=px(84), variable_height=True,
                                      create_row=self.create, bind_row=self.bind_record)
        self.listing.pack(fill='both', expand=True)
        self.count.set(f'{count:,} 条')
        self.log.stream.write(f'已载入 {count:,} 条示例记录。\n')
        ui.reveal_window(self)

    def create(self, parent):
        px = self.px
        row = ttk.Frame(parent)
        row.columnconfigure(1, weight=1)
        row.no = ttk.Label(row, width=10, style='Muted.TLabel')
        row.no.grid(row=0, column=0, sticky='w', padx=(px(17), 0), pady=(px(12), 0))
        row.title = ttk.Label(row, style='Strong.TLabel')
        row.title.grid(row=0, column=1, sticky='w', pady=(px(12), 0))
        row.text = ttk.Label(row, justify='left', style='Muted.TLabel', wraplength=px(530))
        row.text.grid(row=1, column=1, sticky='ew', pady=(px(4), px(12)))
        row.action = ttk.Button(row, style='Quiet.TButton', command=lambda: self.toggle(row.index))
        row.action.grid(row=0, rowspan=2, column=2, padx=px(12))
        ttk.Separator(row).grid(row=2, column=0, columnspan=3, sticky='ew', padx=(px(17), 0))
        def wrap(event):
            if event.width > 30 and getattr(row, 'wrap_width', None) != event.width:
                row.wrap_width = event.width
                row.text.configure(wraplength=event.width)
        row.text.bind('<Configure>', wrap)
        return row

    def bind_record(self, row, index):
        row.index = index
        row.no.configure(text=f'#{index+1:06d}')
        operation, detail = (
            ('导入数据', '已读取源文件，保留原有的列名和单位。'),
            ('合并记录', '已按采集时间排序，重复记录仅保留最新版本。\n缺失值保留为空，供后续复核。'),
            ('检查时间序列', '各测点采样间隔一致，起止时间与批次设置相符。'),
            ('生成摘要', '已汇总各测点的均值、峰值和有效样本数。'),
        )[index % 4]
        row.title.configure(text=f'{operation}    ·    第 {index//4+1:,} 批')
        if index in self.expanded:
            detail += f'\n\n源文件    records_{index//4+1:05d}.csv\n记录编号    {index+1:,}'
        row.text.configure(text=detail)
        row.action.configure(text='收起' if index in self.expanded else '展开')

    def toggle(self, index):
        self.expanded.symmetric_difference_update([index])
        self.listing.invalidate(index)
        action = '展开' if index in self.expanded else '收起'
        self.log.stream.write(f'{action}第 {index+1:,} 条记录。\n')

    def go(self, number=None):
        try:
            n = int(self.number.get()) if number is None else number
            if not 1 <= n <= self.listing.count:
                raise ValueError
        except ValueError:
            self.field.state(['invalid'])
            return
        self.field.state(['!invalid'])
        self.number.set(str(n))
        self.listing.see(n-1)
        self.log.stream.write(f'定位到第 {n:,} 条记录。\n')

    def append_batch(self):
        listing = self.listing
        self._batches += 1
        start = listing.count
        listing.set_count(start + 100)
        self.count.set(f'{listing.count:,} 条')
        for n in range(10):
            self.log.stream.write(f'追加 {self._batches:02d}    已写入 {start+n*10+1:,} 至 {start+n*10+10:,} 条。\n')


if __name__ == '__main__':
    ui.enable_dpi_awareness()
    Activity().mainloop()
