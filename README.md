# MUSIX

Music player di terminal: cari lagu di YouTube Music, putar lewat mpv, dengan lirik sinkron (LRCLIB).

## Pasang cepat (satu perintah)

Termux atau Debian/Ubuntu:

```bash
curl -fsSL https://raw.githubusercontent.com/rizkiwijay133-commits/Musix/main/install.sh | sh
```

Termux yang belum punya curl: `pkg install curl` dulu.

### Windows

**Cara 1, klik dua kali**

1. Buka [MUSIX-Windows.bat](MUSIX-Windows.bat), lalu klik ikon **Download raw file**.
2. Klik dua kali file yang terunduh. Kalau muncul peringatan biru, pilih **More info → Run anyway**.

**Cara 2, satu perintah**

1. Tekan tombol **Windows**, ketik `cmd`, lalu Enter. Jangan "Run as administrator".
2. Salin perintah ini, tempel, lalu Enter (bisa di CMD maupun PowerShell):

```bat
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/rizkiwijay133-commits/Musix/main/install.ps1 | iex"
```

3. Setelah tertulis "Selesai", buka jendela baru lalu ketik `musix`.

Setelah selesai, cukup ketik `musix`. Jalankan perintah yang sama untuk update.

## Instalasi manual

### Termux (Android)
Pakai Termux dari F-Droid atau GitHub.

```bash
pkg update && pkg upgrade
pkg install python python-pip mpv nodejs git
git clone https://github.com/rizkiwijay133-commits/musix.git
cd musix
pip install -U -r requirements.txt
python -m musix
```

### Linux (Debian/Ubuntu)
YouTube butuh Deno (atau Node.js 22+).

```bash
sudo apt update
sudo apt install python3 python3-venv mpv git curl unzip
curl -fsSL https://deno.land/install.sh | sh
# buka terminal baru setelah Deno terpasang
git clone https://github.com/rizkiwijay133-commits/musix.git
cd musix
python3 -m venv .venv
source .venv/bin/activate
pip install -U -r requirements.txt
python -m musix
```

### Windows (PowerShell)
Pasang [Scoop](https://scoop.sh) dulu, lalu:

```powershell
scoop install git
scoop bucket add extras
scoop bucket add versions
scoop install mpv deno versions/python313
git clone https://github.com/rizkiwijay133-commits/musix.git
cd musix
& "$(scoop prefix python313)\python.exe" -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -U -r requirements.txt
python -m musix
```

## Menjalankan lagi
- Termux: `cd ~/musix && python -m musix`
- Linux: `cd musix && source .venv/bin/activate && python -m musix`
- Windows: `cd musix; .venv\Scripts\Activate.ps1; python -m musix`

## Update

```bash
git pull
pip install -U -r requirements.txt
```

## Tombol

| Tombol | Fungsi |
|---|---|
| `/` | Cari lagu |
| `Enter` | Putar / pilih |
| `←` `→` / `↑` `↓` | Pindah panel / pilih |
| `Space` | Jeda / lanjut |
| `N` `P` | Lagu berikut / sebelumnya |
| `+` `-` | Volume |
| `S` `R` | Shuffle / Repeat |
| `F` `A` | Simpan ke Library / tambah antrean |
| `[` `]` | Geser sinkron lirik |
| `Q` | Kembali / keluar |

## Masalah umum
- Lagu gagal diputar: `pip install -U yt-dlp yt-dlp-ejs`
- Lirik tidak muncul: lagunya belum ada di LRCLIB.
- Windows `No module named curses`: `python -m pip install windows-curses`

## Catatan
- ytmusicapi dan yt-dlp tidak resmi. Streaming YouTube lewat alat pihak ketiga bertentangan dengan Ketentuan Layanan YouTube; pakai dengan risiko sendiri. Proyek ini tidak berafiliasi dengan Google.
- Ada easter egg: MUSIX bisa membuat satu file teks kecil di folder Download/home.

## Lisensi
MIT
