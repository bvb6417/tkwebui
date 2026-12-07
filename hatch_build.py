"""Package the verified runtime only in the Windows x64 wheel."""
import hashlib
import os
import platform
import sys
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class RuntimeWheelHook(BuildHookInterface):
    def initialize(self, version, build_data):
        if (sys.platform != 'win32' or platform.machine().upper() != 'AMD64'
                or os.environ.get('TKWEBUI_BUILD_PORTABLE') == '1'):
            return
        runtime = Path(self.root) / 'native' / 'windows' / 'runtime'
        dll = runtime / 'bin' / 'tk86t.dll'
        if hashlib.sha256(dll.read_bytes()).hexdigest() != '265e96934f141397e102c336c3a40bab8c563451b167a1fe3cd763904281cff3':
            raise ValueError('Unexpected Windows Tk runtime')
        build_data['tag'] = 'py3-none-win_amd64'
        build_data['pure_python'] = False
        build_data['force_include'][str(runtime)] = 'tkwebui/_runtime'
