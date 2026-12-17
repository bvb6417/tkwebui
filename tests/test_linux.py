"""Linux graphics and input regressions. Run under X11 or xvfb-run."""

import os
import sys
import tkinter as tk
import unittest
from tkinter import ttk
from unittest.mock import patch

import tkwebui as ui
from tkwebui.render import SmoothImage


@unittest.skipUnless(
    sys.platform.startswith("linux") and os.getenv("DISPLAY"), "Linux display required"
)
class LinuxUI(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.errors = []
        self.root.report_callback_exception = lambda typ, exc, tb: self.errors.append(exc)
        ui.apply_theme(self.root)
        self.root.geometry("600x420")
        self.root.update()

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def test_surface(self):
        from tkwebui import _cairo

        with SmoothImage(self.root, 29, 25, software=True) as soft:
            self.assertEqual(soft.backend, "coverage")
        with patch.object(_cairo, "cairo", None), SmoothImage(self.root, 31, 31) as fallback:
            self.assertEqual(fallback.backend, "coverage")
        if _cairo.cairo is None:
            self.skipTest("Pycairo unavailable")
        with SmoothImage(self.root, 31, 31) as s:
            self.assertEqual(s.backend, "cairo")
            s.ellipse((2, 2, 29, 29), fill="#3366cc")
            pixels = s.rgba()
            self.assertEqual(pixels[3], 0)
            self.assertEqual(pixels[1920:1924], bytes((51, 102, 204, 255)))
            self.assertTrue(any(0 < a < 255 for a in pixels[3::4]))
            img = s.photo()
            self.assertEqual(img.get(15, 15), (51, 102, 204))
        with SmoothImage(self.root, 37, 35, background="#aabbcc") as s:
            s.line([1, 2, 4, 5, 12, 1], "#3c7898", 2)
            s.arc((2, 1, 20, 11), 35, 90, "#334455")
            s.pie((1, 12, 10, 33), 55, 210, "#229944")
            s.rectangle((15, 15, 21, 20), "#bb7711")
            self.assertEqual(s.photo().get(36, 34), (170, 187, 204))
            self.assertEqual(s.photo().get(16, 16), (187, 119, 17))

    def test_wheel_and_cleanup(self):
        area = ui.ScrollArea(self.root)
        area.pack(fill="both", expand=True)
        for i in range(40):
            ttk.Label(area.body, text="Row " + str(i)).pack()
        self.root.update()
        tag = area._wheel_tag
        area.body.event_generate("<Button-5>", x=10, y=10)
        self.root.update()
        after = area.canvas.yview()[0]
        self.assertGreater(after, 0)
        area.body.event_generate("<Button-4>", x=10, y=10)
        self.root.update()
        self.assertLess(area.canvas.yview()[0], after)
        area.destroy()
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.assertFalse(self.root.tk.call("bind", tag, seq))

    def test_indicators_and_modal(self):
        for widget in (ttk.Checkbutton, ttk.Radiobutton):
            button = widget(self.root, text="Choice")
            button.pack()
            button.invoke()
            self.assertTrue(button.instate(["selected"]))
        dialog = ui.Modal(self.root, "Testing", width=340, height=250)
        self.root.update()
        self.assertTrue(dialog.winfo_viewable())
        dialog.close()
        self.assertFalse(dialog.winfo_exists())

    def test_system_decorations_opt_out(self):
        bar = ttk.Frame(self.root)
        bar.pack()
        with patch.dict(os.environ, TKWEBUI_SYSTEM_TITLEBAR="1"):
            owner = ui.WindowChrome(self.root, bar)
            self.assertIsNone(owner._x11.controls)
            owner.detach()
            owner.detach()


if __name__ == "__main__":
    unittest.main()
