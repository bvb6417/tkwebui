# 实时更新与变高行

这些功能都在 `tkwebui` 包内。可以直接运行 [十万条记录示例](../examples/live_updates.py)。示例只使用系统 Tk、TkWebUI 和内存数据，Windows x64 在支持原生运行时的环境下会自动启用随库提供的 DLL。

## 原接口直接受益

- `DataTable.insert_row(values)` 会筛选新记录并按当前排序定位。在可见页外追加时，已有 Treeview 行保持不动。页内追加保留已有行的焦点和选择。需要同时追加一批时，`table.extend_rows(rows)` 会验证整批列数，返回各行 ID。已有排序的大批记录会统一排序一次。
- `Spreadsheet.set_cell(row, column, value)` 在原尺寸内不再遍历所有行。多次写入在空闲时合并，只有可见且文字有变化的单元格需要更新。全选后滚动只比较屏幕内的选区，复制和导出仍读取完整模型。
- `CardList.set_rows(rows, active_id)` 复用已创建的行和点击区域。向下滚动后，如果顶部记录仍存在，列表按它的 ID 和行内偏移恢复阅读位置。每条记录应有稳定、唯一的 `id`。程序化跳转可用 `cards.yview('moveto', 0.75)`。

## 多行文本输出

原生 `tk.Text` 使用 `out = ui.TextStream(text)`。在 `ui.RoundedText` 中，`out = text.stream` 会按需创建写入器。所有 Tk 操作在界面线程执行。

```python
log = ui.RoundedText(root, height=8, state='disabled')
log.pack(fill='both', expand=True)
out = log.stream
out.follow = True
for part in ('文件 3', '  校验完成', '\n'):
    out.write(part)
out.flush()
```

`write` 接收新片段。连续调用会合并到同一次空闲回调，需要立刻读回内容时才调用 `flush()`。默认不主动滚动。开启 `follow` 后，只有读者本来就在末尾时才跟随新内容。用户向上翻阅会暂停跟随。

如果上游每次给出完整的纯文本，改用 `out.set(full_text)`。相同内容不会改写，末尾增长只插入增量，修订从第一个差异处开始。一次刷新前多次收到快照只提交最后一份。含嵌入图片或窗口的 Text 可用 `write` 追加；`set` 会拒绝覆盖嵌入对象。需要重新解析富文本或修改已有标签时由应用处理。写入器关闭后仍可继续使用原控件。

## 变高列表

`VirtualRows` 保留等高模式。使用 `variable_height=True` 后，`row_height` 表示尚未显示的记录的估计高度，单位为像素。行模板用真实控件的请求高度决定实际布局。

```python
import tkwebui as ui
import tkinter as tk
from tkinter import ttk

ui.enable_dpi_awareness()
root = tk.Tk()
root.geometry('840x560')
ui.apply_theme(root)
items = ['记录 %d' % i + '\n详情' * (i % 3) for i in range(10000)]

def create(parent):
    return ttk.Label(parent, padding=10, justify='left')

def bind(row, index):
    row.configure(text=items[index])

rows = ui.VirtualRows(root, count=len(items), row_height=60,
                      variable_height=True, create_row=create, bind_row=bind)
rows.pack(fill='both', expand=True)
rows.see(5000)
root.mainloop()
```

| 数据变化 | 调用方式 |
|---|---|
| 仅一条记录更新 | 改完模型后调用 `rows.invalidate(index)` |
| 末尾追加或截短，原有顺序不变 | `rows.set_count(len(items))` |
| 替换、重排或重新筛选 | `rows.reload(len(items))` |
| 跳转到某行 | `rows.see(index)`，索引从 0 开始 |
| 读取真正可见的记录 | `rows.visible_range()`，不包含缓冲行 |

行控件会复用。将输入值和展开状态保存在模型中，每次绑定都要重设对应的字段和事件所使用的记录索引。避免把数据索引捕获为只在创建时设置的常量。变高列表用稀疏树状数组记录已测高度与估计值的差，只对实际出现的记录测量。跳到不相交的区间时，会保留两组有限的控件供交替排版。连续滚动仍复用重叠行。改变宽度会清除过期的离屏测量值并尽量保持当前行的屏幕位置。

## 普通 ScrollArea

用户翻阅期间，需要在上方插入控件或展开分组时，可用一个已显示且不会被删除的子控件作为锚点。

```python
with area.preserve_view(anchor_label):
    earlier.pack(before=first_row, fill='x')
```

请将同一批布局编辑放进同一个上下文。库在退出时结算布局，再按锚点的像素位置校正滚动。超出可滚动范围时 Tk 会夹到边界。适用于已经用 pack、grid 或 place 排版的普通内容。虚拟列表可直接使用自身的记录索引接口。
