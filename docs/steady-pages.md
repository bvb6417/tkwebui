# 复杂页面和长表单

直接运行仓库内的 `main.py` 可以试用一万行可编辑表单，运行 `gallery.py` 可以浏览全部控件。Windows x64 应先导入 `tkwebui`，再导入 `tkinter`，这样解释器会优先加载本目录随附的 Tk 8.6.12。

## 现有页面

已经使用 `apply_theme` 的程序会自动获得首次映射优化、卡片行复用、表格查询和绘制改进。主题通过低优先级的 Tk 资源设置普通输入框、按钮、选择控件和容器。选项会避开调用方已指定的颜色或图片。需要保留原生控件尺寸或已有皮肤时，在第一次调用时传入 `classic_defaults=False`。自定义图形、固定字符宽度、无指示器的旧复选框及单选框保持原有表示方式。

同一容器中的多个页面可以交给 `ScrollArea.show(previous)` 管理。容器需要已有实际宽高。首次显示可在 `reveal_window` 回调中完成。此用法使用 `place`，容器内的页面应统一使用 `show` 切换。

```python
import tkwebui as ui
import tkinter as tk
from tkinter import ttk

ui.enable_dpi_awareness()
root = tk.Tk()
root.withdraw()
root.geometry('880x620')
ui.apply_theme(root)
nav = ttk.Frame(root)
nav.pack(fill='x')
deck = ttk.Frame(root)
deck.pack(fill='both', expand=True)
pages = [ui.ScrollArea(deck) for _ in range(2)]
active = None

def open_page(index):
    global active
    pages[index].show(active)
    active = pages[index]

for i, name in enumerate(('参数', '备注')):
    ttk.Button(nav, text=name, command=lambda n=i: open_page(n)).pack(side='left')
    ttk.Label(pages[i].body, text=name).pack(anchor='w')
    ttk.Entry(pages[i].body).pack(fill='x')

ui.reveal_window(root, lambda: open_page(0))
root.mainloop()
```

旧的 `prepare(width, height)` 仍可用。布局由 Tk 的尺寸事件驱动，库不再补发一轮合成的 Configure 通知。隐藏后再显示，画布会等自身映射完成才恢复内容。

## 可编辑等高列表

`VirtualRows` 默认保留视口上下各两行缓冲。创建函数只创建控件。绑定函数在行被复用时更新每个字段、选择状态和事件对应的记录。把编辑结果存入数据模型或每条记录自己的变量。按钮命令只需注册一次，读取行当前的记录索引即可。完整例子见 `gallery.py` 中的 `page_rows`。

```python
values = {}

def create_row(parent):
    return ttk.Entry(parent)

def bind_row(entry, index):
    if index not in values:
        values[index] = tk.StringVar(root, f'记录 {index+1}')
    entry.configure(textvariable=values[index])

rows = ui.VirtualRows(deck, count=10000, row_height=round(root.winfo_fpixels('1i') * 42 / 96),
                      create_row=create_row, bind_row=bind_row)
rows.show(active)
active = rows
rows.see(9999)
```

`row_height` 使用像素。数据变化时调用 `reload(count=新行数)`。程序化滚动可用 `see(index)` 或 `yview('moveto', fraction)`，在画布绘制前绑定目标行。行高随文本、表格或图片变化时可启用 `variable_height=True`，详见 [实时更新与变高行](live-updates.md)。

## 原生富文本绘制

聊天区的代码块、表格和嵌图由 Tk Text 持有。旧内核遇到嵌入资源会放弃本轮同步绘制。新内核在显示行有效时复用 Tk 的行布局、裁剪、边框和文字绘制逻辑，只允许内建文字、插入标记和已验证的 PhotoImage。嵌入窗口由各自的 HWND 绘制。未知图像类型、布局无效或带脚本的同步请求继续由正常事件循环处理。最小化还原时，支持 DWM 的窗口在本轮绘制完成后恢复合成，不插入定长等待。

可在导入前设置环境变量 `TKWEBUI_NO_NATIVE=1`，在新进程中使用系统 Tk 对照。用 `ui.native_info()` 检查 DLL 路径，用 `ui.native_stats(root)` 查看 `rich_text_paint`、`rich_text_deferred` 和还原时的合成计数。

## Windows 重绘与性能测量

`0.5.0` 的 Windows DLL 会区分普通重绘和已经在同一轮原生消息内完成的重绘。旧程序可继续监听 Expose。卡片列表的圆角背景按尺寸和配色共享，悬停与选择文字仍按行更新。滚动基准中应同时记录 DLL 的实际加载路径、哈希、widget_draw 和 synchronous_actual_paint 计数，以免将 Python 层优化混入内核对照。
