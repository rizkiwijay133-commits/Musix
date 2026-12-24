import curses, json, os, random, re, textwrap, threading
from . import bigtext, catalog, egg, lyrics
from .bigtext import syllables
from .player import Player, PlayerError

TABS = ["Home", "Search", "Library", "Queue", "Now Playing", "Settings"]
REPEAT = ["off", "all", "one"]
DATA = os.path.expanduser("~/.config/musix/data.json")

def clock(s):
    s = int(s or 0)
    return f"{s // 60}:{s % 60:02d}"

def frame(lines, cur, per_group=3):
    """Return (nomor potongan, teks potongan penuh, jumlah karakter yang sudah dinyanyikan)."""
    act = sum(s <= cur for s, _ in lines) - 1
    if act < 0:
        return 0, "", 0
    start, text = lines[act]
    end = lines[act + 1][0] if act + 1 < len(lines) else start + 4
    words = [syllables(w) for w in text.split()]
    total = sum(map(len, words))
    if not total:
        return act, "", 0
    # LRC hanya per baris: waktu suku kata diperkirakan rata
    step = min(end - start, total * 0.32) / total
    n = min(total, int((cur - start) / step) + 1)
    for g in range(0, len(words), per_group):
        group = words[g:g + per_group]
        size = sum(map(len, group))
        if n <= size or g + per_group >= len(words):
            break
        n -= size
    shown = 0
    for w in group:
        shown += len("".join(w[:max(0, n)])) + (1 if n > len(w) else 0)
        n -= len(w)
    return act + g // per_group, " ".join("".join(w) for w in group), shown

class App:
    def __init__(self):
        self.tab, self.sel = 0, 0
        self.results, self.queue, self.pos = [], [], -1
        self.library, self.volume, self.shuffle, self.repeat = [], 70, False, 0
        self.state, self.msg = "Berhenti", "Tekan / untuk mencari"
        self.found, self.busy, self.fails, self.running = None, False, 0, True
        self.player = Player()
        self.achievements, self.popup = [], []
        self.played, self.words = set(), {}
        self.colors, self.offset = False, 0.0
        try:
            with open(DATA, encoding="utf-8") as f:
                d = json.load(f)
            self.library, self.volume = d["library"], d["volume"]
            self.achievements = d.get("achievements", [])
        except (OSError, ValueError, KeyError):
            pass

    def save(self):
        try:
            os.makedirs(os.path.dirname(DATA), exist_ok=True)
            with open(DATA, "w", encoding="utf-8") as f:
                json.dump({"library": self.library, "volume": self.volume,
                           "achievements": self.achievements}, f)
        except OSError as e:
            self.msg = f"Gagal menyimpan: {e}"

    def close(self):
        self.save()
        self.player.close()

    # ---- pemutaran ----
    def play(self, i):
        if not 0 <= i < len(self.queue):
            return
        self.pos = i
        try:
            if not self.player.sock:
                self.player.start(self.volume)
            self.player.command("loadfile", self.queue[i]["url"], "replace")
            self.player.command("set_property", "pause", False)
            self.state, self.tab, self.sel = "Memuat", 4, 0
            self.load_lyrics(self.queue[i])
        except (PlayerError, OSError) as e:
            self.state, self.msg = "Gagal", str(e)

    def load_lyrics(self, t):
        if self.words.get(t["id"]):
            return
        self.words[t["id"]] = "memuat"
        def work():
            try:
                self.words[t["id"]] = lyrics.fetch(t)
            except Exception:
                self.words[t["id"]] = None
        threading.Thread(target=work, daemon=True).start()

    def center(self, scr, y, text, attr=0):
        w = scr.getmaxyx()[1]
        text = text[:max(0, w - 2)]
        self.put(scr, y, max(0, (w - len(text)) // 2), text, attr)

    def paint(self, scr, pair):
        if self.colors:
            scr.bkgd(" ", curses.color_pair(pair))

    def lyric(self, scr, text, shown):
        h, w = scr.getmaxyx()
        longest = max(map(len, text.split()), default=1)
        # skala terbesar yang muat; 0 = huruf biasa (layar kecil / aksara lain)
        scale = next((k for k in (2, 1) if longest * 6 * k <= w - 2), 0)
        if not bigtext.supported(text):
            scale = 0
        rows = textwrap.wrap(text, (w - 2) // (6 * scale) if scale else max(8, w - 4))
        if scale and len(rows) * 8 > h - 6:
            scale, rows = 0, textwrap.wrap(text, max(8, w - 4))
        tall = 8 if scale else 1
        y = max(2, (h - len(rows) * tall) // 2)
        for row in rows:
            part = row[:max(0, shown)]
            shown -= len(row) + 1
            # posisi dihitung dari baris penuh agar huruf tidak bergeser
            width = len(row) * 6 * scale if scale else len(row)
            x = max(0, (w - width) // 2)
            for n, line in enumerate(bigtext.render(part, scale) if scale else [part]):
                if y + n < h - 4:
                    if not scale:
                        self.put(scr, y + n, x, line, curses.A_BOLD)
                        continue
                    # blok dari spasi terbalik: tepinya rata di font apa pun
                    for m in re.finditer("█+", line):
                        self.put(scr, y + n, x + m.start(), " " * len(m[0]), curses.A_REVERSE)
            y += tall

    def now_playing(self, scr):
        h, w = scr.getmaxyx()
        if self.pos < 0:
            return self.center(scr, h // 2, "Belum ada lagu")
        t = self.queue[self.pos]
        ready = self.state not in ("Memuat", "Gagal")
        cur = self.player.get("time-pos", 0) if ready else 0
        dur = (self.player.get("duration") if ready else 0) or t["duration"]
        top, height = 1, max(0, h - 6)
        data = self.words.get(t["id"])
        if data == "memuat":
            self.center(scr, top + height // 2, "Mencari lirik...")
        elif not data or not data[0]:
            self.center(scr, top + height // 2,
                        "Gagal mengambil lirik" if data is None else "Lirik tidak tersedia")
        elif height:
            lines, synced = data
            if synced:
                num, text, shown = frame(lines, cur + self.offset)
                self.paint(scr, 1 + num % 2)   # putih / hitam bergantian
                self.lyric(scr, text, shown)
            else:
                first = max(0, min(self.sel, len(lines) - height))
                for y, (_, row) in enumerate(lines[first:first + height]):
                    self.center(scr, top + y, row)
        n = max(5, min(50, w - 6))
        fill = int(n * min(1, cur / dur)) if dur else 0
        self.center(scr, h - 4, "━" * fill + "●" + "─" * (n - fill))
        self.center(scr, h - 3, f"{clock(cur)} / {clock(dur)}")

    def step(self, delta, auto=False):
        n = len(self.queue)
        if not n:
            return
        if auto and self.repeat == 2:
            return self.play(self.pos)
        if self.shuffle and delta > 0 and n > 1:
            # tanpa repeat, shuffle memutar tiap lagu sekali
            left = [i for i in range(n) if i != self.pos and i not in self.played]
            if not left and (self.repeat or not auto):
                self.played = set()
                left = [i for i in range(n) if i != self.pos]
            if not left:
                self.state = "Selesai"
                return
            i = random.choice(left)
        else:
            i = self.pos + delta
            if auto and i >= n and not self.repeat:
                self.state = "Selesai"
                return
            i %= n
        self.played.add(i)
        self.play(i)

    def events(self):
        try:
            for e in self.player.poll():
                if e["event"] == "playback-restart":
                    self.state, self.fails = "Memutar", 0
                elif e["event"] == "end-file" and e.get("reason") == "eof":
                    self.step(1, auto=True)
                elif e["event"] == "end-file" and e.get("reason") == "error":
                    self.fails += 1
                    self.state = "Gagal"
                    self.msg = "Gagal memutar: " + e.get("file_error", "?")
                    if self.fails < 3 and len(self.queue) > 1:
                        self.step(1, auto=self.repeat != 2)
        except PlayerError as e:
            self.state, self.msg = "Gagal", str(e)

    # ---- pencarian (thread agar UI tidak beku) ----
    def search(self, query):
        self.busy, self.msg = True, f"Mencari '{query}'..."
        def work():
            try:
                self.found = catalog.search(query)
            except Exception as e:   # thread tidak boleh mati diam-diam
                self.found = ([], str(e))
        threading.Thread(target=work, daemon=True).start()

    def ask(self, scr):
        h, w = scr.getmaxyx()
        text = ""
        curses.curs_set(1)
        scr.timeout(-1)
        while True:
            self.put(scr, h - 1, 0, ("Cari: " + text)[-(w - 2):].ljust(w - 1))
            scr.move(h - 1, min(w - 2, len("Cari: " + text)))
            k = scr.get_wch()
            if k in ("\n", "\r", curses.KEY_ENTER):
                break
            if k == "\x1b":
                text = ""
                break
            if k in ("\x7f", "\b", curses.KEY_BACKSPACE):
                text = text[:-1]
            elif isinstance(k, str) and k.isprintable():
                text += k
        curses.curs_set(0)
        scr.timeout(100)
        if text.strip() and not self.busy:
            self.tab, self.sel = 1, 0
            self.search(text.strip())

    # ---- tampilan ----
    def rows(self):
        name = TABS[self.tab]
        if name == "Home":
            return ["Cari musik", "Library", "Queue", "Now Playing", "Settings", "Keluar"]
        if name == "Settings":
            return [f"Volume: {self.volume}  (+/-)",
                    f"Shuffle: {'on' if self.shuffle else 'off'}",
                    f"Repeat: {REPEAT[self.repeat]}",
                    "Audius key: " + ("ada" if os.getenv("AUDIUS_API_KEY") else "tanpa key"),
                    "Jamendo: " + ("aktif" if os.getenv("JAMENDO_CLIENT_ID") else "nonaktif")]
        return self.tracks()

    def tracks(self):
        return {1: self.results, 2: self.library, 3: self.queue}.get(self.tab, [])

    def put(self, scr, y, x, text, attr=0):
        h, w = scr.getmaxyx()
        if 0 <= y < h and x < w - 1:
            try:
                scr.addnstr(y, x, text, w - 1 - x, attr)
            except curses.error:
                pass

    def check_egg(self):
        """Terbuka sekali, setelah lagunya didengarkan minimal 30 detik."""
        if (egg.TITLE in self.achievements or self.state != "Memutar" or self.pos < 0
                or not egg.matches(self.queue[self.pos])
                or self.player.get("time-pos", 0) < 30):
            return
        path = egg.save_letter()
        self.achievements.append(egg.TITLE)
        self.save()
        egg.notify()
        saved = f"Tersimpan: {path}" if path else "File gagal disimpan"
        self.popup = egg.BANNER + ["", saved, "(tekan tombol apa saja)"]

    def finish(self, scr):
        if self.popup:
            h, w = scr.getmaxyx()
            width = max(10, min(w - 2, 48))
            rows = [""]
            for line in self.popup:
                rows += textwrap.wrap(line, width - 4) or [""]
            rows.append("")
            top, left = max(0, (h - len(rows)) // 2), max(0, (w - width) // 2)
            for y, row in enumerate(rows):
                self.put(scr, top + y, left, row.center(width), curses.A_REVERSE | curses.A_BOLD)
        scr.refresh()

    def draw(self, scr):
        scr.erase()
        self.paint(scr, 0)
        h, w = scr.getmaxyx()
        x = 0
        if w >= 70:
            for i, t in enumerate(TABS):
                self.put(scr, 0, x, f" {t} ", curses.A_REVERSE if i == self.tab else 0)
                x += len(t) + 3
        else:
            self.put(scr, 0, 0, f"◀ {TABS[self.tab]} ▶  MUSIX", curses.A_BOLD)
        self.put(scr, 1, 0, "─" * w)
        rows, top = self.rows(), 2
        if TABS[self.tab] == "Now Playing":
            self.now_playing(scr)
            self.center(scr, h - 2, f"[{self.state}] Vol {self.volume} S:{'on' if self.shuffle else 'off'} R:{REPEAT[self.repeat]} {self.msg if self.state == 'Gagal' else ''}")
            self.center(scr, h - 1, f"Spc N P +/- S R Q  [ ] sinkron {self.offset:+.2f}")
            return self.finish(scr)
        elif not rows:
            self.put(scr, top, 1, "Kosong")
        else:
            is_track = isinstance(rows[0], dict)
            size = 2 if is_track else 1
            visible = max(1, (h - 6) // size)
            first = max(0, self.sel - visible + 1)
            for n, row in enumerate(rows[first:first + visible]):
                i, y = first + n, top + n * size
                attr = curses.A_REVERSE if i == self.sel else 0
                if is_track:
                    mark = "♪ " if self.tab == 3 and i == self.pos else "  "
                    self.put(scr, y, 0, mark + row["title"], attr | curses.A_BOLD)
                    self.put(scr, y + 1, 2, f"{clock(row['duration'])} · {row['artist']} · {row['album']}")
                else:
                    self.put(scr, y, 1, row, attr)
        now = self.queue[self.pos]["title"] if self.pos >= 0 else "-"
        self.put(scr, h - 4, 0, "─" * w)
        self.put(scr, h - 3, 0, f"[{self.state}] {now}", curses.A_BOLD)
        self.put(scr, h - 2, 0, f"Vol {self.volume} S:{'on' if self.shuffle else 'off'} R:{REPEAT[self.repeat]} | {self.msg}")
        self.put(scr, h - 1, 0, "←→ panel / cari Spc N P F simpan A antre Q balik")
        self.finish(scr)

    # ---- input ----
    def key(self, scr, k):
        rows, name = self.rows(), TABS[self.tab]
        track = rows[self.sel] if rows and self.sel < len(rows) and isinstance(rows[self.sel], dict) else None
        c = k.lower() if isinstance(k, str) else k
        if c in (curses.KEY_UP, curses.KEY_DOWN) and name == "Now Playing":
            self.sel = max(0, self.sel + (1 if c == curses.KEY_DOWN else -1))
        elif c in (curses.KEY_UP, curses.KEY_DOWN) and rows:
            self.sel = (self.sel + (1 if c == curses.KEY_DOWN else -1)) % len(rows)
        elif c in (curses.KEY_LEFT, curses.KEY_RIGHT, "\t"):
            self.tab = (self.tab + (-1 if c == curses.KEY_LEFT else 1)) % len(TABS)
            self.sel = 0
        elif c == "q":
            if self.tab:
                self.tab, self.sel = 0, 0
            else:
                self.running = False
        elif c == "/":
            self.ask(scr)
        elif c in ("\n", "\r", curses.KEY_ENTER):
            if name == "Home":
                if self.sel == 0:
                    self.ask(scr)
                elif self.sel == 5:
                    self.running = False
                else:
                    self.tab, self.sel = [2, 3, 4, 5][self.sel - 1], 0
            elif name == "Search" and not rows:
                self.ask(scr)
            elif name == "Settings":
                self.key(scr, {1: "s", 2: "r"}.get(self.sel, ""))
            elif track:
                if name != "Queue":
                    self.queue = list(rows)
                self.played, self.fails = {self.sel}, 0
                self.play(self.sel)
        elif c in ("[", "]"):
            self.offset += 0.25 if c == "]" else -0.25
            self.msg = f"Geser lirik {self.offset:+.2f} dtk"
        elif c == " " and self.pos >= 0:
            if self.state in ("Gagal", "Selesai"):
                self.play(self.pos)
            else:
                try:
                    self.player.command("cycle", "pause")
                    self.state = "Jeda" if self.player.get("pause") else "Memutar"
                except PlayerError as e:
                    self.msg = str(e)
        elif c == "n":
            self.step(1)
        elif c == "p":
            self.step(-1)
        elif c in ("+", "=", "-"):
            self.volume = max(0, min(100, self.volume + (-5 if c == "-" else 5)))
            if self.player.sock:
                try:
                    self.player.command("set_property", "volume", self.volume)
                except PlayerError as e:
                    self.msg = str(e)
        elif c == "s":
            self.shuffle = not self.shuffle
            self.played = {self.pos}
        elif c == "r":
            self.repeat = (self.repeat + 1) % 3
        elif c == "a" and track:
            self.queue.append(track)
            self.msg = "Masuk antrean"
        elif c == "f" and track:
            if any(t["id"] == track["id"] for t in self.library):
                self.library = [t for t in self.library if t["id"] != track["id"]]
                self.msg = "Dihapus dari Library"
                self.sel = max(0, min(self.sel, len(self.tracks()) - 1))
            else:
                self.library.append(track)
                self.msg = "Disimpan ke Library"
            self.save()

    def run(self, scr):
        curses.curs_set(0)
        if curses.has_colors():
            curses.start_color()
            curses.use_default_colors()
            white, black = (231, 16) if curses.COLORS >= 256 else (curses.COLOR_WHITE, curses.COLOR_BLACK)
            curses.init_pair(1, black, white)
            curses.init_pair(2, white, black)
            self.colors = True
        scr.keypad(True)
        scr.timeout(100)
        while self.running:
            if self.found is not None:
                (self.results, warn), self.found = self.found, None
                self.busy, self.sel = False, 0
                self.msg = warn or (f"{len(self.results)} hasil" if self.results else "Tidak ada hasil")
            self.events()
            self.check_egg()
            self.draw(scr)
            try:
                k = scr.get_wch()
                if self.popup:
                    self.popup = []   # tombol pertama hanya menutup popup
                else:
                    self.key(scr, k)
            except curses.error:
                pass
