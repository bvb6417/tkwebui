# Windows x64 Tk 8.6 runtime

The platform wheel contains the verified Tcl/Tk 8.6.12 build. The source commits and file manifest are in manifest.json; the upstream changes are in tk-8.6.12-native.patch. Tcl and Tk licenses are included alongside the runtime. Absolute CodeView debugger paths were reduced to PDB basenames before distribution. The portable wheel contains Python code only. Set TKWEBUI_NO_NATIVE=1 before import to select system Tk.
