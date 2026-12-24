import locale, os, shutil, sys
try:
    import curses
except ImportError:
    sys.exit("Windows: pip install windows-curses")
from .app import App

def main():
    if not shutil.which("mpv"):
        sys.exit("mpv tidak ditemukan. Termux: pkg install mpv | Debian: sudo apt install mpv | Windows: scoop install mpv")
    locale.setlocale(locale.LC_ALL, "")
    os.environ.setdefault("ESCDELAY", "25")
    app = App()
    try:
        curses.wrapper(app.run)
    except KeyboardInterrupt:
        pass
    finally:
        app.close()

main()
