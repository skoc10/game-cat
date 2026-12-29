"""Miyavoke'nin şarkısını besteler, çalar ve notalarının anlarını yazar: karaoke.ogg ve karaoke.json.

Ezgi oyunun ana ezgisidir (make_music.py: "ke-di-yi i-çe-ri al-ma-yın"). Önce iki kat yavaş söylenir ki kedi her heceyi
tek tek miyavlayabilsin; nakaratta asıl hızında oyuncak piyanoya geçer, kediye uzun heceler kalır.

- MIYAV kedinin söyleyeceği satır, PATI el çırpılacak (ölçü, vuruş) yerleridir. Çelesta aynı satırı usulca çalar,
  alkışlar yalnız PATI vuruşlarında duyulur; çizelge de bu ikisinden çıkar. Ses ile çizelge bu yüzden kayamaz.
- Vuruşların yeri kesindir: bu oyunda müziğin nefes alması ya da çalıcının gecikmesi oyuncuya haksızlık olurdu.
  Yalnız arka plandaki çalgılar birkaç milisaniye oynar.
- Son nota şarkının son vuruşudur; ardından gelen birkaç saniye onun çınlamasıdır.

karaoke.json: "vurus" dakikadaki vuruş, "bas" ilk vuruşun anı, "sure" dosyanın uzunluğu; "notalar" sırayla "an" (dosyanın
başından saniye), "tur" (miyav ya da pati), miyavlarda "nota" (midi numarası; 69 = la4 = miyav_nota sesinin perdesi).

Kullanım (ad verilmezse ikisi de yazılır):
    blender --background --factory-startup --python tools/blender/make_karaoke.py -- assets/music [sarki] [cizelge]
"""

import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_more_sounds import (  # noqa: E402
    RATE, apply, body, bump, curve, hertz, high, knock, loudness, low, painted, put, taps)
from make_music import (  # noqa: E402
    CHORDS, Score, bells, brush_tap, celesta, check_harmony, double_bass, echo_of, marimba, master, notes, pluck,
    program_loudness, shaker, shine, soft_kick, strings, triangle, woodblock)
from make_toy_sounds import toy_piano  # noqa: E402

CHORDS.update({"maj7": (0, 4, 7, 11), "dim7": (0, 3, 6, 9)})

TEMPO, SWING = 118.0, 0.57
COUNT = 4                                                  # baştaki sayım vuruşu
START = 0.02                                               # ses açılırken ilk vuruşun başı yutulmasın
BARS = 19
STRAIGHT = 17 * 4                                          # bu vuruştan sonra sekizlikler aksamaz: herkes birlikte vurur
RING = 3.3                                                 # son vuruşun çınlaması (saniye)


# --- NOTALAR ---------------------------------------------------------------------------------------------------------

HARMONY = ("F6 | Gm7 C7 |"
           "F6 | A7:1 Dm:3 | Gm7 | C7 | C7/E | Adim7:1 Am7:3 | Bb6 C7 | F6 C7 |"
           "Bbmaj7 | C7 | Am7 | Dm7 | Bbmaj7 | G7/B | C7sus:1 C7:3 | F6:.75 C7/E:.75 Dm7:.75 Bb6:.75 C7:1 | F6")
MIYAV = ("-:4 | Bb4:2 C5:2 |"
         "F4 A4 D5:2 | C#5 D5 A4:2 | Bb4:3 G4 | C5:2 -:2 | G4 Bb4 E5:2 | D#5 E5 C5:2 | D5:3 C5 | A4:2 -:2 |"
         "- D5 - A4 | Bb4:2 C5 - | - E5 - C5 | D5:2 A4 - | - D5 - F5 | F5:2 G5 - | F5 C5 D5 G4 | A4:.75 -:2.25 E5 | F5:4")
PATI = ((5, 2), (9, 3), (10, 2), (11, 3), (12, 2), (13, 3), (14, 2), (15, 3), (17, 0.75), (17, 1.5), (17, 2.25))

THEME = ("F4:.5 A4:.5 D5 C#5:.5 D5:.5 A4 | Bb4:1.5 G4:.5 C5 - | G4:.5 A4:.5 E5 D#5:.5 E5:.5 C5 | D5:1.5 C5:.5 A4 - |"
         "F4:.5 A4:.5 D5 C#5:.5 D5:.5 F5 | F5:1.5 D5:.5 G5 - | F5:.5 E5:.5 C5 D5:.5 Bb4:.5 G4")
REPLY = ("-:3 A5:.5' C6:.5' | -:3 A5:.5' F5:.5' | - D6:.5' C6:.5' Bb5' - | - - E5:.5' G5:.5' Bb5:.5' G5:.5' |"
         "-:3 G5:.5' Bb5:.5' | -:3 E5:.5' G5:.5' | - D6:.5' Bb5:.5' - E5:.5' G5:.5' |"
         "- - C5:.25 D5:.25 E5:.25 F5:.25 G5:.25 A5:.25 Bb5:.25 C6:.25")
BASS = ("F2:1.5 C3:.5 F2 A2 | G2:2 C3 E2 |"
        "F2:1.5 F2:.5 C3 G2 | A2 D3:1.5 A2:.5 F2 | G2:1.5 G2:.5 D3 Bb2 | C3:1.5 C3:.5 G2 C3 |"
        "E2:1.5 E2:.5 G2 C3 | A2:1.5 A2:.5 E3 C3 | Bb2:1.5 Bb2:.5 C3 E2 | F2:1.5 A2:.5 C3 C2 |"
        "Bb2:1.5 Bb2:.5 F2 Bb2 | C3:1.5 C3:.5 G2 C3 | A2:1.5 A2:.5 C3 E3 | D3:1.5 D3:.5 F2 A2 |"
        "Bb2:1.5 Bb2:.5 F2 Bb2 | B2:1.5 B2:.5 D3 G2 | C3 C3 G2 E2 | F2:.75 E2:.75 D2:.75 Bb1:.75 C2 | F2:3 -")
STABS = "A4:.75 Bb4:.75 C5:.75 D5:.75 E5 | F5:3 -"

# Ukulelenin parmak yerleri (sol do mi la telleri). Bbmaj7'de kök basa kalır: ukulele si bemol çalsa ezginin la'sına sürterdi.
STRINGS = (67, 60, 64, 69)
SHAPES = {"F6": "2010", "Gm7": "0211", "C7": "0001", "C7/E": "0001", "C7sus": "0011", "A7": "0100", "Dm": "2210", "Dm7": "2213",
          "Adim7": "2323", "Am7": "0000", "Bb6": "0211", "Bbmaj7": "2210", "G7/B": "0212"}
DOWN_UP = ((0, 1, 1.0), (1, 1, 0.72), (1.5, -1, 0.55), (2.5, -1, 0.62), (3, 1, 0.72), (3.5, -1, 0.52))    # (vuruş, yön, güç)


# --- Çalgılar --------------------------------------------------------------------------------------------------------

UKULELE = [(250, 9, 0.5), (395, 12, 1.0), (560, 14, 0.9), (780, 12, 0.6), (1050, 10, 0.6), (1450, 9, 0.5), (2100, 8, 0.5),
           (3000, 7, 0.4)]


def ukulele(rng, note, power, length):
    """Naylon tel, küçücük gövde."""
    return pluck(rng, note, power, 1.0, 0.24, 4.5, 2700, UKULELE, spot=0.23, snap=0.12)


def tin_piano(rng, note, power, length):
    """Oyundaki oyuncak piyanonun ta kendisi."""
    return toy_piano(rng, hertz(note), 1.4)


def soft_clap(rng, note, power, length):
    """Birkaç küçük elin yumuşak alkışı; üçü de vuruşun tam üstünde."""
    hits = [(0.001 + 0.0035 * k + rng.uniform(0, 0.0012), power) for k, power in enumerate((0.8, 1.0, 0.7))]
    palms = body([(720, 0.8, 0.008), (1080, 1.0, 0.007), (1620, 0.8, 0.0045), (2450, 0.4, 0.003)])
    air = painted(rng, 0.24, lambda t, f: curve(t, (0, 0), (0.004, 1), (0.03, 0.30), (0.16, 0)) * bump(f, 1500, 0.9), hop=64)
    out = apply(taps(rng, 0.24, hits, 0.0006, 0.7), palms)
    return out / np.abs(out).max() + 0.35 * air / np.abs(air).max()


def paw_drum(rng, note, power, length):
    """Davula konan pati: tok ve kısa."""
    skin = [(172, 1.0, 0.055), (281, 0.7, 0.038), (436, 0.4, 0.022), (690, 0.2, 0.010)]
    return knock(rng, 0.30, skin, contact=0.003, amount=0.0)


# ad -> (işlev, düzey dB, sağ-sol, yankı payı, zamanlama oynaması sn, nota bitince susar mı (sn), ses önbelleği)
BAND = {
    "guide": (celesta, -6, 0.10, 0.34, 0.0, 0.16, True),   # kedinin satırı: hafif, ama hep orada
    "piano": (tin_piano, -4.5, -0.25, 0.26, 0.0, 0.12, True),
    "celesta": (celesta, -4, 0.35, 0.36, 0.003, 0.20, True), "bells": (bells, -1, 0.40, 0.36, 0.003, None, True),
    "ukulele": (ukulele, -4, 0.24, 0.20, 0.002, 0.05, True), "bass": (double_bass, -4.5, 0.0, 0.10, 0.002, 0.06, True),
    "marimba": (marimba, -7, -0.10, 0.20, 0.002, 0.14, True),
    "strings": (strings, -12, 0.0, 0.45, 0.010, None, False), "count": (woodblock, -1, 0.0, 0.26, 0.0, None, True),
    "clap": (soft_clap, -5, -0.08, 0.30, 0.0, None, False), "paw_drum": (paw_drum, -7, 0.0, 0.16, 0.0, None, False),
    "kick": (soft_kick, -9, 0.0, 0.08, 0.0, None, True), "brush_tap": (brush_tap, -11.5, 0.10, 0.18, 0.002, None, True),
    "shaker": (shaker, -15.5, 0.45, 0.14, 0.003, None, True), "woodblock": (woodblock, -9, -0.40, 0.26, 0.002, None, True),
    "triangle": (triangle, -11, 0.50, 0.34, 0.002, None, True),
}


# --- Düzenleme -------------------------------------------------------------------------------------------------------

def compose():
    s = Score(TEMPO, BARS, swing=SWING)
    s.harmonize(HARMONY, 0)
    s.line("guide", MIYAV, 0, 0.85, lead=True)
    s.line("bass", BASS, 0, 0.82)
    s.line("marimba", BASS, 0, 0.60, up=12)                  # bas küçük hoparlörde de seçilsin

    # Giriş: oyuncak piyano ezginin ilk cümlesini tek başına söyler.
    s.line("piano", "F4:.5 A4:.5 D5 C#5:.5 D5:.5 A4 | Bb4:1.5 G4:.5 C5 -", 0, 0.80, up=12)
    s.line("celesta", "-:3 F5:.25 G5:.25 A5:.25 C6:.25", 1, 0.50)
    s.line("piano", REPLY, 2, 0.62)
    s.line("bells", "- - - - | - - - - | - - - - | - - C6 -", 2, 0.35)
    # Nakarat: ezgi asıl hızında, bir oktav yukarıda.
    s.line("piano", THEME, 10, 0.92, up=12)
    s.line("celesta", THEME, 10, 0.42, up=12)
    s.line("bells", "- - - F6? | - - - G5? | - - - G5? | - - - F5? | - - - A5? | - - - D6? | - - - -", 10, 0.45)
    s.pad("strings", 10, 17, 0.55, 55)
    s.line("piano", STABS, 17, 0.85, up=12)
    s.line("bells", STABS, 17, 0.45, up=12)
    s.line("celesta", "-:.75 F5:.25 A5:.25 C6:.25 F6:.5 -:2", 18, 0.42)

    strums(s)
    drums(s)
    return s


def strums(s):
    """Ukulele: aşağı, aşağı-yukarı, yukarı-aşağı-yukarı. Teller sırayla çalınır, yukarı vuruşta yalnız üç tel."""
    names, at = {}, 0.0
    for bar in HARMONY.split("|"):
        for token in bar.split():
            name, _, span = token.partition(":")
            names[at] = name
            at += float(span) if span else 4 / len(bar.split())

    def strum(beat, way, power, span):
        shape = SHAPES[names[max(start for start in names if start <= beat + 1e-6)]]
        strings = [string + int(fret) for string, fret in zip(STRINGS, shape)][::way][:4 if way > 0 else 3]
        for order, note in enumerate(strings):               # vuruş ikinci tele denk gelir
            shift = (order - 1) * (0.008 if way > 0 else 0.006) * TEMPO / 60
            s.events.append(("ukulele", beat + shift, span, note, power * (0.9 + 0.05 * order)))

    for bar in range(17):
        loud = 0.60 if bar < 2 else 0.66 if bar < 10 else 0.78
        for k, (beat, way, power) in enumerate(DOWN_UP):
            after = DOWN_UP[k + 1][0] if k + 1 < len(DOWN_UP) else 4
            strum(bar * 4 + beat, way, loud * power, after - beat)
    for beat, _, _, _, _ in notes(STABS, 4):
        strum(17 * 4 + beat, 1, 0.80, 0.7 if beat < 4 else 3.0)


def drums(s):
    """Yumuşak davul. El çırpma yalnız oyuncunun pati atacağı yerlerde vardır: duyduğu neyse oynadığı da odur."""
    for beat in range(COUNT):
        s.events.append(("count", beat - COUNT, 0.3, 84 if beat == COUNT - 1 else 79, 1.0))
        s.events.append(("shaker", beat - COUNT, 0.2, 60, 0.7))
    for bar in range(17):
        chorus = bar >= 10
        loud = 1.0 if chorus else 0.8
        s.events += [("shaker", bar * 4 + k * 0.5, 0.2, 60, (0.85 if k % 2 else 0.5) * loud) for k in range(8)]
        if bar == 0:
            continue
        s.events += [("kick", bar * 4 + beat, 0.5, 36, power) for beat, power in ((0, 0.9), (2, 0.7))]
        if bar >= 6:
            s.events += [("brush_tap", bar * 4 + beat, 0.4, 60, 0.95 if chorus else 0.7) for beat in (1, 3)]
        if chorus:
            s.events += [("kick", bar * 4 + 2.5, 0.5, 36, 0.55), ("woodblock", bar * 4 + 1.5, 0.2, 79, 0.45),
                         ("woodblock", bar * 4 + 3.5, 0.2, 74, 0.40)]
    s.events += [("brush_tap", 9 * 4 + 2 + 0.5 * k, 0.3, 60, 0.45 + 0.15 * k) for k in range(4)]                  # nakarata geçiş
    for beat, _, _, _, _ in notes(STABS, 4):
        s.events += [("kick", 17 * 4 + beat, 0.5, 36, 1.0), ("brush_tap", 17 * 4 + beat, 0.4, 60, 0.9)]
    s.events += [("triangle", bar * 4, 1, 60, power) for bar, power in ((2, 0.6), (10, 1.0), (18, 1.1))]
    for bar, beat in PATI:
        s.events += [("clap", bar * 4 + beat, 0.3, 60, 1.0), ("paw_drum", bar * 4 + beat, 0.3, 60, 0.9)]


def when(beat):
    """Şarkının vuruşu -> dosyanın saniyesi. Sayım vuruşları eksidir."""
    whole, part = np.divmod(beat, 1.0)
    if beat < STRAIGHT:
        part = part / 0.5 * SWING if part <= 0.5 else SWING + (part - 0.5) / 0.5 * (1 - SWING)
    return START + (whole + part + COUNT) * 60 / TEMPO


def chart():
    """Oyuncunun notaları: hangi anda miyavlanacak, hangi anda pati atılacak."""
    out = [{"an": when(at), "tur": "miyav", "nota": pitches[0]} for at, _, pitches, _, _ in notes(MIYAV, 4)]
    out += [{"an": when(bar * 4 + beat), "tur": "pati"} for bar, beat in PATI]
    return [one | {"an": round(float(one["an"]), 3)} for one in sorted(out, key=lambda one: one["an"])]


def harmony_problems(s):
    """make_music.py'nin armoni denetimi. Büyük yedili akorda basın üstündeki yedili kusur değil, akorun tadıdır."""
    sweet = [(at, at + span) for at, span, root, tones, _ in s.chords if (root + 11) % 12 in tones]
    return [problem for problem in check_harmony(s)
            if not ("yarım ses" in problem and any(a <= float(problem.split(".")[0]) < b for a, b in sweet))]


# --- Çalma ve kayıt --------------------------------------------------------------------------------------------------

def perform(s, room=0.95, wet=0.75):
    """Notaları çalar ve yankıyla karıştırır (make_music.py'deki gibi, ama vuruşlar yerinden oynamadan)."""
    rng = np.random.default_rng(zlib.crc32(b"karaoke"))
    total = int((when((BARS - 1) * 4) + RING) * RATE) // 64 * 64    # Vorbis yazıcısı 64'ten kısa kalan son parçayı bozuyor
    dry, send, cache = np.zeros((total, 2)), np.zeros((total, 2)), {}
    for player, beat, span, note, power in sorted(s.events, key=lambda e: (e[0], e[1])):
        build, level, side, share, loose, damp, keep = BAND[player]
        power = power * np.exp(rng.normal(0, 0.05))
        at = when(beat) + np.clip(rng.normal(0, loose), -2 * loose, 2 * loose)
        length = max(0.06, when(beat + span) - when(beat))
        key = (player, note, round(power, 1), int(rng.integers(3)))
        if key not in cache or not keep:
            x = build(rng, note, float(np.clip(power, 0.2, 1.3)), length)
            cache[key] = x * 10 ** ((-18 - loudness(x)) / 20)       # bütün notalar eşit yükseklikte; farkı güç belirler
        x = cache[key]
        if damp is not None:                                 # tel ya da tuş bırakılınca nota söner
            stop = int(length * RATE)
            if stop < len(x):
                x = x[:stop + int(5 * damp * RATE)].copy()
                x[stop:] *= np.exp(-np.arange(len(x) - stop) / (damp * RATE)) * np.linspace(1, 0, len(x) - stop) ** 0.5
        angle = (side + 1) * np.pi / 4
        for ear, gain in enumerate((np.cos(angle), np.sin(angle))):
            part = x * power ** 1.35 * 10 ** (level / 20) * gain * np.sqrt(2)
            put(dry[:, ear], part, at)
            put(send[:, ear], share * part, at)
    size = 1 << int(np.ceil(np.log2(total + 4 * RATE)))
    echo, both = echo_of(room), send.mean(axis=1)
    for ear in range(2):
        source = np.fft.rfft(0.6 * both + 0.4 * send[:, ear], size) * np.fft.rfft(echo[:, ear], size)
        dry[:, ear] = apply(dry[:, ear] + wet * np.fft.irfft(source, size)[:total], high(38), shine, low(9000, 0.6), low(14400))
    out = master(dry)
    fade = np.clip((total - np.arange(total)) / (0.9 * RATE), 0, 1)
    return out * (np.sin(fade * np.pi / 2) ** 2)[:, None]


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = Path(arguments[0]), arguments[1:] or ["sarki", "cizelge"]
    unknown = [name for name in wanted if name not in ("sarki", "cizelge")]
    if unknown:
        raise SystemExit(f"Böyle bir çıktı yok: {', '.join(unknown)}")
    folder.mkdir(parents=True, exist_ok=True)
    s, game = compose(), chart()
    for problem in harmony_problems(s):
        print(f"  ARMONİ karaoke: {problem}")
    length = int((when((BARS - 1) * 4) + RING) * RATE) // 64 * 64 / RATE
    if "cizelge" in wanted:
        rows = ",\n    ".join(json.dumps(one) for one in game)
        head = f'"vurus": {TEMPO}, "bas": {round(when(-COUNT), 3)}, "sure": {round(length, 3)}'
        (folder / "karaoke.json").write_text(f'{{\n  {head},\n  "notalar": [\n    {rows}\n  ]\n}}\n', encoding="utf-8")
        gaps = np.diff([one["an"] for one in game])
        count = sum(one["tur"] == "miyav" for one in game)
        print(f"çizelge: {count} miyav + {len(game) - count} pati, ilk {game[0]['an']} sn, son {game[-1]['an']} sn,",
              f"en sık {gaps.min():.3f} sn")
    if "sarki" in wanted:
        import aud
        x = perform(s)
        path = folder / "karaoke.ogg"
        aud.Sound.buffer(x.astype(np.float32), RATE).write(
            str(path), RATE, 2, aud.FORMAT_FLOAT32, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 176000, 4096)
        print(f"karaoke    {len(x) / RATE:6.2f} sn  tepe {20 * np.log10(np.abs(x).max()):5.1f} dBFS ",
              f"{program_loudness(x):6.1f} LUFS  {path.stat().st_size / 1e6:.2f} MB  {len(s.events)} nota")


if __name__ == "__main__":
    main()
