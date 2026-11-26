"""Kalku — bahasa mainan lengkap: lexer, parser (recursive descent),
dan evaluator tree-walking dengan lingkungan berscope (L146).

Sintaks ringkas (satu pernyataan per baris; blok dengan { }):
  buat x = 5                  # deklarasi variabel
  x = x + 1                   # penugasan
  cetak x                     # keluaran
  jika x > 3 { ... } lain { ... }
  selama x < 10 { ... }
  fungsi tambah(a, b) { hasil a + b }
  # komentar diawali pagar
Ekspresi: angka, teks "...", benar/salah, + - * / %, perbandingan
(== != < <= > >=), logika (dan/atau/bukan), pemanggilan fungsi.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path


class GalatKalku(Exception):
    def __init__(self, pesan: str, baris: int):
        super().__init__(f"baris {baris}: {pesan}")
        self.baris = baris


# ============================== LEXER ==============================
KATA_KUNCI = {"buat", "cetak", "jika", "lain", "selama", "fungsi",
              "hasil", "benar", "salah", "dan", "atau", "bukan"}


@dataclass
class Token:
    jenis: str   # ANGKA, TEKS, NAMA, KUNCI, SIMBOL, BARIS_BARU, EOF
    nilai: str
    baris: int


def leksikal(sumber: str) -> list[Token]:
    token: list[Token] = []
    i, baris = 0, 1
    while i < len(sumber):
        c = sumber[i]
        if c in " \t\r":
            i += 1
        elif c == "\n":
            token.append(Token("BARIS_BARU", "\n", baris))
            baris += 1
            i += 1
        elif c == "#":
            while i < len(sumber) and sumber[i] != "\n":
                i += 1
        elif c == '"':
            j = i + 1
            isi = []
            while j < len(sumber) and sumber[j] != '"':
                if sumber[j] == "\\" and j + 1 < len(sumber):
                    isi.append({"n": "\n", "t": "\t"}.get(
                        sumber[j + 1], sumber[j + 1]))
                    j += 2
                else:
                    isi.append(sumber[j])
                    j += 1
            if j >= len(sumber):
                raise GalatKalku("teks tidak ditutup", baris)
            token.append(Token("TEKS", "".join(isi), baris))
            i = j + 1
        elif c.isdigit():
            j = i
            while j < len(sumber) and (sumber[j].isdigit() or sumber[j] == "."):
                j += 1
            token.append(Token("ANGKA", sumber[i:j], baris))
            i = j
        elif c.isalpha() or c == "_":
            j = i
            while j < len(sumber) and (sumber[j].isalnum() or sumber[j] == "_"):
                j += 1
            kata = sumber[i:j]
            token.append(Token("KUNCI" if kata in KATA_KUNCI else "NAMA",
                               kata, baris))
            i = j
        elif sumber[i:i + 2] in ("==", "!=", "<=", ">="):
            token.append(Token("SIMBOL", sumber[i:i + 2], baris))
            i += 2
        elif c in "+-*/%(){}<>=,;":
            token.append(Token("SIMBOL", c, baris))
            i += 1
        else:
            raise GalatKalku(f"karakter tidak dikenal: {c!r}", baris)
    token.append(Token("EOF", "", baris))
    return token


# ============================== AST ==============================
@dataclass
class Angka:
    nilai: float
    baris: int = 0


@dataclass
class Teks:
    nilai: str
    baris: int = 0


@dataclass
class Bool:
    nilai: bool
    baris: int = 0


@dataclass
class Nama:
    nama: str
    baris: int = 0


@dataclass
class Biner:
    op: str
    kiri: object
    kanan: object
    baris: int = 0


@dataclass
class Uner:
    op: str
    isi: object
    baris: int = 0


@dataclass
class Panggil:
    nama: str
    argumen: list
    baris: int = 0


@dataclass
class Buat:
    nama: str
    nilai: object
    baris: int = 0


@dataclass
class Tetapkan:
    nama: str
    nilai: object
    baris: int = 0


@dataclass
class Cetak:
    nilai: object
    baris: int = 0


@dataclass
class Jika:
    syarat: object
    blok: list
    blok_lain: list
    baris: int = 0


@dataclass
class Selama:
    syarat: object
    blok: list
    baris: int = 0


@dataclass
class FungsiDef:
    nama: str
    parameter: list
    blok: list
    baris: int = 0


@dataclass
class Hasil:
    nilai: object
    baris: int = 0


# ============================== PARSER ==============================
class Parser:
    def __init__(self, token: list[Token]):
        self.token = token
        self.pos = 0

    def intip(self) -> Token:
        return self.token[self.pos]

    def ambil(self) -> Token:
        t = self.token[self.pos]
        self.pos += 1
        return t

    def cocok(self, jenis: str, nilai: str | None = None) -> bool:
        t = self.intip()
        return t.jenis == jenis and (nilai is None or t.nilai == nilai)

    def harap(self, jenis: str, nilai: str | None = None) -> Token:
        t = self.intip()
        if not self.cocok(jenis, nilai):
            raise GalatKalku(
                f"diharapkan {nilai or jenis}, ditemukan {t.nilai!r}", t.baris)
        return self.ambil()

    def lewati_baris(self):
        while self.cocok("BARIS_BARU") or self.cocok("SIMBOL", ";"):
            self.ambil()

    def program(self) -> list:
        daftar = []
        self.lewati_baris()
        while not self.cocok("EOF"):
            daftar.append(self.pernyataan())
            self.lewati_baris()
        return daftar

    def blok(self) -> list:
        self.harap("SIMBOL", "{")
        isi = []
        self.lewati_baris()
        while not self.cocok("SIMBOL", "}"):
            if self.cocok("EOF"):
                raise GalatKalku("blok tidak ditutup '}'", self.intip().baris)
            isi.append(self.pernyataan())
            self.lewati_baris()
        self.harap("SIMBOL", "}")
        return isi

    def pernyataan(self):
        t = self.intip()
        if t.jenis == "KUNCI":
            if t.nilai == "buat":
                self.ambil()
                nama = self.harap("NAMA").nilai
                self.harap("SIMBOL", "=")
                return Buat(nama, self.ekspresi(), t.baris)
            if t.nilai == "cetak":
                self.ambil()
                return Cetak(self.ekspresi(), t.baris)
            if t.nilai == "jika":
                self.ambil()
                syarat = self.ekspresi()
                blok = self.blok()
                lain = []
                simpan = self.pos
                self.lewati_baris()
                if self.cocok("KUNCI", "lain"):
                    self.ambil()
                    lain = self.blok()
                else:
                    self.pos = simpan
                return Jika(syarat, blok, lain, t.baris)
            if t.nilai == "selama":
                self.ambil()
                syarat = self.ekspresi()
                return Selama(syarat, self.blok(), t.baris)
            if t.nilai == "fungsi":
                self.ambil()
                nama = self.harap("NAMA").nilai
                self.harap("SIMBOL", "(")
                parameter = []
                if not self.cocok("SIMBOL", ")"):
                    parameter.append(self.harap("NAMA").nilai)
                    while self.cocok("SIMBOL", ","):
                        self.ambil()
                        parameter.append(self.harap("NAMA").nilai)
                self.harap("SIMBOL", ")")
                return FungsiDef(nama, parameter, self.blok(), t.baris)
            if t.nilai == "hasil":
                self.ambil()
                return Hasil(self.ekspresi(), t.baris)
        if t.jenis == "NAMA" and self.token[self.pos + 1].jenis == "SIMBOL" \
                and self.token[self.pos + 1].nilai == "=":
            self.ambil()
            self.ambil()
            return Tetapkan(t.nilai, self.ekspresi(), t.baris)
        return self.ekspresi()

    # Ekspresi berjenjang: atau -> dan -> perbandingan -> tambah ->
    # kali -> uner -> primer
    def ekspresi(self):
        return self._atau()

    def _atau(self):
        kiri = self._dan()
        while self.cocok("KUNCI", "atau"):
            op = self.ambil()
            kiri = Biner("atau", kiri, self._dan(), op.baris)
        return kiri

    def _dan(self):
        kiri = self._banding()
        while self.cocok("KUNCI", "dan"):
            op = self.ambil()
            kiri = Biner("dan", kiri, self._banding(), op.baris)
        return kiri

    def _banding(self):
        kiri = self._tambah()
        while self.intip().jenis == "SIMBOL" and \
                self.intip().nilai in ("==", "!=", "<", "<=", ">", ">="):
            op = self.ambil()
            kiri = Biner(op.nilai, kiri, self._tambah(), op.baris)
        return kiri

    def _tambah(self):
        kiri = self._kali()
        while self.intip().jenis == "SIMBOL" and self.intip().nilai in "+-":
            op = self.ambil()
            kiri = Biner(op.nilai, kiri, self._kali(), op.baris)
        return kiri

    def _kali(self):
        kiri = self._uner()
        while self.intip().jenis == "SIMBOL" and self.intip().nilai in "*/%":
            op = self.ambil()
            kiri = Biner(op.nilai, kiri, self._uner(), op.baris)
        return kiri

    def _uner(self):
        t = self.intip()
        if t.jenis == "KUNCI" and t.nilai == "bukan":
            # 'bukan' mencakup seluruh perbandingan (seperti not di Python):
            # bukan a == b  berarti  bukan (a == b)
            self.ambil()
            return Uner("bukan", self._banding(), t.baris)
        if t.jenis == "SIMBOL" and t.nilai == "-":
            self.ambil()
            return Uner("-", self._uner(), t.baris)
        return self._primer()

    def _primer(self):
        t = self.ambil()
        if t.jenis == "ANGKA":
            return Angka(float(t.nilai), t.baris)
        if t.jenis == "TEKS":
            return Teks(t.nilai, t.baris)
        if t.jenis == "KUNCI" and t.nilai in ("benar", "salah"):
            return Bool(t.nilai == "benar", t.baris)
        if t.jenis == "NAMA":
            if self.cocok("SIMBOL", "("):
                self.ambil()
                argumen = []
                if not self.cocok("SIMBOL", ")"):
                    argumen.append(self.ekspresi())
                    while self.cocok("SIMBOL", ","):
                        self.ambil()
                        argumen.append(self.ekspresi())
                self.harap("SIMBOL", ")")
                return Panggil(t.nilai, argumen, t.baris)
            return Nama(t.nilai, t.baris)
        if t.jenis == "SIMBOL" and t.nilai == "(":
            isi = self.ekspresi()
            self.harap("SIMBOL", ")")
            return isi
        raise GalatKalku(f"ekspresi tidak terduga: {t.nilai!r}", t.baris)


# ============================== EVALUATOR ==============================
class SinyalHasil(Exception):
    def __init__(self, nilai):
        self.nilai = nilai


class Lingkungan:
    def __init__(self, induk: "Lingkungan | None" = None):
        self.vars: dict[str, object] = {}
        self.induk = induk

    def cari(self, nama: str, baris: int):
        if nama in self.vars:
            return self.vars[nama]
        if self.induk:
            return self.induk.cari(nama, baris)
        raise GalatKalku(f"nama belum dibuat: {nama}", baris)

    def tetapkan(self, nama: str, nilai, baris: int):
        if nama in self.vars:
            self.vars[nama] = nilai
        elif self.induk and self.induk._punya(nama):
            self.induk.tetapkan(nama, nilai, baris)
        else:
            raise GalatKalku(f"nama belum dibuat: {nama}", baris)

    def _punya(self, nama: str) -> bool:
        return nama in self.vars or (self.induk is not None
                                     and self.induk._punya(nama))


def format_nilai(v) -> str:
    if isinstance(v, bool):
        return "benar" if v else "salah"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


class Penafsir:
    def __init__(self, keluaran=None):
        self.keluaran = keluaran if keluaran is not None else print
        self.global_ = Lingkungan()

    def jalan(self, program: list):
        for pernyataan in program:
            self.nilai_pernyataan(pernyataan, self.global_)

    def nilai_pernyataan(self, p, env: Lingkungan):
        if isinstance(p, Buat):
            env.vars[p.nama] = self.nilai(p.nilai, env)
        elif isinstance(p, Tetapkan):
            env.tetapkan(p.nama, self.nilai(p.nilai, env), p.baris)
        elif isinstance(p, Cetak):
            self.keluaran(format_nilai(self.nilai(p.nilai, env)))
        elif isinstance(p, Jika):
            blok = p.blok if self.nilai(p.syarat, env) else p.blok_lain
            for s in blok:
                self.nilai_pernyataan(s, env)
        elif isinstance(p, Selama):
            while self.nilai(p.syarat, env):
                for s in p.blok:
                    self.nilai_pernyataan(s, env)
        elif isinstance(p, FungsiDef):
            env.vars[p.nama] = p
        elif isinstance(p, Hasil):
            raise SinyalHasil(self.nilai(p.nilai, env))
        else:
            self.nilai(p, env)

    def nilai(self, e, env: Lingkungan):
        if isinstance(e, Angka):
            return e.nilai
        if isinstance(e, Teks):
            return e.nilai
        if isinstance(e, Bool):
            return e.nilai
        if isinstance(e, Nama):
            return env.cari(e.nama, e.baris)
        if isinstance(e, Uner):
            v = self.nilai(e.isi, env)
            return -v if e.op == "-" else (not v)
        if isinstance(e, Biner):
            return self._biner(e, env)
        if isinstance(e, Panggil):
            return self._panggil(e, env)
        raise GalatKalku("simpul AST tidak dikenal", getattr(e, "baris", 0))

    def _biner(self, e: Biner, env: Lingkungan):
        if e.op == "dan":
            return bool(self.nilai(e.kiri, env)) and bool(self.nilai(e.kanan, env))
        if e.op == "atau":
            return bool(self.nilai(e.kiri, env)) or bool(self.nilai(e.kanan, env))
        kiri, kanan = self.nilai(e.kiri, env), self.nilai(e.kanan, env)
        try:
            if e.op == "+":
                return kiri + kanan
            if e.op == "-":
                return kiri - kanan
            if e.op == "*":
                return kiri * kanan
            if e.op == "/":
                return kiri / kanan
            if e.op == "%":
                return kiri % kanan
            if e.op == "==":
                return kiri == kanan
            if e.op == "!=":
                return kiri != kanan
            if e.op == "<":
                return kiri < kanan
            if e.op == "<=":
                return kiri <= kanan
            if e.op == ">":
                return kiri > kanan
            if e.op == ">=":
                return kiri >= kanan
        except (TypeError, ZeroDivisionError) as galat:
            raise GalatKalku(f"operasi {e.op} gagal: {galat}", e.baris) from galat
        raise GalatKalku(f"operator tidak dikenal: {e.op}", e.baris)

    def _panggil(self, e: Panggil, env: Lingkungan):
        definisi = env.cari(e.nama, e.baris)
        if not isinstance(definisi, FungsiDef):
            raise GalatKalku(f"{e.nama} bukan fungsi", e.baris)
        if len(e.argumen) != len(definisi.parameter):
            raise GalatKalku(
                f"fungsi {e.nama} butuh {len(definisi.parameter)} argumen, "
                f"diberi {len(e.argumen)}", e.baris)
        lokal = Lingkungan(self.global_)
        for nama_param, arg in zip(definisi.parameter, e.argumen):
            lokal.vars[nama_param] = self.nilai(arg, env)
        try:
            for s in definisi.blok:
                self.nilai_pernyataan(s, lokal)
        except SinyalHasil as sinyal:
            return sinyal.nilai
        return None


def jalankan_sumber(sumber: str, keluaran=None):
    program = Parser(leksikal(sumber)).program()
    penafsir = Penafsir(keluaran)
    try:
        penafsir.jalan(program)
    except SinyalHasil:
        raise GalatKalku("'hasil' di luar fungsi", 0) from None


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        sumber = Path(argv[1]).read_text(encoding="utf-8")
        try:
            jalankan_sumber(sumber)
        except GalatKalku as g:
            print(f"Galat Kalku: {g}", file=sys.stderr)
            return 1
        return 0
    # REPL
    penafsir = Penafsir()
    print("Kalku — REPL (Ctrl-D untuk keluar)")
    while True:
        try:
            baris = input("kalku> ")
        except EOFError:
            print()
            return 0
        if not baris.strip():
            continue
        try:
            program = Parser(leksikal(baris)).program()
            penafsir.jalan(program)
        except GalatKalku as g:
            print(f"Galat Kalku: {g}")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
