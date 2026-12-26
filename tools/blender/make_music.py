"""Oyunun müziğini besteler, çalar ve kaydeder. Ezgiler bu oyun için yazıldı, çalgıların hepsi burada hesaplanır.

Parçaların hepsi tek bir ezgiden doğar: "ke-di-yi i-çe-ri al-ma-yın" sözünün ritmi (kısa kısa uzun, kısa kısa uzun,
uzun kısa uzun). Ezgi evde sakin, kovalamacada minör ve telaşlı, gece ninni, finalde şenlikli çalınır.

- Notalar NOTALAR bölümünde yazıyla durur; ölçüler eksik ya da fazlaysa betik hata verir.
- Telli çalgılar: Karplus-Strong döngüsünün kapalı çözümü (her üst ses kendi hızında söner) + ahşap gövde + parmak sesi.
- Çalıcılar insandır: her nota birkaç milisaniye erken ya da geç, biraz hafif ya da kuvvetli gelir.
- Döngüler: dosya [baş] + [döngünün kalanı] + [yankısıyla birlikte yeniden baş] diye dizilir. Çalar dosyanın sonuna
  gelince dongu.json'daki "bas" anına atlar; iki uç aynı dalganın ardışık örnekleri olduğu için ek yeri duyulmaz.

Kullanım (Blender, numpy ve Vorbis yazıcısı içinde hazır geldiği için kullanılır; ad verilmezse hepsi üretilir):
    blender --background --factory-startup --python tools/blender/make_music.py -- assets/music [ad ...]
"""

import itertools
import json
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_more_sounds import (  # noqa: E402
    RATE, apply, band, body, bubble, bump, curve, hertz, high, hiss, knock, loudness, low, painted, put, scattered, seconds, taps)

OVERLAP = 4.0                                              # döngünün başı bu kadar saniye yeniden yazılır
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
CHORDS = {"": (0, 4, 7), "6": (0, 4, 7, 9), "7": (0, 4, 7, 10), "m": (0, 3, 7), "m6": (0, 3, 7, 9), "m7": (0, 3, 7, 10),
          "m7b5": (0, 3, 6, 10), "7sus": (0, 5, 7, 10), "7b9": (0, 4, 7, 10, 1)}


# --- Nota yazısı -----------------------------------------------------------------------------------------------------

def pitch(name):
    """"C#5" -> 73"""
    step = NAMES[name[0]] + name.count("#") - name[1:].count("b")
    return step + 12 * (int(name[-1]) + 1)


def notes(line, meter):
    """"F4:.5 A4 - | C5'+E5:2" -> [(vuruş, süre, [notalar], kısa mı, güç)]. "-" sus, "'" kesik, "!" vurgulu, "?" hafif."""
    out, at = [], 0.0
    for number, bar in enumerate(line.split("|"), start=1):
        begin = at
        for token in bar.split():
            name, _, span = token.partition(":")
            power = 1.25 if "!" in token else 0.7 if "?" in token else 1.0
            name, span = name.strip("!?"), float(span.strip("!?'") or 1)
            if name.strip("'") != "-":
                out.append((at, span, [pitch(n.strip("'!?")) for n in name.split("+")], "'" in token, power))
            at += span
        if abs(at - begin - meter) > 1e-6:
            raise ValueError(f"{number}. ölçü {at - begin} vuruş, {meter} olmalı: {bar}")
    return out


def harmony(line, meter):
    """"F6 | Gm7:2 C7:2" -> [(vuruş, süre, kök, akor sesleri, bas)]"""
    out, at = [], 0.0
    for bar in line.split("|"):
        begin = at
        tokens = bar.split()
        for token in tokens:
            name, _, span = token.partition(":")
            span = float(span) if span else meter / len(tokens)
            name, _, bass = name.partition("/")
            size = 2 if name[1:2] in ("#", "b") else 1
            root = (NAMES[name[0]] + name[:size].count("#") - name[1:size].count("b")) % 12
            tones = [(root + step) % 12 for step in CHORDS[name[size:]]]
            low_tone = (NAMES[bass[0]] + bass.count("#") - bass[1:].count("b")) % 12 if bass else root
            out.append((at, span, root, tones, low_tone))
            at += span
        if abs(at - begin - meter) > 1e-6:
            raise ValueError(f"akor ölçüsü {at - begin} vuruş: {bar}")
    return out


class Score:
    """Bir parçanın bütün notaları: (çalgı, vuruş, süre, nota, güç). Süreler vuruş cinsindendir."""

    def __init__(self, tempo, bars, meter=4, swing=0.5):
        self.tempo, self.bars, self.meter, self.swing = tempo, bars, meter, swing
        self.events, self.chords, self.lead = [], [], []

    def line(self, player, text, bar, power=1.0, up=0, short=0.45, lead=False):
        for at, span, pitches, clipped, accent in notes(text, self.meter):
            for note in pitches:
                self.events.append((player, bar * self.meter + at, span * (short if clipped else 1.0), note + up, power * accent))
                if lead:
                    self.lead.append((bar * self.meter + at, span, note + up))

    def harmonize(self, text, bar):
        self.chords += [(bar * self.meter + at, *rest) for at, *rest in harmony(text, self.meter)]

    def at(self, beat):
        return next(chord for chord in reversed(self.chords) if chord[0] <= beat + 1e-6)

    def bass(self, player, first, last, pattern, power=1.0, floor=33, short=1.0):
        """pattern: [(vuruş, ne)]; ne: "1" bas sesi (yazılmamışsa kök), "3" üçlü, "5" beşli."""
        for bar in range(first, last):
            for beat, what in pattern:
                at = bar * self.meter + beat
                _, _, root, tones, low_tone = self.at(at)
                tone = {"1": low_tone, "3": tones[1], "5": tones[2]}[what]
                note = floor + (tone - floor) % 12
                span = min([b for b, _ in pattern if b > beat] + [self.meter]) - beat
                self.events.append((player, at, span * short, note, power * (1.0 if beat == 0 else 0.82)))

    def strum(self, player, first, last, beats, power=1.0, span=0.5, floor=53, size=3, spread=0.0):
        """Akorları, sesler en az yer değiştirecek ve ezgiyle çakışmayacak biçimde dizip verilen vuruşlarda çalar."""
        previous = None
        for bar in range(first, last):
            for beat in beats:
                at = bar * self.meter + beat
                _, _, root, tones, _ = self.at(at)
                melody = [note for start, length, note in self.lead if start < at + span and start + length > at]
                previous = voicing(tones, root, floor, size, previous, melody)
                for order, note in enumerate(previous):
                    self.events.append((player, at + spread * order, span, note, power * (0.94 if order else 1.0)))

    def pad(self, player, first, last, power=1.0, floor=55, size=3):
        """Uzun akorlar: her akor değiştiğinde yenilenir."""
        previous = None
        for at, span, root, tones, _ in self.chords:
            if first * self.meter <= at < last * self.meter:
                melody = [note for start, length, note in self.lead if start < at + span and start + length > at and length >= 1]
                previous = voicing(tones, root, floor, size, previous, melody)
                self.events += [(player, at, span * 0.98, note, power) for note in previous]

    def broken(self, player, first, last, order, step, power=1.0, floor=48, size=4, ring=2.0):
        """Kırık akor (arp). order: akorun kaçıncı sesi; None sus."""
        previous = None
        for bar in range(first, last):
            for i, index in enumerate(order):
                at = bar * self.meter + i * step
                _, _, root, tones, low_tone = self.at(at)
                if i == 0 or self.at(at) != self.at(at - step):
                    previous = voicing(tones, root, floor, size, previous, [])
                if index is not None:
                    end = min([chord[0] for chord in self.chords if chord[0] > at + 1e-6 and chord[2:] != self.at(at)[2:]]
                              + [self.bars * self.meter])
                    self.events.append((player, at, min(ring, end - at), previous[index % size] + 12 * (index // size),
                                        power * (1.0 if i == 0 else 0.8)))


def voicing(tones, root, floor, size, previous, melody):
    """Akorun en uygun dizilişi: üçlü ve yedili bulunsun, sesler az kaysın, ezgiye yarım ses yanaşmasın."""
    best, cost = None, 1e9
    pool = [note for note in range(floor, floor + 19) if note % 12 in tones]
    guides = {tones[1]} | ({tones[3]} if len(tones) > 3 else set())
    for pick in itertools.combinations(pool, size):
        classes = {note % 12 for note in pick}
        price = 6.0 * len(guides - classes) + 5.0 * (size - len(classes)) + 0.8 * (root in classes)
        price += sum(4.0 for a, b in zip(pick, pick[1:]) if b - a < 3) + 0.25 * max(0, pick[-1] - pick[0] - 12)
        price += sum(9.0 for note in pick for other in melody if (other - note) % 12 in (1, 11))
        price += sum(3.0 for note in pick for other in melody if 0 <= other - note < 3)
        price += 0.45 * sum(abs(a - b) for a, b in zip(pick, previous)) if previous else 0.2 * abs(pick[0] - floor - 3)
        if price < cost:
            best, cost = pick, price
    return list(best)


# --- Çalgılar --------------------------------------------------------------------------------------------------------

VIOLIN = [(275, 12, 1.0), (460, 22, 0.9), (535, 24, 0.9), (700, 18, 0.5), (880, 18, 0.5), (1100, 16, 0.5), (1420, 14, 0.45),
          (1760, 12, 0.5),
          (2250, 8, 0.6), (2750, 7, 0.6), (3400, 7, 0.4)]
CELLO = [(98, 10, 0.8), (176, 18, 1.0), (205, 20, 0.9), (300, 16, 0.6), (420, 14, 0.6), (580, 14, 0.5), (760, 12, 0.5),
         (1000, 10, 0.5),
         (1400, 8, 0.6), (1900, 7, 0.5), (2600, 7, 0.3)]
BASS = [(62, 8, 0.9), (102, 12, 1.0), (160, 14, 0.9), (225, 14, 0.7), (330, 12, 0.6), (470, 10, 0.5), (680, 10, 0.4), (950, 8, 0.4),
        (1400, 7, 0.3)]
BOX = [(240, 1.0, 0.030), (415, 0.8, 0.022), (690, 0.6, 0.014), (1150, 0.35, 0.008)]


def wood(modes, direct=0.55):
    """Çalgının gövdesi: (frekans, keskinlik, güç) tepeleri."""
    def gain(f):
        out = np.full(len(f), complex(direct))
        for k, (center, q, power) in enumerate(modes):
            out += (1 if k % 2 else -1) * 0.8 * power * band(center, q)(f)
        return out
    return gain


def ending(x, share=0.3):
    length = len(x) / RATE
    return x * np.clip((length - seconds(length)) / (share * length), 0, 1)


def pluck(rng, note, power, length, ring, damp, soft, modes, spot=0.19, players=1, snap=0.10):
    """Parmakla çekilen tel. ring temel sesin, damp tizlerin sönüşü; soft parmak ucunun yumuşaklığı; spot çekilen nokta."""
    out, t, freq = np.zeros(int(round(length * RATE))), seconds(length), hertz(note)
    soft = soft * (0.62 + 0.45 * power)
    for player in range(players):
        tone = freq * 2 ** (rng.normal(0, 0.03 if players > 1 else 0.012) / 12)
        n = np.arange(1, int(min(9000, 40 * freq) / tone) + 1)
        f = n * tone * np.sqrt(1 + 3e-5 * n * n)
        place = np.sin(np.pi * n * spot * rng.uniform(0.88, 1.12))
        strength = place / n / (1 + (f / soft) ** 2) * np.exp(rng.normal(0, 0.12, len(n)))
        speed = (freq / 440) ** 0.5 / ring + damp * (f / 1000) ** 1.6
        string = np.zeros(len(t))
        for each, amount, d in zip(f, strength, speed):
            string += amount * np.sin(2 * np.pi * each * t) * (0.78 * np.exp(-d * t) + 0.22 * np.exp(-0.42 * d * t))
        put(out, string / players, abs(rng.normal(0, 0.006)) if players > 1 else 0)
    finger = hiss(rng, 0.03, low(soft * 1.2), high(180)) * np.exp(-seconds(0.03) / 0.004)
    put(out, snap * np.abs(out).max() * finger, 0)
    return ending(apply(out, wood(modes)) * (1 - np.exp(-t / 0.0006)))


def bar(rng, note, power, length, partials, ring, contact, box, thump):
    """Çubuklu çalgı (çelesta, müzik kutusu, ksilofon). partials: (oran, güç, sönme payı); thump tokmağın kutudaki sesi."""
    freq = hertz(note) * 2 ** (np.sin(note * 12.9898) * 0.03 / 12)      # her çubuğun kendi küçücük akort farkı
    contact = contact * (1.35 - 0.4 * power)
    hit = taps(rng, length, [(0.0003, 1.0)], contact, 0.25)
    out = apply(hit, body([(freq * ratio, strength, ring * share) for ratio, strength, share in partials if freq * ratio < 12000]))
    knocked = apply(hit, body(box), low(3000))
    return ending(out + thump * np.abs(out).max() * knocked / np.abs(knocked).max())


def wind(rng, note, length, strengths, attack, scoop, breath, formant=None, bright=1.0, release=0.05, sway=5.0):
    """Üflemeli: güçlendikçe parlaklaşır, nota başında perde alttan gelir, uzun notada hafifçe titrer ve şişer."""
    total = length + release + 0.02
    t, freq = seconds(total), hertz(note)
    level = curve(t, (0, 0), (attack, 0.88), (max(attack * 1.5, length * 0.45), 1.0), (max(attack * 1.6, length - 0.01), 0.74),
                  (length + release, 0))
    cents = (-scoop * np.exp(-t / (attack * 0.7)) + 2.5 * hiss(rng, total, low(4))
             + sway * np.clip((t - 0.28) / 0.35, 0, 1) * np.sin(2 * np.pi * 4.9 * t + rng.uniform(0, 6)))
    turn, out = 2 * np.pi * np.cumsum(freq * 2 ** (cents / 1200)) / RATE, np.zeros(len(t))
    for n, strength in enumerate(strengths, start=1):
        if n * freq < 9000:
            shape = 1.0 if formant is None else formant(np.array([n * freq]))[0]
            out += strength * shape * level ** (1 + 0.28 * (n - 1) / bright) * np.sin(n * turn + 0.7 * n * n)
    air = hiss(rng, total, low(4200), high(600)) * level * (1 + 1.5 * np.exp(-t / 0.02))
    return out / np.abs(out).max() + breath * air


def violins(rng, note, power, length):
    return pluck(rng, note, power, 1.1, 0.145, 4.0, 2700, VIOLIN, players=3)


def violas(rng, note, power, length):
    return pluck(rng, note, power, 1.0, 0.125, 5.5, 1900, CELLO if note < 60 else VIOLIN, players=2)


def cello(rng, note, power, length):
    return pluck(rng, note, power, 1.5, 0.24, 7.0, 1500, CELLO)


def double_bass(rng, note, power, length):
    return pluck(rng, note, power, 1.9, 0.30, 9.0, 950, BASS, snap=0.07)


def harp(rng, note, power, length):
    return pluck(rng, note, power, 2.8, 0.60, 2.2, 2900, CELLO if note < 62 else VIOLIN, spot=0.38, snap=0.03)


def celesta(rng, note, power, length):
    return bar(rng, note, power, 2.2, [(1, 1, 1), (1.0012, 0.10, 1.2), (2.0, 0.07, 0.5), (2.756, 0.13, 0.18), (4.1, 0.05, 0.2),
                                       (5.404, 0.06, 0.07)],
               0.50 * (523 / hertz(note)) ** 0.55, 0.0005, BOX, 0.10)


def music_box(rng, note, power, length):
    return bar(rng, note, power, 2.8, [(1, 1, 1), (1.0010, 0.12, 1.3), (2.0, 0.10, 0.6), (3.0, 0.05, 0.4), (5.9, 0.14, 0.06),
                                       (6.27, 0.20, 0.08)],
               0.66 * (1046 / hertz(note)) ** 0.6, 0.0002, BOX, 0.13)


def bells(rng, note, power, length):
    return bar(rng, note, power, 2.2, [(1, 1, 1), (2.756, 0.20, 0.35), (5.404, 0.08, 0.12)], 0.62 * (1046 / hertz(note)) ** 0.6,
               0.0004, BOX, 0.05)


def xylophone(rng, note, power, length):
    return bar(rng, note, power, 0.7, [(1, 1, 1), (3.0, 0.30, 0.35), (6.1, 0.12, 0.13), (9.6, 0.05, 0.07)],
               0.085 * (698 / hertz(note)) ** 0.7, 0.0004,
               [(380, 0.8, 0.012), (820, 1.0, 0.008), (1500, 0.8, 0.005), (2600, 0.5, 0.003)], 0.22)


def marimba(rng, note, power, length):
    return bar(rng, note, power, 1.2, [(1, 1, 1), (3.98, 0.20, 0.16), (9.6, 0.06, 0.05)], 0.20 * (262 / hertz(note)) ** 0.6, 0.0008,
               [(180, 1.0, 0.020), (330, 0.8, 0.014), (640, 0.5, 0.008)], 0.16)


def clarinet(rng, note, power, length):
    """Silindir boru: tek sayılı üst sesler baskın, tizleştikçe çiftler de duyulur."""
    freq = hertz(note)
    even = np.clip((freq - 330) / 500, 0.06, 0.55) * 0.7
    shape = [1.0 if n == 1 else (0.62 if n % 2 else even) * n ** -0.75 * np.exp(-(n * freq / (2300 + 1100 * power)) ** 2)
             for n in range(1, 24)]
    return wind(rng, note, length, shape, 0.045, 14, 0.008)


def bassoon(rng, note, power, length):
    return wind(rng, note, length, [n ** -0.35 for n in range(1, 60)], 0.016, 25, 0.010, bright=3.0, release=0.035,
                formant=lambda f: 0.10 + bump(f, 470, 0.42) + 0.42 * bump(f, 1180, 0.32) + 0.14 * bump(f, 2100, 0.35))


SAW = np.sum([np.sin(2 * np.pi * k * np.arange(4097) / 4096) / k for k in range(1, 40)], axis=0)


def strings(rng, note, power, length):
    """Yaylı grubu: önde bir baş çalıcı, arkasında her biri biraz farklı perdede ve kendi titreşimiyle çalan altı kişi."""
    total = length + 0.45
    t, out = seconds(total), np.zeros(int(round(total * RATE)))
    rise = min(0.30, 0.45 * length)
    for share in (2.2, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5):
        cents = (rng.normal(0, 6) + 3 * hiss(rng, total, low(3))
                 + 8 * np.clip((t - 0.2) / 0.5, 0, 1) * np.sin(2 * np.pi * rng.uniform(4.7, 5.8) * t + rng.uniform(0, 6)))
        turn = (np.cumsum(hertz(note) * 2 ** (cents / 1200)) / RATE + rng.uniform()) % 1
        bow = 1 + 0.10 * hiss(rng, total, low(12))
        swell = curve(t, (0, 0), (rise * rng.uniform(0.7, 1.1), 1), (length, 0.9), (total, 0))
        out += share * np.interp(turn * 4096, np.arange(4097), SAW) * bow * swell
    return apply(out, wood(VIOLIN if note > 62 else CELLO, 0.8), low(1100 + 700 * power, 0.6), high(120))


def brush_tap(rng, note, power, length):
    """Trampete fırçayla hafif bir vuruş."""
    out = painted(rng, 0.30, lambda t, f: curve(t, (0, 0), (0.006, 1), (0.04, 0.38), (0.13, 0.08), (0.28, 0))
                  * bump(f, 1900 + 700 * power, 1.3), hop=128)
    drum = knock(rng, 0.30, [(186, 1, 0.045), (312, 0.7, 0.03), (447, 0.5, 0.02)], contact=0.003)
    return out / np.abs(out).max() + 0.5 * drum / np.abs(drum).max()


def brush_sweep(rng, note, power, length):
    return painted(rng, length, lambda t, f: curve(t, (0, 0), (length * 0.35, 1), (length * 0.7, 0.7), (length, 0))
                   * bump(f, 1700 + 700 * np.sin(np.pi * t / length), 1.0))


def soft_kick(rng, note, power, length):
    t = seconds(0.35)
    turn = 2 * np.pi * np.cumsum(63 + 34 * np.exp(-t / 0.018)) / RATE
    drum = (np.sin(turn) * np.exp(-t / 0.070) + 0.22 * np.sin(1.59 * turn) * np.exp(-t / 0.035)) * (1 - np.exp(-t / 0.002))
    return ending(drum + 0.10 * hiss(rng, 0.35, low(1600), high(300)) * np.exp(-t / 0.006))


def woodblock(rng, note, power, length):
    freq = hertz(note)
    return knock(rng, 0.25, [(freq, 1, 0.022), (freq * 1.52, 0.5, 0.014), (freq * 2.6, 0.25, 0.007)], contact=0.0005, amount=0.01,
                 snap=0.15)


def shaker(rng, note, power, length):
    return painted(rng, 0.14, lambda t, f: curve(t, (0, 0), (0.022, 1), (0.05, 0.4), (0.12, 0)) * bump(f, 4300, 0.7), hop=128)


def clap(rng, note, power, length):
    """Üç dört kişinin alkışı: birkaç milisaniye arayla."""
    hits = [(abs(at), rng.uniform(0.6, 1)) for at in rng.normal(0.010, 0.006, 6)]
    out = apply(taps(rng, 0.28, hits, 0.0005, 0.8),
                body([(780, 0.8, 0.007), (1150, 1.0, 0.006), (1720, 0.8, 0.004), (2600, 0.4, 0.003)]))
    return out + 0.10 * np.abs(out).max() * hiss(rng, 0.28, low(2600), high(700)) * np.exp(-seconds(0.28) / 0.035)


def triangle(rng, note, power, length):
    modes = [(1870, 0.5, 0.35), (3120, 0.8, 0.45), (4460, 0.5, 0.35), (5900, 0.25, 0.22)]
    return ending(knock(rng, 1.3, modes, contact=0.0002, amount=0.0))


# ad -> (işlev, düzey dB, sağ-sol, yankı payı, zamanlama oynaması sn, nota bitince susar mı (sn), ses önbelleği)
PLAYERS = {
    "violins": (violins, 0, -0.35, 0.30, 0.007, 0.07, True), "violas": (violas, -6, 0.30, 0.28, 0.008, 0.07, True),
    "cello": (cello, -2, 0.15, 0.25, 0.007, 0.08, True), "bass": (double_bass, -1, 0.0, 0.10, 0.006, 0.06, True),
    "harp": (harp, -5, -0.25, 0.32, 0.008, 0.18, True), "celesta": (celesta, -3, 0.28, 0.34, 0.006, 0.16, True),
    "music_box": (music_box, -3, 0.10, 0.36, 0.009, None, True), "bells": (bells, -4, 0.40, 0.36, 0.006, None, True),
    "xylophone": (xylophone, -3, 0.25, 0.24, 0.006, None, True), "marimba": (marimba, -2, -0.15, 0.24, 0.006, None, True),
    "clarinet": (clarinet, -2.5, 0.12, 0.34, 0.012, None, False), "bassoon": (bassoon, -4, -0.18, 0.22, 0.007, None, False),
    "strings": (strings, -13, 0.0, 0.45, 0.02, None, False), "brush_tap": (brush_tap, -13, 0.10, 0.18, 0.006, None, True),
    "brush_sweep": (brush_sweep, -20, -0.10, 0.12, 0.012, None, False), "kick": (soft_kick, -10, 0.0, 0.08, 0.005, None, True),
    "woodblock": (woodblock, -13, -0.40, 0.26, 0.005, None, True), "shaker": (shaker, -19, 0.45, 0.14, 0.006, None, True),
    "clap": (clap, -11, 0.0, 0.30, 0.008, None, True), "triangle": (triangle, -20, 0.5, 0.34, 0.006, None, True),
}
DRUMS = {"brush_tap", "brush_sweep", "kick", "woodblock", "shaker", "clap", "triangle"}


# --- NOTALAR ---------------------------------------------------------------------------------------------------------

THEME = ("F4:.5 A4:.5 D5 C#5:.5 D5:.5 A4 | Bb4:1.5 G4:.5 C5 - | G4:.5 Bb4:.5 E5 D#5:.5 E5:.5 C5 | D5:1.5 C5:.5 A4 - |"
         "F4:.5 A4:.5 D5 C#5:.5 D5:.5 F5 | F5:1.5 D5:.5 G5 - | F5:.5 E5:.5 C5 D5:.5 Bb4:.5 G4 | A4:1.5 G4:.5 F4 -")
THEME_CHORDS = "F6 | Gm7 C7/E | C7 | F6 | F6 F7/Eb | Bb6/D G7/B | C7 | F6"
THEME_BASS = "F2:2 A2:2 | G2:2 E2:2 | C3:2 G2:2 | F2:2 C3:2 | F3:2 Eb3:2 | D3:2 B2:2 | C3:2 G2:2 | F2:2 A2:2"
THEME_WALK = "F2 D3 A2 C3 | G2 D3 E3 C3 | Bb2 C3 G2 E2 | F2 A2 D3 C3 | F3 C3 Eb3 C3 | D3 F3 B2 D3 | C3 E3 G2 E2 | F2 A2 C3 -"
ANSWER = ("-:2 F5:.5 E5:.5 D5 | -:2 E5:.5 D5:.5 C#5 | -:2 D5:.5 E5:.5 F5 | G5:1.5 F5:.5 D5 - |"
          "-:2 D5:.5 C5:.5 Bb4 | -:2 C5:.5 Bb4:.5 A4 | Bb4:.5 A4:.5 G4 Bb4:.5 D5:.5 F5 | E5:1.5 D5:.5 G4 -")
ANSWER_CALL = ("D3' F3' - - | C#3' E3' - - | C3' F3' - - | B2' D3' G3' - |"
               "Bb2' D3' - - | A2' C3' - - | G2' D3' G3' - | C3' G2' C3' -")
ANSWER_CHORDS = "Dm | A7/C# | Dm7/C | G7/B | Bb6 | F/A | Gm7 | C7"


def home():
    """Ev: sakin, sıcak. Ezgi dört köşeye dağılır, aralarda bolca boşluk var."""
    s = Score(92, 32, swing=0.58)
    s.harmonize(THEME_CHORDS + "| F6 | Dm7 | Gm7 | C7 |" + ANSWER_CHORDS + "|" + THEME_CHORDS + "| Dm7 | Bb6 | Gm7 | C7", 0)
    s.line("violins", THEME, 0, 0.72, lead=True)
    s.line("celesta", "- - - - | - - -:.5 C6:.5' G5' | - - - - | - - -:.5 A5:.5' F5' |"
                      "- - - - | - - -:.5 G5:.5' D6' | - - - - | - - - C5?'", 0, 0.42)
    s.line("celesta", "-:2 A5:.5 G#5:.5 A5 | F5 - - - | -:2 Bb5:.5 A5:.5 Bb5 | G5 - E5' -", 8, 0.48, lead=True)
    s.line("cello", "- - - - | - A3' - F3' | - - - - | - Bb3' - G3'", 8, 0.60)
    s.line("cello", ANSWER_CALL, 12, 0.78)
    s.line("celesta", ANSWER, 12, 0.56, lead=True)
    s.line("clarinet", THEME, 20, 0.50, lead=True)
    s.line("violins", "- - - - | - - -:.5 G4:.5' E4' | - - - - | - - -:.5 F4:.5' C4' |"
                      "- - - - | - - -:.5 B4:.5' D5' | - - - - | - - - A4'", 20, 0.50)
    s.line("violins", "F4:.5 A4:.5 C5 B4:.5 C5:.5 A4 | D5:1.5 C5:.5 Bb4 -", 28, 0.62, lead=True)
    s.line("celesta", "G4:.5 Bb4:.5 D5 C#5:.5 D5:.5 Bb4 | E5:1.5 D5:.5 G4 -", 30, 0.50, lead=True)
    s.line("bass", THEME_BASS + "| F2:2 C3:2 | D3:2 A2:2 | G2:2 D3:2 | C3:2 G2 E2", 0, 0.72)
    s.bass("bass", 12, 20, [(0, "1")], 0.60, short=0.7)
    s.line("bass", THEME_BASS + "| D3:2 A2:2 | Bb2:2 F2:2 | G2:2 D3:2 | C3:2 E2:2", 20, 0.72)
    s.strum("violas", 0, 8, (1, 3), 0.42, 0.45)
    s.strum("violas", 8, 12, (1,), 0.36, 0.45)
    s.strum("violas", 12, 20, (3.5,), 0.30, 0.45)
    s.strum("violas", 20, 32, (1, 3), 0.42, 0.45)
    s.pad("strings", 20, 28, 0.40)
    brushes(s, 0, 32, 0.8)
    return s, dict(room=1.2, wet=0.9)


def brushes(s, first, last, power):
    """Fırçalı davul: dönen fırça, ikinci ve dördüncü vuruşta hafif dokunuş."""
    for b in range(first, last):
        at = b * s.meter
        for beat in range(0, s.meter, 2):
            s.events += [("brush_sweep", at + beat, 1.9, 60, 0.8 * power), ("brush_tap", at + beat + 1, 0.5, 60, 0.9 * power),
                         ("kick", at + beat, 0.5, 36, (0.8 if beat == 0 else 0.5) * power)]
        s.events.append(("brush_tap", at + s.meter - 0.5, 0.3, 60, 0.4 * power))


def menu():
    """Menü: ezginin en akılda kalan hali."""
    s = Score(104, 24, swing=0.58)
    s.harmonize(THEME_CHORDS + "|" + THEME_CHORDS + "| Bb6 | F/A | Gm7 | C7 | F6 F7/Eb | Bb6/D G7/B | C7 | F6:3 C7:1", 0)
    s.line("violins", THEME, 0, 0.85, lead=True)
    s.line("celesta", THEME, 0, 0.42, up=12)
    s.line("clarinet", THEME, 8, 0.62, lead=True)
    s.line("bells", "- - D6 - | - - - C6' | - - E6 - | - - - A5' | - - C6 - | - - G6 - | - - - - | F6 - - -", 8, 0.42)
    s.line("violins", "- - - - | - - -:.5 G4:.5' E4' | - - - - | - -:.5 C5:.5' A4:.5' G4:.5' F4' |"
                      "- - - - | - - -:.5 B4:.5' D5' | - - - - | -:1.5 A4:.5' C5:.5' D5:.5' F5'", 8, 0.62)
    s.line("cello", ANSWER_CALL.split("|", 4)[4], 16, 0.85)
    s.line("celesta", ANSWER.split("|", 4)[4], 16, 0.70, lead=True)
    close = "F4:.5 A4:.5 D5 C#5:.5 D5:.5 F5 | F5:1.5 D5:.5 G5 - | F5:.5 E5:.5 C5 D5:.5 Bb4:.5 G4 | A4:1.5 G4:.5 F4 -"
    s.line("violins", close, 20, 0.90, lead=True)
    s.line("clarinet", close, 20, 0.48)
    s.line("celesta", close, 20, 0.42, up=12)
    s.line("bass", THEME_BASS, 0, 0.85)
    s.line("bass", THEME_WALK, 8, 0.80)
    s.bass("bass", 16, 20, [(0, "1")], 0.7, short=0.7)
    s.line("bass", "F3:2 Eb3:2 | D3:2 B2:2 | C3:2 G2:2 | F2:2 C3 E2", 20, 0.85)
    s.strum("violas", 0, 16, (1, 3), 0.55, 0.45)
    s.strum("violas", 16, 20, (3.5,), 0.40, 0.45)
    s.strum("violas", 20, 24, (1, 3), 0.55, 0.45)
    s.pad("strings", 8, 16, 0.50)
    s.pad("strings", 20, 24, 0.50)
    brushes(s, 0, 24, 1.0)
    for b in (0, 8, 16, 20):
        s.events.append(("triangle", b * 4, 1, 60, 0.8))
    return s, dict(room=1.2, wet=0.9)


CHASE = ("D4:.5 F4:.5 B4 A#4:.5 B4:.5 F4 | G4:1.5 E4:.5 A4 - | E4:.5 G4:.5 C#5 B#4:.5 C#5:.5 A4 | B4:1.5 A4:.5 F4 - |"
         "D4:.5 F4:.5 B4 A#4:.5 B4:.5 D5 | D5:1.5 Bb4:.5 E5 - | D5:.5 C#5:.5 A4 Bb4:.5 G4:.5 E4 | F4:1.5 E4:.5 D4 -")
CHASE_CHORDS = "Dm6 | Em7b5 A7 | A7/C# | Dm6 | Dm6 | Gm6 E7/G# | A7b9 | Dm"


def chase():
    """Kovalama: aynı ezgi minörde, iki kat hızlı ve telaşlı; sonunda herkes bir an parmak ucunda durur."""
    s = Score(168, 28)
    run = ("F#5:.5 D5:.5 A4:.5 D5:.5 F#5:.5 D5:.5 A4:.5 F#4:.5 | F5:.5 D5:.5 B4:.5 D5:.5 F5:.5 D5:.5 B4:.5 G4:.5 |"
           "E5:.5 C5:.5 G4:.5 C5:.5 E5:.5 C5:.5 Bb4:.5 G4:.5 | A4:.5 C5:.5 D5:.5 F5:.5 A5:.5 F5:.5 D5:.5 C5:.5 |"
           "D5:.5 F5:.5 G5:.5 F5:.5 D5:.5 Bb4:.5 G4:.5 F4:.5 | E4:.5 G#4:.5 B4:.5 D5:.5 E5:.5 D5:.5 B4:.5 G#4:.5 |"
           "A4:.5 C#5:.5 E5:.5 G5:.5 A5!' - | - - - -")
    s.harmonize(CHASE_CHORDS + "|" + CHASE_CHORDS + "| D7 | G7/B | C7 | F6 | Bb6 | E7/G# | A7 | A7 | Dm6 | Dm6 | Em7b5 A7 | A7", 0)
    s.line("xylophone", CHASE, 0, 0.80, up=12, lead=True)
    s.line("violins", CHASE, 0, 0.55)
    s.line("violins", CHASE, 8, 0.85, up=12, lead=True)
    s.line("xylophone", "- - - - | - - -:.5 A5:.5' E5' | - - - - | - - -:.5 F5:.5' D5' |"
                        "- - - - | - - -:.5 G#5:.5' B5' | - - - - | - -:.5 A4:.5' B4:.5' C#5:.5' D5'", 8, 0.75)
    s.line("clarinet", CHASE, 8, 0.42)
    s.line("xylophone", run, 16, 0.72, up=12, lead=True)
    s.line("violins", run, 16, 0.60)
    s.line("bassoon", "- - - - | A2:.5 C#3:.5 E3:.5 G3:.5 Bb3:.5 G3:.5 E3:.5 C#3:.5", 22, 0.95)
    s.line("bassoon", "D3' - A2' - | D3' - - A2:.5' B2:.5' | G3' - A2' - | A2' - C#3:.5' E3:.5' G3'", 24, 0.95)
    s.line("violins", "- F4' - F4' | - F4' - - | - Bb4' - G4' | - G4' - -", 24, 0.55)
    s.line("xylophone", "- - - - | - - -:.5 D6:.5' F6' | - - - - | A5:.5 B5:.5 C#6:.5 D6:.5 E6:.5 F6:.5 G6:.5 A6:.5", 24, 0.62,
           lead=True)
    s.line("woodblock", "- G5' - G5' | - G5' - C5:.5' G5:.5' | - G5' - G5' | - G5' - -", 24, 0.9)
    s.bass("bassoon", 0, 22, [(0, "1"), (2, "5")], 0.80, 38, 0.42)
    s.bass("bass", 0, 23, [(0, "1"), (2, "5")], 0.80, 33, 0.5)
    s.bass("bass", 24, 28, [(0, "1")], 0.7, 33, 0.4)
    s.strum("violas", 0, 22, (1, 3), 0.62, 0.35)
    s.strum("violas", 22, 23, (0, 2), 0.80, 0.35)
    for b in range(22):
        for beat in range(4):
            s.events += [("brush_tap", b * 4 + beat, 0.3, 60, 0.95 if beat % 2 else 0.55),
                         ("brush_tap", b * 4 + beat + 0.5, 0.2, 60, 0.42)]
        s.events += [("kick", b * 4, 0.5, 36, 0.9), ("kick", b * 4 + 2, 0.5, 36, 0.7)]
        if b >= 8:
            s.events += [("woodblock", b * 4 + beat, 0.2, 79 if beat % 1 else 72, 0.5) for beat in (0.5, 1, 2.5, 3)]
    s.events += [("clap", 22 * 4 + 2, 0.3, 60, 0.7), ("kick", 22 * 4 + 2, 0.5, 36, 1.0)]
    return s, dict(room=0.9, wet=0.7)


def night():
    """Gece: ezginin ilk üç notasından doğan ninni."""
    s = Score(72, 24, meter=3)
    s.harmonize("F6 | F/A | C7/G | F/A | Dm7 | Bb6 | Gm7 | C7 | F6 | F/A | C7/G | F/A | Dm7 | Bb6 | C7 | F6 |"
                "Bb | Bbm6 | F/A | D7 | Gm7 | C7sus | F | C7", 0)
    song = ("F4 A4 D5 | C5:3 | G4 Bb4 E5 | D5:2 C5 | A4 D5 F5 | G5:2 F5 | D5 Bb4 G4 | C5:2 E4 |"
            "F4 A4 D5 | C5:3 | G4 Bb4 E5 | D5:2 C5 | A4 D5 F5 | G5:2 F5 | E5 C5 G4 | F4:3")
    s.line("celesta", song, 0, 0.66, lead=True)
    s.line("music_box", "- - - | - - C6? | - - - | - - A5? | - - - | - - D6? | - - - | - G5? C6?", 8, 0.50)
    s.line("clarinet", "D5:2 F5 | Db5:2 F5 | C5:2 A4 | C5 A4 F#4 | G4 Bb4 D5 | F5:2 D5 | C5:2 A4 | Bb4:2 G4", 16, 0.46, lead=True)
    s.line("music_box", "- - - | - - - | - A5? C6? | - - - | - - - | - - - | - C6? F6? | - E6? C6?", 16, 0.42)
    s.broken("harp", 0, 24, (0, 1, 2, 3, 2, 1), 0.5, 0.42, 45, 4, 2.0)
    s.pad("strings", 4, 24, 0.40, 53)
    s.bass("bass", 0, 24, [(0, "1")], 0.55, 33)
    return s, dict(room=2.0, wet=1.15, dark=6500)


def mini():
    """Mini oyun: ezgi baş aşağı çevrildi; zıplaya zıplaya iner."""
    s = Score(138, 16, swing=0.54)
    song = ("D5:.5 Bb4:.5 F4 F#4:.5 F4:.5 Bb4 | A4:1.5 C5:.5 F4 - | Eb5:.5 C5:.5 A4 Bb4:.5 A4:.5 C5 | Bb4:1.5 D5:.5 F5 - |"
            "D5:.5 F5:.5 Ab5 G5:.5 Ab5:.5 F5 | G5:1.5 Eb5:.5 C5 - | Eb5:.5 D5:.5 C5 Eb5:.5 C5:.5 A4 | Bb4 D5:.5 F5:.5 Bb5' - |"
            "Bb4:.5' Bb4:.5' Bb4' A4:.5 Bb4:.5 D5 | A4:.5' A4:.5' A4' C5:.5 A4:.5 F#4 |"
            "Bb4:.5 D5:.5 G5 F#5:.5 G5:.5 D5 | E5:1.5 D5:.5 C5 - |"
            "Eb5:.5 G5:.5 C6 B5:.5 C6:.5 G5 | F5:1.5 D5:.5 Bb4 - | C5:.5 Eb5:.5 G5 F5:.5 Eb5:.5 A4 | Bb4' - C5:.5' C5:.5' A4'")
    s.harmonize("Bb6 | F7/C | F7 | Bb6 | Bb7/D | Eb6 | Cm7 F7 | Bb6 | Gm | D7/F# | Gm | C7/E | Eb6 | Bb/F | Cm7 F7 | Bb6 F7", 0)
    s.line("marimba", song, 0, 0.85, lead=True)
    s.line("violins", "- - - - | - - -:.5 F4:.5' A4' | - - - - | - - -:.5 Bb4:.5' D5' |"
                      "- - - - | - - -:.5 G4:.5' Bb4' | - - - - | - - - F4'", 0, 0.62)
    s.line("xylophone", song.split("|", 8)[8], 8, 0.55, up=12)
    s.line("bassoon", "- - - - | - - - F2' | - - - - | - - - Bb2' | - - - - | - - - Eb3' | - - - - | - - F3' Bb2' |"
                      "- - - - | - - - - | - - - - | - - -:.5 C3:.5' E3' |"
                      "- - - - | - - -:.5 F3:.5' Bb3' | - - - - | - - F3:.5' F3:.5' F2'", 0, 0.80)
    s.line("bass", "Bb2' - F2' - | C3' - A2' - | F2' - A2' - | Bb2' - D3' - |"
                   "D3' - Bb2' - | Eb3' - G2' - | C3' - F2' - | Bb2' - F2' - |"
                   "G2' - D3' - | F#2' - A2' - | G2' - Bb2' - | E2' - G2' - |"
                   "Eb3' - Bb2' - | F2' - D3' - | C3' - Eb3' - | D3' - F2' -", 0, 0.85, short=0.65)
    s.strum("violas", 0, 16, (1, 3), 0.60, 0.40)
    for b in range(16):
        at = b * 4
        s.events += [("shaker", at + i * 0.5, 0.2, 60, 0.9 if i % 2 else 0.55) for i in range(8)]
        s.events += [("kick", at, 0.5, 36, 0.9), ("kick", at + 2, 0.5, 36, 0.6), ("clap", at + 1, 0.3, 60, 0.42),
                     ("clap", at + 3, 0.3, 60, 0.50)]
        s.events += [("woodblock", at + beat, 0.2, note, 0.55) for beat, note in ((1.5, 79), (3.5, 74))]
    return s, dict(room=0.9, wet=0.7)


def finale():
    """Final: herkes birlikte çalar, el çırpar."""
    s = Score(126, 24, swing=0.55)
    middle = ("D5:1.5 F5:.5 G5:2 | E5:1.5 G5:.5 Bb5:2 | A5 G5:.5 E5:.5 C5:2 | D5:.5 E5:.5 F5 A5:2 |"
              "Bb5 A5:.5 G5:.5 D5:2 | E5 G5:.5 F5:.5 E5 C5 | F5 A5 C6 A5 | G5 E5 C5 -")
    s.harmonize(THEME_CHORDS + "| Bb6 | C7 | Am7 | Dm7 | Gm7 | C7 | F6 | C7 |" + THEME_CHORDS, 0)
    s.line("violins", THEME, 0, 0.90, lead=True)
    s.line("bells", THEME, 0, 0.45, up=12)
    s.line("clarinet", THEME, 0, 0.50)
    s.line("clarinet", middle, 8, 0.70, lead=True)
    s.line("violins", "- D4' - F4' | - E4' - G4' | - E4' - G4' | - F4' - A4' |"
                      "- G4' - Bb4' | - E4' - G4' | - A4' - C5' | - G4:.5' A4:.5' Bb4:.5' B4:.5' C5'", 8, 0.62)
    s.line("bells", "- - - D6 | - - - E6 | - - - C6 | - - - F6 | - - - D6 | - - - C6 | - - - F6 | - - - -", 8, 0.42)
    s.line("violins", THEME, 16, 0.95, lead=True)
    s.line("xylophone", THEME, 16, 0.55, up=12)
    s.line("clarinet", "A4:4 | Bb4:2 Bb4:2 | Bb4:4 | A4:4 | A4:2 C5:2 | D5:2 D5:2 | C5:2 Bb4:2 | A4:3 -", 16, 0.42)
    s.line("bells", "- - - - | - - -:.5 C6:.5 G5 | - - - - | - - -:.5 A5:.5 F5 | - - - - | - - -:.5 G5:.5 D6 | - - - - | - - F6 -",
           16, 0.45)
    s.line("bass", THEME_WALK, 0, 0.90)
    s.line("bass", "Bb2:2 D3:2 | C3:2 E3:2 | A2:2 E3:2 | D3:2 A2:2 | G2:2 Bb2:2 | C3:2 G2:2 | F2:2 A2:2 | C3 Bb2 G2 E2", 8, 0.95)
    s.line("bass", THEME_WALK, 16, 0.95)
    s.strum("violas", 0, 24, (1, 3), 0.65, 0.45)
    s.strum("harp", 0, 24, (0,), 0.60, 1.6, 53, 4, 0.045)
    s.pad("strings", 0, 24, 0.62)
    brushes(s, 0, 24, 1.1)
    for b in range(24):
        s.events += [("clap", b * 4 + 1, 0.3, 60, 0.75), ("clap", b * 4 + 3, 0.3, 60, 0.85)]
        s.events += [("shaker", b * 4 + i * 0.5, 0.2, 60, 0.9 if i % 2 else 0.55) for i in range(8)]
        if b % 4 == 0:
            s.events.append(("triangle", b * 4, 1, 60, 1.0))
    return s, dict(room=1.3, wet=0.9)


def opening():
    """Açılış: yağmurlu gecede tek başına bir müzik kutusu; yayı boşaldıkça yavaşlar ve durur."""
    s = Score(80, 9, meter=3)
    s.harmonize("F6 | F/A | C7/G | F/A | Dm7 | Bb6 | Gm7:2 C7:1 | F6 | F6", 0)
    s.line("music_box", "F4 A4 D5 | C5:3 | G4 Bb4 E5 | D5:2 C5 | A4 D5 F5 | G5:2 F5 | D5 Bb4 E5 | F5:3 | - - -", 0, 0.90, up=12,
           lead=True)
    s.line("music_box", "F4 - - | A4 - C5? | G4 - - | A4 - F4? | D4 - A4? | Bb4 - D5? | G4 - C5? | F4 A4? C5? | F5? - -", 0, 0.50)
    return s, dict(room=1.9, wet=1.1, rain=True, before=2.6, slow=0.7)


TRACKS = {"ev": home, "kovalama": chase, "gece": night, "menu": menu, "final": finale, "mini": mini, "opening": opening}


# --- Armoni denetimi -------------------------------------------------------------------------------------------------

def check_harmony(s):
    """Kural dışı sesleri listeler: akora ait olmayan ezgi notası, çözülmeyen yarım ses çakışması, pes bölgede sıkışık
    aralık, ezgi ile bas arasında koşut beşli ya da oktav."""
    problems = []
    lead = sorted(s.lead)
    for i, (at, span, note) in enumerate(lead):
        _, _, root, tones, _ = s.at(at)
        step = abs(lead[i + 1][2] - note) if i + 1 < len(lead) else 99
        allowed = set(tones) | {(root + 2) % 12, (root + 9) % 12}
        if note % 12 not in allowed and not (span <= 0.5 and step <= 2):
            problems.append(f"{at:6.1f}. vuruş: ezgideki {note} akora ait değil ve çözülmüyor")
    tuned = sorted((e for e in s.events if e[0] not in DRUMS), key=lambda e: e[1])
    for i, (one, at, span, note, _) in enumerate(tuned):
        for two, at2, span2, note2, _ in tuned[i + 1:]:
            if at2 >= at + span:
                break
            shared = min(at + span, at2 + span2) - at2
            short = min(span, span2) <= 0.5
            if abs(note - note2) % 12 in (1, 11) and shared > 0.26 and not short:
                problems.append(f"{at2:6.1f}. vuruş: {one} {note} ile {two} {note2} yarım ses çakışıyor ({shared:.1f} vuruş)")
            if max(note, note2) < 48 and 0 < abs(note - note2) < 5 and shared > 0.4:
                problems.append(f"{at2:6.1f}. vuruş: pes bölgede sıkışık {note}-{note2}")
    ground = sorted((at, note) for player, at, _, note, _ in s.events if player == "bass")
    for (_, under), (at, under2) in zip(ground, ground[1:]):
        before = [note for start, _, note in lead if at - s.meter < start < at - 1e-6]
        now = [note for start, span, note in lead if start - 1e-6 <= at < start + span - 1e-6]
        if before and now and (now[0] - before[-1]) * (under2 - under) > 0:
            if (before[-1] - under) % 12 == (now[0] - under2) % 12 in (0, 7):
                kind = "oktav" if (now[0] - under2) % 12 == 0 else "beşli"
                problems.append(f"{at:6.1f}. vuruş: ezgi ile bas koşut {kind}")
    return problems


# --- Çalma, karıştırma ve kayıt --------------------------------------------------------------------------------------

def echo_of(room, seed=3):
    """Ahşap döşemeli küçük bir salonun iki kulağa farklı gelen yankısı; tizler çabuk söner."""
    rng = np.random.default_rng(seed)
    ears = []

    def dying(t, f):
        return np.exp(-6.9 * t / (0.16 + room / (1 + (f / 3200) ** 1.3))) * bump(f, 700, 2.6)

    for _ in range(2):
        tail = painted(rng, min(room * 1.25, OVERLAP - 1.2), dying)
        ear = np.concatenate([np.zeros(int(0.016 * RATE)), tail * np.clip(seconds(len(tail) / RATE) / 0.012, 0, 1)])
        for at in rng.uniform(0.006, 0.034, 7):
            ear[int(at * RATE)] += rng.choice([-1, 1]) * 3.0 * np.exp(-at / 0.03)
        ear = apply(ending(ear, 0.2), low(5200, 0.6), high(170))
        ears.append(ear / np.sqrt((ear ** 2).sum()))
    return np.stack(ears, axis=1)


def rain(rng, length):
    """Cama ve saçağa vuran gece yağmuru: geniş bir fısıltı, binlerce damla, çok uzakta tek bir gök gürültüsü."""
    t, ears = seconds(length), []
    drops = scattered(rng, length, int(length * 70), 0.8)
    for _ in range(2):
        out = 0.55 * hiss(rng, length, low(2600, 0.6), high(500, 0.6)) * (1 + 0.10 * hiss(rng, length, low(0.6)))
        out += 0.30 * hiss(rng, length, low(420), high(110))
        near = [(at + rng.uniform(0, 0.0006), power * rng.uniform(0.2, 1)) for at, power in drops]
        out += 1.1 * apply(taps(rng, length, near, 0.0004, 0.5),
                           body([(740, 0.8, 0.0040), (1350, 1.0, 0.0024), (2300, 0.6, 0.0014)]))
        for at in rng.uniform(0, length, int(length * 5)):
            put(out, rng.uniform(0.1, 0.5) * bubble(rng.uniform(500, 1500), 0.3, 1.2), at)
        ears.append(out)
    thunder = hiss(rng, length, low(95), high(38)) * curve(t, (0.8, 0), (1.9, 1.0), (3.1, 0.45), (4.2, 0.6), (7.5, 0))
    return np.stack(ears, axis=1) + 1.1 * thunder[:, None]


def perform(name, s, room=1.2, wet=1.0, dark=9000, rain_on=False, before=0.0, slow=0.0):
    """Notaları çalar ve yankıyla karıştırır. Dönen: (iki kulaklı ses, döngü uzunluğu örnek olarak)."""
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    beats = s.bars * s.meter
    count = int(round(beats * 60 / s.tempo * RATE))
    drift = rng.uniform(0, 6, 2)

    def when(beat):
        """Vuruş -> saniye: aksak sekizlikler, cümle boyunca hafif nefes, istenirse sonda yavaşlama."""
        whole, part = divmod(beat, 1.0)
        part = part / 0.5 * s.swing if part <= 0.5 else s.swing + (part - 0.5) / 0.5 * (1 - s.swing)
        place = whole + part
        turn = 2 * np.pi * place / (8 * s.meter)
        sway = 0.012 * np.sin(turn + drift[0]) + 0.006 * np.sin(2 * turn + drift[1])
        late = slow * 60 / s.tempo * max(0, place - 0.55 * beats) ** 2 / (0.45 * beats)
        return before + place * 60 / s.tempo + (sway if not slow else 2 * sway) + late

    total = int(round((when(beats) + 3.5) * RATE)) if slow else count + int(OVERLAP * RATE)
    dry, send, cache = np.zeros((total, 2)), np.zeros((total, 2)), {}
    for player, beat, span, note, power in sorted(s.events, key=lambda e: (e[0], e[1])):
        build, level, side, share, loose, damp, keep = PLAYERS[player]
        power = power * np.exp(rng.normal(0, 0.07))
        at = when(beat) + np.clip(rng.normal(0, loose), -2 * loose, 2 * loose)
        length = max(0.06, when(beat + span) - when(beat))
        key = (player, note, round(power, 1), int(rng.integers(3)))
        if keep and key in cache:
            x = cache[key]
        else:
            x = build(rng, note, float(np.clip(power, 0.2, 1.3)), length)
            x = x * 10 ** ((-18 - loudness(x)) / 20)          # bütün notalar eşit yükseklikte; farkı güç belirler
            if keep:
                cache[key] = x
        if damp is not None:                                 # tel ya da tuş bırakılınca nota söner
            stop = int(length * RATE)
            if stop < len(x):
                x = x[:stop + int(5 * damp * RATE)].copy()
                x[stop:] *= np.exp(-np.arange(len(x) - stop) / (damp * RATE)) * np.linspace(1, 0, len(x) - stop) ** 0.5
        x = x * power ** 1.35 * 10 ** (level / 20)
        start = max(0, int(round(at * RATE)))
        angle = (side + 1) * np.pi / 4
        pair = x[:, None] * np.array([np.cos(angle), np.sin(angle)]) * np.sqrt(2)
        pair = pair[:total - start]
        dry[start:start + len(pair)] += pair
        send[start:start + len(pair)] += share * pair
    size = 1 << int(np.ceil(np.log2(total + 4 * RATE)))
    echo = echo_of(room)
    both = send.mean(axis=1)
    for ear in range(2):
        source = 0.6 * both + 0.4 * send[:, ear]             # yankıya iki kulağın karışımı, biraz da kendi tarafı gider
        dry[:, ear] += wet * np.fft.irfft(np.fft.rfft(source, size) * np.fft.rfft(echo[:, ear], size), size)[:total]
        dry[:, ear] = apply(dry[:, ear], high(38), shine, low(dark, 0.6), low(1.6 * dark))
    if rain_on:
        t = seconds(total / RATE)
        wash = rain(rng, total / RATE) * curve(t, (0, 0), (1.8, 1), (total / RATE - 5.5, 0.9), (total / RATE - 0.1, 0))[:, None]
        under = program_loudness(dry) - 11                   # yağmur, müzik kutusunun 11 dB altında kalır
        dry = dry + wash * 10 ** ((under - program_loudness(wash)) / 20)
    return dry, count


def soft_top(x, knee=0.46, top=0.66):
    """Sivri vuruşları yumuşakça bastırır; belleksiz olduğu için döngüyü bozmaz."""
    size = np.abs(x)
    return np.where(size <= knee, x, np.sign(x) * (knee + (top - knee) * np.tanh((size - knee) / (top - knee))))


def program_loudness(x):
    """BS.1770 kapılı bütünleşik yükseklik (iki kulak)."""
    def ear(f):
        shelf, rumble = 1j * f / 1681.97, 1j * f / 38.135
        return ((1.5849 * shelf ** 2 + 1.2585 / 0.7072 * shelf + 1) / (shelf ** 2 + shelf / 0.7072 + 1)
                * rumble ** 2 / (rumble ** 2 + rumble / 0.5003 + 1))
    power = np.concatenate([[0], np.cumsum(sum(apply(x[:, i], ear) ** 2 for i in range(2)))])
    size, hop = int(0.4 * RATE), int(0.1 * RATE)
    starts = np.arange(0, len(x) - size, hop)
    blocks = (power[starts + size] - power[starts]) / size
    blocks = blocks[blocks > 10 ** ((-70 + 0.691) / 10)]
    return -0.691 + 10 * np.log10(blocks[blocks > 0.1 * blocks.mean()].mean())


def shine(f, center=2600, lift=1.5):
    """Tizleri hafifçe açan raf; 9 kHz üstünde yeniden kapanır."""
    return 1 + (lift - 1) * -(f / center) ** 2 / (1 - (f / center) ** 2 + 1.4j * f / center)


def master(x, target=-20.0):
    """Yüksekliği hedefe getirir; bastırma yüksekliği biraz düşürdüğü için birkaç kez yinelenir."""
    gain = 1.0
    for _ in range(4):
        gain *= 10 ** ((target - program_loudness(soft_top(x * gain))) / 20)
    return soft_top(x * gain)


def main():
    import aud
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = Path(arguments[0]), arguments[1:]
    folder.mkdir(parents=True, exist_ok=True)
    table = folder / "dongu.json"
    points = json.loads(table.read_text(encoding="utf-8")) if table.exists() else {}
    for name, compose in TRACKS.items():
        if wanted and name not in wanted:
            continue
        s, options = compose()
        for problem in check_harmony(s):
            print(f"  ARMONİ {name}: {problem}")
        options["rain_on"] = options.pop("rain", False)
        x, count = perform(name, s, **options)
        looped = not options["rain_on"]
        if looped:
            # Vorbis yazıcısı 64'ten kısa kalan son parçayı bozuyor: toplam uzunluk 64'ün katı olacak kadar baş eklenir.
            head = next(441 * k for k in range(400) if 441 * k >= (OVERLAP - 0.7) * RATE and (count + 441 * k) % 64 == 0)
            fade = np.clip((head - np.arange(len(x) - count)) / (0.6 * RATE), 0, 1)
            x[count:] *= fade[:, None]
            x = np.concatenate([x[:count], x[:head] + x[count:count + head]])
        else:
            x = x[:len(x) // 64 * 64]
        x = master(x)
        path = folder / f"{name}.ogg"
        aud.Sound.buffer(x.astype(np.float32), RATE).write(
            str(path), RATE, 2, aud.FORMAT_FLOAT32, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 176000, 4096)
        points[name] = {"dongu": looped, "bas": round((len(x) - count) / RATE, 2) if looped else 0.0,
                        "son": round(len(x) / RATE, 6)}
        print(f"{name:10} {len(x) / RATE:6.2f} sn  tepe {20 * np.log10(np.abs(x).max()):5.1f} dBFS",
              f" {program_loudness(x):6.1f} LUFS  {path.stat().st_size / 1e6:.2f} MB  {len(s.events)} nota")
    table.write_text(json.dumps({name: points[name] for name in TRACKS if name in points}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
