#!/usr/bin/env python3
"""WCAG 2.x contrast check for Tarupala palette B tokens (D05, K44).

Usage: python3 design/tools/contrast.py [--strict]

Prints a Markdown table: every text/background and graphic/background pair
the design uses, its contrast ratio, the WCAG threshold for its role, and the
result. Roles:
  text     normal text, needs >= 4.5
  large    large text only (>= 24 px, or >= 18.66 px bold), needs >= 3.0
  graphic  graphical object / UI component boundary, needs >= 3.0
  info     reported for context, no threshold (decorative or redundant cue)
  forbid   pair is NOT allowed in the UI; listed to document why

--strict exits 1 when a text/large/graphic pair fails.
"""

import colorsys
import sys

# Fixed by K44 (do not change): primary, accent-sprout, earth, background,
# card, alert-yellow, alert-red, chart-mid and module-rain (provisional).
TOKENS = {
    "primary": "#1F4D3A",
    "primary-foreground": "#FFFFFF",
    "primary-raised": "#2E6A4E",
    "primary-muted-foreground": "#D3E6DA",
    "primary-subtle": "#E3EDE6",
    "accent-sprout": "#8DBF5A",
    "earth": "#7A5A3A",
    "background": "#F3EDE2",
    "card": "#FFFFFF",
    "foreground": "#1B2420",
    "muted": "#F7F3EC",
    "muted-foreground": "#5C574E",
    "placeholder": "#6B655B",
    "border": "#DDD3C3",
    "input": "#7A7266",
    "sim": "#E3E7EA",
    "sim-foreground": "#2B333B",
    "chart-mid": "#3E7A57",
    "module-rain": "#2F6FA8",
    "module-peat": "#7A5A3A",
    "alert-yellow": "#FFD54A",
    "alert-yellow-foreground": "#3B2F00",
    "alert-yellow-text": "#5C4A00",
    "alert-red": "#B3261E",
    "alert-red-foreground": "#FFFFFF",
    "peat-near": "#EFE4D4",
    "peat-near-foreground": "#5A4127",
    "peat-track": "#E8DECF",
    "stage-background-fallback": "#F7F7F7",
}

THRESHOLD = {"text": 4.5, "large": 3.0, "graphic": 3.0, "info": None, "forbid": None}

# (foreground token, background token, role, where it is used)
PAIRS = [
    # Text on cream page background
    ("foreground", "background", "text", "Teks utama di latar halaman"),
    ("muted-foreground", "background", "text", "Teks sekunder, keterangan di latar"),
    ("primary", "background", "text", "Judul layar, tautan"),
    ("primary-raised", "background", "text", "Kalimat tindakan di luar kartu"),
    ("alert-red", "background", "text", "Kata MERAH (bila di luar kartu)"),
    ("sim-foreground", "background", "text", "Teks banner netral"),
    # Text on white card
    ("foreground", "card", "text", "Teks utama di kartu"),
    ("muted-foreground", "card", "text", "Teks sekunder, label, DI ATAS BATAS"),
    ("placeholder", "card", "text", "Placeholder isian"),
    ("primary", "card", "text", "Judul panel, tombol sekunder"),
    ("primary-raised", "card", "text", "Kalimat tindakan + panah"),
    ("earth", "card", "text", "Teks modul Gambut (hanya di kartu putih)"),
    ("module-rain", "card", "text", "Teks/judul modul Hujan (hanya di kartu putih)"),
    ("chart-mid", "card", "text", "Teks modul Kumbang, label minggu lalu (hanya di kartu putih)"),
    ("alert-red", "card", "text", "Kata MERAH di baris putih"),
    ("alert-yellow-text", "card", "text", "Kata KUNING di baris putih"),
    ("sim-foreground", "card", "text", "Lencana netral di kartu"),
    # Text on muted / subtle surfaces
    ("foreground", "muted", "text", "Blok banding angka"),
    ("muted-foreground", "muted", "text", "Label di blok banding"),
    ("primary", "primary-subtle", "text", "Pil tab aktif, blok 'Yang harus dilakukan'"),
    # Text on primary (header, buttons, stage band)
    ("primary-foreground", "primary", "text", "Kepala, tombol utama"),
    ("primary-muted-foreground", "primary", "text", "Teks sekunder di kepala"),
    ("accent-sprout", "primary", "large", "Teks besar/motif di kepala, sampul (K44)"),
    ("primary-foreground", "primary-raised", "text", "Chip MODE PERAGAAN"),
    # Filled badges and tiles
    ("alert-yellow-foreground", "alert-yellow", "text", "Lencana KUNING"),
    ("alert-red-foreground", "alert-red", "text", "Lencana MERAH"),
    ("sim-foreground", "sim", "text", "Lencana SIMULASI"),
    ("peat-near-foreground", "peat-near", "text", "Chip zona 'Mendekati batas'"),
    ("primary-foreground", "chart-mid", "text", "Ikon/teks di ubin modul Kumbang"),
    ("primary-foreground", "module-rain", "text", "Ikon/teks di ubin modul Hujan"),
    ("primary-foreground", "module-peat", "text", "Ikon/teks di ubin modul Gambut"),
    # Badges against their surroundings
    ("alert-yellow", "card", "info", "Tepi lencana/penanda Kuning di putih (kata+segitiga membawa arti)"),
    ("alert-red", "card", "graphic", "Lencana/penanda Merah di putih"),
    # Charts and graphics
    ("primary", "card", "graphic", "Batang minggu berjalan di kartu"),
    ("primary", "background", "graphic", "Batang minggu berjalan di latar"),
    ("chart-mid", "card", "graphic", "Batang minggu lalu di kartu"),
    ("chart-mid", "background", "graphic", "Batang minggu lalu di latar"),
    ("chart-mid", "primary", "info", "Minggu lalu vs minggu ini (dibedakan label 'Minggu ini')"),
    ("module-rain", "card", "graphic", "Batang hujan harian (P1)"),
    ("module-rain", "background", "graphic", "Ikon Hujan di latar"),
    ("foreground", "card", "graphic", "Garis batas putus-putus di grafik"),
    ("earth", "peat-track", "graphic", "Isi skala gambut di lintasan"),
    ("earth", "card", "graphic", "Garis chip zona gambut"),
    ("input", "card", "graphic", "Garis kolom isian, kotak centang"),
    ("border", "card", "info", "Garis kartu (dekoratif)"),
    ("sim", "card", "info", "Chip SIMULASI di putih (dibedakan oleh kata, bukan warna)"),
    ("peat-near", "card", "info", "Chip zona gambut di putih (dibedakan oleh kata, bukan warna)"),
    ("card", "background", "info", "Kartu putih di latar krem (dibantu border)"),
    # Forbidden pairs (documented, must not appear)
    ("accent-sprout", "background", "forbid", "Hijau pucuk di krem: DILARANG (K44)"),
    ("accent-sprout", "card", "forbid", "Hijau pucuk di putih: DILARANG (K44)"),
    ("accent-sprout", "alert-yellow", "forbid", "Hijau pucuk vs Kuning: tidak boleh berdampingan"),
    ("alert-yellow", "background", "forbid", "Lencana Kuning langsung di krem: DILARANG (BK-6)"),
    ("alert-yellow", "primary", "forbid", "Lencana status di kepala: DILARANG (D05 no. 3)"),
    ("alert-red", "primary", "forbid", "Lencana status di kepala: DILARANG (D05 no. 3)"),
    ("module-rain", "background", "forbid", "Teks warna modul di krem: DILARANG (D05 no. 1)"),
    ("chart-mid", "background", "forbid", "Teks warna modul di krem: DILARANG (D05 no. 1; batang tetap boleh)"),
    ("earth", "background", "forbid", "Teks warna modul di krem: DILARANG (D05 no. 1)"),
    # Stage fallback background (BK-6, only if cream looks yellow at rehearsal)
    ("foreground", "stage-background-fallback", "text", "Mode panggung, latar cadangan"),
    ("muted-foreground", "stage-background-fallback", "text", "Mode panggung, latar cadangan"),
    ("chart-mid", "stage-background-fallback", "graphic", "Mode panggung, latar cadangan"),
    # D06: desktop and Mode panggung screens
    ("chart-mid", "muted", "graphic", "Ikon Kumbang di ubin ikon (D06)"),
    ("module-rain", "muted", "graphic", "Ikon Hujan di ubin ikon (D06)"),
    ("earth", "muted", "graphic", "Ikon Gambut di ubin ikon (D06)"),
    ("foreground", "border", "graphic", "Isi bilah 'Kenapa muncul' di lintasan (D06)"),
    ("border", "muted", "info", "Lintasan bilah di blok 'Kenapa muncul' (D06)"),
    ("muted-foreground", "card", "graphic", "Garis lencana netral BARU dan label pratinjau (D06)"),
    ("primary", "card", "graphic", "Garis baris daftar yang dipilih (D06)"),
    ("primary-subtle", "card", "info", "Navigasi samping/tab aktif di putih (D06; dibedakan oleh bobot + ikon)"),
    ("accent-sprout", "primary", "graphic", "Pola sentinel di pita kepala Mode panggung (D06)"),
    ("primary-raised", "primary", "info", "Chip PERAGAAN di kepala (dibedakan oleh kata, D06)"),
]


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    channels = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def hue(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hls(r, g, b)[0] * 360


def fmt(x: float) -> str:
    return f"{x:.2f}".replace(".", ",")


def main() -> int:
    strict = "--strict" in sys.argv
    failures = 0
    print("| Depan | Latar | Rasio | Peran | Batas | Hasil | Dipakai untuk |")
    print("|---|---|---|---|---|---|---|")
    for fg, bg, role, use in PAIRS:
        ratio = contrast(TOKENS[fg], TOKENS[bg])
        limit = THRESHOLD[role]
        if role == "forbid":
            result = "dilarang"
        elif limit is None:
            result = "info"
        elif ratio >= limit:
            result = "lolos"
        else:
            result = "GAGAL"
            failures += 1
        limit_s = "-" if limit is None else fmt(limit)
        print(
            f"| `{fg}` {TOKENS[fg]} | `{bg}` {TOKENS[bg]} | {fmt(ratio)} | {role} | {limit_s} | {result} | {use} |"
        )

    sprout, yellow = TOKENS["accent-sprout"], TOKENS["alert-yellow"]
    gap = abs(hue(sprout) - hue(yellow))
    print()
    print(
        f"Jarak hue hijau pucuk {sprout} ({hue(sprout):.0f}°) - Kuning {yellow} "
        f"({hue(yellow):.0f}°): {gap:.0f}°; kontras {fmt(contrast(sprout, yellow))}:1."
    )
    print(f"Pasangan wajib yang gagal: {failures}")
    return 1 if (strict and failures) else 0


if __name__ == "__main__":
    sys.exit(main())
