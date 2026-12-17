# Linux 安装与验证

适配范围为 Python 3 的 Tkinter 和 X11。测试环境为 Ubuntu 24.04 ARM64、Python 3.12、Tk 8.6.14、Cairo 1.18 和 XFCE 4.18 的 xfwm4。使用系统 Tk，无需安装 Windows 运行时。

## 安装

在 Ubuntu 上，推荐从系统仓库安装图形依赖，再创建可访问这些依赖的虚拟环境。

```sh
sudo apt install python3-tk python3-venv python3-cairo python3-xlib fonts-noto-cjk
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
python -m pip install --upgrade tkwebui
```

如果使用独立的虚拟环境，可通过 `python -m pip install "tkwebui[linux]"` 安装 Pycairo 和 python-xlib。构建 Pycairo 可能需要系统提供的 `libcairo2-dev`、`pkg-config`、编译器和匹配的 Python 开发头文件。Tkinter 和字体仍由发行版提供。

## 检查绘制方式

在图形会话中运行以下代码。

```python
import tkinter as tk
import tkwebui as ui
from tkwebui.render import SmoothImage

root = tk.Tk()
root.withdraw()
ui.apply_theme(root)
with SmoothImage(root, 64, 64) as surface:
    print(surface.backend)
root.destroy()
```

安装 Pycairo 后应输出 `cairo`。若显示 `coverage`，请用同一解释器执行 `python -c "import cairo"` 检查模块和系统库。显式传入 `software=True` 仍可使用纯 Python 路径。Cairo 绘制线条、弧线和形状，文字和事件仍由 Tk 负责。

## 桌面与交互

- X11 识别鼠标按键 4 和 5 的滚动事件。选项控件使用按 DPI 绘制的指示图标。默认主题优先查找 Noto Sans CJK SC，也可传入 `apply_theme(root, font_family=...)` 指定字体。
- `WindowChrome` 在 xfwm4 配合 python-xlib 时绘制集成标题栏。可以置顶、最小化、最大化、拖动和缩放。其他窗口管理器保留系统装饰。在启动前设置 `TKWEBUI_SYSTEM_TITLEBAR=1` 可主动选择系统标题栏。
- 未启用合成的桌面使用浅色轮廓代替半透明遮罩。圆角依赖 X Shape 扩展。原生 Wayland、GNOME 和 KDE 的窗口管理行为尚未验证。

## 示例与测试

在源码目录中执行 `python gallery.py --page button`，或使用 `--page line`、`--page dialog` 检查曲线及弹窗。可用 `python -m unittest discover -s tests -p 'test_linux.py' -v` 运行专项检查。无桌面的 CI 可安装 `xvfb` 和 `xauth`，并在命令前加 `xvfb-run -a`。

本次在同一台 ARM64 主机上，对 410×110 不透明背景绘制 100 点折线、圆弧和实心圆，再生成 Tk PhotoImage。31 次采样中，原版纯 Python 和 Cairo 的中位耗时分别约为 53 和 1.5 毫秒。该数据只衡量这一绘制任务，未计入远程传输时间。页面切换等操作还受布局、字体及 Tk 事件处理影响。
