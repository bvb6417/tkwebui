# 更新记录

## 0.6.1 — 2026-12-17

- Windows 使用系统 Tk 时，拖动窗口边缘调整大小会保留子控件已绘制的内容，减少文字和控件反复消失造成的白闪（#10）。
- 在可滚动页面中，鼠标悬停于可用的 `ttk.Combobox` 或 `ThemedCombobox` 上时，滚轮切换选项。到达首尾时，外层页面也保持原位（#11）。
- `FontPicker` 选中字体后可以继续滚动切换并实时预览。搜索得到多个结果时保留候选列表，未搜索时可以连续浏览超过 80 种字体（#12）。

## 0.6.0 — 2026-12-17

### Linux 桌面支持

- 在 Linux 上安装 Pycairo 后，曲线、仪表和图标会使用 Cairo 抗锯齿绘制。保留纯 Python 绘制选项，Windows 继续使用 GDI+。
- XFCE 的 xfwm4 在 X11 会话下支持一体化标题栏、置顶、最小化、最大化和边缘缩放。弹窗支持圆角，在未开启桌面合成时使用浅色轮廓。
- 改进中文字体选择、复选框、单选按钮和 X11 鼠标滚轮。可选依赖可通过 `pip install "tkwebui[linux]"` 安装，详见 [Linux 安装与验证](https://github.com/bvb6417/tkwebui/blob/v0.6.0/docs/linux.md)。
- 保留 Python 3.15 的下拉框销毁修复（#9），统一清理滚轮绑定，避免重复删除 Tcl 回调。

在 Ubuntu 24.04 ARM64、XFCE 4.18 和 Tk 8.6 上验证。其他窗口管理器沿用系统标题栏。

## 0.5.0 — 2026-12-12

### 长列表与实时输出

- 新增 `VirtualRows`，等高表单和变高列表均可复用可见行控件。支持跳转、单行刷新、追加与截短，跨段跳转时先完成目标行的布局。
- 新增 `TextStream` 和 `RoundedText.stream`，可合并连续输出或增量更新纯文本快照。开启跟随后，向上翻阅时暂停自动滚动。
- 新增 `ScrollArea.show()` 和 `preserve_view()`，减少重复布局，支持在上方插入内容后保持阅读位置。

### 控件与绘制

- `DataTable.insert_row()` 增量筛选和定位记录，新增 `extend_rows()` 批量追加。电子表格只更新受影响的可见单元格，卡片列表按记录 ID 保持阅读位置。
- 补齐经典输入框、按钮和选择控件的主题适配。已有自定义样式的程序可在首次调用 `apply_theme()` 时传入 `classic_defaults=False`。
- 改进图表、取色器、图片查看器及进度控件。默认进度文字按 `value / maximum` 计算百分比，可用 `mask='{value:.0f}%'` 保留旧格式。
- Windows x64 运行时减少重复重绘，改善最小化还原时含嵌图、代码框或表格的 Text 黑块。请在 `tkinter` 前导入 `tkwebui` 以启用随附运行时。

[实时更新与变高行](https://github.com/bvb6417/tkwebui/blob/v0.5.0/docs/live-updates.md) · [十万条记录示例](https://github.com/bvb6417/tkwebui/blob/v0.5.0/examples/live_updates.py) · [页面切换与长表单](https://github.com/bvb6417/tkwebui/blob/v0.5.0/docs/steady-pages.md)

## 0.4.2 — 2026-12-06

- Windows x64 的默认安装包附带经过左上角拉伸录屏对照的 Tk 8.6 运行时。在兼容环境先导入 tkwebui，普通 Tkinter 应用即可启用；已有 Tk 解释器继续使用当前内核。
- apply_theme 为既有和新建的常规多行文本、列表、组合框和 Python 弹出菜单应用主题。空输入框在聚焦时让出插入光标；选中卡片的直接子标签继承底色。
- WindowChrome 保留标题栏输入控件与顶部缩放区之间的间距，边角与客户区同色。ScrollArea 默认预留滚动条位置，可用 reserve_scrollbar=False 恢复旧布局。
- 日历翻月时保持格子尺寸，提示框避开指针，水平 TextProgress 与等宽 ProgressSlider 默认对齐。track_inset=0 可恢复通栏进度轨道。

## 0.4.1 — 2026-12-05

- CardList 仅为可见行及上下缓冲行创建 Canvas 图元。240 行基准的缩放中位耗时由 69.1 ms 降至 30.3 ms。
- ScrollArea 在 Tcl 内收集需要处理 Configure 的控件尺寸。WindowChrome 独立处理顶层布局事件，减少设置窗口尺寸时非客户区导致的重复布局。
- 新增无动画的 38 页控件 Gallery，可运行 `python gallery.py`。本机测试条件与跨主题对照见 `docs/gallery-benchmark.json`。

## 0.4.0 — 2026-12-04

- **性能强化**：
  - `apply_theme` 移除重复光栅构建、共享 `_cached_patch` 并缩小非卡片 9-slice 贴图尺寸，新增 `tcl_bridge` 延迟 `<<ThemeChanged>>` 与单入口 `on_map` 分发，主题初始化显著加速。
  - `Card` 改为原生 C 绘制的 `Card.TFrame` 9-slice（移除独立子 `Canvas` HWND 与缩放重绘），自定义 `border_color` 走 `additive_styles` 零全树广播。
  - `Spreadsheet` 改为常驻 Canvas 图元池与差分选区更新；`CardList` 支持增量切换选中与截断缓存；`CalendarPopup` 复用 42 个常驻日期按钮；`DonutChart`、`Meter`、`ColorPicker`、`ImageViewer` 不透明表面改走原始 PPM (`P6`) 并原地复用 `PhotoImage`。
  - `ScrollArea` 在 `<Unmap>` 时隐藏内嵌窗口、改用单次根级滚轮分发，并只在绑定 `<Configure>` 的控件上派发合成事件。
- **滚动条按需显隐与默认体验修复**：
  - `apply_theme(root, auto_hide_scrollbars=True)` 默认为普通 `ttk.Scrollbar`（同时支持 `grid` 与 `pack`）开启按需自动显隐，支持全局关闭或通过 `bar._tkwebui_auto_hide = False` / `detach_auto_hide(bar)` 单独退出。
  - `AutoScrollbar` 新增 `pack()` 支持并在重新显示时精确恢复兄弟排版顺序；`RoundedText` 默认 `wrap='word'` 不再生成多余横向滚动条；修复高 DPI 下短 `ChoicePopup` / `MenuPopup` 误出滚动条；`DataTable` 默认高度匹配 `page_size` 且纵向滚动条自动对齐表头下沿。
  - 统一关闭按钮、开关、复选/单选框的焦点虚线框（`focusthickness=0`）；新增 `reveal_window(root, callback=None)` 消除 Windows 启动闪烁。
- **可选原生绘制运行时与 `WindowChrome` 协同**：
  - 新增可选依赖 `tkwebui[native]`（依赖 `tk-native-win`），在 `import tkinter` 之前导入 `tkwebui` 即可在 Windows x64（Python 3.8–3.13）自动启用隔离的原生绘制 Tcl/Tk 8.6 运行时，其他环境静默回退；提供 `activate_native()`、`native_active()`、`native_info()`、`native_stats(root)`。
  - `WindowChrome` 合并标题栏按钮边缘同步（`check_caption_edges.py`），移除 `WM_NCPAINT` 吞噬与最大化 `WM_SETREDRAW(0)`，原版 Tk 下默认启用主题底色 `WM_ERASEBKGND` 缓解，检测到补丁 `tk86t.dll` 时自动切换原生协同。

## 0.3.2 — 2026-11-08

- 修复多显示器下 Dropdown / ThemedCombobox 和 Tooltip 跑到主屏边缘的问题，按触发控件所在显示器工作区定位（#7、#8）。
- 修复菜单在左侧、上方副屏的负坐标定位；提示框在底部空间不足时向上展开，长文字限制到工作区宽度。
- 新增 8 项真实 Tk 弹窗回归测试，覆盖模拟多屏工作区、子窗口独立定位、负坐标及边界；实体左侧副屏的演示程序启动和截图检查通过。
- 添加 PyPI 发行配置，提供无第三方必需依赖的 wheel 和源码包；版本号统一读取库内 `__version__`。
