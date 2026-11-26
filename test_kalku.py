"""Verifikasi L146 — jalankan 5 program contoh Kalku dan bandingkan
keluarannya dengan yang diharapkan; program bersalah sintaks harus
menghasilkan pesan galat yang menunjuk baris yang benar.
"""
import subprocess
import sys
from pathlib import Path

DIR = Path(__file__).parent
KALKU = DIR / "kalku" / "kalku.py"
CONTOH = DIR / "kalku" / "contoh"

HARAPAN = {
    "01_fibonacci.kalku": ["0", "1", "1", "2", "3", "5", "8", "13", "21", "34"],
    "02_fizzbuzz.kalku": ["1", "2", "Fizz", "4", "Buzz", "Fizz", "7", "8",
                          "Fizz", "Buzz", "11", "Fizz", "13", "14", "FizzBuzz"],
    "03_faktorial.kalku": ["120", "1", "5040"],
    "04_teks_logika.kalku": ["Selamat pagi, Bapak/Ibu Budi", "Halo, Sari!",
                             "3", "14", "20"],
    "05_fpb.kalku": ["12", "1", "25"],
}


def jalankan(berkas: Path):
    return subprocess.run([sys.executable, str(KALKU), str(berkas)],
                          capture_output=True, text=True, timeout=60)


def main():
    for nama, harapan in HARAPAN.items():
        r = jalankan(CONTOH / nama)
        assert r.returncode == 0, (nama, r.stderr)
        didapat = r.stdout.strip().splitlines()
        assert didapat == harapan, (nama, didapat, harapan)
        print(f"1. {nama}: keluaran persis seperti diharapkan ({len(harapan)} baris)")

    # Galat sintaks di baris 3 harus dilaporkan sebagai baris 3
    buruk = DIR / "salah.kalku"
    buruk.write_text("buat x = 1\ncetak x\nbuat y = \ncetak y\n",
                     encoding="utf-8")
    r = jalankan(buruk)
    assert r.returncode == 1, r
    assert "baris 3" in r.stderr, r.stderr
    print(f"2. Program salah: keluar 1, pesan menunjuk baris yang benar -> {r.stderr.strip()}")

    # REPL: dua baris masukan interaktif
    r = subprocess.run([sys.executable, str(KALKU)], input="buat a = 6\na * 7\ncetak a * 7\n",
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and "42" in r.stdout, r.stdout
    print("3. REPL mengevaluasi masukan interaktif (a * 7 = 42)")
    buruk.unlink()
    print("L146 SEMUA LULUS")


if __name__ == "__main__":
    main()
