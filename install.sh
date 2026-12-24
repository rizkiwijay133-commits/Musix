#!/bin/sh
# Installer MUSIX untuk Termux dan Debian/Ubuntu
set -e

main() {
    APP="$HOME/.local/share/musix"
    if [ -n "$TERMUX_VERSION" ]; then
        BIN="$PREFIX/bin"
        pkg install -y python python-pip mpv nodejs git
    elif command -v apt-get >/dev/null; then
        BIN="$HOME/.local/bin"
        sudo apt-get update
        sudo apt-get install -y python3 python3-venv mpv git curl unzip
        command -v deno >/dev/null || [ -x "$HOME/.deno/bin/deno" ] ||
            curl -fsSL https://deno.land/install.sh | sh -s -- -y
    else
        echo "Distro ini belum didukung installer. Lihat README."; exit 1
    fi

    if [ -d "$APP/.git" ]; then
        git -C "$APP" pull --ff-only
    else
        git clone https://github.com/rizkiwijay133-commits/Musix.git "$APP"
    fi

    if [ -n "$TERMUX_VERSION" ]; then
        pip install -U -r "$APP/requirements.txt"
        RUN=python
    else
        python3 -m venv "$APP/.venv"
        "$APP/.venv/bin/python" -m pip install -U -r "$APP/requirements.txt"
        RUN="$APP/.venv/bin/python"
    fi

    mkdir -p "$BIN"
    cat > "$BIN/musix" <<LAUNCHER
#!/bin/sh
export PATH="$APP/.venv/bin:\$HOME/.deno/bin:\$PATH"
PYTHONPATH="$APP" exec "$RUN" -m musix
LAUNCHER
    chmod +x "$BIN/musix"
    echo "Selesai. Ketik: musix"
    case ":$PATH:" in
        *":$BIN:"*) ;;
        *) echo "Kalau 'musix' tidak dikenali, buka terminal baru atau jalankan $BIN/musix" ;;
    esac
}

main
