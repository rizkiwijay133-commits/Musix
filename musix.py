
import curses
import json
import socket
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://archive.org/advancedsearch.php"
MUSIC = Path.home() / "MUSIX" / "downloads"
SOCKET = str(Path(tempfile.gettempdir()) / "musix.sock")

queue = []
current = 0
volume = 70
mpv = None


def search(query):
    params = urllib.parse.urlencode({
        "q": f'mediatype:audio AND "{query}"',
        "fl[]": ["identifier", "title", "creator"],
        "rows": 15,
        "page": 1,
        "output": "json"
    }, doseq=True)

    url = API + "?" + params

    with urllib.request.urlopen(url, timeout=15) as response:
        data = json.loads(response.read())

    return data["response"]["docs"]


def metadata(identifier):
    url = f"https://archive.org/metadata/{identifier}"

    with urllib.request.urlopen(url, timeout=15) as response:
        data = json.loads(response.read())

    files = data.get("files", [])

    return [
        f for f in files
        if f.get("name", "").lower().endswith(
            (".mp3", ".ogg", ".flac", ".m4a", ".wav")
        )
    ]


def audio_url(identifier, filename):
    return (
        "https://archive.org/download/"
        + urllib.parse.quote(identifier, safe="")
        + "/"
        + urllib.parse.quote(filename, safe="/")
    )


def start_player():
    global mpv

    mpv = subprocess.Popen([
        "mpv",
        "--no-video",
        "--idle=yes",
        "--input-ipc-server=" + SOCKET,
        "--volume=" + str(volume)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    for _ in range(40):
        try:
            with socket.socket(socket.AF_UNIX) as s:
                s.connect(SOCKET)
            return
        except OSError:
            time.sleep(0.1)


def command(cmd):
    try:
        with socket.socket(socket.AF_UNIX) as s:
            s.connect(SOCKET)
            s.sendall((json.dumps({"command": cmd}) + "\n").encode())
    except OSError:
        pass


def play(index):
    global current

    if not queue:
        return

    current = index % len(queue)
    item = queue[current]
    command(["loadfile", item["url"], "replace"])


def menu(stdscr, title, items):
    selected = 0

    while True:
        stdscr.erase()
        h, w = stdscr.getmaxyx()

        stdscr.addstr(1, 2, "MUSIX v0.4")
        stdscr.addstr(3, 2, title[:w-4])

        for i, item in enumerate(items):
            if i + 5 >= h - 2:
                break
            prefix = "❯ " if i == selected else "  "
            stdscr.addnstr(i + 5, 2, prefix + item, w - 4)

        stdscr.addstr(h - 2, 2, "↑↓ navigasi | Enter pilih | Q kembali")
        stdscr.refresh()

        key = stdscr.getch()

        if key == curses.KEY_UP:
            selected = (selected - 1) % len(items)
        elif key == curses.KEY_DOWN:
            selected = (selected + 1) % len(items)
        elif key in (10, 13, curses.KEY_ENTER):
            return selected
        elif key in (ord("q"), ord("Q"), 27):
            return None


def search_screen(stdscr):
    curses.echo()
    stdscr.clear()
    stdscr.addstr(2, 2, "Cari judul atau artis: ")
    query = stdscr.getstr().decode().strip()
    curses.noecho()

    if not query:
        return

    try:
        docs = search(query)
    except Exception as e:
        message(stdscr, "Search error: " + str(e)[:60])
        return

    if not docs:
        message(stdscr, "Tidak ada hasil.")
        return

    labels = [
        f"{d.get('title', 'Unknown')} - {d.get('creator', 'Unknown')}"
        for d in docs
    ]

    labels.append("Kembali")

    choice = menu(stdscr, "SEARCH RESULTS", labels)

    if choice is None or choice == len(docs):
        return

    item = docs[choice]

    try:
        files = metadata(item["identifier"])
    except Exception as e:
        message(stdscr, "Metadata error: " + str(e)[:60])
        return

    if not files:
        message(stdscr, "Tidak ada file audio.")
        return

    file_labels = [f["name"] for f in files]
    file_labels.append("Kembali")

    selected = menu(stdscr, "PILIH AUDIO", file_labels)

    if selected is None or selected == len(files):
        return

    filename = files[selected]["name"]

    global queue
    queue = [{
        "title": item.get("title", "Unknown"),
        "url": audio_url(item["identifier"], filename)
    }]

    play(0)
    message(stdscr, "Streaming dimulai: " + item.get("title", "")[:50])


def message(stdscr, text):
    stdscr.clear()
    stdscr.addstr(2, 2, text[:70])
    stdscr.addstr(4, 2, "Tekan tombol untuk kembali.")
    stdscr.refresh()
    stdscr.getch()


def controls(stdscr):
    global volume

    while True:
        stdscr.erase()
        h, w = stdscr.getmaxyx()

        title = queue[current]["title"] if queue else "Tidak ada lagu"

        lines = [
            "NOW PLAYING",
            "",
            title,
            f"Volume: {volume}%",
            "",
            "SPACE  Pause / Play",
            "N      Next",
            "P      Previous",
            "+/-    Volume",
            "Q      Kembali"
        ]

        for i, line in enumerate(lines):
            if i + 2 < h:
                stdscr.addnstr(i + 2, 2, line, w - 4)

        stdscr.refresh()
        key = stdscr.getch()

        if key == ord(" "):
            command(["cycle", "pause"])
        elif key in (ord("n"), ord("N")):
            play(current + 1)
        elif key in (ord("p"), ord("P")):
            play(current - 1)
        elif key in (ord("+"), ord("=")):
            volume = min(100, volume + 5)
            command(["set_property", "volume", volume])
        elif key == ord("-"):
            volume = max(0, volume - 5)
            command(["set_property", "volume", volume])
        elif key in (ord("q"), ord("Q"), 27):
            return


def main(stdscr):
    curses.curs_set(0)
    stdscr.keypad(True)
    start_player()

    while True:
        choice = menu(
            stdscr,
            "MAIN MENU",
            ["Search Music", "Now Playing", "Exit"]
        )

        if choice == 0:
            search_screen(stdscr)
        elif choice == 1:
            controls(stdscr)
        else:
            break

    command(["quit"])


if __name__ == "__main__":
    curses.wrapper(main)
