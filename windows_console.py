"""Windows entry point, started by main.py inside a dedicated Console Host."""

import ctypes
from ctypes import wintypes
import msvcrt
import os
from pathlib import Path
import subprocess
import sys

from monitor import MineTerminal


WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 1000


class ConsoleFont(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.ULONG), ("nFont", wintypes.DWORD),
        ("dwFontSize", wintypes._COORD), ("FontFamily", wintypes.UINT),
        ("FontWeight", wintypes.UINT), ("FaceName", wintypes.WCHAR * 32),
    ]


class MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD),
    ]


def checked(result):
    if not result:
        raise ctypes.WinError(ctypes.get_last_error())
    return result


def configure_window():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user = ctypes.WinDLL("user32", use_last_error=True)
    user.SetProcessDPIAware()
    kernel.GetConsoleWindow.restype = wintypes.HWND
    window = wintypes.HWND(checked(kernel.GetConsoleWindow()))
    output = wintypes.HANDLE(msvcrt.get_osfhandle(sys.stdout.fileno()))
    user.MonitorFromWindow.restype = wintypes.HMONITOR
    monitor = wintypes.HMONITOR(checked(user.MonitorFromWindow(window, 2)))
    info = MonitorInfo(cbSize=ctypes.sizeof(MonitorInfo))
    checked(user.GetMonitorInfoW(monitor, ctypes.byref(info)))
    work = info.rcWork
    width = min(WINDOW_WIDTH, work.right - work.left)
    height = min(WINDOW_HEIGHT, work.bottom - work.top)

    # Remove the sizing border and maximize button from this window only.
    GWL_STYLE = -16
    WS_THICKFRAME = 0x00040000
    WS_MAXIMIZEBOX = 0x00010000
    style = checked(user.GetWindowLongW(window, GWL_STYLE))
    checked(user.SetWindowLongW(window, GWL_STYLE, style & ~(WS_THICKFRAME | WS_MAXIMIZEBOX)))
    user.GetSystemMenu.restype = wintypes.HMENU
    menu = wintypes.HMENU(checked(user.GetSystemMenu(window, False)))
    for action in (0xF000, 0xF030):  # SC_SIZE, SC_MAXIMIZE
        user.DeleteMenu(menu, action, 0)
    checked(user.SetWindowPos(window, None, 0, 0, 0, 0, 0x27))  # apply the new frame

    # Size the glyphs to leave room for the 124-column camera panorama.
    font = ConsoleFont(cbSize=ctypes.sizeof(ConsoleFont))
    checked(kernel.GetCurrentConsoleFontEx(output, False, ctypes.byref(font)))
    font.FaceName = "Consolas"
    font.FontFamily = 54
    font.FontWeight = 400
    font.dwFontSize = wintypes._COORD(0, max(1, min(18, (width - 24) // 66, (height - 50) // 40)))
    checked(kernel.SetCurrentConsoleFontEx(output, False, ctypes.byref(font)))
    checked(kernel.GetCurrentConsoleFontEx(output, False, ctypes.byref(font)))

    # Convert the outer pixel target into whole character cells.
    border = wintypes.RECT()
    style = user.GetWindowLongW(window, GWL_STYLE) & ~(0x00100000 | 0x00200000)
    ex_style = user.GetWindowLongW(window, -20)
    checked(user.AdjustWindowRectExForDpi(ctypes.byref(border), style, False, ex_style,
                                          user.GetDpiForWindow(window)))
    columns = max(1, (width - (border.right - border.left)) // font.dwFontSize.X)
    rows = max(1, (height - (border.bottom - border.top)) // font.dwFontSize.Y)
    mode = Path(os.environ["SystemRoot"]) / "System32" / "mode.com"
    subprocess.run([mode, "con", f"cols={columns}", f"lines={rows}"], check=True)
    checked(kernel.SetConsoleTitleW("MINE OS"))

    bounds = wintypes.RECT()
    checked(user.GetWindowRect(window, ctypes.byref(bounds)))
    x = work.left + max(0, (work.right - work.left - (bounds.right - bounds.left)) // 2)
    y = work.top + max(0, (work.bottom - work.top - (bounds.bottom - bounds.top)) // 2)
    checked(user.SetWindowPos(window, None, x, y, 0, 0, 0x15))  # move only


if __name__ == "__main__":
    configure_window()
    MineTerminal().run()
