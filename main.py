import os
from pathlib import Path
import subprocess
import sys

from monitor import MineTerminal


if __name__ == "__main__":
    if sys.platform == "win32":
        conhost = Path(os.environ["SystemRoot"]) / "System32" / "conhost.exe"
        game = Path(__file__).resolve().with_name("windows_console.py")
        sys.exit(subprocess.call([conhost, sys.executable, game]))
    MineTerminal().run()
