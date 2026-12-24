# MUSIX
Music player terminal: cari di YouTube Music, putar lewat mpv, lirik sinkron (LRCLIB).

## Instalasi
Termux:

    pkg update && pkg install python mpv nodejs git

Debian/Ubuntu (perlu deno atau Node.js 22+):

    sudo apt install python3 python3-venv mpv nodejs git
    python3 -m venv .venv && . .venv/bin/activate

Windows (PowerShell, scoop):

    scoop bucket add extras
    scoop install python mpv deno git

Semua platform, di folder proyek:

    pip install -U -r requirements.txt
    python -m musix

## Tombol
/ cari, Enter putar, ←→ panel, ↑↓ pilih, Space jeda, N/P lagu, +/- volume,
S shuffle, R repeat, F library, A antrean, [ ] sinkron lirik, Q kembali

## Catatan
- ytmusicapi dan yt-dlp tidak resmi. Streaming YouTube lewat alat pihak ketiga bertentangan
  dengan Ketentuan Layanan YouTube; pakai dengan risiko sendiri. Proyek ini tidak berafiliasi dengan Google.
- Kalau lagu gagal diputar: pip install -U yt-dlp yt-dlp-ejs
- Lirik hanya tampil bila tersedia di LRCLIB.
- Ada easter egg: MUSIX bisa membuat satu file teks kecil di folder Download/home.
