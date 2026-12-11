# Fingerprint Downloader (Windows .exe)

Versi desktop dari fitur download di `App\Livewire\Kepegawaian\Absensi\Index::download()`.
Menarik log absensi dari mesin fingerprint (SOAP `iWsService`, port 80) dan menyimpannya ke Excel.

## Build exe (di PC Windows)

1. Install Python 3.9+ dari python.org (centang **Add Python to PATH**).
2. Copy folder ini ke PC Windows, lalu double-click `build.bat`.
3. Hasil: `dist\FingerprintDownloader.exe` (satu file, bisa dicopy ke PC mana pun tanpa Python).

## Pemakaian

1. Jalankan `FingerprintDownloader.exe` di PC yang satu jaringan dengan mesin.
2. Isi **IP Mesin**, **Port** (default 80), **Comm Key** (sama dengan `FINGERPRINT_KEY` di `.env`).
3. Pilih rentang tanggal & folder simpan, klik **Download & Simpan Excel**.

Setting disimpan otomatis ke `config.json` di sebelah exe.

## Isi file Excel

- **Log Absensi**: semua scan: No, PIN, Nama, Tanggal, Jam, Status (Masuk/Pulang/...), Verifikasi.
- **Rekap Harian**: per PIN per tanggal: Masuk (scan pertama), Pulang (scan terakhir), Durasi, Jumlah Scan.
  Logika sama dengan `posting()` di aplikasi web.

PIN = `kepegawaian_pegawai_id` di aplikasi web.
