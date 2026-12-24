"""Kontrol mpv lewat JSON IPC (Unix socket)."""
import json, os, select, shutil, socket, subprocess, sys, tempfile, time

WIN = sys.platform == "win32"

class PlayerError(Exception):
    pass

class Unix:
    def __init__(self, path):
        self.s = socket.socket(socket.AF_UNIX)
        try:
            self.s.connect(path)
        except OSError:
            self.s.close()
            raise

    def recv(self, timeout):
        if not select.select([self.s], [], [], timeout)[0]:
            return None
        return self.s.recv(65536)

    def sendall(self, data):
        self.s.sendall(data)

    def close(self):
        self.s.close()

class Pipe:
    """Named pipe Windows; diintip dulu agar read tidak memblokir."""
    def __init__(self, path):
        import msvcrt
        self.f = open(path, "r+b", buffering=0)
        self.h = msvcrt.get_osfhandle(self.f.fileno())

    def recv(self, timeout):
        import ctypes
        from ctypes import wintypes
        n, end = wintypes.DWORD(), time.time() + timeout
        while True:
            if not ctypes.windll.kernel32.PeekNamedPipe(
                    wintypes.HANDLE(self.h), None, 0, None, ctypes.byref(n), None):
                raise OSError("pipe mpv tertutup")
            if n.value:
                return self.f.read(n.value)
            if time.time() >= end:
                return None
            time.sleep(0.01)

    def sendall(self, data):
        self.f.write(data)

    def close(self):
        self.f.close()

def ytdl_args():
    args = ["--ytdl=yes", "--ytdl-format=bestaudio/best"]
    exe = shutil.which("yt-dlp")
    if exe:
        args.append(f"--script-opts=ytdl_hook-ytdl_path={exe}")
    if not shutil.which("deno") and shutil.which("node"):
        args.append("--ytdl-raw-options=js-runtimes=node")
    return args

class Player:
    def __init__(self):
        self.proc = self.sock = None
        self.buf, self.events, self.rid = b"", [], 0

    def start(self, volume=70):
        self.close()
        self.dir = tempfile.mkdtemp(prefix="musix-")   # ikut $TMPDIR Termux
        name = os.path.basename(self.dir)
        path = rf"\\.\pipe\{name}" if WIN else os.path.join(self.dir, "mpv.sock")
        self.proc = subprocess.Popen(
            ["mpv", "--idle=yes", "--no-video", "--no-terminal", *ytdl_args(),
             f"--volume={volume}", f"--input-ipc-server={path}"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                self.sock = (Pipe if WIN else Unix)(path)
                return
            except OSError:
                if self.proc.poll() is not None:
                    break
                time.sleep(0.05)
        raise PlayerError("mpv gagal dijalankan / IPC tidak tersambung")

    def _read(self, timeout):
        data = self.sock.recv(timeout)
        if data is None:
            return []
        if not data:
            raise PlayerError("mpv berhenti")
        *lines, self.buf = (self.buf + data).split(b"\n")
        return [json.loads(x) for x in lines if x]

    def command(self, *args):
        if not self.sock:
            raise PlayerError("mpv belum aktif")
        self.rid += 1
        msg = json.dumps({"command": args, "request_id": self.rid}) + "\n"
        try:
            self.sock.sendall(msg.encode())
            end = time.time() + 3
            while time.time() < end:
                reply = None
                for m in self._read(0.2):
                    if m.get("request_id") == self.rid:
                        reply = m
                    elif "event" in m:
                        self.events.append(m)
                if reply:
                    if reply.get("error") != "success":
                        raise PlayerError(f"mpv: {reply.get('error')}")
                    return reply.get("data")
        except (OSError, ValueError) as e:
            raise PlayerError(f"IPC putus: {e}")
        raise PlayerError("mpv tidak merespons")

    def get(self, prop, default=None):
        try:
            value = self.command("get_property", prop)
            return default if value is None else value
        except PlayerError:
            return default

    def poll(self):
        if self.sock:
            try:
                self.events += [m for m in self._read(0) if "event" in m]
            except (OSError, ValueError) as e:
                self.sock = None
                raise PlayerError(str(e))
        events, self.events = self.events, []
        return events

    def close(self):
        if self.sock:
            self.sock.close()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(2)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self.proc:
            sock = os.path.join(self.dir, "mpv.sock")
            if os.path.exists(sock):
                os.remove(sock)
            os.rmdir(self.dir)
        self.proc = self.sock = None
