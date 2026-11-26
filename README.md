<!-- Draf README repo untuk proyek L146 (Kalku) — PERSIAPAN L151.
     Sumber: exercises/L146 (kalku/kalku.py, test_kalku.py). -->

# Kalku — Interpreter Bahasa Pemrograman Mini

Satu kalimat: Kalku adalah interpreter lengkap (lexer, parser
recursive-descent, evaluator tree-walking) untuk bahasa mainan
berkata kunci Bahasa Indonesia, ditulis dalam satu berkas Python
murni tanpa dependensi.

## Cara menjalankan

```sh
# mode berkas
python3 kalku/kalku.py kalku/contoh/01_fibonacci.kalku

# REPL interaktif
python3 kalku/kalku.py

# verifikasi (menjalankan kelima contoh + uji galat + REPL terpipa)
python3 test_kalku.py
```

## Fitur

- **Tiga tahap klasik**: lexer yang memberi nomor baris pada setiap
  token, parser recursive-descent yang membangun AST dengan jenjang
  presedensi (atau → dan → perbandingan → tambah/kurang →
  kali/bagi/modulo → uner → primer), dan evaluator tree-walking.
- **Bahasa yang utuh untuk ukurannya**: variabel (`buat`), penugasan,
  kondisi (`jika`/`lain`), loop (`selama`), fungsi dengan parameter
  dan nilai hasil (`fungsi`/`hasil`), teks dengan escape, komentar
  `#`.
- **Scope yang benar**: lingkungan berinduk — fungsi melihat global
  dan lokalnya sendiri; penugasan menelusur ke scope pemilik nama.
- **Pesan galat yang menunjuk baris**: semua kesalahan (sintaks,
  nama tak dikenal, argumen salah) dilaporkan sebagai
  `GalatKalku` berisi nomor baris sumber.
- **Dua mode**: berkas `.kalku` dan REPL interaktif; lima program
  contoh (fibonacci rekursif, fizzbuzz, faktorial, teks & logika,
  FPB Euclid) yang keluarannya diuji persis.

## Demo / kode

- Demo: jalankan salah satu dari lima program di `kalku/contoh/`.
- Kode: <tautan repo GitHub — placeholder, isi setelah repo dibuat>

## Catatan pengerjaan

Bug presedensi nyata ditemukan oleh test dan diperbaiki: `bukan a == b`
kini berarti `bukan (a == b)`, meniru perilaku `not` di Python.
