"""
Fingerprint Downloader
----------------------
Aplikasi desktop (Windows .exe) untuk menarik log absensi dari mesin fingerprint
(protokol SOAP iWsService, port 80 — sama dengan App\\Livewire\\Kepegawaian\\Absensi\\Index::download)
lalu menyimpannya ke file Excel (.xlsx).

Sheet yang dihasilkan:
  1. "Log Absensi"   : semua scan mentah (PIN, Nama, Tanggal, Jam, Status, Verifikasi)
  2. "Rekap Harian"  : per pegawai per tanggal -> jam masuk (scan pertama) & pulang (scan terakhir)
"""

import json
import os
import re
import socket
import sys
import threading
from collections import OrderedDict
from datetime import datetime, date

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

APP_TITLE = "Fingerprint Downloader"

STATUS_LABEL = {
    "0": "Masuk",
    "1": "Pulang",
    "2": "Istirahat Keluar",
    "3": "Istirahat Masuk",
    "4": "Lembur Masuk",
    "5": "Lembur Pulang",
}

VERIFIED_LABEL = {
    "0": "Password",
    "1": "Sidik Jari",
    "2": "Kartu",
    "15": "Wajah",
}


# --------------------------------------------------------------------------- #
# Lokasi file config (di sebelah .exe, atau di sebelah script saat dev)
# --------------------------------------------------------------------------- #
def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONFIG_PATH = os.path.join(app_dir(), "config.json")

DEFAULT_CONFIG = {
    "ip": "192.168.1.201",
    "port": 80,
    "key": "0",
    "output_dir": os.path.join(os.path.expanduser("~"), "Documents"),
    "ambil_nama": True,
}


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    return cfg


def save_config(cfg):
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# Komunikasi ke mesin
# --------------------------------------------------------------------------- #
def soap_call(ip, port, body, timeout=30):
    """Kirim request SOAP mentah (HTTP/1.0) dan kembalikan seluruh response sebagai str."""
    payload = body.encode("utf-8")
    request = (
        b"POST /iWsService HTTP/1.0\r\n"
        b"Content-Type: text/xml\r\n"
        + b"Content-Length: " + str(len(payload)).encode() + b"\r\n\r\n"
        + payload + b"\r\n"
    )
    with socket.create_connection((ip, int(port)), timeout=timeout) as s:
        s.settimeout(300)  # log bisa besar, beri waktu baca yang panjang
        s.sendall(request)
        chunks = []
        while True:
            data = s.recv(65536)
            if not data:
                break
            chunks.append(data)
    return b"".join(chunks).decode("utf-8", errors="replace")


def _tag(text, name):
    m = re.search(r"<{0}>(.*?)</{0}>".format(name), text, re.S)
    return m.group(1).strip() if m else ""


def get_att_log(ip, port, key):
    body = (
        '<GetAttLog><ArgComKey xsi:type="xsd:integer">{}</ArgComKey>'
        '<Arg><PIN xsi:type="xsd:integer">All</PIN></Arg></GetAttLog>'
    ).format(key)
    resp = soap_call(ip, port, body)
    inner = _tag(resp, "GetAttLogResponse")
    rows = []
    seen = set()
    for row in re.findall(r"<Row>(.*?)</Row>", inner, re.S):
        pin = _tag(row, "PIN")
        dt = _tag(row, "DateTime")
        if not pin or not dt:
            continue
        uid = "{}-{}".format(dt, int(pin) if pin.isdigit() else pin)
        if uid in seen:
            continue
        seen.add(uid)
        try:
            waktu = datetime.strptime(dt, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        rows.append({
            "pin": int(pin) if pin.isdigit() else pin,
            "waktu": waktu,
            "status": _tag(row, "Status"),
            "verified": _tag(row, "Verified"),
            "workcode": _tag(row, "WorkCode"),
        })
    rows.sort(key=lambda r: (r["waktu"], str(r["pin"])))
    return rows, resp


def get_user_info(ip, port, key):
    body = (
        '<GetUserInfo><ArgComKey xsi:type="xsd:integer">{}</ArgComKey>'
        '<Arg><PIN xsi:type="xsd:integer">All</PIN></Arg></GetUserInfo>'
    ).format(key)
    resp = soap_call(ip, port, body)
    names = {}
    for row in re.findall(r"<Row>(.*?)</Row>", resp, re.S):
        pin = _tag(row, "PIN2") or _tag(row, "PIN")
        name = _tag(row, "Name")
        if pin:
            names[int(pin) if pin.isdigit() else pin] = name
    return names


# --------------------------------------------------------------------------- #
# Excel
# --------------------------------------------------------------------------- #
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _write_table(ws, title, headers, rows, widths):
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append([])
    ws.append(headers)
    hr = ws.max_row
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=hr, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER
    for r in rows:
        ws.append(r)
        for c in range(1, len(headers) + 1):
            ws.cell(row=ws.max_row, column=c).border = BORDER
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=hr + 1, column=1)
    if rows:
        ws.auto_filter.ref = "A{}:{}{}".format(hr, get_column_letter(len(headers)), ws.max_row)
    return hr


def build_excel(path, logs, names, tgl1, tgl2):
    wb = Workbook()
    periode = "Periode {} s/d {}".format(tgl1.strftime("%d-%m-%Y"), tgl2.strftime("%d-%m-%Y"))

    # Sheet 1: log mentah
    ws = wb.active
    ws.title = "Log Absensi"
    data = []
    for i, r in enumerate(logs, start=1):
        data.append([
            i,
            r["pin"],
            names.get(r["pin"], ""),
            r["waktu"].date(),
            r["waktu"].time(),
            STATUS_LABEL.get(r["status"], r["status"]),
            VERIFIED_LABEL.get(r["verified"], r["verified"]),
        ])
    hr = _write_table(
        ws, "Log Absensi Fingerprint — " + periode,
        ["No", "PIN", "Nama", "Tanggal", "Jam", "Status", "Verifikasi"],
        data, [6, 10, 28, 13, 10, 18, 14],
    )
    for row in ws.iter_rows(min_row=hr + 1, min_col=4, max_col=5):
        row[0].number_format = "DD-MM-YYYY"
        row[1].number_format = "HH:MM:SS"

    # Sheet 2: rekap harian (scan pertama = masuk, scan terakhir = pulang)
    ws2 = wb.create_sheet("Rekap Harian")
    grouped = OrderedDict()
    for r in sorted(logs, key=lambda x: (str(x["pin"]), x["waktu"])):
        k = (r["pin"], r["waktu"].date())
        grouped.setdefault(k, []).append(r["waktu"])
    data2 = []
    for i, ((pin, tgl), waktu) in enumerate(grouped.items(), start=1):
        masuk = waktu[0]
        pulang = waktu[-1] if len(waktu) > 1 else None
        durasi = ""
        if pulang:
            detik = int((pulang - masuk).total_seconds())
            durasi = "{:02d}:{:02d}".format(detik // 3600, (detik % 3600) // 60)
        data2.append([
            i, pin, names.get(pin, ""), tgl,
            masuk.time(), pulang.time() if pulang else None,
            durasi, len(waktu),
        ])
    hr2 = _write_table(
        ws2, "Rekap Kehadiran Harian — " + periode,
        ["No", "PIN", "Nama", "Tanggal", "Masuk", "Pulang", "Durasi (jam)", "Jumlah Scan"],
        data2, [6, 10, 28, 13, 10, 10, 13, 12],
    )
    for row in ws2.iter_rows(min_row=hr2 + 1, min_col=4, max_col=6):
        row[0].number_format = "DD-MM-YYYY"
        row[1].number_format = "HH:MM:SS"
        row[2].number_format = "HH:MM:SS"

    wb.save(path)


# --------------------------------------------------------------------------- #
# GUI
# --------------------------------------------------------------------------- #
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.resizable(False, False)
        self.cfg = load_config()

        today = date.today()
        self.var_ip = tk.StringVar(value=self.cfg["ip"])
        self.var_port = tk.StringVar(value=str(self.cfg["port"]))
        self.var_key = tk.StringVar(value=str(self.cfg["key"]))
        self.var_tgl1 = tk.StringVar(value=today.replace(day=1).strftime("%Y-%m-%d"))
        self.var_tgl2 = tk.StringVar(value=today.strftime("%Y-%m-%d"))
        self.var_out = tk.StringVar(value=self.cfg["output_dir"])
        self.var_nama = tk.BooleanVar(value=bool(self.cfg.get("ambil_nama", True)))

        frm = ttk.Frame(self, padding=12)
        frm.grid(sticky="nsew")

        def row(r, label, widget):
            ttk.Label(frm, text=label).grid(row=r, column=0, sticky="w", pady=3)
            widget.grid(row=r, column=1, sticky="we", pady=3, padx=(8, 0))

        row(0, "IP Mesin", ttk.Entry(frm, textvariable=self.var_ip, width=32))
        row(1, "Port", ttk.Entry(frm, textvariable=self.var_port, width=32))
        row(2, "Comm Key", ttk.Entry(frm, textvariable=self.var_key, width=32))
        row(3, "Dari Tanggal (YYYY-MM-DD)", ttk.Entry(frm, textvariable=self.var_tgl1, width=32))
        row(4, "Sampai Tanggal (YYYY-MM-DD)", ttk.Entry(frm, textvariable=self.var_tgl2, width=32))

        out = ttk.Frame(frm)
        ttk.Entry(out, textvariable=self.var_out, width=24).pack(side="left", fill="x", expand=True)
        ttk.Button(out, text="...", width=3, command=self.pilih_folder).pack(side="left", padx=(4, 0))
        row(5, "Folder Simpan", out)

        ttk.Checkbutton(frm, text="Ambil nama pegawai dari mesin", variable=self.var_nama) \
            .grid(row=6, column=1, sticky="w", pady=3, padx=(8, 0))

        btns = ttk.Frame(frm)
        btns.grid(row=7, column=0, columnspan=2, sticky="we", pady=(8, 4))
        self.btn_test = ttk.Button(btns, text="Tes Koneksi", command=self.tes_koneksi)
        self.btn_test.pack(side="left")
        self.btn_dl = ttk.Button(btns, text="Download & Simpan Excel", command=self.download)
        self.btn_dl.pack(side="right")

        self.progress = ttk.Progressbar(frm, mode="indeterminate")
        self.progress.grid(row=8, column=0, columnspan=2, sticky="we", pady=4)

        self.log = tk.Text(frm, height=10, width=60, state="disabled", font=("Consolas", 9))
        self.log.grid(row=9, column=0, columnspan=2, sticky="we")

    # ---- helpers ----
    def write_log(self, msg):
        def _do():
            self.log.configure(state="normal")
            self.log.insert("end", "[{}] {}\n".format(datetime.now().strftime("%H:%M:%S"), msg))
            self.log.see("end")
            self.log.configure(state="disabled")
        self.after(0, _do)

    def set_busy(self, busy):
        def _do():
            state = "disabled" if busy else "normal"
            self.btn_dl.configure(state=state)
            self.btn_test.configure(state=state)
            if busy:
                self.progress.start(10)
            else:
                self.progress.stop()
        self.after(0, _do)

    def pilih_folder(self):
        d = filedialog.askdirectory(initialdir=self.var_out.get() or os.path.expanduser("~"))
        if d:
            self.var_out.set(d)

    def simpan_cfg(self):
        self.cfg.update({
            "ip": self.var_ip.get().strip(),
            "port": int(self.var_port.get().strip() or 80),
            "key": self.var_key.get().strip() or "0",
            "output_dir": self.var_out.get().strip(),
            "ambil_nama": bool(self.var_nama.get()),
        })
        save_config(self.cfg)

    def run_bg(self, fn):
        def wrapper():
            self.set_busy(True)
            try:
                fn()
            except Exception as e:
                self.write_log("GAGAL: {}".format(e))
                self.after(0, lambda: messagebox.showerror(APP_TITLE, str(e)))
            finally:
                self.set_busy(False)
        threading.Thread(target=wrapper, daemon=True).start()

    # ---- actions ----
    def tes_koneksi(self):
        ip, port = self.var_ip.get().strip(), self.var_port.get().strip() or "80"

        def job():
            self.write_log("Menghubungi {}:{} ...".format(ip, port))
            with socket.create_connection((ip, int(port)), timeout=10):
                pass
            self.write_log("Koneksi OK.")
            self.after(0, lambda: messagebox.showinfo(APP_TITLE, "Mesin dapat dihubungi."))
        self.run_bg(job)

    def download(self):
        try:
            tgl1 = datetime.strptime(self.var_tgl1.get().strip(), "%Y-%m-%d").date()
            tgl2 = datetime.strptime(self.var_tgl2.get().strip(), "%Y-%m-%d").date()
        except ValueError:
            messagebox.showerror(APP_TITLE, "Format tanggal harus YYYY-MM-DD.")
            return
        if tgl1 > tgl2:
            messagebox.showerror(APP_TITLE, "Tanggal awal tidak boleh lebih besar dari tanggal akhir.")
            return
        out_dir = self.var_out.get().strip()
        if not os.path.isdir(out_dir):
            messagebox.showerror(APP_TITLE, "Folder simpan tidak ditemukan.")
            return
        self.simpan_cfg()
        ip, port, key = self.cfg["ip"], self.cfg["port"], self.cfg["key"]
        ambil_nama = self.cfg["ambil_nama"]

        def job():
            self.write_log("Mengambil log absensi dari {}:{} ...".format(ip, port))
            logs, raw = get_att_log(ip, port, key)
            if not logs and "GetAttLogResponse" not in raw:
                raise RuntimeError("Response mesin tidak dikenali. Periksa IP / Comm Key.")
            self.write_log("Total log di mesin: {}".format(len(logs)))

            logs = [r for r in logs if tgl1 <= r["waktu"].date() <= tgl2]
            self.write_log("Log dalam periode: {}".format(len(logs)))

            names = {}
            if ambil_nama:
                try:
                    self.write_log("Mengambil data nama pegawai ...")
                    names = get_user_info(ip, port, key)
                    self.write_log("Nama pegawai: {}".format(len(names)))
                except Exception as e:
                    self.write_log("Nama tidak bisa diambil ({}), lanjut tanpa nama.".format(e))

            fname = "Absensi_{}_sd_{}_{}.xlsx".format(
                tgl1.strftime("%Y%m%d"), tgl2.strftime("%Y%m%d"),
                datetime.now().strftime("%H%M%S"),
            )
            path = os.path.join(out_dir, fname)
            build_excel(path, logs, names, tgl1, tgl2)
            self.write_log("Tersimpan: {}".format(path))

            def done():
                if messagebox.askyesno(APP_TITLE, "Berhasil disimpan:\n{}\n\nBuka file sekarang?".format(path)):
                    try:
                        os.startfile(path)  # Windows
                    except AttributeError:
                        pass
            self.after(0, done)
        self.run_bg(job)


if __name__ == "__main__":
    App().mainloop()
