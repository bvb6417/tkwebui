# TkWebUI · 现代 Web 风格的 Tkinter 主题与控件

给 Python 自带的 `tkinter` / `ttk` 换一身现代 Web 应用风格的外观，并补齐一批科研、工程与桌面小工具常用控件。

- **标准库为核心**：所有核心控件仅基于 Python 标准库与 `tkinter`，不依赖 ttkbootstrap、customtkinter、NumPy 或浏览器内核（`ImageViewer` 可选 Pillow 以支持 JPEG/WebP）。
- **不用外部皮肤图**：圆角、图标、开关、仪表与抗锯齿曲线都在内存中按 DPI 生成，没有外部 PNG 皮肤文件。
- **Linux 桌面支持（0.6+）**：可选 Cairo 渲染、X11 鼠标滚轮、中文字体和 XFCE 一体化标题栏。[安装与验证](docs/linux.md)
- **Windows 原生绘制优化（0.4+）**：Windows x64（Python 3.8–3.13、Tk 8.6）通过 `pip install tkwebui` 默认附带已验证的 Tcl/Tk 8.6 原生绘制运行时，在 `import tkinter` 之前导入 `tkwebui` 即可自动启用，减少拉伸重绘与闪白；其他环境静默回退到系统 Tk。
- **开箱适配旧控件**：创建窗口后调用 `apply_theme(root)`，除了全部 `ttk` 控件自动换肤，0.4.2 起也会自动适配既有和新建的 `tk.Text`、`tk.Listbox`、`ttk.Combobox` 下拉浮层与 `tk.Menu` 弹出菜单，并为普通 `ttk.Scrollbar` 默认开启按需自动显隐。
- **两种接入方式**：既可通过 `pip install tkwebui` 安装，也可直接把仓库里的 `tkwebui` 文件夹放进自己的项目纯标准库运行，方便阅读与按需修改源码。

> A modern, Web-style theme and widget set for Python's built-in tkinter/ttk. Standard library core,
> no external theme images, optional verified native Win32 Tk 8.6 runtime on Windows x64,
> Excel-like spreadsheet with copy/paste, and native interactive charts. Docs and demos are in Chinese.

![TkWebUI Gallery：一体化标题栏、左侧导航与 Excel 式单元格表格](docs/images/gallery-spreadsheet.png)

## 控件 Gallery 与演示

`0.5.0` 支持变高记录、流式输出和增量表格更新。旧项目使用原有的 `DataTable.insert_row`、`Spreadsheet.set_cell` 和 `CardList.set_rows` 即可获得增量更新。详见 [实时更新与变高行](docs/live-updates.md) 及 [复杂页面与等高表单](docs/steady-pages.md)。

- 双击 [examples/live_updates.py](examples/live_updates.py) 可查看十万条变高记录、展开行、首尾跳转和日志追加。
- 双击 [main.py](main.py) 可直接打开一万行可编辑表单。

仓库还提供两套交互式演示程序（可从 [GitHub 源码](https://github.com/bvb6417/tkwebui) 或 PyPI 源码包直接运行）：

- **39 页控件 Gallery**（推荐，每页附可展开的示例代码与实时选项）：

  ```bash
  python gallery.py
  python gallery.py --page spreadsheet   # 直接打开单元格表格页
  python gallery.py --page cardlist      # 直接打开 240 行虚拟化卡片列表
  python gallery.py --page dpi           # 查看本机缩放与切页性能对照
  ```

- **12 页精简演示**（按场景汇总展示）：

  ```bash
  python demo.py
  python demo.py --page 7                # 直接打开第 7 页（可编辑表格）
  ```

### 历史性能对照（v0.4.1）

0.4.1 的主要改动包括`Card` 改用原生 C 绘制的 9-slice 边框（移除独立子 `Canvas` 窗口句柄）、`CardList` 仅渲染可见行及上下缓冲行、`Spreadsheet` 复用常驻图元池并按差分更新选区、`ScrollArea` 将子控件尺寸采集下沉至 Tcl。

本机基准（Windows、144 DPI、`1720×990` 与 `1840×990` 交替拉伸，预热 2 次后测 20 次中位数并取 3 个新进程中位数；`CardList` 为 240 行，原始数据见 [docs/gallery-benchmark.json](docs/gallery-benchmark.json)）：

| 方案 | 全部控件 | 文本框 | 多行文本 | 240 行卡片 | 缓存切页 |
| --- | ---: | ---: | ---: | ---: | ---: |
| TkWebUI 0.4.0（优化前） | 52.4 ms | 31.4 ms | 32.7 ms | 69.1 ms | 37.0 ms |
| **TkWebUI 0.4.1+（优化后）** | **46.3 ms** | **26.5 ms** | **27.9 ms** | **30.3 ms** | **36.5 ms** |
| TkWin11（同布局同内核对照） | 85.2 ms | 32.2 ms | 43.4 ms | 125.9 ms | 49.4 ms |

![TkWebUI Gallery 性能对照页](docs/images/gallery-benchmark.png)

## 如何选择：TkWebUI 还是 TkWin11

[TkWin11](https://github.com/bvb6417/tkwin11) 由 TkWebUI 分支而来，两者的控件大体相同，取舍不同：

| | TkWebUI | TkWin11 |
| --- | --- | --- |
| 外观 | 现代 Web 应用风格 | Windows 11 Fluent |
| 实现 | 样式一次生成后固定，不改写 Tk 底层控件命令；结构更精简 | 运行时接管样式、图片、字体和控件命令，支持动画、多显示器 DPI 和一键换肤 |
| 接入 | 创建窗口后调用 `apply_theme(root)`，换肤 `ttk` 控件并自动适配 `tk.Text` / `tk.Listbox` / `ttk.Combobox` 下拉与 `tk.Menu` 弹层 | 创建窗口前调用 `tkwin11.install()`，`tk.Button`、`tk.Label`、`tk.Frame` 等经典控件也一并换肤 |
| 动效 | 无过渡动画 | 悬停、按下、开关、导航和页面切换均有过渡 |
| 缩放/切页开销 | 见上表实测（240 行卡片拉伸 30.3 ms，缓存切页 36.5 ms） | 同布局同内核下高于 TkWebUI（240 行卡片 125.9 ms，缓存切页 49.4 ms） |
| 平台 | 以 Windows 为主（x64 默认含原生 Tk 运行时），其他平台使用纯 Python 回退（未完整测试） | 以 Windows 11 为目标，一体化标题栏和多显示器适配只在 Windows 生效 |

- **选 TkWebUI**：做科研、工程或内部效率工具，重点是单元格表格、数据表、图表、表单这类高信息密度组件；追求渲染轻量、行为可预期、源码容易排查。
- **选 TkWin11**：做发给 Windows 用户的桌面软件，或希望老 tkinter 程序一行代码换上 Windows 11 观感，愿意为动效和多显示器适配付出一定开销。

两个库不要在同一个 Tk 解释器里混用。

## 快速开始

### 1. 安装

**通过 pip 安装（推荐）：**

```bash
python -m pip install --upgrade tkwebui
```

- 在 **Windows x64 + Python 3.8–3.13（Tk 8.6）** 下，默认安装的平台 wheel 内置了经过拉伸录屏验证的 Tcl/Tk 8.6.12 原生绘制运行时（`tkwebui/_runtime`），并配合 `tk-native-win` 加载器工作。
- 只需把 `import tkwebui` 写在 `import tkinter` 之前即可自动启用；如果先导入了 `tkinter`，或运行在非 Windows x64 / Python 3.14+（Tcl 9.0）环境，会自动静默回退到系统 Tk，不报错。
- 常用控制与诊断接口：
  - 手动关闭原生运行时：在导入前设置环境变量 `TKWEBUI_NO_NATIVE=1`。
  - 查看当前加载状态：`ui.native_info()`、`ui.native_active()`。
  - 读取实时原生绘制计数器：`ui.native_stats(root)`。

**零依赖源码复制：** 也可以直接从仓库把 `tkwebui` 目录复制到自己的项目旁使用，不安装任何第三方包，自动以系统自带 Tk 运行。

### 2. 最小示例

```python
import tkwebui as ui        # 放在 import tkinter 之前以自动启用 Windows 原生运行时
import tkinter as tk
from tkinter import ttk

ui.enable_dpi_awareness()   # 在创建 Tk() 之前调用，高分屏下不发虚
root = tk.Tk()
root.withdraw()
root.title('TkWebUI 示例')
ui.apply_theme(root)        # 自动换肤 ttk 并默认开启普通 ttk.Scrollbar 按需自动显隐

ttk.Button(root, text='保存', style='Primary.TButton').pack(padx=16, pady=8)
ui.Spreadsheet(root, data=[['项目', '数量'], ['资料整理', '12']], rows=12, columns=6).pack(fill='both', expand=True)
ui.LineChart(root, values=[12, 18, 14, 26, 23], labels=['一', '二', '三', '四', '五']).pack(fill='both', expand=True)
ui.reveal_window(root)      # Windows 下通过 DWM Cloak 待布局完成后再显窗，避免启动闪烁
root.mainloop()
```

常用开关：

- 如需关闭普通 `ttk.Scrollbar` 的默认按需自动显隐，可传 `apply_theme(root, auto_hide_scrollbars=False)`，或对单个滚动条设置 `bar._tkwebui_auto_hide = False` / `ui.detach_auto_hide(bar)`。
- 0.4.2 起 `ScrollArea` 默认预留滚动条占位，避免内容增减时横向宽度抖动；如需恢复紧凑旧布局可传 `ScrollArea(parent, reserve_scrollbar=False)`。
- `TextProgress` 默认与等宽 `ProgressSlider` 轨道对齐；如需通栏填充可传 `track_inset=0`。

更多示例见 [examples/](examples/)。

## 截图

以下截图均采自 TkWebUI 0.4.2（Windows 11、150% DPI、`python gallery.py`）：

| | |
| --- | --- |
| ![文本框与输入提示](docs/images/gallery-entry.png) | ![日期选择与日历浮层](docs/images/gallery-date.png) |
| ![折线与散点交互图表](docs/images/gallery-line.png) | ![分组柱状与环形图表](docs/images/gallery-bar.png) |
| ![数据管理表格](docs/images/gallery-datagrid.png) | ![240 行虚拟化卡片列表](docs/images/gallery-cardlist.png) |
| ![仪表与状态徽章](docs/images/gallery-meter.png) | ![颜色选择](docs/images/gallery-color.png) |

菜单浮层与 12 页精简演示的其余截图见 [docs/images](docs/images/)。

### 用它重做界面的程序

开源工具 [文献工作台](https://github.com/bvb6417/literature-suite) 使用这套主题重做了桌面界面：

![文献工作台](docs/images/example-literature-suite.png)

## 组件一览

| 类别 | 组件 |
| --- | --- |
| 原生 ttk / 自动适配控件 | Button、Entry、Spinbox、Checkbutton、Radiobutton、LabelFrame、Notebook、Panedwindow、Treeview、Progressbar、Scale、Scrollbar（默认按需显隐）、Separator、Sizegrip；`tk.Text` / `tk.Listbox` / `ttk.Combobox` 下拉浮层 / `tk.Menu` 弹出菜单（0.4.2 自动适配） |
| 按钮与选择 | 主按钮 / 轻量按钮 / 语义色按钮（实心、描边、链接）、ToggleButton、ToolButton、圆形开关、SquareSwitch、SegmentedControl、Dropdown |
| 输入 | RoundedText、TextStream、ThemedCombobox、DateEntry（带三级日历）、ValidatedEntry（表单校验）、PlaceholderEntry / set_placeholder（输入提示灰字）、ValueSlider、ProgressSlider |
| 菜单与弹窗 | ThemedMenu（图标、快捷键文字、勾选/单选、级联子菜单、键盘操作）、MenuButton、OptionMenu、Modal、Dialogs、ChoicePopup、Tooltip、notify 轻提示 |
| 表格与列表 | SortableTreeview（表头点击排序、自然排序）、**Spreadsheet（Excel 式单元格表格）**、DataTable（搜索、筛选、分页、列管理、CSV 导出）、RoundedListbox |
| 图表 | LineChart、ColumnChart、ScatterChart、DonutChart、PieChart（悬停提示、图例开关、点击回调、滚轮缩放与拖动平移）、BarChart |
| 状态与反馈 | Meter（圆环 / 半圆仪表）、TextProgress（带文字进度条）、Badge |
| 布局与外观 | Card、SectionCard、Sidebar、Accordion、SettingRow、CardList（视口虚拟化）、VirtualRows（等高与变高行）、ScrollArea、ImageViewer、ColorPicker / ColorDialog、FontPicker / FontDialog、WindowChrome（一体化窗口操作栏）、reveal_window |

### Excel 式单元格表格

`Spreadsheet` 面向桌面工具里的数据录入与校对场景：

- 单击定位，拖动 / Shift 选择矩形区域，Ctrl+点击追加不连续单元格；
- Ctrl+C 复制为 TSV，可直接粘贴进 Excel；在 Excel 里复制一块区域，也能 Ctrl+V 粘回来，空间不够时自动扩展；
- 双击 / F2 编辑，Enter、Tab 移动，Delete 清空，Ctrl+Z / Ctrl+Y 撤销重做；
- 常驻 Canvas 图元池，只绘制可见区域，默认最多支持 100 万个单元格。

它只处理单元格的值，不读写 xlsx 文件，也不做公式计算和格式复制。

### 输入提示（灰字）

框内为空时显示浅灰色提示，聚焦时让出插入光标，开始输入后消失：

```python
ui.PlaceholderEntry(parent, placeholder='请输入用户名')
ui.set_placeholder(existing_entry, '搜索')       # 已有的 Entry / Combobox / Spinbox / tk.Entry
ui.set_placeholder(readonly_combo, '请选择…')    # 只读下拉框未选择时
```

提示是浮在输入框上的标签，不是框里的文字：`get()` 和 `textvariable` 始终返回真实内容（为空即空字符串），密码框、输入校验与只读状态不受影响。没有 `textvariable` 的输入框会自动绑定内部变量感知内容变化。

## 旧工具接入

如果旧工具主要基于 `ttk` 与常见 `tk` 输入/菜单控件，通常只需在入口处加几行：

```python
import tkwebui as ui        # 如需启用 Windows 原生运行时，放在 import tkinter 之前
import tkinter as tk

ui.enable_dpi_awareness()   # 创建 Tk() 之前
root = tk.Tk()
ui.apply_theme(root)        # 既有和新建的 ttk 控件及常见经典控件自动适配
```

自 0.4.2 起，`apply_theme(root)` 会自动为既有和新建的 `tk.Text`、`tk.Listbox` 套上圆角焦点外壳，为普通 `ttk.Combobox` 接管统一的下拉浮层，并让 `tk.Menu.tk_popup()` / `post()` 使用主题弹出菜单。

传统 `tk.Button`、`tk.Entry`、`tk.Label`、`tk.Frame`、`tk.Checkbutton`、`tk.Radiobutton` 不会被自动替换，需要手动改为对应的 `ttk` 控件；如需内置按需滚动条或图标菜单等扩展能力，推荐使用 `RoundedText`、`RoundedListbox`、`ThemedCombobox`、`ThemedMenu`。详见 [docs/migration.md](docs/migration.md)。

## 打包说明（PyInstaller 与单份原生 Tk 瘦身）

### 为什么默认打包会出现两份（甚至三份）`tk86t.dll`？

在 Windows x64 下安装了带原生优化的 `tkwebui` 后，如果直接运行 `pyinstaller app.py`，打包产物中会同时出现多套完整的 Tcl/Tk 8.6 运行时：

1. **Python 自带的系统 Tcl/Tk**：`_tkinter.pyd` 链接到 `tcl86t.dll` / `tk86t.dll`，PyInstaller 默认把系统 Python 的两个 DLL 以及 `_tcl_data` / `_tk_data` 脚本库打进包里（约 7.1 MB）。
2. **`tk-native-win` 的 PyInstaller hook 再打第二份**：`tkwebui` 导入 `tk_native_win`，其内置 hook 会把 `tk_native_win/runtime/` 整套目录（又一份 `tcl86t.dll`、`tk86t.dll`、`lib/tcl8.6`、`lib/tk8.6` 乃至 `.lib` 静态库，约 7.8 MB）全部复制进去。
   - **额外注意**：`tkwebui >= 0.4.2` 的已验证新版运行时位于 `tkwebui/_runtime/`，而 `tk_native_win` 的 hook 默认收集的是 `tk_native_win/runtime/`；如果额外加了 `--collect-all tkwebui`，还会再打入第三份运行时（总计超过 22 MB）。

### 推荐方案：在 `.spec` 中原地替换系统 Tcl/Tk（只保留一份原生 DLL）

在打包产物（`sys._MEIPASS`）内部，`_tkinter.pyd` 会直接从同级目录加载 `tcl86t.dll` 和 `tk86t.dll`，PyInstaller 的运行时 hook 也会将 `TCL_LIBRARY` / `TK_LIBRARY` 指向同级 `_tcl_data` / `_tk_data`。

因此**不需要**保留 `tk_native_win` 预加载器，也不需要把原生运行时单独放一份副目录——只需在 `.spec` 中：

1. **排除 `tk_native_win`**（阻止其 hook 打包第二套运行时）；
2. 在 `a.binaries` 中把 PyInstaller 收集的系统 `tcl86t.dll` / `tk86t.dll` **原地替换**为 `tkwebui/_runtime/bin/` 中的补丁版本；
3. 在 `a.datas` 中把 `_tcl_data` / `_tk_data`（PyInstaller 5.x 为 `tcl` / `tk`）**原地替换**为 `tkwebui/_runtime/lib/tcl8.6` 与 `tk8.6`（确保在 Python 3.8–3.13 各小版本上，Tcl/Tk 脚本与补丁 DLL 始终同为 8.6.12，避免版本错配）。

下面这份 `.spec` 模板已在 Windows 11 + Python 3.11 + PyInstaller 6.14.2 上实测通过，同时适用于 `--onefile` 与 `--onedir`：

```python
# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
import tkwebui

def _find_native_runtime() -> Path:
    # 1. 优先使用 tkwebui>=0.4.2 内置的已验证运行时
    bundled = Path(tkwebui.__file__).resolve().parent / '_runtime'
    if (bundled / 'bin' / 'tk86t.dll').is_file():
        return bundled
    # 2. 若安装的是便携轮子 + tk-native-win，回退到 tk_native_win
    import tk_native_win
    rt = tk_native_win.runtime_dir()
    if rt is not None and (rt / 'bin' / 'tk86t.dll').is_file():
        return rt
    raise RuntimeError('未找到原生 Tcl/Tk 8.6 运行时目录')

_runtime = _find_native_runtime()
_native_dlls = {
    'tcl86t.dll': str(_runtime / 'bin' / 'tcl86t.dll'),
    'tk86t.dll': str(_runtime / 'bin' / 'tk86t.dll'),
}

a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # 关键：排除 tk_native_win，避免其 PyInstaller hook 打包第二套 Tcl/Tk
    # 若程序不用 ImageViewer 加载 JPEG/WebP，可一并排除 PIL（及未使用的 numpy）
    excludes=['tk_native_win', 'PIL', 'numpy'],
    noarchive=False,
)

# 1) 原地替换 PyInstaller 默认收集的系统 tcl86t.dll / tk86t.dll，仅留一份原生 DLL
a.binaries = [
    (dest, _native_dlls.get(Path(dest).name.lower(), src), kind)
    for dest, src, kind in a.binaries
    if 'tkwebui/_runtime/' not in dest.replace('\\', '/').lower()
]

# 2) 自动识别 PyInstaller 6.x (_tcl_data/_tk_data) 或 5.x (tcl/tk) 前缀，原地替换为同版本脚本库
def _detect_prefix(entries, marker, default):
    for dest, _, _ in entries:
        norm = dest.replace('\\', '/')
        if norm.lower().endswith('/' + marker):
            return norm.split('/', 1)[0]
    return default

_tcl_prefix = _detect_prefix(a.datas, 'init.tcl', '_tcl_data')
_tk_prefix = _detect_prefix(a.datas, 'tk.tcl', '_tk_data')
_drop_prefixes = (
    _tcl_prefix.lower() + '/',
    _tk_prefix.lower() + '/',
    'tkwebui/_runtime/',
)

a.datas = [
    entry for entry in a.datas
    if not entry[0].replace('\\', '/').lower().startswith(_drop_prefixes)
]
a.datas += Tree(str(_runtime / 'lib' / 'tcl8.6'), prefix=_tcl_prefix)
a.datas += Tree(str(_runtime / 'lib' / 'tk8.6'), prefix=_tk_prefix)

# 保留 Tcl/Tk 许可证文件
for _lic in ('LICENSE.tcl.txt', 'LICENSE.tk.txt'):
    if (_runtime / _lic).is_file():
        a.datas.append((_lic, str(_runtime / _lic), 'DATA'))

pyz = PYZ(a.pure)

# 单文件版（--onefile）；若需单目录版（--onedir），改为 exclude_binaries=True + COLLECT(...)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MyApp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
)
```

执行构建：

```bash
pyinstaller --noconfirm --clean MyApp.spec
```

#### 实测体积对照

同一最小 `WindowChrome` 示例（Windows 11 x64、Python 3.11、PyInstaller 6.14.2，均排除 `PIL`/`numpy`，未启用 UPX）：

| 打包方式 | 包含 Tcl/Tk 份数 | `--onedir` 体积 | `--onefile` 体积 | 原生绘制内核 |
| --- | --- | ---: | ---: | --- |
| 默认 `pyinstaller`（保留 `tk_native_win` hook） | 2 套 | 33.23 MB | 13.96 MB | 启用（加载 `tk_native_win` 附带版） |
| **本文 `.spec` 原地替换（推荐）** | **1 套** | **25.46 MB（-7.77 MB）** | **11.10 MB（-2.86 MB）** | **启用（加载 `tkwebui` 已验证版）** |
| 关闭原生优化（`--exclude-module tk_native_win`） | 1 套（系统原版） | 25.43 MB | 11.09 MB | 未启用（系统原版 Tk） |

原地替换后，启用原生优化的成品体积与纯系统 Tk 打包几乎完全一致（仅相差约 0.01–0.03 MB）。

### 其他常见打包场景

- **仅做 `--onedir` 且不想维护 `.spec`**：打包时加 `--exclude-module tk_native_win`，构建完成后直接用 `tkwebui/_runtime/bin/{tcl86t.dll, tk86t.dll}` 覆盖 `_internal/` 中的同名 DLL，并用 `tkwebui/_runtime/lib/{tcl8.6, tk8.6}` 替换 `_internal/_tcl_data` 与 `_internal/_tk_data` 即可。
- **不需要原生优化、按系统原版 Tk 打包**：直接加 `--exclude-module tk_native_win`（且不要 `--collect-all tkwebui`），打包后 `tkwebui` 会静默使用系统原版 Tk。
- **避免全局环境带入 Pillow / NumPy**：`tkwebui/media.py` 对 `PIL` 有可选导入；如果在系统全局 Python 环境打包且应用未用 `ImageViewer` 加载 JPEG/WebP，建议在命令或 `.spec` 中排除 `PIL`（以及未使用的 `numpy`），可避免无意打入数十 MB 依赖。
- **打包后的路径定位**：源码运行时用 `Path(__file__).resolve().parent` 定位程序目录，打包成 EXE 后用 `Path(sys.executable).resolve().parent`（通过 `getattr(sys, 'frozen', False)` 区分），包内静态资源使用 `sys._MEIPASS`。

### 打包后如何确认原生优化已生效？

使用 `.spec` 原地替换并排除 `tk_native_win` 后，`_tkinter.pyd` 直接加载了包内根目录的补丁 `tk86t.dll`，不再经过 `tk_native_win.activate()` 预加载——因此 **`ui.native_active()` 返回 `False`（`status='not_installed'`）属于正常现象**，并不代表原生优化未生效。

`WindowChrome` 与运行时本身会直接检测活体 Tk 解释器中是否存在 `::tk::native::stats` 命令，并自动进入原生绘制协同模式。验证方式：

```python
has_native = bool(root.tk.call('info', 'commands', '::tk::native::stats'))
print('native tk loaded:', has_native)            # True 表示已加载原生补丁 tk86t.dll
print('chrome native paint:', chrome._native_paint)  # True 表示 WindowChrome 已启用原生协同
```

## 文档

- [使用指南](docs/guide.md)：模块分工、最小接入、菜单、可排序列表、单元格表格、按需滚动条
- [扩展组件](docs/components.md)：日期、表单校验、对话框、轻提示、仪表、数据表、图片、颜色与字体
- [原生图表](docs/charts.md)：折线、柱状、散点、饼图 / 环形图的数据格式和交互
- [旧工具接入](docs/migration.md)：已有 tkinter 程序如何迁移
- [更新记录](CHANGELOG.md)：各版本改动明细

## 环境与限制

- 开发和测试环境：Windows 11 + Python 3.11（CI 覆盖 Windows 回归测试与 wheel 验证）。代码语法兼容 Python 3.8+；Windows 原生运行时覆盖 x64 Python 3.8–3.13（Tk 8.6 ABI），Python 3.14+（Tcl 9.0）自动回退系统 Tk。
- Linux 下的 Cairo 加速、X11 滚轮、XFCE 一体化标题栏和圆角弹窗请参阅 [Linux 安装与验证](docs/linux.md)。macOS 和原生 Wayland 尚未完整测试。
- 目前只有浅色主题；主色可以通过 `apply_theme(root, accent='#RRGGBB', accent_hover='#RRGGBB')` 修改。
- 图表定位是小工具里的常见图表（几十到几千个数据点），不是 Matplotlib 的替代品。

## 参与贡献

这个库是按实际写桌面小工具的需求逐步完善起来的，欢迎：

- 提 [Issue](https://github.com/bvb6417/tkwebui/issues) 反馈 bug 或想要的控件；
- 提 Pull Request 补充新组件、修复问题或适配其他平台；
- 直接 fork 改成自己喜欢的样子。

## 致谢

本项目的主要代码由作者与 [OpenAI Codex](https://openai.com/codex/) 协作开发，开源整理、文档与测试由 [Claude Code](https://claude.com/claude-code) 与 Antigravity 协助完成。

## 许可证

[MIT](LICENSE)（Windows 原生运行时遵循所附 [Tcl](native/windows/runtime/LICENSE.tcl.txt) / [Tk](native/windows/runtime/LICENSE.tk.txt) 许可证）
