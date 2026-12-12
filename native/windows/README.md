# Windows x64 Tk 8.6 runtime

The platform wheel contains the verified Tcl/Tk 8.6.12 build. The source commits and file manifest are in manifest.json; the upstream changes are in tk-8.6.12-native.patch. Tcl and Tk licenses are included alongside the runtime. Absolute CodeView debugger paths were reduced to PDB basenames before distribution. The portable wheel contains Python code only. Set TKWEBUI_NO_NATIVE=1 before import to select system Tk.

## Rendering changes in 0.5.0

During window restoration, the native patch repaints settled Text lines containing embedded windows and built-in photos. On Windows, TkWinChildProc now avoids drawing a second time inside a synchronous WM_ERASEBKGND nested in BeginPaint. GenerateXEvent records successful paint serials per widget. Ttk CoreEventProc ignores only the redundant redisplay request for that exact Expose. The event itself still reaches application bindings. Size and state changes still run layout and invalidate cached surfaces.

Use a fresh process for each runtime. The runtime digest is in manifest.json. The complete source patch applies to the pinned upstream Tk revision with LF line endings.
