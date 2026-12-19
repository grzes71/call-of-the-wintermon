# MEMORY_OPTIMIZATION_AUDIT — Call of the Wintermon

**Audyt optymalizacji pamięci gry na Atari 8-bit (MOS 6502C, 64 KB RAM, asembler MADS)**

| Pole | Wartość |
|---|---|
| Stan projektu | branch `feat/updates-to-scenes`, commit `54c9917` (v0.4.2+), 7 scen |
| Data audytu | 2026-11-10 |
| Tryb | **wyłącznie odczyt** — nie zmieniono żadnego pliku projektu; utworzono tylko ten raport |
| Artefakty analizy | `call_of_the_wintermon_pl.xex` (33 425 B), `call_of_the_wintermon_en.xex` (33 444 B), `gen/main.lst`, `gen/main.lab`, wynik `scripts/check_memory.py` |
| Poprzedni audyt | `AUDIT_REPORT.md` (stan `d97e4d2`) — większość rekomendacji MEM-001…006 wdrożona; ten raport opisuje **stan bieżący** |

Metodologia: rozmiary segmentów i bloki wolne — **zmierzone** (parser XEX w `check_memory.py` na obu binariach). Rozmiary modułów — **zmierzone** z tabeli symboli `gen/main.lab` (różnice adresów etykiet). Kompresja RLE — **zmierzona** (estymator PackBits na `gen/tiles_*.bin`). Szacunki oznaczono `~`.

---

## A. Executive Summary

Gra jest w **bardzo dobrej kondycji pamięciowej** — znacznie lepszej niż w stanie z poprzedniego audytu:

- Plik XEX skurczył się z 39 206 B do **33 425 B** (−15 %), mimo wzrostu z 2 do **7 scen**.
- Wdrożono overlaye: bitmapy tekstu tytułowego i bufor tekstów Game Over dzielą obszar VRAM gry (`$3000`+); PMG i VRAM są pominięte w XEX jako BSS (−5 216 B pliku).
- Wszystkie 4 tilesety są **realnie używane** (7 scen) — dawny problem 10,6 KB martwych bitmap (MEM-001) nie istnieje.
- Generator scen emituje niemal zero martwych tabel (z 405 etykiet danych nieużywane są 3, ~15 B).
- Zero page zagospodarowane w 103 B z 128 dostępnych ($80–$E6), bez kolizji.

**Najważniejsze fakty:**

- Z przestrzeni `$2000–$BFFF` (40 960 B) gra zajmuje **38 571 B** (z buforami BSS). Wolne: **2 389 B (5,8 %)**, z czego tylko **1 533 B** to jeden ciągły blok (`$BA03–$BFFF`); reszta to 13 drobnych luk (2–251 B).
- W czasie gry nie gra muzyka (tylko SFX), ale **wszystkie 4 utwory (3 460 B) są rezydentne** — w modelu jednokrotnego ładowania XEX nie da się tego tanio obejść (D/MUS-01).
- Nie ma już „grubych" oszczędności pokroju dawnego MEM-001. Realistyczny potencjał bez zmiany architektury: **~1,0–1,3 KB RAM** (i tyle samo w XEX) oraz dodatkowo **~1,0–1,4 KB samego pliku XEX**. Duże odzyski (6–14 KB) wymagają zmian architektonicznych.

**Największe możliwości (skrót):**

| # | Kierunek | Zysk RAM | Zysk XEX | Ryzyko |
|---|---|---:|---:|---|
| 1 | Overlay zasobów intro do obszaru VRAM (M-01) | ~560 B | 0 B | niskie–średnie |
| 2 | Dopasowanie tablic stanu do danych (QW-01) | ~208 B | ~208 B | niskie |
| 3 | Wspólna procedura kopiowania tabel SoA (QW-03) | ~120–180 B | tyle samo | niskie–średnie |
| 4 | Unifikacja silników PMG secrets/enemies (M-02) | ~250–400 B | tyle samo | średnie–wysokie |
| 5 | Eliminacja zer inicjalizacyjnych z XEX (M-03) | 0 B | ~1,0–1,4 KB | średnie |
| 6 | Ładowanie tilesetów/danych per scena (A-01) | ~6 KB | zależne | wysokie |
| 7 | RAM pod ROM OS (A-02) | do ~14 KB | 0 B | bardzo wysokie |

---
