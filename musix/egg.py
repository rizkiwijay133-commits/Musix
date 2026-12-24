"""Easter egg: achievement tersembunyi."""
import os, re, shutil, subprocess, sys

TITLE = "A Familiar Echo"
BANNER = ["CONGRATULATIONS!", "Achievement unlocked", "", TITLE,
          "ABOUT YOU · THE 1975", '"Some echoes never truly fade."']
LETTER = """The Last Echo

Perhaps forgetting was never the point.

Some people leave, yet somehow remain in the smallest corners of our existence.

A familiar melody, an unfinished thought, a moment that returns without permission.

I wonder if you ever remember, too.

Not everything that ends disappears. Some things simply become memories we learn to live with.

And maybe, somewhere in another version of time, things were different.

But here, this is where the story rests.

Some echoes never ask to be heard again.
"""

def matches(track):
    title = re.split(r"\s*[(\[]|\s+-\s+", track["title"])[0].strip().lower()
    return title == "about you" and "the 1975" in track["artist"].lower()

def save_letter():
    """Tulis ke folder Download (atau home). Return path, None jika gagal."""
    for folder in ("~/storage/downloads", "~/Downloads", "~"):
        folder = os.path.expanduser(folder)
        if not os.path.isdir(folder):
            continue
        path = os.path.join(folder, "The Last Echo.txt")
        try:
            with open(path, "x", encoding="utf-8") as f:
                f.write(LETTER)
            return path
        except FileExistsError:
            return path   # jangan menimpa file pengguna
        except OSError:
            continue
    return None

def notify():
    """Notifikasi sistem; diam saja bila alatnya tidak ada."""
    head = "Congratulations! Achievement unlocked"
    body = f"{TITLE} - About You, The 1975"
    if shutil.which("termux-notification"):
        cmd = ["termux-notification", "--title", head, "--content", body]
    elif sys.platform == "win32":
        cmd = ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command",
               "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
               "$n=New-Object System.Windows.Forms.NotifyIcon;"
               "$n.Icon=[System.Drawing.SystemIcons]::Information;$n.Visible=$true;"
               f"$n.ShowBalloonTip(8000,'{head}','{body}','Info');Start-Sleep 9;$n.Dispose()"]
    elif shutil.which("notify-send"):
        cmd = ["notify-send", head, body]
    else:
        return
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    except OSError:
        pass
