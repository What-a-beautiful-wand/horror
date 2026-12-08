import os
from pathlib import Path
import subprocess
import sys

from monitor import MineTerminal


if __name__ == "__main__":
    if sys.platform == "win32" or sys.platform == "win64":
        conhost = Path(os.environ["SystemRoot"]) / "System32" / "conhost.exe"
        game = Path(__file__).resolve().with_name("windows_console.py")
        sys.exit(subprocess.call([conhost, sys.executable, game]))
    """
    else:
        raise OSError('А вот надо на винде сидеть')
    """
    MineTerminal().run()