"""Nonanimated TkWebUI control gallery adapted from TkWin11 Gallery (docs/LICENSE.gallery)."""
from __future__ import annotations

import argparse
import random
import sys
import textwrap
import time
import traceback
from datetime import date
from pathlib import Path

import tkwebui as ui

backend_name = "TkWebUI"
import tkinter as tk
from tkinter import font as tkfont, ttk

PALETTE = ui.PALETTE
WORKSPACE = PALETTE['bg']
# key, title, icon, short description, keywords. Group rows have key None.
NAVIGATION = [
    ('home', '主页', 'home', '', ''),
    ('all', '全部控件', 'controls', '', ''),
    (None, '基础输入', 'edit', 'basic', ''),
    ('button', '按钮', 'play', '主要、次要、轻量、语义色与图标按钮。', 'Button FluentButton Primary Quiet'),
    ('toggle', '切换按钮', 'check', '保持选中状态的按钮、工具按钮与分段选择。', 'ToggleButton ToolButton SegmentedControl'),
    ('check', '复选框与单选', 'check', '复选、三态复选与单选按钮组。', 'Checkbutton Radiobutton CheckBox RadioButton'),
    ('switch', '开关', 'controls', '立即生效的开 / 关切换。', 'ToggleSwitch FluentSwitch Switch'),
    ('slider', '滑块', 'speed', '连续或步进数值、垂直滑块与数值框联动。', 'Slider Scale FluentSlider ValueSlider ProgressSlider'),
    ('combo', '下拉选择', 'chevrondown', '只读、可编辑下拉框与按钮式选择。', 'ComboBox Combobox Dropdown OptionMenu MenuButton'),
    (None, '文本', 'text', 'text', ''),
    ('entry', '文本框', 'edit', '单行输入、输入提示、密码、数字框与输入校验。', 'TextBox Entry PasswordBox NumberBox Spinbox ValidatedEntry PlaceholderEntry PlaceholderText set_placeholder 占位 输入提示 灰字'),
    ('richtext', '多行文本', 'text', '多行编辑、只读模式与快捷键块。', 'RichEditBox Text RoundedText KeyChord'),
    (None, '集合', 'list', 'collections', ''),
    ('listview', '列表', 'list', '单选、多选列表与原生 Listbox。', 'ListView Listbox RoundedListbox'),
    ('treeview', '树形与多列列表', 'layers', '层级节点、多列排序列表。', 'TreeView Treeview SortableTreeview'),
    ('datagrid', '数据表格', 'library', '搜索、筛选、排序、分页与导出。', 'DataGrid DataTable'),
    ('spreadsheet', '电子表格', 'library', '单元格选择、编辑、复制粘贴与撤销。', 'Spreadsheet Excel'),
    ('rows', '长表单', 'list', '一万行可编辑记录，滚动时复用可见行。', 'VirtualRows 表单 虚拟列表'),
    ('cardlist', '卡片列表', 'layers', '大数据量卡片列表，单一画布绘制。', 'CardList ItemsView'),
    (None, '日期与时间', 'calendar', 'datetime', ''),
    ('date', '日期选择', 'calendar', '输入或在日历中选择日期，支持范围限制。', 'CalendarDatePicker DateEntry Calendar'),
    (None, '对话框与浮层', 'dialog', 'dialogs', ''),
    ('dialog', '对话框', 'dialog', '模态对话框、确认与输入。', 'ContentDialog Modal Dialogs MessageBox'),
    ('flyout', '浮层', 'window', '在操作按钮旁选择项目。', 'ChoicePopup'),
    ('menu', '菜单', 'more', '菜单浮层、右键菜单与级联子菜单。', 'MenuFlyout Menu ThemedMenu ContextMenu'),
    ('tooltip', '工具提示', 'info', '悬停或聚焦时显示的说明。', 'ToolTip Tooltip'),
    ('toast', '通知', 'bell', '不阻塞操作、自动消失的通知。', 'InfoBar Toast notify'),
    (None, '布局', 'layers', 'layout', ''),
    ('settings_card', '设置卡片与展开', 'settings', '设置行、展开卡片与折叠区。', 'SettingsCard Expander ExpanderCard Accordion SettingRow'),
    ('tabs', '标签页', 'window', '带禁用状态的标签页。', 'TabView Notebook Tabs'),
    ('split', '分割面板', 'expandview', '可拖动调整的分割区域。', 'SplitView Panedwindow'),
    ('card', '卡片与分组', 'layers', '卡片、分组框、分隔线与尺寸手柄。', 'Card SectionCard LabelFrame Separator Sizegrip'),
    (None, '导航', 'navigation', 'navigation', ''),
    ('navview', '导航视图', 'navigation', '按组展开并选择页面。', 'Treeview'),
    ('sidebar', '侧栏与分段', 'navigation', '紧凑侧栏与分段选择。', 'Sidebar SegmentedControl Pivot'),
    (None, '状态与信息', 'info', 'status', ''),
    ('progress', '进度', 'timer', '确定与不确定进度、带文字进度。', 'ProgressBar ProgressRing TextProgress'),
    ('meter', '仪表与徽章', 'speed', '圆环 / 半圆仪表与状态徽章。', 'Meter Badge InfoBadge'),
    (None, '图表', 'chart', 'charts', ''),
    ('line', '折线与散点图', 'chart', '多系列、缩放平移与悬停数值。', 'LineChart ScatterChart Chart'),
    ('bar', '柱状与饼图', 'chart', '分组柱状、饼图 / 环形图。', 'ColumnChart DonutChart PieChart BarChart'),
    (None, '媒体与外观', 'image', 'media', ''),
    ('image', '图片查看', 'image', '缩放、平移与适应窗口。', 'Image ImageViewer'),
    ('color', '颜色选择', 'palette', '色板、十六进制与 RGB 输入。', 'ColorPicker ColorDialog'),
    ('font', '字体选择', 'text', '字体、字号与样式实时预览。', 'FontPicker FontDialog Typography'),
    (None, '窗口与系统', 'window', 'window', ''),
    ('titlebar', '标题栏', 'window', '拖动、缩放、置顶与还原。', 'WindowChrome'),
    ('legacy', '经典控件', 'refresh', '查看原生 Tk 控件的外观。', 'tk.Entry tk.Text'),
    ('dpi', '性能对照', 'maximize', '同一负载下的窗口缩放与切页耗时。', 'DPI Monitor Performance Animation'),
]
BOTTOM = [('settings', '设置', 'settings', '查看当前主题与 Tk 版本。', 'Settings About')]
GROUP_TITLES = {item[3]: item[1] for item in NAVIGATION if item[0] is None}


class Example(ttk.Frame):
    """WinUI Gallery style sample: title, demo surface, options pane, source code."""

    def __init__(self, parent, app, title, *, description='', code='', options=False):
        super().__init__(parent, style='Workspace.TFrame')
        self.app = app
        px = app.px
        ttk.Label(self, text=title, style='Demo.Example.TLabel').pack(anchor='w', pady=(0, px(8)))
        if description:
            app.wrap(ttk.Label(self, text=description, style='Workspace.Muted.TLabel', justify='left')).pack(anchor='w', fill='x', pady=(0, px(8)))
        self.card = ttk.Frame(self, style='Fluent.Card.TFrame', padding=px(2))
        self.card.pack(fill='x')
        top = ttk.Frame(self.card)
        top.pack(fill='x')
        top.columnconfigure(0, weight=1)
        self.demo = ttk.Frame(top, padding=px(20))
        self.demo.grid(row=0, column=0, sticky='nsew')
        self.options = None
        if options:
            ttk.Separator(top, orient='vertical').grid(row=0, column=1, sticky='ns', pady=px(8))
            top.columnconfigure(2, minsize=px(230))
            self.options = ttk.Frame(top, padding=(px(18), px(16)))
            self.options.grid(row=0, column=2, sticky='nsew')
            ttk.Label(self.options, text='选项', style='Muted.TLabel').pack(anchor='w', pady=(0, px(6)))
        self.code = textwrap.dedent(code).strip('\n')
        self.code_view = None
        if self.code:
            ttk.Separator(self.card).pack(fill='x', padx=px(8))
            self.code_button = ttk.Button(self.card, text='  源代码', style='Popup.Quiet.TButton', compound='left',
                                          image=app.chevron(False), command=self.toggle_code)
            self.code_button.pack(fill='x', padx=px(6), pady=px(4))
        self.pack(fill='x', pady=(0, px(26)))

    def toggle_code(self):
        if self.code_view is None:
            px = self.app.px
            lines = self.code.count('\n') + 1
            self.code_view = ui.RoundedText(self.card, height=min(lines, 18), wrap='none', font=self.app.mono,
                                            padding=(px(12), px(10)))
            self.code_view.insert('1.0', self.code)
            self.code_view.configure(state='disabled')
            self.code_view.pack(fill='x', padx=px(10), pady=(0, px(10)))
            self.code_button.configure(image=self.app.chevron(True))
        elif self.code_view.container.winfo_manager():
            self.code_view.pack_forget()
            self.code_button.configure(image=self.app.chevron(False))
        else:
            self.code_view.pack(fill='x', padx=self.app.px(10), pady=(0, self.app.px(10)))
            self.code_button.configure(image=self.app.chevron(True))

    def option(self, widget, pady=4):
        widget.pack(anchor='w', fill='x', pady=self.app.px(pady))
        return widget

    def disable_option(self, controls, text='禁用控件'):
        """Options-pane checkbox that disables the listed controls."""
        variable = tk.BooleanVar(self, value=False)
        def apply():
            disabled = variable.get()
            for control in controls:
                set_disabled(control, disabled)
            self.app.status.set(('已禁用：' if disabled else '已启用：') + self.master_title())
        return self.option(ttk.Checkbutton(self.options, text=text, variable=variable, command=apply))

    def master_title(self):
        return str(self.winfo_children()[0].cget('text'))


def set_disabled(control, disabled):
    if isinstance(control, ui.ProgressSlider):
        control.configure(state='disabled' if disabled else 'normal')
    elif isinstance(control, (tk.Text, tk.Listbox, tk.Scale, tk.Button)):
        control.configure(state='disabled' if disabled else 'normal')
    else:
        control.state(['disabled' if disabled else '!disabled'])


class Demo(tk.Tk):
    def __init__(self, page='home'):
        super().__init__()
        self.withdraw()
        self.errors = []
        self.variables = []     # demo variables must outlive the page builders
        self.title(backend_name + ' Gallery')
        ui.apply_theme(self)
        self.motion_enabled = False
        self.scale = self.winfo_fpixels('1i') / 96
        self.px = lambda v: max(1, round(v * self.scale))
        self.info = {item[0]: item for item in NAVIGATION + BOTTOM if item[0]}
        self.group_of = {}
        group = None
        for item in NAVIGATION:
            if item[0] is None:
                group = item[3]
            elif group:
                self.group_of[item[0]] = group
        self.pages = {}
        self.active = None
        self.history = []
        self.jobs = set()
        self.status = tk.StringVar(self, value='就绪')
        mono = 'Cascadia Mono' if tkfont.Font(self, family='Cascadia Mono').actual('family') == 'Cascadia Mono' else 'Consolas'
        if self.tk.call('tk', 'windowingsystem') == 'x11':
            mono = 'DejaVu Sans Mono'
        self.mono = tkfont.Font(self, family=mono, size=10)
        self.styles()
        self.build()
        self.position()
        self.reveal(page if page in self.info else 'home')

    def reveal(self, page):
        """Show the window only after Tk has applied its size and laid it out.

        Once the native window exists, Tk applies wm geometry at the first map,
        so a withdrawn window is laid out at 200x200 and the first visible
        frames would show the title bar, sidebar and page still resizing. On
        Windows the window is mapped DWM-cloaked (laid out, not composed).
        """
        ui.reveal_window(self, lambda: self.open(page))

    # ---------------------------------------------------------------- shell
    def styles(self):
        style = ttk.Style(self)
        family = tkfont.nametofont('TkDefaultFont',root=self).actual('family')
        style.configure('Demo.Title.TLabel', background=WORKSPACE, font=(family, 20, 'bold'))
        style.configure('Demo.Example.TLabel', background=WORKSPACE, font=(family, 11, 'bold'))
        style.configure('Demo.Group.TLabel', background=WORKSPACE, foreground=PALETTE['muted'], font=(family, 10, 'bold'))
        style.configure('Demo.Api.TLabel', background='#EEF2F6', foreground='#3A4350', font=(self.mono.actual('family'), 9),
                        padding=(self.px(8), self.px(3)))
        style.configure('Demo.Value.TLabel', foreground=PALETTE.get('accent', PALETTE.get('blue')), font=(family, 10, 'bold'))
        style.configure('Demo.Big.TLabel', font=(family, 16, 'bold'))

    def report_callback_exception(self, exc, value, tb):
        detail = ''.join(traceback.format_exception(exc, value, tb))
        self.errors.append(detail)
        sys.stderr.write(detail)
        self.status.set('出现错误：' + str(value))

    def position(self):
        left, top, right, bottom = 0, 0, self.winfo_screenwidth(), self.winfo_screenheight()
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes
            rect = wintypes.RECT()
            if ctypes.windll.user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0):
                left, top, right, bottom = rect.left, rect.top, rect.right, rect.bottom
        width = min(right - left - self.px(20), self.px(1320))
        height = min(bottom - top - self.px(60), self.px(860))
        self.geometry(f'{width}x{height}{left + (right - left - width) // 2:+d}{top + self.px(16):+d}')
        self.minsize(self.px(1000), self.px(600))

    def build(self):
        toolbar = ttk.Frame(self, padding=(12, 4))
        toolbar.pack(fill='x')
        title = ttk.Label(toolbar, text=backend_name + ' Gallery', style='Strong.TLabel')
        title.pack(side='left')
        self.query = tk.StringVar(self)
        self.search = ui.PlaceholderEntry(toolbar, textvariable=self.query, placeholder='搜索控件')
        if self.tk.call('tk','windowingsystem') == 'x11':
            zero = tkfont.nametofont("TkDefaultFont", root=self).measure('0')
            self.search.configure(width=round(self.px(160)/max(1,zero)))
        self.search.pack(side='left', padx=self.px(24))
        self.search.bind('<Return>', lambda _: self.search_go())
        self.search.bind('<Down>', lambda _: self.search_list())
        self.chrome = ui.WindowChrome(self, toolbar, drag_widgets=(toolbar, title), on_close=self.close)
        self.nav = ttk.Treeview(self, show='tree', selectmode='browse', takefocus=True)
        self.nav.column('#0', width=self.px(205), stretch=False)
        self.nav.pack(side='left', fill='y')
        group = ''
        for key, title, _, category, _ in NAVIGATION:
            if key is None:
                group = 'group_' + category
                self.nav.insert('', 'end', iid=group, text=title, open=category=='basic')
            else:
                self.nav.insert(group, 'end', iid=key, text=title)
        for key, title, *_ in BOTTOM:
            self.nav.insert('', 'end', iid=key, text=title)
        self.nav.bind('<<TreeviewSelect>>', self.select_page)
        self.deck = ttk.Frame(self)
        self.deck.pack(fill='both', expand=True)
        ttk.Label(self, textvariable=self.status, padding=(12, 4)).pack(fill='x')
        self.bind('<Control-f>', lambda _: self.search.focus_set())
        self.bind('<Alt-Left>', lambda _: self.back())
        self.bind('<Control-Prior>', lambda _: self.step(-1))
        self.bind('<Control-Next>', lambda _: self.step(1))

    def select_page(self, event):
        selected = self.nav.selection()
        if selected:
            self.open(selected[0])


    def matches(self):
        text = self.query.get().strip().casefold()
        if not text:
            return []
        scored = []
        for key, (k, title, _, desc, words) in self.info.items():
            haystack = ' '.join((title, desc, words, GROUP_TITLES.get(self.group_of.get(key), ''))).casefold()
            if text in haystack:
                scored.append((0 if title.casefold().startswith(text) else 1 if text in title.casefold() else 2, key))
        return [key for _, key in sorted(scored)]

    def search_go(self):
        found = self.matches()
        if found:
            self.open(found[0])
            self.status.set(f'搜索“{self.query.get()}”：{len(found)} 个结果，已打开 {self.info[found[0]][1]}')
        else:
            self.status.set(f'没有找到“{self.query.get()}”')
        return 'break'

    def search_list(self):
        found = self.matches() or [key for key in self.info if key not in ('home', 'all')]
        items = [dict(label=f'{self.info[key][1]}    {GROUP_TITLES.get(self.group_of.get(key), "")}',
                      command=lambda k=key: self.open(k)) for key in found]
        ui.ChoicePopup(self.search, items, self.search.winfo_rootx(), self.search.winfo_rooty() + self.search.winfo_height() + self.px(4),
                       width=self.search.winfo_width(), selected=0)
        return 'break'

    def open(self, key):
        if key not in self.info:
            return
        if key == self.active:
            return
        previous = self.pages.get(self.active)
        first_visit = key not in self.pages
        if first_visit:
            started = time.perf_counter()
            if key == 'rows':
                page = self.page_rows(self.deck)
            else:
                page = ui.ScrollArea(self.deck)
                page.body.configure(padding=(self.px(40), self.px(28), self.px(40), self.px(36)))
                getattr(self, 'page_' + key)(page.body)
            self.pages[key] = page
        page = self.pages[key]
        page.show(previous)
        built = (time.perf_counter() - started) * 1000 if first_visit else None
        if self.active is not None and not getattr(self, '_going_back', False):
            self.history = (self.history + [self.active])[-30:]
        self.active = key
        if self.nav.selection() != (key,):
            self.nav.selection_set(key)
            self.nav.see(key)
        self.status.set(self.info[key][1] + (f' · 首次构建 {built:.0f} ms' if built is not None else ''))

    def back(self):
        if self.history:
            self._going_back = True
            try:
                self.open(self.history.pop())
            finally:
                self._going_back = False
        return 'break'

    def step(self, delta):
        keys = [item[0] for item in NAVIGATION + BOTTOM if item[0]]
        index = keys.index(self.active) if self.active in keys else 0
        self.open(keys[(index + delta) % len(keys)])
        return 'break'

    def var(self, cls, value=None, master=None):
        """A Tk variable that stays alive. An unreferenced tk.BooleanVar is
        garbage-collected, which unsets the Tcl variable and silently drops
        the initial value (a menu check mark, a checkbox, a slider position)."""
        variable = cls(master or self) if value is None else cls(master or self, value=value)
        self.variables.append(variable)
        return variable

    def after_job(self, delay, callback):
        job = None
        def run():
            self.jobs.discard(job)
            callback()
        job = self.after(delay, run)
        self.jobs.add(job)
        return job


    def close(self):
        self.withdraw()
        for job in list(self.jobs):
            try:
                self.after_cancel(job)
            except tk.TclError:
                pass
        self.jobs.clear()
        for child in self.winfo_children():
            chrome = getattr(child, '_window_chrome', None)
            if isinstance(child, tk.Toplevel) and chrome is not None:
                chrome.detach()
        self.chrome.detach()
        self.destroy()

    # -------------------------------------------------------------- helpers
    def chevron(self, opened):
        return ui.icon(self, 'chevrondown' if opened else 'chevronright', self.px(14))

    def wrap(self, label, minimum=120):
        def resized(event):
            width = max(minimum, event.width)
            if getattr(label, '_wrap_width', None) != width:
                label._wrap_width = width
                label.configure(wraplength=width)
        label.bind('<Configure>', resized, add='+')
        return label

    def header(self, body, key, apis=()):
        _, title, symbol, desc, _ = self.info[key]
        group = GROUP_TITLES.get(self.group_of.get(key))
        if group:
            ttk.Label(body, text=group, style='Demo.Group.TLabel').pack(anchor='w')
        ttk.Label(body, text=title, style='Demo.Title.TLabel').pack(anchor='w', pady=(self.px(2), self.px(6)))
        if desc:
            self.wrap(ttk.Label(body, text=desc, style='Workspace.Muted.TLabel', justify='left')).pack(anchor='w', fill='x')
        if apis:
            row = ttk.Frame(body, style='Workspace.TFrame')
            row.pack(anchor='w', pady=(self.px(12), 0))
            for name in apis:
                ttk.Label(row, text=name, style='Demo.Api.TLabel').pack(side='left', padx=(0, self.px(6)))
        ttk.Frame(body, style='Workspace.TFrame', height=self.px(24)).pack(fill='x')

    def example(self, body, title, **kwargs):
        return Example(body, self, title, **kwargs)

    def row(self, parent, pady=6):
        frame = ttk.Frame(parent)
        frame.pack(anchor='w', fill='x', pady=self.px(pady))
        return frame

    def value_label(self, parent, variable=None, text=''):
        label = ttk.Label(parent, textvariable=variable, text=text, style='Demo.Value.TLabel')
        return label

    def say(self, text):
        return lambda *_: self.status.set(text)

    def tile(self, parent, key, row, column, columns_weight=True):
        _, title, symbol, desc, _ = self.info[key]
        card = ui.Card(parent, padding=self.px(16), takefocus=True)
        card.grid(row=row, column=column, sticky='nsew', padx=self.px(5), pady=self.px(5))
        ttk.Label(card, image=ui.icon(self, symbol, self.px(26), color=PALETTE.get('accent', PALETTE.get('blue')))).pack(anchor='w')
        ttk.Label(card, text=title, style='Strong.TLabel').pack(anchor='w', pady=(self.px(10), self.px(3)))
        self.wrap(ttk.Label(card, text=desc or ' ', style='Muted.TLabel', justify='left'), 80).pack(anchor='w', fill='x')
        for child in [card, *card.winfo_children()]:
            child.bind('<Button-1>', lambda _, k=key: self.open(k))
        card.bind('<Return>', lambda _: self.open(key))
        return card

    # ---------------------------------------------------------------- pages
    def page_home(self, body):
        self.header(body, 'home')
        for title, key in [('全部控件', 'all'), ('文本框', 'entry'), ('多行文本', 'richtext'), ('卡片列表', 'cardlist')]:
            ttk.Button(body, text=title, command=lambda k=key: self.open(k)).pack(anchor='w', pady=5)

    def page_all(self, body):
        ttk.Label(body, text='全部控件', style='Demo.Title.TLabel').pack(anchor='w', pady=(0, self.px(20)))
        group = None
        grid = None
        index = 0
        for key, title, symbol, gkey, _ in NAVIGATION:
            if key in ('home', 'all'):
                continue
            if key is None:
                ttk.Label(body, text=title, style='Demo.Example.TLabel').pack(anchor='w', pady=(self.px(6), self.px(6)))
                grid = ttk.Frame(body, style='Workspace.TFrame')
                grid.pack(fill='x', pady=(0, self.px(14)))
                for column in range(4):
                    grid.columnconfigure(column, weight=1, uniform='tile')
                index = 0
                continue
            self.tile(grid, key, index // 4, index % 4)
            index += 1

    # basic input ------------------------------------------------------------
    def page_button(self, body):
        self.header(body, 'button', ('ttk.Button', 'Primary.TButton', 'Quiet.TButton'))
        ex = self.example(body, '标准按钮', options=True, code='''
            import tkinter.ttk as ttk
            ttk.Button(parent, text='标准按钮', command=on_click).pack()   # 即刻执行
        ''')
        b = ttk.Button(ex.demo, text='标准按钮', command=self.say('点击了标准按钮'))
        b.pack(anchor='w')
        ex.disable_option([b])
        ex = self.example(body, '强调按钮', description='每个视图中通常只有一个主要操作。', options=True, code='''
            ttk.Button(parent, text='保存', style='Primary.TButton', command=save)
        ''')
        b = ttk.Button(ex.demo, text='保存更改', style='Primary.TButton', command=self.say('点击了强调按钮'))
        b.pack(anchor='w')
        ex.disable_option([b])
        ex = self.example(body, '轻量按钮与图标按钮', code='''
            icon = ui.icon(root, 'edit', 16)
            button = ttk.Button(parent, image=icon, style='Quiet.TButton', command=edit)
            ui.Tooltip(button, '编辑')
        ''')
        row = self.row(ex.demo, 0)
        ttk.Button(row, text='轻量操作', style='Quiet.TButton', command=self.say('轻量操作')).pack(side='left', padx=(0, self.px(12)))
        for symbol, tip in [('edit', '编辑'), ('search', '搜索'), ('download', '下载'), ('more', '更多')]:
            button = ttk.Button(row, image=ui.icon(self, symbol, self.px(16)), style='Quiet.TButton', command=self.say(tip))
            button.pack(side='left', padx=self.px(2))
            ui.Tooltip(button, tip)
        ex = self.example(body, '语义色按钮', description='实心、描边、链接三种变体，用于成功、警告、危险等语义。', code='''
            ttk.Button(parent, text='删除', style='Danger.TButton')
            ttk.Button(parent, text='重试', style='Warning.Outline.TButton')
            ttk.Button(parent, text='了解更多', style='Info.Link.TButton')
        ''')
        for kind, text in [('Success', '成功'), ('Warning', '警告'), ('Danger', '危险'), ('Info', '信息'), ('Neutral', '次要')]:
            row = self.row(ex.demo, 3)
            for variant, label in [('', '实心'), ('Outline.', '描边'), ('Link.', '链接')]:
                ttk.Button(row, text=f'{text} · {label}', style=f'{kind}.{variant}TButton',
                           command=self.say(f'{text}{label}按钮')).pack(side='left', padx=(0, self.px(8)))
        ex = self.example(body, '状态对照', description='固定显示各状态的外观，便于检查主题；鼠标经过会改变悬停状态。键盘焦点框只在用 Tab 键移动焦点时出现，可在本页其他按钮上按 Tab 查看。', code='''
            button.state(['active'])      # 悬停
            button.state(['pressed'])     # 按下
            button.state(['disabled'])    # 禁用
        ''')
        grid = ttk.Frame(ex.demo)
        grid.pack(fill='x')
        self._state_previews = []
        for column, (name, state) in enumerate([('正常', []), ('悬停', ['active']), ('按下', ['pressed']), ('禁用', ['disabled'])]):
            grid.columnconfigure(column, weight=1, uniform='state')
            ttk.Label(grid, text=name, style='Muted.TLabel').grid(row=0, column=column, pady=(0, self.px(8)))
            for row, style in [(1, 'TButton'), (2, 'Primary.TButton')]:
                button = ttk.Button(grid, text='普通按钮' if row == 1 else '强调按钮', style=style, takefocus=False)
                button.grid(row=row, column=column, padx=self.px(5), pady=self.px(4), sticky='ew')
                button.state(state)
                self._state_previews.append(button)

    def page_toggle(self, body):
        self.header(body, 'toggle', ('ToggleButton', 'ToolButton', 'SegmentedControl'))
        ex = self.example(body, '切换按钮', options=True, code='''
            pinned = tk.BooleanVar(value=True)
            ui.ToggleButton(parent, text='置顶', variable=pinned)
        ''')
        row = self.row(ex.demo, 0)
        controls = []
        for name, on in [('收藏', True), ('置顶', False), ('标记', False)]:
            v = self.var(tk.BooleanVar, on)
            t = ui.ToggleButton(row, text=name, variable=v, command=lambda n=name, var=v: self.status.set(f'{n}：{"开" if var.get() else "关"}'))
            t.pack(side='left', padx=(0, self.px(8)))
            controls.append(t)
        ex.disable_option(controls)
        ex = self.example(body, '工具按钮', description='常用于格式工具栏，可同时选中多个。', code='''
            ui.ToolButton(toolbar, text='B', variable=bold)
        ''')
        row = self.row(ex.demo, 0)
        for name in ('B', 'I', 'U', 'S'):
            ui.ToolButton(row, text=name, variable=self.var(tk.BooleanVar, name == 'B')).pack(side='left', padx=(0, self.px(4)))
        ex = self.example(body, '分段选择', description='在少量互斥选项之间切换视图；方向键可移动选择。', code='''
            period = tk.StringVar(value='week')
            ui.SegmentedControl(parent, [('day', '日'), ('week', '周'), ('month', '月')], period)
        ''')
        value = self.var(tk.StringVar, 'week')
        ui.SegmentedControl(ex.demo, [('day', '日'), ('week', '周'), ('month', '月'), ('year', '年')], value,
                            command=lambda v: self.status.set('分段选择：' + v)).pack(anchor='w')

    def page_check(self, body):
        self.header(body, 'check', ('ttk.Checkbutton', 'ttk.Radiobutton'))
        ex = self.example(body, '复选框', options=True, code='''
            agree = tk.BooleanVar()
            ttk.Checkbutton(parent, text='我已阅读并同意', variable=agree)
        ''')
        controls = []
        for text, on in [('自动保存', True), ('显示详细信息', False), ('启动时检查更新', True)]:
            c = ttk.Checkbutton(ex.demo, text=text, variable=self.var(tk.BooleanVar, on))
            c.pack(anchor='w', pady=self.px(4))
            controls.append(c)
        ex.disable_option(controls)
        ex = self.example(body, '三态复选框', description='父级根据子项显示全选、未选或部分选中（alternate 状态）。', code='''
            def sync_parent(*_):
                values = [v.get() for v in children]
                parent.state(['!alternate'])
                select_all.set(all(values))
                if any(values) and not all(values):
                    parent.state(['alternate'])
        ''')
        select_all = self.var(tk.BooleanVar, False)
        children = [self.var(tk.BooleanVar, v) for v in (True, False, True)]
        parent = ttk.Checkbutton(ex.demo, text='全选', variable=select_all)
        parent.pack(anchor='w')
        def sync_parent(*_):
            values = [v.get() for v in children]
            parent.state(['!alternate'])
            select_all.set(all(values))
            if any(values) and not all(values):
                parent.state(['alternate'])
        def toggle_all():
            target = select_all.get()
            for v in children:
                v.set(target)
        parent.configure(command=toggle_all)
        for text, v in zip(['选项 1', '选项 2', '选项 3'], children):
            ttk.Checkbutton(ex.demo, text=text, variable=v).pack(anchor='w', padx=(self.px(28), 0), pady=self.px(3))
            v.trace_add('write', sync_parent)
        sync_parent()
        ex = self.example(body, '单选按钮组', options=True, code='''
            choice = tk.StringVar(value='标准')
            for value in ('紧凑', '标准', '宽松'):
                ttk.Radiobutton(parent, text=value, value=value, variable=choice).pack(anchor='w')
        ''')
        choice = self.var(tk.StringVar, '标准')
        radios = []
        for text in ('紧凑', '标准', '宽松'):
            r = ttk.Radiobutton(ex.demo, text=text, value=text, variable=choice, command=lambda: self.status.set('选择：' + choice.get()))
            r.pack(anchor='w', pady=self.px(4))
            radios.append(r)
        ex.disable_option(radios)
        horizontal = self.var(tk.BooleanVar, False)
        def orient():
            for r in radios:
                r.pack_configure(side='left' if horizontal.get() else 'top', anchor='w', padx=(0, self.px(18)) if horizontal.get() else 0)
        ex.option(ttk.Checkbutton(ex.options, text='水平排列', variable=horizontal, command=orient))

    def page_switch(self, body):
        self.header(body, 'switch', ('SquareSwitch', "ttk.Checkbutton(style='Switch.TCheckbutton')"))
        ex = self.example(body, '带状态文字的开关', options=True, code='''
            wifi = tk.BooleanVar(value=True)
            ui.SquareSwitch(parent, variable=wifi, command=lambda: print(wifi.get()))
        ''')
        v = self.var(tk.BooleanVar, True)
        row = self.row(ex.demo, 0)
        s = ui.SquareSwitch(row, variable=v, command=lambda: self.status.set('WLAN ' + ('已开启' if v.get() else '已关闭')))
        s.pack(side='left')
        ttk.Label(row, text='WLAN').pack(side='left', padx=self.px(16))
        ex.disable_option([s])
        ex = self.example(body, '原生 ttk 写法', description='使用 Switch.TCheckbutton 样式切换状态。', code='''
            ttk.Checkbutton(parent, text='后台同步', style='Switch.TCheckbutton', variable=sync)
        ''')
        for text, on, disabled in [('开启通知', True, False), ('后台同步', False, False), ('禁用 · 开', True, True), ('禁用 · 关', False, True)]:
            ttk.Checkbutton(ex.demo, text=text, style='Switch.TCheckbutton', variable=self.var(tk.BooleanVar, on),
                            state='disabled' if disabled else 'normal').pack(anchor='w', pady=self.px(6))

    def page_slider(self, body):
        self.header(body, 'slider', ('ProgressSlider', 'ttk.Scale', 'ValueSlider'))
        ex = self.example(body, '基本滑块', description='拖动直接跟手；可使用键盘调整。', options=True, code='''
            volume = tk.DoubleVar(value=35)
            ui.ProgressSlider(parent, variable=volume, from_=0, to=100, width=260)
        ''')
        volume = self.var(tk.DoubleVar, 35)
        row = self.row(ex.demo, 0)
        slider = ui.ProgressSlider(row, variable=volume, from_=0, to=100, width=self.px(280))
        slider.pack(side='left')
        label = ttk.Label(row, style='Demo.Value.TLabel', width=5)
        label.pack(side='left', padx=self.px(14))
        volume.trace_add('write', lambda *_: label.configure(text=f'{volume.get():.0f}'))
        label.configure(text='35')
        ex.disable_option([slider])
        step = self.var(tk.StringVar, '1')
        ex.option(ttk.Label(ex.options, text='步长'))
        combo = ex.option(ui.ThemedCombobox(ex.options, values=['1', '5', '10', '25'], textvariable=step, state='readonly', width=8))
        combo.bind('<<ComboboxSelected>>', lambda e: setattr(slider, 'step', float(step.get())))
        ex = self.example(body, '原生 ttk.Scale（水平与垂直）', code='''
            ttk.Scale(parent, from_=0, to=100, variable=value)
            ttk.Scale(parent, orient='vertical', from_=100, to=0, length=120)
        ''')
        row = self.row(ex.demo, 0)
        ttk.Scale(row, orient='vertical', from_=100, to=0, length=self.px(120), variable=self.var(tk.DoubleVar, 60)).pack(side='left', padx=(0, self.px(30)))
        right = ttk.Frame(row)
        right.pack(side='left', fill='x', expand=True)
        ttk.Scale(right, from_=0, to=100, variable=self.var(tk.DoubleVar, 40)).pack(fill='x', pady=self.px(10))
        ttk.Scale(right, from_=0, to=100, variable=self.var(tk.DoubleVar, 75), state='disabled').pack(fill='x', pady=self.px(10))
        ex = self.example(body, '滑块与数值框联动', code='''
            ui.ValueSlider(parent, variable=opacity, from_=0, to=100, step=1, unit='%')
        ''')
        ui.ValueSlider(ex.demo, variable=self.var(tk.DoubleVar, 80), from_=0, to=100, step=1, unit='%').pack(fill='x', pady=self.px(4))
        ui.ValueSlider(ex.demo, variable=self.var(tk.DoubleVar, 1.5), from_=0, to=5, step=.1, unit='秒').pack(fill='x', pady=self.px(8))

    def page_combo(self, body):
        self.header(body, 'combo', ('ThemedCombobox', 'ttk.Combobox', 'Dropdown', 'OptionMenu', 'MenuButton'))
        ex = self.example(body, '只读下拉框', description='当前选中项在原位置展开；方向键定位，输入首字母跳转，Enter 确认。', options=True, code='''
            combo = ui.ThemedCombobox(parent, values=fonts, state='readonly')
            combo.current(0)
            combo.bind('<<ComboboxSelected>>', lambda e: print(combo.get()))
        ''')
        combo = ui.ThemedCombobox(ex.demo, values=['Arial', 'Calibri', 'Consolas', 'Segoe UI', 'Microsoft YaHei UI', 'Times New Roman'],
                                  state='readonly', width=26)
        combo.current(3)
        combo.pack(anchor='w')
        combo.bind('<<ComboboxSelected>>', lambda e: self.status.set('字体：' + combo.get()))
        ex.disable_option([combo])
        ex = self.example(body, '可编辑下拉框', description='既可输入也可从列表选择；原生 ttk.Combobox 写法获得相同浮层。', code='''
            ttk.Combobox(parent, values=['8', '9', '10', '11', '12', '14'])   # 原生写法
        ''')
        row = self.row(ex.demo, 0)
        editable = ttk.Combobox(row, values=['8', '9', '10', '11', '12', '14', '16', '20', '24'], width=10)
        editable.set('11')
        editable.pack(side='left', padx=(0, self.px(14)))
        native = ttk.Combobox(row, values=['普通', '重要', '稍后处理'], state='readonly', width=16)
        native.current(1)
        native.pack(side='left')
        ex = self.example(body, '按钮式选择与菜单按钮', code='''
            ui.Dropdown(parent, ['最近一天', '最近一周', '最近一月'], variable=period)
            ui.OptionMenu(parent, level, '普通', '普通', '重要', '紧急')
        ''')
        row = self.row(ex.demo, 0)
        ui.Dropdown(row, ['最近一天', '最近一周', '最近一月', '全部时间'], variable=self.var(tk.StringVar, '最近一周'),
                    command=lambda v: self.status.set('范围：' + v)).pack(side='left', padx=(0, self.px(12)))
        ui.OptionMenu(row, self.var(tk.StringVar), '普通', '普通', '重要', '紧急',
                      command=lambda v: self.status.set('级别：' + v)).pack(side='left', padx=(0, self.px(12)))
        more = ui.MenuButton(row, text='更多操作')
        more['menu'] = self.make_menu(more)
        more.pack(side='left')

    # text ------------------------------------------------------------------
    def page_entry(self, body):
        self.header(body, 'entry', ('ttk.Entry', 'PlaceholderEntry', 'set_placeholder', 'ttk.Spinbox', 'ValidatedEntry'))
        ex = self.example(body, '单行文本框', options=True, code='''
            name = tk.StringVar(value='项目资料')
            ttk.Entry(parent, textvariable=name)
            ttk.Entry(parent, show='●')            # 密码
            entry.state(['invalid'])                # 错误状态
        ''')
        fields = []
        for label, text, kwargs, state in [('普通输入', '项目资料 / Project notes', {}, None), ('密码', 'tkwin11', {'show': '●'}, None),
                                          ('错误状态', 'name@', {}, 'invalid'), ('只读（可选择复制）', '只读内容', {}, 'readonly')]:
            ttk.Label(ex.demo, text=label).pack(anchor='w', pady=(self.px(6), self.px(4)))
            e = ttk.Entry(ex.demo, width=36, **kwargs)
            e.insert(0, text)
            if state:
                e.state([state])
            e.pack(anchor='w')
            fields.append(e)
        ex.disable_option(fields[:2])
        ex = self.example(body, '输入提示（占位文字）', options=True,
                          description='框内为空时显示灰色提示，开始输入即消失；聚焦时让出插入光标。提示不是内容：get() 与 textvariable 始终是真实文字。', code='''
            ui.PlaceholderEntry(parent, placeholder='请输入用户名')

            # 已有控件（包括旧代码里的 ttk.Entry / Combobox / Spinbox / tk.Entry）加一行即可
            ui.set_placeholder(entry, '搜索')
            ui.set_placeholder(combo, '请选择…')        # 只读下拉框未选择时
        ''')
        user = self.var(tk.StringVar)
        hinted = [ui.PlaceholderEntry(ex.demo, placeholder='请输入用户名', textvariable=user, width=36),
                  ui.PlaceholderEntry(ex.demo, placeholder='密码（至少 8 位）', show='●', width=36)]
        level = ui.ThemedCombobox(ex.demo, values=['普通', '重要', '紧急'], state='readonly', width=34)
        ui.set_placeholder(level, '请选择优先级…')
        size = ttk.Combobox(ex.demo, values=['8', '10', '12', '14'], width=34)
        ui.set_placeholder(size, '输入或选择字号')
        for widget in (*hinted, level, size):
            widget.pack(anchor='w', pady=self.px(5))
        ex.disable_option([*hinted, level, size])
        ex.option(ttk.Button(ex.options, text='读取 get()',
                             command=lambda: self.status.set(f'用户名 get() = {hinted[0].get()!r} · textvariable = {user.get()!r} · 优先级 = {level.get()!r}')))
        ex = self.example(body, '数字框', description='超出范围或非数字时，失去焦点自动恢复为最近的有效值。', code='''
            ttk.Spinbox(parent, from_=1, to=100, textvariable=count)
        ''')
        row = self.row(ex.demo, 0)
        ttk.Spinbox(row, from_=1, to=100, textvariable=self.var(tk.IntVar, 12), width=10).pack(side='left', padx=(0, self.px(14)))
        ttk.Spinbox(row, from_=0, to=1, increment=.05, format='%.2f', width=10).pack(side='left')
        ex = self.example(body, '输入校验', description='必填、整数范围与邮箱格式；失去焦点或回车时显示提示。', code='''
            field = ui.ValidatedEntry(parent, label='处理数量', kind='integer', minimum=1, maximum=100)
            if field.validate():
                print(field.get_value())
        ''')
        fields = []
        for label, kind, initial, options in [('任务名称', 'text', '', {'required': True}), ('处理数量', 'integer', '10', {'minimum': 1, 'maximum': 100}),
                                              ('联系邮箱', 'email', 'demo@example.com', {})]:
            f = ui.ValidatedEntry(ex.demo, label=label, kind=kind, **options)
            f.set(initial)
            f.pack(fill='x', pady=self.px(4))
            fields.append(f)
        ttk.Button(ex.demo, text='校验全部', style='Primary.TButton',
                   command=lambda: ui.notify(self, '校验通过' if all([f.validate() for f in fields]) else '请检查标红的输入项',
                                             kind='success' if all(f.validate() for f in fields) else 'warning')).pack(anchor='w', pady=(self.px(6), 0))

    def page_richtext(self, body):
        self.header(body, 'richtext', ('RoundedText', 'TextStream', 'tk.Text'))
        ex = self.example(body, '多行文本', description='保留 tk.Text 全部接口：标签、撤销、选择与滚动。', options=True, code='''
            editor = ui.RoundedText(parent, height=8, wrap='word', undo=True)
            editor.configure(state='disabled')
        ''')
        editor = ui.RoundedText(ex.demo, height=7, wrap='word', undo=True)
        editor.pack(fill='x')
        editor.insert('1.0', '这是一段可编辑的多行文本。\n\n观察圆角边框、内边距、焦点下划线以及文字选择。可直接输入，按 Ctrl+Z 撤销。')
        mode = self.var(tk.StringVar, '编辑')
        def apply_mode():
            editor.configure(state='normal')
            editor.configure(state='disabled' if mode.get() == '只读' else 'normal')
            if mode.get() == '禁用':
                editor.configure(state='disabled')
            self.status.set('文本模式：' + mode.get())
        for text in ('编辑', '只读', '禁用'):
            ex.option(ttk.Radiobutton(ex.options, text=text, value=text, variable=mode, command=apply_mode))
        ex = self.example(body, '原生 tk.Text 自动适配', description='旧代码中的 tk.Text / tk.Entry 会自动获得圆角外框和焦点反馈。', code='''
            tk.Text(parent, height=4)     # 无需修改
        ''')
        t = tk.Text(ex.demo, height=3, wrap='word')
        t.insert('1.0', '这是原生 tk.Text。')
        t.pack(fill='x')
        ex = self.example(body, '流式输出', options=True, code='''
            log = ui.RoundedText(parent, state='disabled')
            log.pack(fill='x')
            log.stream.write('已完成一项' + chr(10))
            log.stream.follow = True
        ''')
        log = ui.RoundedText(ex.demo, height=5, state='disabled', wrap='none')
        log.pack(fill='x')
        writer = log.stream
        writer.follow = True
        position = [0]
        def append_lines():
            for _ in range(100):
                position[0] += 1
                writer.write(f'记录 {position[0]:05d}    已完成校验\n')
        append_lines()
        ex.option(ttk.Button(ex.options, text='追加 100 行', command=append_lines))
        ex.option(ttk.Button(ex.options, text='清空', command=lambda: writer.set('')))
        ex = self.example(body, '快捷键块', code='''
            ttk.Button(parent, text='Ctrl+Shift+S', command=save)
        ''')
        ttk.Button(ex.demo, text='Ctrl+Shift+S', command=self.say('Ctrl+Shift+S')).pack(anchor='w')

    # collections -----------------------------------------------------------
    def page_listview(self, body):
        self.header(body, 'listview', ('RoundedListbox', 'tk.Listbox'))
        ex = self.example(body, '列表', description='悬停高亮、Ctrl / Shift 多选，保留原生 Listbox 接口。', options=True, code='''
            lst = ui.RoundedListbox(parent, height=7, selectmode='extended')
            for name in items:
                lst.insert('end', name)
        ''')
        lst = ui.RoundedListbox(ex.demo, height=7, selectmode='extended')
        lst.pack(fill='x')
        for label in ['全部项目', '最近使用', '已收藏', '待处理', '已完成', '已归档', '回收站', '共享给我', '离线可用']:
            lst.insert('end', label)
        lst.selection_set(2)
        lst.bind('<<ListboxSelect>>', lambda e: self.status.set('选中：' + '、'.join(lst.get(i) for i in lst.curselection())))
        ex.disable_option([lst])
        ex = self.example(body, '原生 tk.Listbox', code='''
            tk.Listbox(parent, height=4)    # 无需修改
        ''')
        native = tk.Listbox(ex.demo, height=4)
        for label in ['北京', '上海', '广州', '深圳', '杭州']:
            native.insert('end', label)
        native.pack(fill='x')

    def page_treeview(self, body):
        self.header(body, 'treeview', ('ttk.Treeview', 'SortableTreeview', 'configure_table', 'AutoScrollbar'))
        ex = self.example(body, '树形列表', code='''
            tree = ttk.Treeview(parent, show='tree')
            node = tree.insert('', 'end', text='工作空间', open=True)
            tree.insert(node, 'end', text='文档')
        ''')
        area = ttk.Frame(ex.demo)
        area.pack(fill='x')
        area.columnconfigure(0, weight=1)
        tree = ttk.Treeview(area, height=8, show='tree', selectmode='browse')
        tree.grid(row=0, column=0, sticky='nsew')
        bar = ui.AutoScrollbar(area, command=tree.yview)
        bar.grid(row=0, column=1, sticky='ns')
        tree.configure(yscrollcommand=bar.set)
        for title in ['工作空间', '个人收藏', '共享']:
            item = tree.insert('', 'end', text=title, open=title == '工作空间')
            for name in ['文档', '图片', '归档']:
                child = tree.insert(item, 'end', text=name)
                for i in range(2):
                    tree.insert(child, 'end', text=f'示例文件 {i + 1}')
        ex = self.example(body, '多列列表', description='点击表头排序，Ctrl / Shift 多选；列对齐分别由 column 与 heading 的 anchor 指定。', code='''
            tree = ui.SortableTreeview(parent, columns=('name', 'count'), show='headings')
            tree.heading('name', text='名称', anchor='w')
            ui.configure_table(tree)
        ''')
        area = ttk.Frame(ex.demo)
        area.pack(fill='x')
        area.columnconfigure(0, weight=1)
        table = ui.SortableTreeview(area, columns=('name', 'count', 'state', 'date'), show='headings', height=7, selectmode='extended')
        for key, title, width, anchor in [('name', '名称', 300, 'w'), ('count', '数量', 100, 'e'), ('state', '状态', 110, 'center'), ('date', '更新日期', 140, 'center')]:
            table.heading(key, text=title, anchor=anchor)
            table.column(key, width=self.px(width), minwidth=self.px(70), anchor=anchor)
        for i in range(24):
            table.insert('', 'end', values=(f'{i + 1:02d}  项目资料 / 示例条目', [2, 10, 3, 27][i % 4], ['已完成', '待处理', '进行中'][i % 3], f'2026-10-{i % 28 + 1:02d}'))
        table.grid(row=0, column=0, sticky='nsew')
        vbar = ttk.Scrollbar(area, command=table.yview)
        vbar.grid(row=0, column=1, sticky='ns')
        table.configure(yscrollcommand=vbar.set)
        ui.configure_table(table)

    def page_datagrid(self, body):
        self.header(body, 'datagrid', ('DataTable',))
        ex = self.example(body, '数据表格', description='排序作用于全部筛选结果再分页；右键表头可排序、移动或隐藏列；翻页保留选择。', code='''
            table = ui.DataTable(parent, columns=[{'key': 'name', 'text': '文件名称', 'width': 260}, ...],
                                 rows=rows, page_size=10)
            table.export_csv(scope='filtered')
        ''')
        table = ui.DataTable(ex.demo, columns=[{'key': 'name', 'text': '文件名称', 'width': 260}, {'key': 'count', 'text': '数量', 'width': 90},
                                               {'key': 'state', 'text': '状态', 'width': 120}, {'key': 'group', 'text': '分组', 'width': 140}],
                             rows=[[f'资料_{i + 1:03d}.csv', [2, 10, 30, 5][i % 4], ['待处理', '已完成', '处理中'][i % 3], ['工作', '个人'][i % 2]] for i in range(87)],
                             page_size=10, height=10)
        table.pack(fill='x')
        row = self.row(ex.demo, 8)
        ttk.Button(row, text='导出筛选结果', style='Primary.TButton', command=lambda: table.export_csv(scope='filtered')).pack(side='left', padx=(0, self.px(8)))
        ttk.Button(row, text='恢复列布局', command=table.reset_layout).pack(side='left')
        def append_rows():
            first = len(table.records) + 1
            table.extend_rows((f'资料_{n:03d}.csv', n, '待处理', '工作') for n in range(first, first+100))
        ttk.Button(row, text='追加 100 行', command=append_rows).pack(side='left', padx=self.px(8))

    def page_spreadsheet(self, body):
        self.header(body, 'spreadsheet', ('Spreadsheet',))
        ex = self.example(body, '可编辑表格', description='单击选择、拖动或 Shift 框选、Ctrl 追加；双击 / F2 编辑；可与 Excel 互相复制粘贴。', code='''
            sheet = ui.Spreadsheet(parent, data=[['项目', '数量'], ['资料整理', '12']], rows=24, columns=8)
            sheet.undo(); sheet.redo()
        ''')
        data = [['项目', '数量', '单价', '备注'], ['资料整理', '12', '25.50', '双击编辑'], ['图片归档', '8', '10.00', 'Ctrl+C / Ctrl+V'],
                ['数据校对', '20', '8.50', 'Shift 选择矩形区域'], ['文献检索', '6', '18.00', 'Ctrl+单击追加']]
        actions = self.row(ex.demo, 0)
        sheet = ui.Spreadsheet(ex.demo, data=data, rows=24, columns=8, height=self.px(380))
        sheet.pack(fill='x', pady=(self.px(10), 0))
        sheet.pack_propagate(False)
        for text, command, primary in [('复制', lambda: sheet._shortcut(sheet.copy), False), ('粘贴', lambda: sheet._shortcut(sheet.paste), True),
                                       ('撤销', sheet.undo, False), ('重做', sheet.redo, False), ('清空选区', sheet.clear_selection, False)]:
            ttk.Button(actions, text=text, command=command, style='Primary.TButton' if primary else 'TButton').pack(side='left', padx=(0, self.px(8)))

    def page_cardlist(self, body):
        self.header(body, 'cardlist', ('CardList',))
        ex = self.example(body, '卡片列表', description='单一 Canvas 绘制全部行；上下键切换行，左右键选择操作，Enter 执行。', options=True, code='''
            cards = ui.CardList(parent, on_action=lambda key, action, x, y: print(key, action))
            cards.set_rows(rows, active_id='0', density='标准')
        ''')
        rows = [dict(id=str(i), name=name, detail='本地演示数据 · 点击右侧图标执行操作', tag=tag, mark=name[0], color=color)
                for i, (name, tag, color) in enumerate([('项目资料', '工作', '#0067C0'), ('个人收藏', '个人', '#159576'), ('图片归档', '归档', '#B77717'),
                                                        ('数据校对', '工作', '#D54B58'), ('文献检索', '研究', '#197FA8'), ('会议纪要', '工作', '#657080')])]
        cards = ui.CardList(ex.demo, lambda key, action, x, y: (cards.set_active(key) if action == 'use' else None, self.status.set(f'卡片 {key}：{action}')),
                            height=self.px(300))
        cards.pack(fill='x')
        cards.pack_propagate(False)
        rows = [dict(rows[i % len(rows)], id=str(i), name=f'{rows[i % len(rows)]["name"]} {i+1}') for i in range(240)]
        self.cards = cards
        cards.set_rows(rows, '0')
        density = self.var(tk.StringVar, '标准')
        ex.option(ttk.Label(ex.options, text='行密度'))
        for text in ('紧凑', '标准', '宽松'):
            ex.option(ttk.Radiobutton(ex.options, text=text, value=text, variable=density,
                                      command=lambda: cards.set_rows(rows, cards.active_id, density=density.get())))

    # date & time -----------------------------------------------------------
    def page_date(self, body):
        self.header(body, 'date', ('DateEntry', 'CalendarPopup'))
        ex = self.example(body, '日期选择', description='可直接输入 2026-10-18，或点击日历按钮；日历支持月 / 年 / 十年三级视图。', options=True, code='''
            entry = ui.DateEntry(parent, value=date.today(), command=lambda value: print(value))
            entry.get_date()
        ''')
        entry = ui.DateEntry(ex.demo, value=date.today(), command=lambda value: self.status.set(f'日期：{value}'))
        entry.pack(anchor='w', fill='x')
        ex.disable_option([entry.entry, entry.button])
        ex = self.example(body, '日期范围与可空', code='''
            ui.DateEntry(parent, minimum=date(2026, 1, 1), maximum=date(2026, 12, 31))   # 默认为空
        ''')
        ttk.Label(ex.demo, text='仅限 2026 年，可留空').pack(anchor='w', pady=(0, self.px(6)))
        ui.DateEntry(ex.demo, minimum=date(2026, 1, 1), maximum=date(2026, 12, 31)).pack(anchor='w', fill='x')

    # dialogs & flyouts -----------------------------------------------------
    def page_dialog(self, body):
        self.header(body, 'dialog', ('Modal', 'Dialogs.info', 'Dialogs.confirm', 'Dialogs.ask_string'))
        ex = self.example(body, '自定义对话框', description='遮罩淡入；Esc 关闭；Tab 在对话框内循环。', code='''
            dialog = ui.Modal(root, '编辑项目', width=480, height=380)
            ttk.Entry(dialog.body).pack(fill='x')
            dialog.primary.configure(text='保存', command=dialog.close)
            dialog.secondary.pack(side='right', padx=8)
        ''')
        ttk.Button(ex.demo, text='打开对话框', style='Primary.TButton', command=self.open_modal).pack(anchor='w')
        ex = self.example(body, '常用对话框', description='阻塞式调用，直接返回结果。', code='''
            if ui.Dialogs.confirm(root, '确认删除这 3 个文件吗？', danger=True):
                ...
            name = ui.Dialogs.ask_string(root, '请输入名称', initial='我的项目')
            count = ui.Dialogs.ask_integer(root, '输入 1–100 的整数', minimum=1, maximum=100)
        ''')
        row = self.row(ex.demo, 0)
        result = self.var(tk.StringVar, '结果会显示在这里')
        D = ui.Dialogs
        for text, command in [('提示', lambda: D.info(self, '这是一条提示信息。')),
                              ('确认', lambda: D.confirm(self, '确认执行这项演示操作吗？')),
                              ('危险确认', lambda: D.confirm(self, '确认删除这 3 个文件吗？此操作无法撤销。', danger=True)),
                              ('输入文本', lambda: D.ask_string(self, '请输入名称', initial='我的项目', title='重命名')),
                              ('输入整数', lambda: D.ask_integer(self, '输入 1–100 的整数', initial=10, minimum=1, maximum=100)),
                              ('错误', lambda: D.error(self, '这是一个演示错误提示。'))]:
            ttk.Button(row, text=text, command=lambda c=command, t=text: result.set(f'{t} → {c()!r}')).pack(side='left', padx=(0, self.px(8)))
        ttk.Label(ex.demo, textvariable=result, style='Muted.TLabel').pack(anchor='w', pady=(self.px(12), 0))

    def open_modal(self):
        existing = getattr(self, 'dialog', None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            return
        dialog = self.dialog = ui.Modal(self, '编辑项目', width=480, height=390)
        dialog.secondary.pack(side='right', padx=self.px(8))
        ttk.Label(dialog.body, text='项目名称').pack(anchor='w', pady=(0, self.px(5)))
        ttk.Entry(dialog.body, textvariable=self.var(tk.StringVar, '示例项目', master=dialog)).pack(fill='x')
        ttk.Label(dialog.body, text='优先级').pack(anchor='w', pady=(self.px(12), self.px(5)))
        combo = ui.ThemedCombobox(dialog.body, values=['普通', '重要', '紧急'], state='readonly')
        combo.current(1)
        combo.pack(fill='x')
        ttk.Checkbutton(dialog.body, text='保存后保留当前窗口设置', variable=self.var(tk.BooleanVar, True, master=dialog)).pack(anchor='w', pady=self.px(14))
        dialog.primary.configure(text='保存', command=lambda: (self.status.set('表单已保存（演示）'), dialog.close()))



    def make_menu(self, parent):
        menu = ui.ThemedMenu(parent, tearoff=False)
        menu.add_command(label='新建项目', image=ui.icon(self, 'edit', self.px(15)), compound='left', accelerator='Ctrl+N', command=self.say('新建项目'))
        menu.add_command(label='复制名称', accelerator='Ctrl+C', command=self.say('复制名称'))
        menu.add_separator()
        menu.add_checkbutton(label='显示已完成', variable=self.var(tk.BooleanVar, True))
        order = self.var(tk.StringVar, '名称')
        for value in ('名称', '日期', '大小'):
            menu.add_radiobutton(label='按' + value + '排序', variable=order, value=value)
        menu.add_separator()
        sub = ui.ThemedMenu(menu, tearoff=False)
        sub.add_command(label='导出 CSV', command=self.say('导出 CSV（演示）'))
        sub.add_command(label='导出 JSON', command=self.say('导出 JSON（演示）'))
        menu.add_cascade(label='导出为', menu=sub)
        menu.add_command(label='暂不可用', state='disabled')
        return menu

    def page_menu(self, body):
        self.header(body, 'menu', ('ThemedMenu', 'tk.Menu', 'bind_context_menu', 'MenuButton'))
        ex = self.example(body, '菜单浮层', description='图标、快捷键文字、勾选 / 单选项、分隔线、禁用项与级联子菜单；←/→ 展开返回，Esc 关闭。', code='''
            menu = ui.ThemedMenu(root, tearoff=False)
            menu.add_command(label='新建', accelerator='Ctrl+N', command=new)
            menu.add_cascade(label='导出为', menu=submenu)
            menu.tk_popup(x, y)
        ''')
        menu = self.make_menu(self)
        button = ttk.Button(ex.demo, text='打开菜单')
        button.configure(command=lambda: menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height() + self.px(4)))
        button.pack(anchor='w')
        ex = self.example(body, '右键菜单', code='''
            widget.bind('<Button-3>', lambda e: menu.tk_popup(e.x_root, e.y_root))
        ''')
        area = ttk.Label(ex.demo, text='在此处右键，或聚焦后按 Shift+F10', takefocus=True, anchor='center',
                         padding=self.px(28), style='Muted.TLabel')
        area.pack(fill='x')
        area.bind('<Button-3>', lambda event: menu.tk_popup(event.x_root, event.y_root))
        area.bind('<Shift-F10>', lambda _: menu.tk_popup(area.winfo_rootx(), area.winfo_rooty()+area.winfo_height()))
        ex = self.example(body, '原生 tk.Menu 自动适配', description='旧代码中的 tk.Menu.tk_popup / post 自动使用同一浮层。', code='''
            m = tk.Menu(root, tearoff=False)
            m.add_command(label='刷新')
            m.tk_popup(event.x_root, event.y_root)
        ''')
        legacy = tk.Menu(self, tearoff=False)
        for label in ('刷新', '属性'):
            legacy.add_command(label=label, command=self.say('原生菜单：' + label))
        b2 = ttk.Button(ex.demo, text='原生 tk.Menu')
        b2.configure(command=lambda: legacy.tk_popup(b2.winfo_rootx(), b2.winfo_rooty() + b2.winfo_height() + self.px(4)))
        b2.pack(anchor='w')

    def page_tooltip(self, body):
        self.header(body, 'tooltip', ('Tooltip',))
        ex = self.example(body, '工具提示', description='悬停 0.45 秒或键盘聚焦时出现；不抢焦点，不影响窗口激活。', code='''
            ui.Tooltip(widget, '保存当前文件 (Ctrl+S)')
            ui.Tooltip(widget, lambda: f'当前值：{value.get()}')   # 动态文本
        ''')
        row = self.row(ex.demo, 0)
        save = ttk.Button(row, text='保存', style='Primary.TButton')
        save.pack(side='left', padx=(0, self.px(10)))
        ui.Tooltip(save, '保存当前文件 (Ctrl+S)')
        long = ttk.Button(row, text='长文本提示')
        long.pack(side='left', padx=(0, self.px(10)))
        ui.Tooltip(long, '工具提示会自动换行。较长的说明文字不会超出屏幕，并在靠近屏幕边缘时自动调整位置。')
        counter = [0]
        dynamic = ttk.Button(row, text='动态提示', command=lambda: counter.__setitem__(0, counter[0] + 1))
        dynamic.pack(side='left')
        ui.Tooltip(dynamic, lambda: f'已点击 {counter[0]} 次')

    def page_toast(self, body):
        self.header(body, 'toast', ('notify', 'ToastNotification'))
        ex = self.example(body, '通知', description='不阻塞操作；多条按角落堆叠；悬停时暂停计时。', options=True, code='''
            ui.notify(root, '文件已保存', kind='success')
            ui.notify(root, '网络不稳定', kind='warning', title='请注意', position='top-right', duration=5000)
        ''')
        position = self.var(tk.StringVar, 'bottom-right')
        row = self.row(ex.demo, 0)
        for kind, text in [('success', '成功'), ('info', '信息'), ('warning', '警告'), ('danger', '失败')]:
            ttk.Button(row, text=text, style=kind.title() + '.Outline.TButton',
                       command=lambda k=kind, t=text: ui.notify(self, f'{t}：这是自动消失的通知。', kind=k, position=position.get())).pack(side='left', padx=(0, self.px(8)))
        ex.option(ttk.Label(ex.options, text='位置'))
        for value, text in [('bottom-right', '右下角'), ('top-right', '右上角')]:
            ex.option(ttk.Radiobutton(ex.options, text=text, value=value, variable=position))

    # layout ----------------------------------------------------------------
    def page_settings_card(self, body):
        self.header(body, 'settings_card')
        group = ui.Accordion(body, '工作区设置', opened=True)
        group.pack(fill='x')
        row = ui.SettingRow(group.body, '自动保存')
        row.pack(fill='x')
        ttk.Checkbutton(row.action, variable=self.var(tk.BooleanVar, True)).pack()

    def page_tabs(self, body):
        self.header(body, 'tabs', ('ttk.Notebook',))
        ex = self.example(body, '标签页', description='Ctrl+Tab 切换，Home / End 跳到首尾；禁用的标签不可选。', options=True, code='''
            notebook = ttk.Notebook(parent)
            notebook.add(frame, text='基本')
            notebook.add(other, text='禁用', state='disabled')
        ''')
        notebook = ttk.Notebook(ex.demo)
        notebook.pack(fill='x')
        for text in ['基本', '高级', '网络', '禁用']:
            frame = ttk.Frame(notebook, padding=self.px(16))
            notebook.add(frame, text=text, state='disabled' if text == '禁用' else 'normal')
            ttk.Label(frame, text=f'{text}设置').pack(anchor='w', pady=(0, self.px(8)))
            ttk.Entry(frame).pack(fill='x', pady=self.px(4))
            ttk.Checkbutton(frame, text='启用当前选项', variable=self.var(tk.BooleanVar)).pack(anchor='w', pady=self.px(4))
        count = [4]
        def add_tab():
            count[0] += 1
            frame = ttk.Frame(notebook, padding=self.px(16))
            ttk.Label(frame, text=f'新标签 {count[0]} 的内容').pack(anchor='w')
            notebook.add(frame, text=f'标签 {count[0]}')
            notebook.select(frame)
        def close_tab():
            current = notebook.select()
            if current and len(notebook.tabs()) > 1:
                notebook.forget(current)
        ex.option(ttk.Button(ex.options, text='添加标签', command=add_tab))
        ex.option(ttk.Button(ex.options, text='关闭当前标签', command=close_tab))

    def page_split(self, body):
        self.header(body, 'split', ('ttk.Panedwindow',))
        ex = self.example(body, '水平分割', description='拖动中间分隔条，或聚焦后用方向键调整（Shift 精细）。', code='''
            paned = ttk.Panedwindow(parent, orient='horizontal')
            paned.add(left, weight=1); paned.add(right, weight=3)
        ''')
        paned = ttk.Panedwindow(ex.demo, orient='horizontal', height=self.px(180))
        paned.pack(fill='x')
        for text, weight in [('资源区域', 1), ('内容工作区', 3)]:
            frame = ttk.Frame(paned, padding=self.px(14))
            paned.add(frame, weight=weight)
            ttk.Label(frame, text=text, style='Strong.TLabel').pack(anchor='w')
            ttk.Label(frame, text='拖动分隔条调整宽度', style='Muted.TLabel').pack(anchor='w', pady=self.px(6))
        ex = self.example(body, '垂直分割', code='''
            ttk.Panedwindow(parent, orient='vertical')
        ''')
        vertical = ttk.Panedwindow(ex.demo, orient='vertical', height=self.px(180))
        vertical.pack(fill='x')
        for title in ['上方区域', '下方区域']:
            pane = ttk.Frame(vertical, padding=self.px(10))
            vertical.add(pane, weight=1)
            ttk.Label(pane, text=title).pack(anchor='w')

    def page_card(self, body):
        self.header(body, 'card')
        for selected, text in [(False, '普通卡片'), (True, '选中卡片')]:
            card = ui.Card(body, selected=selected, padding=self.px(16))
            card.pack(fill='x', pady=4)
            ttk.Label(card, text=text).pack(anchor='w')

    # navigation ------------------------------------------------------------

    def page_sidebar(self, body):
        self.header(body, 'sidebar', ('Sidebar', 'SegmentedControl'))
        ex = self.example(body, '紧凑侧栏', options=True, code='''
            sidebar = ui.Sidebar(parent, [('all', '全部项目', 'library'), ('star', '我的收藏', 'star')], on_select)
            sidebar.set_collapsed(True)
        ''')
        row = ttk.Frame(ex.demo, height=self.px(190))
        row.pack(fill='x')
        row.pack_propagate(False)
        view = self.var(tk.StringVar, '全部项目')
        sidebar = ui.Sidebar(row, [('all', '全部项目', 'library'), ('star', '我的收藏', 'star'), ('settings', '设置', 'settings')],
                             lambda key: view.set({'all': '全部项目', 'star': '我的收藏', 'settings': '设置'}[key]), width=self.px(180))
        sidebar.pack(side='left', fill='y')
        sidebar.select('all', notify=False)
        ttk.Label(row, textvariable=view, style='Demo.Big.TLabel', padding=self.px(20)).pack(side='left', anchor='n')
        collapsed = self.var(tk.BooleanVar, False)
        def collapse():
            sidebar.set_collapsed(collapsed.get())
            sidebar.configure(width=self.px(64 if collapsed.get() else 180))
        ex.option(ttk.Checkbutton(ex.options, text='收起为图标', variable=collapsed, command=collapse))

    # status ----------------------------------------------------------------
    def page_progress(self, body):
        self.header(body, 'progress')
        ex = self.example(body, '确定进度')
        value = self.var(tk.DoubleVar, 65)
        slider = ui.ProgressSlider(ex.demo, from_=0, to=100, variable=value)
        ui.TextProgress(ex.demo, variable=value, maximum=100).pack(fill='x')
        slider.pack(fill='x')

    def page_meter(self, body):
        self.header(body, 'meter', ('Meter', 'Badge'))
        ex = self.example(body, '仪表', description='圆环可拖动或用方向键调整；阈值决定颜色。', code='''
            ui.Meter(parent, variable=value, interactive=True, subtext='完成率',
                     thresholds=[(60, 'success'), (85, 'warning'), (100, 'danger')])
        ''')
        value = self.var(tk.DoubleVar, 65)
        thresholds = [(60, 'success'), (85, 'warning'), (100, 'danger')]
        row = self.row(ex.demo, 0)
        ui.Meter(row, variable=value, interactive=True, subtext='完成率', size=170, thresholds=thresholds).pack(side='left', padx=(0, self.px(30)))
        ui.Meter(row, variable=value, meter_type='semi', subtext='资源使用', size=170, thresholds=thresholds).pack(side='left')
        ui.ValueSlider(ex.demo, variable=value, unit='%').pack(fill='x', pady=(self.px(10), 0))
        ex = self.example(body, '状态徽章', code='''
            ui.Badge(parent, text='已完成', kind='success')
        ''')
        row = self.row(ex.demo, 0)
        for kind, text in [('success', '已完成'), ('warning', '待审核'), ('danger', '失败'), ('info', '进行中'), ('neutral', '草稿')]:
            ui.Badge(row, text=text, kind=kind).pack(side='left', padx=(0, self.px(8)))

    # charts ----------------------------------------------------------------
    def chart_clicked(self, data):
        name = data.get('series', data.get('name', ''))
        value = data.get('y', data.get('value', ''))
        self.status.set(f'图表点击：{name} · {data.get("label", "")} · {value}')

    def page_line(self, body):
        self.header(body, 'line', ('LineChart', 'ScatterChart'))
        ex = self.example(body, '折线图', description='悬停查看数值；滚轮缩放，拖动平移，双击重置；点击图例隐藏系列。', options=True, code='''
            chart = ui.LineChart(parent, series=[{'name': '本周', 'values': [12, 18, 14]}],
                                 labels=['周一', '周二', '周三'], on_click=print)
            chart.set_data([{'name': '本周', 'values': new_values}])
        ''')
        labels = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
        line = ui.LineChart(ex.demo, series=[{'name': '本周', 'values': [12, 18, 14, 26, 23, 34, 29]},
                                             {'name': '上周', 'values': [8, 11, 15, 17, 19, 20, 24]}],
                            labels=labels, height=220, on_click=self.chart_clicked)
        line.pack(fill='x')
        counter = [0]
        def refresh():
            counter[0] += 1
            rng = random.Random(counter[0])
            line.set_data([{'name': '本周', 'values': [rng.randint(10, 36) for _ in labels]}, {'name': '上周', 'values': [8, 11, 15, 17, 19, 20, 24]}])
        ex.option(ttk.Button(ex.options, text='随机数据', style='Primary.TButton', command=refresh))
        ex.option(ttk.Button(ex.options, text='重置缩放', command=line.reset_view))
        ex = self.example(body, '散点图', code='''
            ui.ScatterChart(parent, series=[{'name': '观测 A', 'points': [(x, y), ...]}])
        ''')
        rng = random.Random(7)
        ui.ScatterChart(ex.demo, series=[{'name': '观测 A', 'points': [(round(rng.uniform(8, 80), 1), round(rng.gauss(45, 12), 1)) for _ in range(60)]},
                                         {'name': '观测 B', 'points': [(round(rng.uniform(25, 95), 1), round(rng.gauss(65, 10), 1)) for _ in range(60)]}],
                        height=220, on_click=self.chart_clicked).pack(fill='x')

    def page_bar(self, body):
        self.header(body, 'bar', ('ColumnChart', 'DonutChart', 'PieChart', 'BarChart'))
        ex = self.example(body, '分组柱状图', description='支持正负值；点击柱形触发回调。', code='''
            ui.ColumnChart(parent, series=[{'name': '流入', 'values': [12, 18]}, {'name': '流出', 'values': [-6, -9]}],
                           labels=['一月', '二月'])
        ''')
        ui.ColumnChart(ex.demo, series=[{'name': '流入', 'values': [12, 18, 15, 21, 24, 19]}, {'name': '流出', 'values': [-6, -9, -5, -8, -10, -7]}],
                       labels=['一月', '二月', '三月', '四月', '五月', '六月'], height=220, on_click=self.chart_clicked).pack(fill='x')
        ex = self.example(body, '饼图 / 环形图', options=True, code='''
            donut = ui.DonutChart(parent, data=[('已完成', 42), ('处理中', 18)])
            donut.set_hole(0)     # 变为饼图
        ''')
        donut = ui.DonutChart(ex.demo, data=[('已完成', 42), ('处理中', 18), ('待处理', 12), ('已取消', 5)], height=220, on_click=self.chart_clicked)
        donut.pack(fill='x')
        ex.option(ttk.Button(ex.options, text='切换饼图 / 环形', command=lambda: donut.set_hole(0 if donut.hole else .62)))
        ex = self.example(body, '简易柱状图', code='''
            ui.BarChart(parent, [12, 20, 16], ['周一', '周二', '周三'])
        ''')
        chart = ui.BarChart(ex.demo, [12, 20, 16, 28, 22], ['周一', '周二', '周三', '周四', '周五'])
        chart.canvas.configure(height=self.px(150))
        chart.pack(fill='x')

    # media -----------------------------------------------------------------
    def page_image(self, body):
        self.header(body, 'image', ('ImageViewer',))
        ex = self.example(body, '图片查看', description='滚轮缩放，拖动平移，双击适应窗口；“打开”可载入本地 PNG / GIF。', code='''
            viewer = ui.ImageViewer(parent, height=260)
            viewer.set_image(tk.PhotoImage(file='photo.png'))
        ''')
        viewer = ui.ImageViewer(ex.demo, height=260)
        viewer.pack(fill='x')
        image = tk.PhotoImage(master=self, width=720, height=260)
        image.put('#EAF3FF', to=(0, 0, 720, 260))
        for i, (color, box) in enumerate([('#0067C0', (40, 40, 210, 220)), ('#19A58B', (240, 90, 440, 220)), ('#E9A13B', (470, 130, 680, 220))]):
            image.put(color, to=box)
        image.put('#FFFFFF', to=(60, 60, 190, 80))
        viewer.set_image(image)

    def page_color(self, body):
        self.header(body, 'color', ('ColorPicker', 'ColorDialog'))
        ex = self.example(body, '颜色选择', code='''
            picker = ui.ColorPicker(parent, color='#0067C0', command=print)
            value = ui.ColorDialog(root, color=picker.get_color()).show_result()
        ''')
        swatch = tk.Frame(ex.demo, height=self.px(10), background='#0067C0')
        picker = ui.ColorPicker(ex.demo, command=lambda color: (swatch.configure(background=color), self.status.set('颜色：' + color)))
        picker.pack(fill='x')
        swatch.pack(fill='x', pady=self.px(8))
        def dialog():
            value = ui.ColorDialog(self, color=picker.get_color()).show_result()
            if value:
                picker.set_color(value)
        ttk.Button(ex.demo, text='以对话框选择颜色', command=dialog).pack(anchor='w')

    def page_font(self, body):
        self.header(body, 'font', ('FontPicker', 'FontDialog'))
        ex = self.example(body, '字体选择', code='''
            picker = ui.FontPicker(parent)
            font = ui.FontDialog(root).show_result()     # tkinter.font.Font 或 None
        ''')
        ui.FontPicker(ex.demo).pack(fill='x')
        def dialog():
            result = ui.FontDialog(self).show_result()
            if result:
                self._picked_font = result
                self.status.set('已选择字体：' + str(result.actual()))
        ttk.Button(ex.demo, text='以对话框选择字体', command=dialog).pack(anchor='w', pady=(self.px(10), 0))

    # window & system -------------------------------------------------------


    def page_dpi(self, body):
        import json
        self.header(body, 'dpi')
        report = json.loads((Path(__file__).resolve().parent / 'docs' / 'gallery-benchmark.json').read_text(encoding='utf8'))
        box = self.example(body, '本机基准', description='1720 × 990 与 1840 × 990 交替缩放。各进程预热后取 20 次中位数，再取三轮中位数，单位为 ms。')
        keys = ['all', 'entry', 'richtext', 'cardlist']
        table = ttk.Treeview(box.demo, columns=keys+['switch'], height=5)
        table.heading('#0', text='主题')
        table.column('#0', width=self.px(216))
        for key, label in zip(keys+['switch'], ['全部控件', '文本框', '多行文本', '240 行卡片', '缓存切页']):
            table.heading(key, text=label)
            table.column(key, width=self.px(88), anchor='center')
        for mode, label in [('final-reference', 'TkWin11 · 最终版原 Gallery'),
                            ('stock', 'TkWebUI · 原版'),
                            ('optimized', 'TkWebUI · 优化版'),
                            ('matched-reference', 'TkWin11 · 同布局同内核'),
                            ('optimized-reference-dll', 'TkWebUI · 同布局同内核')]:
            values = report['medians_ms'][mode]
            table.insert('', 'end', text=label, values=[f'{values[key]:.1f}' for key in keys+['switch']])
        table.pack(fill='x')



    def page_settings(self, body):
        self.header(body, 'settings')
        ttk.Label(body, text=f'{backend_name} {ui.__version__}  ·  Tk {self.tk.call("package", "provide", "Tk")}').pack(anchor='w')



    def page_flyout(self, body):
        self.header(body, 'flyout', ('ChoicePopup',))
        anchor = ttk.Button(body, text='选择操作')
        def show():
            items = [dict(label=name, command=self.say(name)) for name in ('打开', '重命名', '复制')]
            ui.ChoicePopup(anchor, items, anchor.winfo_rootx(), anchor.winfo_rooty()+anchor.winfo_height(),
                           width=self.px(160), selected=0)
        anchor.configure(command=show)
        anchor.pack(anchor='w')

    def page_navview(self, body):
        self.header(body, 'navview')
        tree = ttk.Treeview(body, show='tree', height=6)
        tree.pack(fill='x')
        for group, pages in [('输入', ['button', 'entry']), ('集合', ['cardlist', 'treeview'])]:
            parent = tree.insert('', 'end', text=group, open=True)
            for key in pages:
                tree.insert(parent, 'end', iid=key, text=self.info[key][1])
        def open_selected(event):
            selected = tree.selection()
            if selected:
                self.open(selected[0])
        tree.bind('<Double-Button-1>', open_selected)
        tree.bind('<Return>', open_selected)

    def page_titlebar(self, body):
        self.header(body, 'titlebar', ('WindowChrome',))
        def show():
            win = tk.Toplevel(self)
            win.withdraw()
            win.configure(background=PALETTE['bg'])
            win.transient(self)
            x = self.winfo_rootx() + (self.winfo_width() - 640) // 2
            y = self.winfo_rooty() + (self.winfo_height() - 320) // 2
            win.geometry(f'640x320+{x}+{y}')
            bar = ttk.Frame(win)
            bar.pack(fill='x')
            title = ttk.Label(bar, text='窗口操作', padding=10)
            title.pack(side='left')
            win._chrome = ui.WindowChrome(win, bar, drag_widgets=(bar, title))
            ttk.Entry(win).pack(fill='x', padx=16, pady=16)
            ui.reveal_window(win)
        ttk.Button(body, text='打开窗口', command=show).pack(anchor='w')

    def page_rows(self, deck):
        # Keep the record variables outside the recycled widget. Only visited
        # records need a model here. Each physical button has one command.
        values = {}
        px = self.px
        def create(parent):
            row = ttk.Frame(parent, padding=(px(24), px(5)))
            row.code = ttk.Label(row, width=11, style='Muted.TLabel')
            row.code.pack(side='left')
            row.name = ttk.Entry(row, width=18)
            row.name.pack(side='left', fill='x', expand=True)
            row.group = ttk.Combobox(row, state='readonly', width=10, values=('水位', '流量', '压力'))
            row.group.pack(side='left', padx=px(12))
            row.enabled = ttk.Checkbutton(row, text='启用')
            row.enabled.pack(side='left')
            def reset():
                name, group, enabled = values[row.index]
                name.set(f'监测点 {row.index + 1:05d}')
                group.set('水位')
                enabled.set(True)
            ttk.Button(row, text='重置', style='Quiet.TButton', command=reset).pack(side='left', padx=(px(12), 0))
            return row

        def bind(row, i):
            if i not in values:
                values[i] = (tk.StringVar(self, f'监测点 {i + 1:05d}'),
                             tk.StringVar(self, ('水位', '流量', '压力')[i % 3]),
                             tk.BooleanVar(self, True))
            name, group, enabled = values[i]
            row.index = i
            row.code.configure(text=f'#{i+1:05d}')
            row.name.configure(textvariable=name)
            row.group.configure(textvariable=group)
            row.enabled.configure(variable=enabled)

        return ui.VirtualRows(deck, count=10000, row_height=px(46), create_row=create, bind_row=bind)

    def page_legacy(self, body):
        self.header(body, 'legacy')
        box = self.example(body, '输入与选择', code='''
            ui.apply_theme(root)
            field = tk.Entry(root)
            ui.set_placeholder(field, '项目名称')
            field.pack(fill='x')
        ''')
        panel = box.demo
        panel.columnconfigure(1, weight=1)
        tk.Label(panel, text='项目名称').grid(row=0, column=0, padx=(0, 18), sticky='w')
        name = tk.Entry(panel)
        name.grid(row=0, column=1, sticky='ew')
        ui.set_placeholder(name, '输入项目名称')
        tk.Button(panel, text='应用', command=lambda: self.status.set(name.get() or '请输入名称')).grid(
            row=0, column=2, padx=(12, 0), sticky='ns')
        tk.Label(panel, text='样本数').grid(row=1, column=0, sticky='w')
        tk.Spinbox(panel, from_=1, to=100, width=9).grid(row=1, column=1, sticky='w', pady=14)
        tk.Label(panel, text='显示方式').grid(row=2, column=0, sticky='w')
        options = tk.Frame(panel)
        options.grid(row=2, column=1, sticky='w')
        mode = self.var(tk.StringVar, '简洁')
        for text in ('简洁', '完整'):
            tk.Radiobutton(options, text=text, variable=mode, value=text).pack(side='left', padx=(0, 18))
        tk.Checkbutton(options, text='显示详情', variable=self.var(tk.BooleanVar, True)).pack(side='left')
        box = self.example(body, '多行文本与列表')
        tk.Listbox(box.demo, listvariable=self.var(tk.StringVar, ('草稿', '待复核', '已完成')),
                   width=14, height=4).pack(side='left', fill='y', padx=(0, 14))
        notes = tk.Text(box.demo, height=4, width=24, wrap='word')
        notes.insert('1.0', '在这里编辑备注')
        notes.pack(side='left', fill='both', expand=True)


def main():
    parser = argparse.ArgumentParser(description="TkWebUI control gallery")
    parser.add_argument("--page", default="all", choices=[row[0] for row in NAVIGATION + BOTTOM if row[0]])
    args = parser.parse_args()
    ui.enable_dpi_awareness()
    Demo(args.page).mainloop()


if __name__ == "__main__":
    main()
