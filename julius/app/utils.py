import os
import subprocess
import sys
from pathlib import Path


def open_folder_in_os(path):
    p = Path(path)
    if not p.exists():
        return

    if sys.platform.startswith('win'):
        os.startfile(str(p))
    elif sys.platform == 'darwin':
        subprocess.run(['open', str(p)], check=False)
    else:
        subprocess.run(['xdg-open', str(p)], check=False)
