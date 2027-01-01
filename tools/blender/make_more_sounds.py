"""Oyunun kalan ses efektlerini üretir: saat ve görev sesleri, ev eşyaları, kedi, Pamuk Nine, Lokma ve Fındık.

Hiçbiri kayıt değildir, hepsi burada hesaplanır:
- Çarpma, tıkırtı ve ziller: kısa bir itki, cismin titreşim kiplerinden (frekans, güç, sönme) geçirilir.
- Hışırtı, su ve nefes: rengi zamanla değişen gürültü.
- Nine, Lokma, Fındık ve ördek: gırtlak titreşimi, ağız boşluğunun biçimlendiricilerinden (formant) geçirilir.
- Döngüler: bütün işlemler daireseldir, sondan taşan ses başa eklenir; bu yüzden ek yeri yoktur. Dosyaya döngü
  noktası da yazılır, Godot bunları kendiliğinden döngü olarak açar.

Her ses kendi adından türeyen rastgele sayılarla üretilir: birini değiştirmek ötekileri değiştirmez.
Blender yalnızca numpy içinde hazır geldiği için kullanılır.

Kullanım (ad verilmezse hepsi üretilir):
    blender --background --factory-startup --python tools/blender/make_more_sounds.py -- assets/audio [ad ...]
"""

import struct
import sys
import zlib
from pathlib import Path

import numpy as np

RATE = 44100


# --- Temel araçlar -------------------------------------------------------------------------------------------------

def seconds(length):
    return np.arange(int(round(length * RATE))) / RATE


def curve(t, *points):
    """(an, değer) noktalarından köşesiz geçen eğri."""
    times, values = np.array(points, dtype=float).T
    i = np.clip(np.searchsorted(times, t, side="right") - 1, 0, len(times) - 2)
    x = np.clip((t - times[i]) / (times[i + 1] - times[i]), 0, 1)
    return values[i] + (values[i + 1] - values[i]) * x * x * (3 - 2 * x)


def put(out, part, at, loop=False):
    """Parçayı verilen saniyeye ekler. Döngüde sondan taşan, başa sarar."""
    start = int(round(at * RATE))
    if loop:
        np.add.at(out, (start + np.arange(len(part))) % len(out), part)
    elif start < len(out):
        part = part[max(0, -start):len(out) - start]
        out[max(0, start):max(0, start) + len(part)] += part


def mixed(*parts):
    out = np.zeros(max(len(part) for part in parts))
    for part in parts:
        out[:len(part)] += part
    return out


# Süzgeçler, frekans (Hz) alıp karmaşık kazanç veren işlevlerdir; apply() hepsini tek dönüşümde uygular.

def low(cut, q=0.71):
    return lambda f: 1 / (1 - (f / cut) ** 2 + 1j * f / (cut * q))


def high(cut, q=0.71):
    return lambda f: -(f / cut) ** 2 / (1 - (f / cut) ** 2 + 1j * f / (cut * q))


def band(center, q=1.0):
    return lambda f: 1j * f / (center * q) / (1 - (f / center) ** 2 + 1j * f / (center * q))


def body(modes, direct=0.0):
    """Titreşim kipleri: (frekans, güç, sönme süresi). Tek bir itkiye sönen sinüslerin toplamıyla karşılık verir."""
    def gain(f):
        out = np.full(len(f), complex(direct))
        for freq, power, decay in modes:
            w = 2 * np.pi * freq
            out += RATE * power * w / ((2j * np.pi * f + 1 / decay) ** 2 + w * w)
        return out
    return gain


def apply(x, *filters, loop=False):
    count = len(x)
    size = count if loop else 1 << int(np.ceil(np.log2(count + RATE // 2)))
    f = np.fft.rfftfreq(size, 1 / RATE)
    spectrum = np.fft.rfft(x, size)
    for gain in filters:
        spectrum *= gain(f)
    return np.fft.irfft(spectrum, size)[:count]


def hiss(rng, length, *filters, loop=False):
    """Süzülmüş gürültü; ortalama gücü 1."""
    out = apply(rng.normal(size=int(round(length * RATE))), *filters, loop=loop)
    return out / out.std()


def painted(rng, length, gain, loop=False, hop=256):
    """Rengi zamanla değişen gürültü. gain(t, f), her an için frekans eğrisini verir."""
    count, size = int(round(length * RATE)), 4 * hop
    starts = np.round(np.linspace(0, count, count // hop, endpoint=False) if loop
                      else np.arange(-3 * hop, count, hop)).astype(int)
    shape = np.broadcast_to(gain((starts[:, None] + size / 2) / RATE, np.fft.rfftfreq(size, 1 / RATE)[None, :]),
                            (len(starts), size // 2 + 1))
    spectra = shape * (rng.normal(size=shape.shape) + 1j * rng.normal(size=shape.shape))
    frames = np.fft.irfft(spectra, size) * np.hanning(size + 1)[:-1] * np.sqrt(size / 3)
    out = np.zeros(count)
    for start, frame in zip(starts, frames):
        put(out, frame, start / RATE, loop)
    return out


def bump(f, center, width):
    """Frekans ekseninde yumuşak tepe; width oktav cinsinden."""
    return np.exp(-(np.log2(np.maximum(f, 1.0) / center) / width) ** 2)


def taps(rng, length, hits, contact=0.001, rough=0.4, loop=False):
    """Vuruşlar: [(an, güç), ...]. contact değme süresidir, uzadıkça vuruş yumuşar."""
    out = np.zeros(int(round(length * RATE)))
    for at, power in hits:
        size = max(5, int(contact * rng.uniform(0.85, 1.2) * RATE))
        pulse = np.hanning(size + 2)[1:-1]
        put(out, power * pulse / pulse.sum() * (1 + rough * rng.normal(size=size)), at, loop)
    return out


def vary(rng, modes, amount=0.05):
    """Aynı cismin biraz farklı kopyası; her vuruş aynı duyulmasın."""
    shift = rng.uniform(1 - amount, 1 + amount)
    return [(freq * shift * rng.uniform(0.985, 1.015), power * rng.uniform(0.7, 1.25), decay * rng.uniform(0.85, 1.2))
            for freq, power, decay in modes]


def grain(rng, bottom, top, count, power, decay):
    """Cismin sayısız küçük kipi: aralığa rastgele serpilir, tizler çabuk söner. Sese doku ve gerçeklik katar."""
    return [(freq, power * rng.uniform(0.3, 1.0) * rng.choice([-1, 1]), decay * (bottom / freq) ** 0.6 * rng.uniform(0.6, 1.4))
            for freq in np.exp(rng.uniform(np.log(bottom), np.log(top), count))]


def knock(rng, length, modes, hits=((0.0005, 1.0),), contact=0.001, rough=0.4, amount=0.05, snap=0.0, loop=False):
    """Vurulan cisim. snap, değme anındaki kısacık hışırtının kiplere oranı."""
    out = apply(taps(rng, length, hits, contact, rough, loop), body(vary(rng, modes, amount)), loop=loop)
    if snap:
        burst = hiss(rng, 0.02, low(6500), high(1300)) * np.exp(-seconds(0.02) / 0.0028)
        scale = snap * np.abs(out).max() / max(power for _, power in hits) / 2.5
        for at, power in hits:
            put(out, power * scale * burst, at, loop)
    return out if loop else out * np.clip((length - seconds(length)) / (0.25 * length), 0, 1)


ROOM = None


def room(x, wet=0.15, loop=False):
    """Küçük, eşyalı bir odanın yankısı: ilk yansımalar ve çabuk sönen kuyruk. wet, yankının kuru sese oranı."""
    global ROOM
    if ROOM is None:
        rng, t = np.random.default_rng(11), seconds(0.42)
        ROOM = 0.5 * rng.normal(size=len(t)) * np.exp(-t / 0.055) * np.clip((t - 0.006) / 0.018, 0, 1)
        for at in (0.0031, 0.0049, 0.0067, 0.0094, 0.0128, 0.0171, 0.0232, 0.0305):
            ROOM[int(at * RATE)] += 9 * rng.choice([-1, 1]) * np.exp(-at / 0.016)
        ROOM = apply(ROOM, low(3600, 0.6), high(160))
        ROOM /= np.sqrt((ROOM ** 2).sum())
    count = len(x)
    size = count if loop else 1 << int(np.ceil(np.log2(count + len(ROOM))))
    echo = np.zeros(size)
    put(echo, ROOM, 0, True)
    return x + wet * np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(echo), size)[:count]


def hertz(note):
    return 440 * 2 ** ((note - 69) / 12)


# --- Saat, görev ve menü ---------------------------------------------------------------------------------------------

def chime(rng, note, length=1.2, soft=0.0006):
    """Çelesta: keçeli çekiç, çelik çubuk, altında ahşap kutu."""
    freq = hertz(note)
    decay = 0.42 * (880 / freq) ** 0.6
    bar = [(freq, 1.0, decay), (freq * 1.0025, 0.3, decay * 1.3), (freq * 2.0, 0.09, decay * 0.5),
           (freq * 2.756, 0.16, decay * 0.2), (freq * 5.404, 0.05, decay * 0.07)]
    hit = apply(taps(rng, length, [(0.0005, 1.0)], soft, 0.3), body(bar))
    return hit + 0.10 * apply(taps(rng, length, [(0.0005, 1.0)], 0.0015),
                              body([(210, 1, 0.03), (430, 0.8, 0.02), (760, 0.5, 0.01)]))


def tune(rng, length, notes, **options):
    """[(an, nota, güç), ...] -> çelesta ezgisi."""
    out = np.zeros(int(round(length * RATE)))
    for at, note, power in notes:
        put(out, power * chime(rng, note, length - at, **options), at)
    return out


def watch_beep(rng, i):
    """Kol saatinin küçük hoparlörü: tatlı "dıt dıt"."""
    out, freq = np.zeros(int(0.35 * RATE)), hertz(89)
    for at in (0.003, 0.148):
        t = seconds(0.19)
        shape = curve(t, (0, 0), (0.007, 1.0), (0.055, 0.70), (0.085, 0.14), (0.19, 0))
        put(out, shape * (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 1.004 * t)
                          + 0.20 * np.sin(4 * np.pi * freq * t + 0.5) + 0.08 * np.sin(6 * np.pi * freq * t)), at)
        put(out, 0.5 * knock(rng, 0.1, [(freq * 2.76, 0.6, 0.012), (870, 0.5, 0.010)] + grain(rng, 900, 6000, 12, 0.25, 0.006),
                             contact=0.0002), at)
    return room(out, 0.14)


def watch_buzz(rng, i):
    """Bilekte dönen dengesiz ağırlık: her turda bir vuruş kasayı ve kayışı titretir."""
    t = seconds(0.70)
    power = curve(t, (0.005, 0), (0.045, 1), (0.25, 0.92), (0.30, 0)) + curve(t, (0.37, 0), (0.41, 1), (0.60, 0.92), (0.655, 0))
    turn = np.cumsum(95 + 72 * np.sqrt(np.clip(power, 0, 1))) / RATE
    push = np.exp(45 * (np.cos(2 * np.pi * turn) - 1)) + 0.4 * np.exp(60 * (np.cos(2 * np.pi * turn + 2.4) - 1))
    push *= power ** 1.5 * (1 + 0.3 * hiss(rng, 0.70, low(90)))
    case = [(185, 0.8, 0.010), (335, 0.9, 0.007), (520, 0.8, 0.005), (890, 0.6, 0.0035), (1480, 0.4, 0.002), (2300, 0.2, 0.0015)]
    return room(apply(push, high(130), body(case + grain(rng, 700, 4500, 14, 0.12, 0.002))), 0.10)


def quest_step(rng, i):
    freq = hertz(77)
    return room(knock(rng, 0.30, [(freq, 1.0, 0.060), (freq * 2.0, 0.22, 0.03), (freq * 2.76, 0.25, 0.014),
                                  (freq * 5.4, 0.12, 0.006),
                                  (262, 0.8, 0.022), (524, 0.5, 0.014)] + grain(rng, 900, 6000, 16, 0.12, 0.008),
                      contact=0.0004, amount=0.0), 0.16)


def quest_done(rng, i):
    """Oyunun ana ezgisinin ilk üç notası, sonra eve dönüş."""
    out = tune(rng, 1.70, [(0.00, 77, 0.70), (0.095, 81, 0.75), (0.19, 86, 0.95), (0.345, 84, 0.80),
                           (0.50, 89, 1.10), (0.505, 81, 0.45), (0.51, 77, 0.40)])
    for at, note, power in ((0.0, 53, 0.5), (0.50, 53, 0.7), (0.50, 60, 0.4)):
        freq = hertz(note)
        put(out, power * knock(rng, 0.9, [(freq, 1.2, 0.20), (freq * 2, 0.6, 0.12), (freq * 3, 0.35, 0.08), (freq * 4, 0.2, 0.05)],
                               contact=0.002, amount=0.0), at)
    return room(out, 0.2)


def quest_new(rng, i):
    """Açılan kâğıt, ardından birkaç yıldız pırıltısı."""
    flick = painted(rng, 0.34, lambda t, f: curve(t, (0, 0), (0.05, 1), (0.10, 0.25), (0.15, 0.6), (0.33, 0))
                    * bump(f, curve(t, (0, 900), (0.08, 2600), (0.33, 1500)), 0.9))
    flick *= 1 + 0.6 * hiss(rng, 0.34, band(45, 0.8))
    out = tune(rng, 1.15, [(0.15, 84, 0.50), (0.235, 89, 0.55), (0.30, 93, 0.42), (0.40, 96, 0.34)], soft=0.00035)
    put(out, 0.45 * flick, 0)
    return room(out, 0.22)


def keys(rng, i):
    """Halkaya takılı eski, iri anahtarların şıngırtısı."""
    out = np.zeros(int(1.0 * RATE))
    for at, power in ((0.001, 0.9), (0.048, 0.5), (0.080, 0.35), (0.121, 0.8), (0.150, 0.3), (0.205, 0.55), (0.236, 0.25),
                      (0.281, 0.6), (0.330, 0.3), (0.372, 0.4), (0.455, 0.25), (0.560, 0.14)):
        base = 1230 * rng.choice([0.86, 1.0, 1.17])
        key = [(base, 0.5, 0.12), (base * 1.58, 1.0, 0.14), (base * 2.24, 0.8, 0.11), (base * 2.92, 0.7, 0.08),
               (base * 3.7, 0.45, 0.05),
               (base * 4.6, 0.3, 0.035), (610, 0.5, 0.010)] + grain(rng, 2000, 8000, 10, 0.18, 0.05)
        put(out, power * knock(rng, 0.5, key, contact=0.0002, amount=0.02), at)
    return room(out, 0.2)


def button(rng, i):
    """Parlak düğme: tahtada küçük bir tık, sonra iki notalık pırıltı."""
    first, second = ((84, 89), (86, 93))[i]
    out = tune(rng, 0.85, [(0.045, first, 0.6), (0.125, second, 0.8), (0.13, second - 12, 0.25)], soft=0.0003)
    put(out, 0.6 * knock(rng, 0.2, [(940, 1, 0.009), (1870, 0.7, 0.006), (2950, 0.45, 0.004), (410, 0.6, 0.014)]
                         + grain(rng, 1500, 7000, 14, 0.25, 0.005), contact=0.0003), 0)
    return room(out, 0.18)


BRASS = [(780, 0.6, 0.030), (1420, 1.0, 0.045), (2380, 0.8, 0.035), (3650, 0.5, 0.022), (5200, 0.3, 0.012)]
PLANK = [(118, 1.0, 0.050), (205, 0.9, 0.040), (390, 0.7, 0.026), (690, 0.45, 0.016), (1150, 0.25, 0.010)]


def padlock(rng, i):
    """Asma kilit: yay atar, kanca açılır, kilit tahtaya düşer ve bir kez seker."""
    out = np.zeros(int(1.15 * RATE))
    put(out, 0.60 * knock(rng, 0.3, BRASS + grain(rng, 1500, 7000, 14, 0.25, 0.012), contact=0.0003, snap=0.2), 0)
    put(out, 1.00 * knock(rng, 0.3, BRASS + grain(rng, 1500, 7000, 14, 0.25, 0.012), contact=0.0003, snap=0.2), 0.072)
    fall = 0.40 + 0.03 * i
    for at, power in ((fall, 1.0), (fall + 0.145, 0.42), (fall + 0.215, 0.18), (fall + 0.255, 0.08)):
        put(out, power * 1.2 * knock(rng, 0.4, PLANK + grain(rng, 300, 2500, 16, 0.25, 0.018), contact=0.0012, amount=0.08,
                                     snap=0.15), at)
        put(out, power * 0.65 * knock(rng, 0.4, BRASS + grain(rng, 1500, 7000, 14, 0.25, 0.010), contact=0.0005, amount=0.08), at)
    return room(out, 0.2)


def shutter(rng, i):
    """Eski fotoğraf makinesi: ayna kalkar, perde açılır, perde kapanır; yayı bir an tınlar."""
    out = np.zeros(int(0.55 * RATE))
    click = [(620, 0.8, 0.011), (1180, 1.0, 0.010), (2050, 0.8, 0.007), (3300, 0.5, 0.005), (240, 0.6, 0.018)]
    for at, power, contact in ((0.001, 0.75, 0.0006), (0.012, 0.35, 0.0004), (0.062, 1.0, 0.0004), (0.071, 0.4, 0.0003),
                               (0.150, 0.85, 0.0005), (0.163, 0.3, 0.0004)):
        put(out, power * knock(rng, 0.25, click + grain(rng, 900, 7000, 18, 0.3, 0.007), contact=contact, amount=0.12, snap=0.3),
            at)
    put(out, 0.30 * knock(rng, 0.4, [(1650, 1, 0.045), (2470, 0.6, 0.03)], contact=0.0004), 0.062)
    slide = painted(rng, 0.10, lambda t, f: curve(t, (0, 0), (0.03, 1), (0.10, 0)) * bump(f, 2200, 0.8))
    put(out, 0.12 * slide, 0.066)
    return room(out, 0.16)


def menu_pick(rng, i):
    out = np.zeros(int(0.42 * RATE))
    for at, note, power in ((0.001, 72, 0.7), (0.068, 77, 1.0)):
        freq = hertz(note)
        put(out, power * knock(rng, 0.35, [(freq, 1.0, 0.065), (freq * 3.93, 0.22, 0.012), (freq * 0.5, 0.35, 0.03)]
                               + grain(rng, 800, 5000, 12, 0.10, 0.006), contact=0.0007, amount=0.0), at)
    return room(out, 0.14)


def menu_move(rng, i):
    return room(knock(rng, 0.16, [(587, 1.0, 0.018), (1190, 0.35, 0.009), (290, 0.7, 0.016)]
                      + grain(rng, 900, 5000, 12, 0.10, 0.004),
                      contact=0.0006, amount=0.0), 0.12)


# --- Ev --------------------------------------------------------------------------------------------------------------

def creak(rng, length, rate, power, modes, loop=False, contact=0.0004):
    """Gıcırtı: tahta takılır, gerilir, kurtulur. rate saniyedeki kurtuluş sayısı, power gücü; ikisi de (an, değer) noktaları."""
    t = seconds(length)
    speed = curve(t, *rate) * (1 + 0.05 * hiss(rng, length, low(14), loop=loop))
    hits = np.flatnonzero(np.diff(np.floor(np.cumsum(speed) / RATE))) / RATE
    strength = curve(hits, *power)
    keep = strength > 0.001
    hits, strength = hits[keep], strength[keep] * np.exp(rng.normal(0, 0.35, keep.sum()))
    hits = hits + rng.normal(0, 0.05, len(hits)) / curve(hits, *rate)
    return apply(taps(rng, length, zip(hits, strength), contact, 0.5, loop), body(modes), loop=loop)


LATCH = [(310, 0.9, 0.018), (640, 0.9, 0.014), (1240, 0.9, 0.010), (2150, 0.6, 0.008), (3400, 0.35, 0.005)]


def door_open(rng, i):
    """Kol iner, dil çekilir, kapı yerinden ayrılıp hafifçe gıcırdar."""
    length = 1.30
    out = np.zeros(int(length * RATE))
    put(out, 0.8 * knock(rng, 0.2, LATCH + grain(rng, 900, 6000, 16, 0.25, 0.007), contact=0.0003, snap=0.2), 0)
    put(out, 0.55 * knock(rng, 0.2, LATCH + grain(rng, 900, 6000, 16, 0.25, 0.007), contact=0.0003, snap=0.2), 0.085)
    put(out, 0.8 * knock(rng, 0.3, [(92, 1, 0.045), (168, 0.8, 0.032), (290, 0.5, 0.02)], contact=0.004), 0.115)
    rate, power = (([(0.2, 60), (0.45, 118), (0.7, 86), (0.95, 150), (1.15, 105)],
                    [(0.18, 0), (0.30, 0.7), (0.52, 0.35), (0.62, 0.2), (0.85, 0.9), (1.02, 0.45), (1.16, 0)]),
                   ([(0.2, 95), (0.5, 170), (0.8, 128), (1.15, 74)],
                    [(0.18, 0), (0.34, 0.55), (0.55, 0.9), (0.72, 0.3), (0.9, 0.5), (1.15, 0)]))[i]
    hinge = [(430, 0.7, 0.011), (735, 1.0, 0.009), (1090, 0.9, 0.007), (1590, 0.7, 0.005), (2240, 0.4, 0.004), (3100, 0.2, 0.003)]
    out += 0.42 * creak(rng, length, rate, power, vary(rng, hinge) + grain(rng, 500, 4000, 14, 0.2, 0.006))
    return room(out, 0.2)


def door_close(rng, i):
    """Kapı kasaya oturur: tok bir gümleme, mandal, kasada kısa bir titreme."""
    out = 1.5 * knock(rng, 0.75, [(78, 1.0, 0.060), (134, 1.0, 0.050), (228, 0.8, 0.034), (371, 0.55, 0.024), (618, 0.4, 0.015),
                                  (1010, 0.25, 0.009)]
                      + grain(rng, 250, 3000, 22, 0.22, 0.016), contact=0.003)
    put(out, 0.6 * knock(rng, 0.2, LATCH + grain(rng, 900, 6000, 16, 0.25, 0.007), contact=0.0003, snap=0.2), 0.024)
    put(out, 0.30 * knock(rng, 0.2, LATCH, contact=0.0005), 0.061)
    rattle = [(0.03 + 0.03 * k + rng.uniform(0, 0.012), 0.35 * 0.55 ** k) for k in range(4)]
    out += knock(rng, 0.75, PLANK, rattle, contact=0.0012)
    put(out, 0.10 * hiss(rng, 0.25, low(170), high(60)) * np.exp(-seconds(0.25) / 0.05), 0.004)
    return room(out, 0.26)


def scratch(rng, i):
    """Döşemeli ahşaba geçen dört tırnak: iplikler tek tek takılıp bırakır."""
    length = 0.46
    t = seconds(length)
    end = rng.uniform(0.26, 0.34)
    stroke = [(0, 0), (0.018, 1.0), (end * 0.55, 0.8), (end, 0)]
    out = np.zeros_like(t)
    cloth = [(560, 0.7, 0.005), (980, 1.0, 0.004), (1620, 1.0, 0.003), (2450, 0.8, 0.0022), (3500, 0.6, 0.0016),
             (5000, 0.35, 0.0012)]
    for claw in range(4):
        speed = curve(t, (0, 170), (end * 0.4, 430), (end, 230)) * rng.uniform(0.8, 1.2)
        hits = np.flatnonzero(np.diff(np.floor(np.cumsum(speed) / RATE))) / RATE
        hits = hits + rng.normal(0, 0.0008, len(hits))
        power = curve(hits - 0.006 * claw, *stroke) * np.exp(rng.normal(0, 0.55, len(hits)))
        out += apply(taps(rng, length, zip(hits, power), 0.0003, 0.6), body(vary(rng, cloth, 0.12)))
    rub = painted(rng, length, lambda t, f: curve(t, *stroke) * bump(f, curve(t, (0, 1100), (end * 0.5, 2100), (end, 1300)), 1.0))
    out = out / np.abs(out).max() + 0.16 * rub
    out += 0.5 * knock(rng, length, [(112, 1, 0.022), (205, 0.8, 0.018), (360, 0.5, 0.012)], contact=0.004)
    return room(out, 0.12)


def wall_clock(rng, i):
    """Tik ve tak: her vuruş üç küçük parçadan oluşur (dişli düşer, kilitlenir, çatal iter); ahşap kasa tınlatır."""
    out = np.zeros(2 * RATE)
    case = [(188, 0.8, 0.038), (322, 1.0, 0.032), (508, 0.8, 0.024), (826, 0.6, 0.015), (1340, 0.4, 0.009)]
    gear = [(1720, 0.5, 0.016), (2630, 0.45, 0.012), (3900, 0.3, 0.007), (5300, 0.15, 0.004)]
    for at, size, power in ((0.25, 1.0, 1.0), (1.25, 0.87, 0.9)):
        modes = [(freq * size, gain, decay) for freq, gain, decay in case + gear + grain(rng, 600, 5000, 14, 0.12, 0.008)]
        put(out, power * knock(rng, 0.6, modes, ((0.0005, 1.0), (0.0068, 0.45), (0.0142, 0.25)), contact=0.0005, amount=0.0), at,
            True)
    return room(out, 0.22, True)


def scattered(rng, length, count, power=0.6):
    """Rastgele anlarda, gücü çok değişen vuruşlar: çok sayıda zayıf, az sayıda güçlü; hiçbiri tek başına sivrilmez."""
    return list(zip(rng.uniform(0, length, count), np.exp(np.minimum(rng.normal(-1, power, count), -1 + 1.6 * power))))


def stove(rng, i):
    """Dökme demir soba: içeride uğuldayan ateş, küme küme çıtırtı, ara sıra patlayan odun."""
    length = 8.0
    slow = np.clip(1 + 0.32 * hiss(rng, length, low(0.7), loop=True), 0.3, 2)
    roar = hiss(rng, length, low(190), high(70), loop=True) * slow * (1 + 0.28 * hiss(rng, length, low(8), loop=True))
    draft = hiss(rng, length, low(1500), high(420), loop=True) * slow ** 2
    small, big = scattered(rng, length, 130, 0.9), scattered(rng, length, 9, 0.4)
    for start in rng.uniform(0, length, 14):
        gaps = np.cumsum(rng.exponential(0.024, rng.integers(4, 13)))
        small += [(start + gap, 0.8 * np.exp(rng.normal(-1, 0.7)) * np.exp(-gap / 0.12)) for gap in gaps]
    out = 0.075 * roar + 0.016 * draft
    for hits, modes, contact in ((small[::3], [(1450, 1, 0.0022), (2300, 0.8, 0.0016), (760, 0.6, 0.004)], 0.0003),
                                 (small[1::3], [(2050, 1, 0.0016), (3300, 0.8, 0.0011), (1100, 0.6, 0.003)], 0.0002),
                                 (small[2::3], [(980, 1, 0.0032), (1750, 0.8, 0.0022), (520, 0.7, 0.006)], 0.0004),
                                 (big, [(165, 1.2, 0.022), (340, 1.0, 0.014), (720, 0.9, 0.008), (1500, 0.6, 0.004),
                                        (2600, 0.3, 0.002)], 0.0008)):
        out += 0.55 * apply(taps(rng, length, hits, contact, 0.6, True), body(modes), loop=True)
    iron = body([(395, 0.0016, 0.020), (655, 0.0012, 0.016), (1080, 0.0007, 0.010)], direct=1.0)
    return room(apply(out, iron, loop=True), 0.2, True)


def bubble(freq, rise=0.1, ring=1.0):
    """Suda titreşen hava kabarcığı. Küçük olan tiz ve kısadır; yüzeye yaklaştıkça perdesi 'rise' oranında yükselir."""
    radius = 3 / freq
    damping = (0.13 / radius + 0.0072 * radius ** -1.5) / ring
    t = seconds(min(0.3, 6 / damping))
    climb = rise * (t - (1 - np.exp(-damping * t)) / damping)
    return np.sin(2 * np.pi * freq * (t + climb)) * np.exp(-damping * t) * (1 - np.exp(-t * freq * 1.5))


SINK = [(228, 0.004, 0.012), (415, 0.004, 0.010), (672, 0.003, 0.007)]


def tap_water(rng, i):
    """Musluktan evyeye akan su: binlerce küçük kabarcık ve ince bir hışırtı."""
    length = 4.0
    out = np.zeros(int(length * RATE))
    for at, freq in zip(rng.uniform(0, length, 1500), 1050 * np.exp(rng.normal(0, 0.50, 1500))):
        put(out, rng.uniform(0.1, 1) ** 2 * (900 / freq) ** 0.5 * bubble(freq, rng.uniform(0.04, 0.25)), at, True)
    out = out / out.std()
    out += 0.50 * hiss(rng, length, low(4200, 0.6), high(900, 0.6), loop=True) * (1 + 0.12 * hiss(rng, length, low(6), loop=True))
    out += 0.22 * hiss(rng, length, low(420), high(140), loop=True)
    return room(apply(out, body(SINK, direct=1.0), loop=True), 0.2, True)


def splash(rng, i):
    """Suya düşen pati: şap, köpüren kabarcıklar, geri düşen damlalar."""
    length = 0.95
    out = np.zeros(int(length * RATE))
    slap = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.007, 1), (0.05, 0.42), (0.16, 0.12), (0.5, 0))
                   * bump(f, curve(t, (0, 480), (0.05, 1300), (0.3, 2300)), 1.35))
    count = 64
    for at, freq in zip(rng.exponential(0.11, count) + 0.008, 640 * np.exp(rng.normal(0, 0.45, count))):
        put(out, np.exp(-at / 0.22) * rng.uniform(0.2, 1) ** 1.5 * bubble(freq, rng.uniform(0.1, 0.4), 1.5), at)
    for at in rng.uniform(0.22, 0.75, 13):
        put(out, 0.32 * np.exp(-at / 0.5) * rng.uniform(0.3, 1) * bubble(rng.uniform(1100, 2700), 0.25, 1.6), at)
    out = 0.9 * out / np.abs(out).max() + 0.55 * slap
    out += 0.8 * knock(rng, length, [(135, 1, 0.03), (240, 0.8, 0.024), (420, 0.5, 0.014)], contact=0.005)
    return room(out, 0.2)


def foam(rng, i):
    """Sönen köpük: binlerce minicik kabarcık, altında yumuşak bir fışırtı."""
    length = 3.0
    out = 0.25 * hiss(rng, length, low(3400, 0.6), high(1300, 0.6), loop=True)
    for modes, count in (([(1500, 1, 0.0016), (2300, 0.5, 0.0010)], 900), ([(2200, 1, 0.0012), (3500, 0.5, 0.0008)], 1100),
                         ([(3100, 1, 0.0009), (4600, 0.5, 0.0006)], 1000), ([(850, 1, 0.0030), (1400, 0.5, 0.0018)], 260)):
        part = apply(taps(rng, length, scattered(rng, length, count, 0.7), 0.0003, 0.4, True), body(modes), loop=True)
        out += 0.6 * part / part.std()
    return out * (1 + 0.10 * hiss(rng, length, low(2.5), loop=True))


def gong(freq, power=1.0):
    """Zil çanağı: birbirine çok yakın ikiz kipler hafifçe dalgalanır."""
    return [(freq, power, 0.34), (freq * 1.004, 0.6 * power, 0.30), (freq * 2.83, 0.42 * power, 0.14),
            (freq * 2.845, 0.25 * power, 0.12),
            (freq * 5.42, 0.12 * power, 0.05)]


def alarm(rng, i):
    """Çift çanlı çalar saat: tokmak iki çana sırayla vurur."""
    length, strikes = 1.0, 16
    hits = [(k / strikes + rng.uniform(-0.0012, 0.0012), rng.uniform(0.8, 1.1)) for k in range(strikes)]
    out = apply(taps(rng, length, hits[::2], 0.00035, 0.3, True), body(gong(932)), loop=True)
    out += apply(taps(rng, length, hits[1::2], 0.00035, 0.3, True), body(gong(1109, 0.9)), loop=True)
    case = [(330, 0.8, 0.014), (610, 0.8, 0.010), (1020, 0.6, 0.006)] + grain(rng, 900, 5000, 12, 0.2, 0.005)
    out += 0.7 * apply(taps(rng, length, hits, 0.0005, 0.5, True), body(case), loop=True)
    return room(apply(out, low(4200, 0.6), loop=True), 0.2, True)


def telephone(rng, i):
    """Çevirmeli telefonun zili. İlki tek uzun, ikincisi iki kısa çalar."""
    rings = ((0.0, 1.05),) if i == 0 else ((0.0, 0.42), (0.60, 0.42))
    length = 1.95
    out = np.zeros(int(length * RATE))
    for start, span in rings:
        count = int(span * 38)
        hits = [(start + 0.002 + k / 38 + rng.uniform(-0.001, 0.001), rng.uniform(0.75, 1.1) * min(1, 0.5 + k / 5))
                for k in range(count)]
        out += apply(taps(rng, length, hits[::2], 0.0003, 0.3), body(gong(1047)))
        out += apply(taps(rng, length, hits[1::2], 0.0003, 0.3), body(gong(1319, 0.9)))
        case = [(270, 0.7, 0.014), (540, 0.7, 0.010), (980, 0.5, 0.006)] + grain(rng, 900, 5000, 12, 0.2, 0.005)
        out += 0.5 * apply(taps(rng, length, hits, 0.0005, 0.5), body(case))
    return room(apply(out, low(4600, 0.6)), 0.24)


def reed(rng, note, length, strengths, attack=0.03):
    """Dilli çalgı: üst seslerinin gücü verilen, hafifçe titreyen uzun nota."""
    t = seconds(length)
    turn = 2 * np.pi * np.cumsum(hertz(note) * (1 + 0.004 * np.sin(2 * np.pi * 5.2 * t + rng.uniform(0, 6)))) / RATE
    shape = curve(t, (0, 0), (attack, 1), (max(attack + 0.01, length - 0.05), 0.75), (length, 0))
    return shape * sum(power * np.sin((k + 1) * turn + k) for k, power in enumerate(strengths) if power)


def radio(rng, i):
    """Eski radyo: cızırtı içinden gelen, ana ezginin valse dönmüş hali."""
    length, beat, start = 4.0, 0.302, 0.16
    clarinet, box = [1, 0.10, 0.55, 0.08, 0.28, 0.05, 0.12], [1, 0.8, 0.6, 0.45, 0.3, 0.2, 0.12, 0.08]
    music = np.zeros(int(length * RATE))
    for at, span, note in ((0, 1, 65), (1, 1, 69), (2, 1, 74), (3, 0.5, 73), (3.5, 0.5, 74), (4, 2, 69), (6, 2, 70), (8, 1, 67),
                           (9, 3, 72)):
        put(music, reed(rng, note, span * beat * 0.96, clarinet), start + at * beat)
    for bar, (root, chord) in enumerate(((41, (57, 60, 65)), (38, (57, 60, 65)), (43, (58, 62, 65)), (48, (58, 60, 64)))):
        put(music, 0.7 * reed(rng, root, beat * 0.8, [0.6, 1, 0.8, 0.5, 0.3], 0.015), start + bar * 3 * beat)
        for step in (1, 2):
            for note in chord:
                put(music, 0.16 * reed(rng, note, beat * 0.55, box, 0.015), start + (bar * 3 + step) * beat)
    t = seconds(length)
    speaker = (high(420, 0.9), low(2700, 0.9), body([(640, 0.0025, 0.004), (1150, 0.0035, 0.003), (2050, 0.0020, 0.002)],
                                                    direct=1.0))
    music = apply(music / np.abs(music).max(), *speaker)
    music = np.tanh(1.8 * music / np.abs(music).max()) * curve(t, (0.05, 0.1), (0.35, 1), (3.7, 1), (3.95, 0))
    fade = 1 + 0.25 * hiss(rng, length, low(3))
    noise = hiss(rng, length, low(3000, 0.6), high(700, 0.6)) * curve(t, (0, 0), (0.02, 1.0), (0.4, 0.40), (3.4, 0.34), (3.8, 0.8),
                                                                      (3.99, 0))
    crackle = apply(taps(rng, length, scattered(rng, length, 150, 0.8), 0.0002, 0.5),
                    body([(1300, 1, 0.0012), (2300, 0.7, 0.0009)]))
    return room(0.8 * music * fade + 0.075 * noise + 0.35 * crackle * curve(t, (0, 1), (0.5, 0.6), (3.7, 1), (3.99, 0)), 0.15)


def unroll(rng, i):
    """Yere açılan kâğıt rulosu: rulo hızlanıp yavaşlar, her turda kâğıt bir kez çarpar."""
    length = 1.15
    t = seconds(length)
    turn = np.cumsum(curve(t, (0, 5), (0.35, 13 + i), (1.0, 6))) / RATE
    flap = 0.30 + np.exp(4 * (np.cos(2 * np.pi * turn) - 1)) + 0.5 * np.exp(6 * (np.cos(2 * np.pi * turn + 2.2) - 1))
    shape = curve(t, (0, 0), (0.06, 0.8), (0.35, 1), (0.8, 0.55), (1.12, 0))
    paper = painted(rng, length, lambda t, f: bump(f, curve(t, (0, 1500), (0.35, 2700), (1.1, 1700)), 1.25))
    crinkle = apply(taps(rng, length, scattered(rng, length, 170, 0.8), 0.0002, 0.6),
                    body([(1900, 1, 0.0014), (3100, 0.8, 0.001), (4600, 0.4, 0.0007)]))
    out = (0.55 * paper + 1.6 * crinkle) * flap * shape
    hits = np.flatnonzero(np.diff(np.floor(turn))) / RATE
    out += 0.35 * apply(taps(rng, length, zip(hits, curve(hits, (0, 0.4), (0.35, 1), (1.1, 0.2))), 0.004),
                        body([(170, 1, 0.022), (310, 0.7, 0.016), (560, 0.4, 0.010)]))
    return room(out, 0.12)


def feathers(rng, i):
    """Yastık patlar: yumuşak bir pof, ardından havada süzülen tüyler."""
    length = 0.85
    out = 1.7 * knock(rng, length, [(74, 1, 0.055), (126, 0.8, 0.042), (208, 0.45, 0.030), (330, 0.25, 0.02)], contact=0.008,
                      amount=0.08)
    puff = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.014, 1), (0.07, 0.42), (0.22, 0.10), (0.5, 0))
                   * bump(f, curve(t, (0, 850), (0.12, 480), (0.5, 380)), 1.4))
    wing = sum(curve(seconds(length), (at, 0), (at + 0.045, 1), (at + 0.12, 0)) * rng.uniform(0.3, 1)
               for at in rng.uniform(0.06, 0.62, 9))
    float_ = painted(rng, length, lambda t, f: bump(f, 1900, 0.9)) * wing * curve(seconds(length), (0, 1), (0.25, 0.7), (0.8, 0))
    return room(0.75 * out + 1.0 * puff + 0.12 * float_, 0.16)


def flour(rng, i):
    """Un çuvalı devrilir: ağır bir pıf ve havaya kalkan ince toz."""
    length = 1.25
    out = 0.9 * knock(rng, length, [(66, 1, 0.06), (112, 0.8, 0.045), (190, 0.4, 0.03)], contact=0.010)
    puff = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.030, 1), (0.13, 0.5), (0.40, 0.14), (0.9, 0))
                   * bump(f, curve(t, (0, 620), (0.2, 900), (0.8, 600)), 1.5))
    dust = painted(rng, length, lambda t, f: curve(t, (0.02, 0), (0.12, 1), (0.45, 0.5), (1.2, 0)) * bump(f, 3300, 0.8))
    dust *= 1 + 0.35 * hiss(rng, length, low(40))
    return room(out + 0.8 * puff + 0.13 * dust, 0.18)


def squish(rng, i):
    """Reçele basan pati: yapışkan bir vıcık, kalkarken küçük bir emme sesi."""
    length = 0.42
    out = 0.5 * knock(rng, length, [(150, 1, 0.022), (270, 0.8, 0.016), (460, 0.4, 0.01)], contact=0.006)
    top = rng.uniform(950, 1300)

    def color(t, f):
        """Reçel ağız gibi açılıp kapanır: rengi bir pesleşir, bir tizleşir."""
        smack = curve(t, (0, 0), (0.018, 1), (0.06, 0.35), (0.10, 0.8), (0.17, 0))
        return (smack * bump(f, curve(t, (0, 420), (0.05, top), (0.09, 560), (0.17, top * 1.25)), 0.33)
                + 0.35 * curve(t, (0, 0), (0.02, 1), (0.16, 0)) * bump(f, 2300, 0.6))

    out += 0.75 * painted(rng, length, color, hop=128)
    for at in np.sort(rng.uniform(0.012, 0.20, 11)):
        put(out, rng.uniform(0.15, 0.5) * bubble(rng.uniform(420, 1500), rng.uniform(0.2, 0.6), 1.3), at)
    lift = rng.uniform(0.21, 0.25)
    put(out, 0.75 * bubble(rng.uniform(430, 560), 0.85, 1.5), lift)
    put(out, 0.30 * bubble(rng.uniform(900, 1200), 0.5, 1.2), lift + 0.014)
    return room(out, 0.10)


def bite(rng, i):
    """Pastadan bir ısırık: diş kremaya ve gevrek kata girer, ardından iki yumuşak çiğneme."""
    length = 0.72
    out = np.zeros(int(length * RATE))
    crumb = [(430, 0.8, 0.008), (820, 1, 0.006), (1420, 0.8, 0.004), (2350, 0.5, 0.0028), (3600, 0.25, 0.002)]
    teeth = np.concatenate([rng.normal(0.022, 0.010, 11), rng.normal(0.105, 0.014, 9)]).clip(0.002)
    hits = [(at, rng.uniform(0.3, 1)) for at in teeth]
    out += 0.8 * apply(taps(rng, length, hits, 0.0006, 0.6), body(crumb + grain(rng, 500, 5000, 12, 0.3, 0.004)))
    out += 0.7 * knock(rng, length, [(125, 1, 0.022), (235, 0.8, 0.016)], ((0.004, 0.7), (0.108, 1.0)), contact=0.005)
    for at, power in ((0.0, 1.0), (0.085, 0.9), (0.27 + 0.02 * i, 0.55), (0.45 + 0.02 * i, 0.42)):
        chew = painted(rng, 0.15, lambda t, f: curve(t, (0, 0), (0.03, 1), (0.14, 0))
                       * bump(f, curve(t, (0, 700), (0.07, 1250), (0.14, 560)), 0.7), hop=128)
        put(out, 0.30 * power * chew, at)
    for at in (0.36 + 0.02 * i, 0.53 + 0.02 * i):
        put(out, 0.16 * bubble(rng.uniform(700, 950), 0.4, 1.2), at)
    return room(out, 0.10)


def plastic_hit(rng, i):
    """İçi boş, hafif plastik."""
    shell = [(410, 0.7, 0.020), (690, 1.0, 0.017), (1140, 1.0, 0.014), (1790, 0.8, 0.010), (2740, 0.6, 0.007), (4100, 0.3, 0.004)]
    out = knock(rng, 0.30, shell + grain(rng, 700, 6000, 26, 0.28, 0.010), contact=0.0005, amount=0.09, snap=0.15)
    put(out, 0.28 * knock(rng, 0.2, shell, contact=0.0005, amount=0.09), rng.uniform(0.035, 0.055))
    return room(out, 0.13)


def pop(rng, i):
    """Patlayan balon; kulağı yormayacak kadar tok."""
    out = knock(rng, 0.45, [(165, 1.0, 0.024), (310, 0.9, 0.017), (590, 0.7, 0.011), (1080, 0.5, 0.007), (1900, 0.35, 0.004),
                            (3100, 0.2, 0.003)], contact=0.0007, amount=0.0)
    air = painted(rng, 0.45, lambda t, f: curve(t, (0, 0), (0.004, 1), (0.025, 0.35), (0.09, 0.06), (0.2, 0)) * bump(f, 1100, 1.6),
                  hop=128)
    flap = knock(rng, 0.45, [(420, 0.8, 0.010), (890, 0.7, 0.006), (1700, 0.4, 0.003)],
                 ((0.045, 0.30), (0.078, 0.20), (0.118, 0.12)), contact=0.0012)
    return room(1.2 * out + 0.55 * air + flap, 0.24)


def windup(rng, i):
    """Kurmalı oyuncak: anahtar iki kez çevrilir, sonra yay boşalırken dişliler tıkırdayarak yavaşlar."""
    length = 2.7
    out = np.zeros(int(length * RATE))
    teeth = [(720, 0.7, 0.010), (1310, 1.0, 0.009), (2060, 0.8, 0.007), (3150, 0.5, 0.005),
             (300, 0.6, 0.014)] + grain(rng, 900, 6500, 18, 0.25, 0.006)
    for start in (-0.045, 0.42):
        steps = start + np.cumsum(1 / curve(np.arange(9) / 9, (0, 20), (0.5, 29), (1, 21)))
        out += apply(taps(rng, length, [(at, rng.uniform(0.7, 1) * (0.7 + 0.04 * k)) for k, at in enumerate(steps)], 0.0004),
                     body(teeth))
    t = seconds(length)
    turn = np.cumsum(curve(t, (0.95, 46), (1.6, 40), (2.45, 15), (2.6, 9))) / RATE
    hits = np.flatnonzero(np.diff(np.floor(turn))) / RATE
    hits = hits[(hits > 0.97) & (hits < 2.56)]
    out += 0.55 * apply(taps(rng, length, [(at, rng.uniform(0.5, 1) * curve(at, (0.95, 0.5), (1.05, 1), (2.3, 0.8), (2.6, 0.4)))
                                           for at in hits], 0.0005),
                        body([(freq * 0.82, gain, decay) for freq, gain, decay in teeth]))
    whirr = np.sin(2 * np.pi * turn * 6) + 0.6 * np.sin(2 * np.pi * turn * 12 + 1) + 0.4 * np.sin(2 * np.pi * turn * 18)
    out += 0.030 * whirr * (1 + 0.3 * hiss(rng, length, low(30))) * curve(t, (0.95, 0), (1.05, 1), (2.2, 0.5), (2.55, 0))
    return room(out, 0.15)


def leaves(rng, i):
    """Saksı bitkisine sürtünmek: birbirine değen yapraklar."""
    length = 0.80
    t = seconds(length)
    shape = sum(curve(t, (at, 0), (at + rng.uniform(0.008, 0.03), 1), (at + rng.uniform(0.05, 0.12), 0)) * rng.uniform(0.25, 1)
                for at in np.concatenate([rng.uniform(0.0, 0.30, 13), rng.uniform(0.28, 0.62, 8)]))
    rustle = painted(rng, length, lambda t, f: bump(f, curve(t, (0, 2100), (0.2, 3100), (0.75, 2300)), 0.95), hop=128) * shape
    touch = apply(taps(rng, length, [(at, power) for at, power in scattered(rng, 0.6, 90, 0.8)], 0.0003, 0.6),
                  body([(980, 0.8, 0.003), (1900, 1, 0.0018), (3300, 0.7, 0.0011), (5200, 0.4, 0.0008)]))
    return room(0.30 * rustle + 1.3 * touch * curve(t, (0, 1), (0.35, 0.8), (0.7, 0)), 0.14)


def pendulum_stop(rng, i):
    """Sarkaca asılan kedi: iki yorgun tik tak, sarkaç kasaya çarpar, içerideki gong boğuk boğuk tınlar."""
    out = np.zeros(int(2.1 * RATE))
    case = [(150, 1.0, 0.045), (262, 1.0, 0.036), (415, 0.8, 0.026), (730, 0.5, 0.015), (1250, 0.3, 0.009)]
    for at, power in ((0.0, 0.40), (0.34, 0.30)):
        put(out, power * knock(rng, 0.4, case + grain(rng, 900, 5000, 12, 0.2, 0.008), ((0.0005, 1), (0.007, 0.4)), contact=0.0006),
            at)
    put(out, 1.3 * knock(rng, 0.6, case + grain(rng, 300, 3000, 20, 0.25, 0.018), ((0.0005, 1.0), (0.062, 0.45), (0.105, 0.2)),
                         contact=0.002), 0.62)
    rod = [(196, 0.60, 0.42), (197.6, 0.16, 0.38), (520, 0.42, 0.30), (1005, 0.22, 0.18), (1640, 0.10, 0.09)]
    put(out, 0.55 * knock(rng, 1.45, rod, contact=0.0025, amount=0.0), 0.625)
    return room(out, 0.24)


def confetti(rng, i):
    """Konfeti: kâğıt külahtan yumuşak bir pat, sonra süzülen kâğıtlar."""
    length = 1.6
    t = seconds(length)
    out = 1.1 * knock(rng, length, [(190, 1, 0.022), (360, 0.9, 0.016), (690, 0.7, 0.010), (1250, 0.45, 0.006), (2200, 0.3, 0.004)],
                      contact=0.0008)
    burst = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.006, 1), (0.05, 0.35), (0.25, 0.05), (0.5, 0))
                    * bump(f, 1500, 1.4))
    drops = zip(rng.exponential(0.34, 320), np.exp(rng.normal(-1, 0.7, 320)))
    fall = apply(taps(rng, length, [(0.05 + at, power) for at, power in drops], 0.0003, 0.6),
                 body([(1700, 0.8, 0.0022), (2600, 1, 0.0016), (3900, 0.7, 0.0011), (5600, 0.35, 0.0008)]))
    flutter = painted(rng, length, lambda t, f: curve(t, (0.02, 0), (0.12, 1), (0.6, 0.4), (1.5, 0))
                      * bump(f, 2900, 0.9)) * (1 + 0.5 * hiss(rng, length, band(17, 1.0)))
    return room(out + 0.45 * burst + (0.85 * fall + 0.09 * flutter) * curve(t, (0, 1), (0.8, 0.7), (1.55, 0)), 0.2)


def rocking_chair(rng, i):
    """Sallanan sandalye: öne giderken bir gıcırtı, arkaya giderken daha pes bir başkası, altında ayakların yuvarlanışı."""
    length = 2.6
    wood = [(255, 0.8, 0.016), (440, 1.0, 0.013), (715, 0.9, 0.010), (1120, 0.6, 0.007), (1750, 0.35, 0.004), (2600, 0.15, 0.003)]
    front = creak(rng, length, [(0.2, 38), (0.5, 82), (0.85, 55), (1.05, 40)],
                  [(0.16, 0), (0.42, 1.0), (0.62, 0.35), (0.78, 0.6), (1.0, 0)],
                  wood + grain(rng, 400, 3000, 12, 0.15, 0.008), True, 0.0007)
    back = creak(rng, length, [(1.45, 60), (1.75, 41), (2.1, 58), (2.3, 44)],
                 [(1.45, 0), (1.66, 0.7), (1.88, 0.25), (2.05, 0.45), (2.27, 0)],
                 [(freq * 0.84, gain, decay) for freq, gain, decay in wood], True, 0.0008)
    t = seconds(length)
    roll = hiss(rng, length, low(150), high(60), loop=True) * (0.15 + np.sin(2 * np.pi * t / length) ** 2)
    turn = knock(rng, length, [(140, 1, 0.03), (260, 0.7, 0.02), (520, 0.3, 0.012)], ((1.22, 0.30), (2.50, 0.24)), contact=0.004,
                 loop=True)
    return room(front + back + 0.030 * roll + turn, 0.2, True)


def needles(rng, i):
    """Örgü şişleri: birbirine değen iki ince çubuk, arada yünün sürtünmesi."""
    length = 0.50
    out = np.zeros(int(length * RATE))
    rod = [(1180, 0.7, 0.012), (1960, 1.0, 0.013), (3080, 0.8, 0.010), (4450, 0.45, 0.006),
           (420, 0.5, 0.010)] + grain(rng, 1500, 7000, 10, 0.2, 0.006)
    at = 0.0
    for power in rng.permutation([1.0, 0.6, 0.75, 0.4][:3 + i % 2]):
        put(out, power * knock(rng, 0.2, rod, contact=0.0003, amount=0.07), at)
        at += rng.uniform(0.075, 0.135)
    yarn = painted(rng, 0.30, lambda t, f: curve(t, (0, 0), (0.09, 1), (0.28, 0)) * bump(f, 1500, 0.8))
    put(out, 0.055 * yarn, 0.06)
    return room(out, 0.13)


# --- Kedi ------------------------------------------------------------------------------------------------------------

def purr(rng, i):
    """Mırlama: gırtlak saniyede yaklaşık 25 kez açılıp kapanır. Nefes verirken pes ve dolgun, alırken biraz tiz ve hışırtılı."""
    length, breath = 4.8, 2.4
    t = seconds(length)
    out_breath = sum(curve(t, (s + 0.05, 0), (s + 0.22, 1), (s + 0.95, 0.85), (s + 1.24, 0)) for s in (0, breath))
    in_breath = sum(curve(t, (s + 1.30, 0), (s + 1.42, 1), (s + 2.05, 0.9), (s + 2.36, 0)) for s in (0, breath))
    speed = 25.6 * out_breath + 23.4 * in_breath + 24.5 * (1 - np.clip(out_breath + in_breath, 0, 1))
    speed = speed * (1 + 0.012 * hiss(rng, length, low(5), loop=True))
    turn = np.cumsum(speed) / RATE
    turn *= round(turn[-1]) / turn[-1]                     # döngü tam sayıda vuruşta biter
    hits = np.flatnonzero(np.diff(np.floor(turn + 1e-9))) / RATE
    hits = hits + rng.normal(0, 0.0009, len(hits))
    power = np.exp(rng.normal(0, 0.14, len(hits)))
    level_out, level_in = (np.interp(hits, t, level) for level in (out_breath, in_breath))
    chest = [(92, 0.8, 0.012), (170, 0.9, 0.011), (290, 1.0, 0.009), (460, 1.0, 0.006), (770, 0.8, 0.004), (1260, 0.55, 0.0025),
             (2100, 0.30, 0.0015)]
    out = apply(taps(rng, length, zip(hits, power * level_out), 0.0016, 0.7, True), body(chest), loop=True)
    out += 0.85 * apply(taps(rng, length, zip(hits + 0.018, 0.5 * power * level_out), 0.0022, 0.7, True), body(chest[:5]),
                        loop=True)
    out += 0.95 * apply(taps(rng, length, zip(hits, power * level_in), 0.0011, 0.8, True),
                        body([(freq * 1.17, gain, decay) for freq, gain, decay in chest]), loop=True)
    gate = 0.35 + 0.65 * np.exp(2.5 * (np.cos(2 * np.pi * turn - 0.5) - 1))
    air = painted(rng, length, lambda t, f: bump(f, 820, 1.1) + 0.45 * bump(f, 2300, 0.8), True)
    out = out / out.std() + 0.16 * air / air.std() * gate * (0.8 * out_breath + 1.5 * in_breath)
    return room(out, 0.12, True)


def hiss_cat(rng, i):
    """Tıslama: ağız açılır, dilin üstünden üflenen hava; tükürüklü, kısa bir titreme."""
    length = 0.80
    t = seconds(length)
    mouth = curve(t, (0, 0), (0.035, 1), (0.16, 0.85), (0.42, 0.45), (0.72, 0))
    air = painted(rng, length, lambda t, f: 0.55 * bump(f, curve(t, (0, 1100), (0.06, 1750), (0.7, 1400)), 0.55)
                  + 1.0 * bump(f, curve(t, (0, 2600), (0.08, 3700), (0.7, 3000)), 0.55)
                  + 0.32 * bump(f, 6000, 0.45) + 0.25 * bump(f, 620, 0.7))
    spit = 1 + 0.35 * hiss(rng, length, band(38, 0.7)) * curve(t, (0, 1), (0.3, 0.8), (0.7, 0.2))
    return room(air * mouth * np.clip(spit, 0.1, 2.2), 0.14)


def lick(rng, i):
    """Pütürlü dil: üç yumuşak sürtünme, sonunda ıslak bir şapırtı."""
    length = 0.80
    out = np.zeros(int(length * RATE))
    for at, power in ((0.0, 0.85), (0.235 + 0.015 * i, 1.0), (0.475 - 0.01 * i, 0.8)):
        rasp = painted(rng, 0.17, lambda t, f: curve(t, (0, 0), (0.045, 1), (0.10, 0.7), (0.155, 0))
                       * bump(f, curve(t, (0, 850), (0.12, 2300)), 0.75), hop=128)
        rasp *= 1 + 0.5 * hiss(rng, 0.17, band(85, 1.0))
        put(out, 0.5 * power * rasp, at)
        put(out, 0.55 * power * bubble(rng.uniform(850, 1250), 0.5, 1.1), at + 0.135)
        put(out, 0.35 * power * knock(rng, 0.1, [(320, 1, 0.012), (610, 0.7, 0.008), (1400, 0.4, 0.003)], contact=0.002), at + 0.13)
    return room(out, 0.10)


# --- Konuşma sentezi -------------------------------------------------------------------------------------------------

# harf -> (biçimlendiriciler, genişlikleri, ses gücü, nefes, patlama merkezi). Biçimlendiricisi olmayan harf sonrakininkini alır.
LETTERS = {
    "a": ((830, 1430, 2700, 3850), (110, 120, 190, 300), 1.00, 0.0, 0),
    "e": ((590, 2050, 2800, 3900), (90, 120, 190, 300), 1.00, 0.0, 0),
    "ı": ((470, 1560, 2650, 3800), (85, 120, 190, 300), 0.95, 0.0, 0),
    "i": ((350, 2450, 3100, 3950), (70, 130, 220, 320), 0.90, 0.0, 0),
    "o": ((540, 1000, 2650, 3750), (90, 110, 200, 300), 0.95, 0.0, 0),
    "ö": ((500, 1620, 2450, 3700), (85, 120, 190, 300), 0.95, 0.0, 0),
    "u": ((380, 900, 2550, 3700), (75, 110, 200, 300), 0.90, 0.0, 0),
    "ü": ((350, 1850, 2450, 3700), (70, 120, 190, 300), 0.90, 0.0, 0),
    "m": ((275, 1120, 2150, 3400), (70, 260, 330, 420), 0.42, 0.0, 0),
    "n": ((285, 1550, 2450, 3500), (70, 260, 330, 420), 0.42, 0.0, 0),
    "l": ((390, 1400, 2750, 3700), (90, 170, 260, 380), 0.55, 0.0, 0),
    "y": ((330, 2350, 3000, 3900), (75, 140, 240, 340), 0.62, 0.0, 0),
    "v": ((360, 1000, 2300, 3600), (90, 190, 280, 380), 0.45, 0.12, 0),
    "r": ((430, 1480, 2050, 3500), (100, 180, 260, 380), 0.38, 0.0, 0),
    "b": ((260, 850, 2250, 3500), (90, 200, 300, 400), 0.10, 0.0, 750),
    "d": ((270, 1750, 2650, 3700), (90, 200, 300, 400), 0.10, 0.0, 3000),
    "g": ((270, 2050, 2500, 3600), (90, 200, 300, 400), 0.09, 0.0, 1900),
    "p": ((300, 850, 2250, 3500), (100, 200, 300, 400), 0.0, 0.25, 800),
    "t": ((300, 1750, 2650, 3700), (100, 200, 300, 400), 0.0, 0.25, 3300),
    "k": ((300, 1950, 2500, 3600), (100, 200, 300, 400), 0.0, 0.25, 1900),
    "h": (None, None, 0.12, 1.0, 0),
    "-": (None, None, 0.0, 0.0, 0),
}
STEP = 0.0025                                              # biçimlendiriciler bu aralıkla hesaplanır, arası doldurulur


def smooth(steps, span, mode="edge"):
    """Basamakları yumuşatır; ağız bir harften ötekine kayarak geçer."""
    size = max(3, int(span / STEP) | 1)
    window = np.hanning(size + 2)[1:-1]
    padded = np.pad(steps, [(size // 2, size // 2)] + [(0, 0)] * (steps.ndim - 1), mode=mode)
    if steps.ndim == 1:
        return np.convolve(padded, window / window.sum(), "valid")
    return np.stack([np.convolve(column, window / window.sum(), "valid") for column in padded.T], axis=1)


def voice(rng, length, pitch, level, formants, widths, breath, *, tremor=0.0, wander=0.006, rough=0.0, tilt=4200, noise_floor=0.10):
    """Gırtlak + ağız. pitch, level, breath birer dizi (STEP aralıklı); formants ve widths (an, sayı) tabloları."""
    t, frames = seconds(length), np.arange(len(pitch)) * STEP
    shake = tremor * np.sin(2 * np.pi * np.cumsum(5.4 + 0.5 * hiss(rng, length, low(1.5))) / RATE + rng.uniform(0, 6))
    tone = np.interp(t, frames, pitch) * (1 + shake + wander * hiss(rng, length, low(28)))
    turn = 2 * np.pi * np.cumsum(tone) / RATE
    tone = np.interp(frames, t, tone)

    def mouth(f, at):
        """at anlarındaki ağız boşluğunun f frekanslarındaki kazancı."""
        out = 1.0
        for column in range(formants.shape[1]):
            center, width = (np.interp(at, frames, table[:, column]) for table in (formants, widths))
            out = out / (1 - (f / center) ** 2 + 1j * f * width / center ** 2)
        for center, width in ((5900, 650), (7000, 850), (8200, 1100)):    # üstteki değişmeyen tepeler; olmazsa ses boğuklaşır
            out = out / (1 - (f / center) ** 2 + 1j * f * width / center ** 2)
        return out

    out = np.zeros_like(t)
    around, step = np.exp(1j * turn), np.ones(len(t), complex)
    for k in range(1, int(8500 / tone.min()) + 1):
        step = step * around
        f = k * tone
        opening = tone * 0.85                               # gırtlağın kendi tepesi: ilk üst sesler dolgun, tizler yumuşak
        source = np.conj((f / opening) / (1 - (f / opening) ** 2 + 1j * f / (opening * 1.1))) / (1 + 1j * f / tilt)
        gain = source * mouth(f, frames) * level * np.clip((8500 - f) / 2000, 0, 1)
        out += np.interp(t, frames, gain.real) * step.real - np.interp(t, frames, gain.imag) * step.imag
    if rough:                                               # çatallanan ses: her ikinci titreşim biraz zayıf
        out *= 1 - rough * (0.5 + 0.5 * np.cos(turn / 2)) * (1 + 0.4 * hiss(rng, length, low(20)))
    out *= 1 + 0.05 * hiss(rng, length, low(35))
    air = painted(rng, length, lambda at, f: np.abs(mouth(f, at)) * (f / 1000) ** 0.5 / (1 + (f / 6500) ** 2), hop=128)
    flow = np.interp(t, frames, np.maximum(noise_floor * level, 0) + breath)
    return out + 0.38 * air * flow * (1 + 0.5 * np.cos(turn) * np.interp(t, frames, np.clip(level, 0, 1)))


def speak(rng, sounds, pitch, tract=1.07, accent=(), glide=0.055, tail=0.05, **options):
    """Harflerden anlamsız heceler. sounds: [(harf, süre), ...]; pitch ve accent (yükseklik): [(an, değer), ...]."""
    length = sum(span for _, span in sounds) + tail
    count = int(np.ceil(length / STEP)) + 2
    formants, widths = np.zeros((count, 5)), np.zeros((count, 5))
    level, breath = np.zeros(count), np.zeros(count)
    bursts, at, index = [], 0.0, 0
    for order, (letter, span) in enumerate(sounds):
        shape, wide, power, air, burst = LETTERS[letter]
        near = order
        while shape is None:                                # h ve sus: ağız sonraki (yoksa önceki) harfin biçimini alır
            near = near + 1 if near + 1 < len(sounds) and near >= order else (order - 1 if near >= order else near - 1)
            shape, wide = LETTERS[sounds[near][0]][:2]
        end = int(round((at + span) / STEP))
        formants[index:], widths[index:] = np.log(np.array(shape + (4700,)) * tract), wide + (450,)
        level[index:end], breath[index:end] = power, air
        at, index = at + span, end
        if burst:
            bursts.append((at, burst * tract, 1.0 if letter in "ptk" else 0.55))
    frames = np.arange(count) * STEP
    onset = curve(frames, (0, 0), (0.016, 1))              # ses sıfırdan açılır, başında tıkırtı kalmaz
    level, breath = onset * smooth(level, 0.022, "constant"), onset * smooth(breath, 0.022, "constant")
    if accent:
        level, breath = level * curve(frames, *accent), breath * curve(frames, *accent)
    out = voice(rng, length, curve(frames, *pitch), level, np.exp(smooth(formants, glide)), smooth(widths, glide), breath,
                **options)
    for moment, center, power in bursts:
        puff = painted(rng, 0.030, lambda t, f: curve(t, (0, 0), (0.003, 1), (0.010, 0.35), (0.026, 0)) * bump(f, center, 0.75),
                       hop=64)
        put(out, 0.55 * power * puff, moment - 0.004)
    return out


def duck(rng, i):
    """Lastik ördek: sıkınca "vak", bırakınca içine hava dolarken küçücük bir "ik"."""
    length, top = 0.50, (610, 540, 690)[i]
    frames = np.arange(int(np.ceil(length / STEP)) + 2) * STEP
    pitch = curve(frames, (0, top * 0.70), (0.035, top), (0.11, top * 0.94), (0.19, top * 0.62), (0.265, top * 1.20),
                  (0.33, top * 1.42), (0.39, top * 1.3))
    level = curve(frames, (0, 0), (0.012, 1), (0.10, 0.85),
                  (0.185, 0)) + 0.26 * curve(frames, (0.262, 0), (0.285, 1), (0.32, 0.7), (0.375, 0))
    first = curve(frames, (0, 720), (0.05, 1180), (0.18, 760), (0.27, 900), (0.38, 900))
    formants = np.stack([first, first * 1.95, np.full(len(frames), 3500.0)], axis=1)
    out = voice(rng, length, pitch, level, formants, np.tile((170, 260, 420), (len(frames), 1)), 0.05 * level, wander=0.010,
                rough=0.12, tilt=3200, noise_floor=0.12)
    return room(apply(out, high(300)), 0.12)


# --- Pamuk Nine ------------------------------------------------------------------------------------------------------

def nine(rng, sounds, pitch, wet=0.12, **options):
    """Yaşlı, tatlı, biraz titrek kadın sesi."""
    settings = {"tremor": 0.014, "wander": 0.007, "tilt": 4600, "noise_floor": 0.13, **options}
    return room(apply(speak(rng, sounds, pitch, **settings), high(150)), wet)


def nine_talk(rng, i):
    """Anlamsız heceler; oyun bunları art arda çalıp cümle kurar."""
    sounds, pitch = (
        ([("b", 0.028), ("a", 0.090)], [(0, 268), (0.06, 292), (0.12, 262)]),
        ([("n", 0.042), ("i", 0.088)], [(0, 262), (0.08, 300), (0.13, 306)]),
        ([("m", 0.045), ("ö", 0.098)], [(0, 285), (0.08, 276), (0.145, 244)]),
        ([("y", 0.040), ("u", 0.085)], [(0, 300), (0.06, 284), (0.125, 258)]),
        ([("l", 0.040), ("a", 0.095)], [(0, 256), (0.07, 284), (0.135, 272)]),
        ([("d", 0.026), ("ı", 0.078)], [(0, 272), (0.05, 282), (0.105, 270)]),
        ([("g", 0.028), ("e", 0.066), ("l", 0.045)], [(0, 290), (0.055, 306), (0.14, 262)]),
        ([("h", 0.036), ("o", 0.095)], [(0, 292), (0.065, 312), (0.13, 250)]),
        ([("m", 0.038), ("ı", 0.060), ("n", 0.052)], [(0, 252), (0.07, 270), (0.15, 296)]),
        ([("v", 0.035), ("e", 0.068), ("y", 0.050)], [(0, 278), (0.065, 300), (0.155, 248)]),
    )[i]
    return nine(rng, sounds, pitch, 0.08, glide=0.046, tail=0.040)


def nine_hmm(rng, i):
    """Önce soran bir "hımm?", sonra düşünen bir "hmmm"."""
    if i == 0:
        return nine(rng, [("h", 0.05), ("ı", 0.09), ("m", 0.36)], [(0, 246), (0.18, 236), (0.34, 276), (0.50, 322)],
                    accent=[(0, 1), (0.16, 1), (0.38, 1.5), (0.52, 0.6)])
    return nine(rng, [("h", 0.04), ("m", 0.62)], [(0, 262), (0.16, 286), (0.36, 248), (0.66, 232)],
                accent=[(0, 1), (0.18, 1.7), (0.45, 1.3), (0.66, 0.5)])


def nine_surprise(rng, i):
    sounds, pitch, accent = (
        ([("a", 0.34)], [(0, 268), (0.09, 366), (0.20, 340), (0.35, 262)], [(0, 0.4), (0.06, 1.2), (0.2, 1), (0.34, 0.3)]),
        ([("o", 0.42)], [(0, 262), (0.12, 335), (0.26, 372), (0.42, 300)], [(0, 0.4), (0.08, 1), (0.28, 1.1), (0.42, 0.3)]),
        ([("a", 0.10), ("h", 0.045), ("a", 0.30)], [(0, 290), (0.08, 316), (0.16, 330), (0.26, 384), (0.45, 270)],
         [(0, 0.5), (0.05, 0.9), (0.14, 0.8), (0.22, 1.2), (0.45, 0.3)]),
    )[i]
    return nine(rng, sounds, pitch, 0.16, accent=accent, tilt=6000, noise_floor=0.15, tremor=0.016)


def nine_angry(rng, i):
    """Söylenme: hızlı, homurdanan heceler. Üçüncüsü "cık cık cık"."""
    if i == 2:
        out = np.zeros(int(1.05 * RATE))
        for at, power in ((0.0, 0.8), (0.235, 1.0), (0.47, 0.9)):
            put(out, power * knock(rng, 0.16, [(1150, 0.8, 0.006), (1880, 1.0, 0.007), (2950, 0.6, 0.004), (4300, 0.25, 0.002),
                                               (520, 0.4, 0.008)],
                                   ((0.0005, 1.0), (0.0055, 0.45), (0.013, 0.2)), contact=0.0004), at)
        out = out / np.abs(out).max() * 0.75
        grunt = nine(rng, [("h", 0.045), ("ı", 0.08), ("m", 0.13)], [(0, 268), (0.10, 282), (0.26, 236)], 0.12, tilt=5500, rough=0.18)
        put(out, 0.9 * grunt * np.clip((len(grunt) - np.arange(len(grunt))) / (0.03 * RATE), 0, 1), 0.70)
        return out
    sounds, pitch = (
        ([("m", 0.05), ("ı", 0.07), ("d", 0.03), ("ı", 0.065), ("b", 0.03), ("ı", 0.065), ("d", 0.03), ("ı", 0.07), ("g", 0.03),
          ("ı", 0.12)],
         [(0, 246), (0.10, 276), (0.2, 252), (0.3, 270), (0.4, 246), (0.56, 226)]),
        ([("h", 0.04), ("e", 0.09), ("y", 0.045), ("h", 0.03), ("e", 0.10), ("y", 0.05), ("b", 0.03), ("u", 0.07), ("n", 0.05),
          ("e", 0.13)],
         [(0, 292), (0.08, 326), (0.18, 268), (0.26, 318), (0.38, 262), (0.48, 276), (0.64, 232)]),
        None,
        ([("o", 0.10), ("f", 0.0), ("h", 0.09), ("n", 0.045), ("e", 0.07), ("d", 0.03), ("i", 0.06), ("r", 0.025), ("b", 0.035),
          ("u", 0.13)],
         [(0, 312), (0.10, 268), (0.22, 262), (0.32, 288), (0.44, 256), (0.60, 230)]),
    )[i]
    sounds = [part for part in sounds if part[1] > 0]
    end = sum(span for _, span in sounds)
    return nine(rng, sounds, pitch, accent=[(0, 0.8), (0.08, 1.1), (end * 0.7, 1.0), (end, 0.7)], tilt=6500, rough=0.20,
                noise_floor=0.10, glide=0.045)


def nine_laugh(rng, i):
    """Kıkırdama: her "hi" bir öncekinden biraz pes ve zayıf."""
    vowel, beats, top = (("i", 6, 336), ("e", 5, 304))[i]
    sounds, pitch, accent, at = [], [], [], 0.0
    for k in range(beats):
        span = 0.062 + 0.006 * k
        sounds += [("h", 0.052 + 0.004 * k), (vowel, span)]
        fall = top * (1 - 0.045 * k)
        pitch += [(at + 0.03, fall * 1.02), (at + 0.052 + span * 0.5, fall), (at + 0.052 + span, fall * 0.88)]
        accent += [(at, 0.9 - 0.11 * k), (at + 0.08, 1.0 - 0.11 * k)]
        at += 0.052 + 0.004 * k + span
    return nine(rng, sounds, pitch, 0.14, accent=accent, noise_floor=0.20, tilt=5000, glide=0.035)


def nine_snore(rng, i):
    """Nefes alırken hafif bir horultu, verirken dudaktan "püff" ve minik bir ıslık."""
    length = 4.0
    t = seconds(length)
    draw = curve(t, (0.15, 0), (0.55, 0.65), (1.35, 1), (1.62, 0))
    turn = np.cumsum(curve(t, (0.15, 27), (0.9, 38), (1.6, 44)) * (1 + 0.05 * hiss(rng, length, low(12)))) / RATE
    hits = np.flatnonzero(np.diff(np.floor(turn))) / RATE
    hits = hits + rng.normal(0, 0.0014, len(hits))
    palate = [(190, 0.8, 0.012), (395, 1.0, 0.009), (720, 0.7, 0.006), (1250, 0.4, 0.004), (2100, 0.18, 0.002)]
    out = apply(taps(rng, length, zip(hits, np.interp(hits, t, draw) * np.exp(rng.normal(0, 0.25, len(hits)))), 0.0018, 0.7),
                body(palate))
    out = out / out.std()
    gate = 0.4 + 0.6 * np.exp(2 * (np.cos(2 * np.pi * turn) - 1))
    out += 0.45 * painted(rng, length, lambda t, f: bump(f, curve(t, (0.2, 650), (1.4, 1050)), 0.9)) * draw * gate
    blow = curve(t, (2.12, 0), (2.17, 1), (2.45, 0.55), (3.15, 0.35), (3.5, 0))
    out += 0.60 * painted(rng, length, lambda t, f: bump(f, curve(t, (2.1, 700), (2.3, 1300), (3.5, 900)), 0.8)) * blow
    for at in (2.125, 2.160, 2.192, 2.232):
        put(out, 2.2 * knock(rng, 0.2, [(170, 1, 0.012), (330, 0.7, 0.009), (640, 0.4, 0.005)], contact=0.004), at)
    whistle = np.cumsum(curve(t, (2.35, 760), (2.6, 930), (3.4, 640)) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))) / RATE
    thin = curve(t, (2.35, 0), (2.62, 1), (3.0, 0.7), (3.42, 0)) * (1 + 0.15 * hiss(rng, length, low(30)))
    out += 0.55 * np.sin(2 * np.pi * whistle) * thin
    return room(out, 0.16, True)


def nine_hum(rng, i):
    """İş yaparken mırıldandığı ezgi: oyunun ana ezgisinin ağır, içli hali. Ağız kapalı, notalar birbirine kayarak bağlanır."""
    beat = 0.60
    song = [(0, 0.5, 60), (0.5, 0.5, 62), (1, 1.5, 65), (2.5, 0.5, 64), (3, 1.0, 62), (4, 1.5, 65), (5.5, 0.5, 67), (6, 1.5, 60),
            (8, 0.5, 62), (8.5, 0.5, 65), (9, 1.5, 67), (10.5, 0.5, 69), (11, 1.0, 67), (12, 1.5, 65), (13.5, 0.5, 62),
            (14, 1.6, 65)]
    length, start = 16 * beat, 0.12
    count = int(np.ceil(length / STEP)) + 2
    frames = np.arange(count) * STEP
    pitch, level = np.full(count, float(hertz(60))), np.zeros(count)
    for at, span, note in song:
        begin, end = start + at * beat, start + (at + span) * beat
        pitch[frames >= begin - 0.03] = hertz(note)
        swell = curve(frames, (begin - 0.02, 0), (begin + 0.09, 1), (max(begin + 0.10, end - 0.10), 0.80), (end + 0.02, 0))
        level = np.maximum(level, swell * (0.85 + 0.15 * (span > 1)))
    pitch = np.exp(smooth(np.log(pitch), 0.11))
    shape, wide = LETTERS["m"][:2]
    formants = np.tile(np.array(shape + (4700,)) * 1.07, (count, 1))
    formants[:, 0] = 300
    out = voice(rng, length, pitch, level, formants, np.tile((260,) + wide[1:] + (450,), (count, 1)), np.zeros(count), tremor=0.011,
                tilt=3500, noise_floor=0.10)
    t, turn_over = seconds(length), start + 7.5 * beat
    inhale = (curve(t, (turn_over + 0.03, 0), (turn_over + 0.15, 1), (turn_over + 0.282, 0))
              + curve(t, (length - 0.36, 0), (length - 0.16, 1), (length - 0.01, 0)))
    breath = painted(rng, length, lambda t, f: bump(f, 1500, 0.9)) * inhale
    return room(apply(out / out.std() + 0.05 * breath, high(150), loop=True), 0.18, True)


def slippers(rng, i):
    """Keçe terlik: topuk yumuşakça basar, taban yerde kısacık sürünür."""
    length = 0.34
    out = 1.3 * knock(rng, length, [(96, 1, 0.028), (168, 0.9, 0.022), (290, 0.5, 0.014), (520, 0.25, 0.008)],
                      ((0.001, 1.0), (rng.uniform(0.050, 0.070), 0.45)),
                      contact=0.005, amount=0.08)
    drag = painted(rng, length, lambda t, f: curve(t, (0.005, 0), (0.035, 0.7), (0.09, 1), (0.21, 0))
                   * bump(f, curve(t, (0, 700), (0.1, 1350), (0.2, 900)), 1.1))
    drag *= 1 + 0.4 * hiss(rng, length, band(60, 0.8))
    return room(out + 0.50 * drag, 0.14)


# --- Lokma -----------------------------------------------------------------------------------------------------------

def underwater(x, wet=0.16):
    """Fanusun içinden gelen ses: cam ve su tizleri yutar, kap hafifçe tınlar."""
    return room(apply(x, low(2600, 0.8), body([(520, 0.003, 0.006), (910, 0.003, 0.005), (1480, 0.002, 0.003)], direct=1.0)), wet)


def blub(rng, vowel, span, pitch, tail=0.07, tract=1.75):
    """Balık hecesi: minik bir ses, başında ve sonunda birer kabarcık."""
    out = speak(rng, [("b", 0.022), (vowel, span), ("b", 0.020)], pitch, tract, glide=0.07, tremor=0.0, wander=0.012, tilt=4500,
                noise_floor=0.06, tail=tail)
    t = seconds(len(out) / RATE)
    out = out / np.abs(out).max() * (1 - 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * 27 * t + rng.uniform(0, 6))))
    put(out, 0.40 * bubble(rng.uniform(480, 640), 0.5, 1.5), 0.004)
    put(out, 0.50 * bubble(rng.uniform(560, 800), 0.75, 1.5), 0.018 + span)
    return out


def fish_talk(rng, i):
    vowel, span, pitch = (("u", 0.080, [(0, 470), (0.07, 560), (0.12, 520)]), ("o", 0.095, [(0, 560), (0.06, 520), (0.13, 430)]),
                          ("a", 0.072, [(0, 500), (0.05, 590), (0.11, 560)]), ("ü", 0.100, [(0, 520), (0.06, 500), (0.14, 600)]),
                          ("ö", 0.080, [(0, 600), (0.06, 530), (0.12, 470)]), ("u", 0.115, [(0, 440), (0.06, 540), (0.15, 450)]),
                          ("e", 0.072, [(0, 540), (0.06, 620), (0.11, 600)]), ("o", 0.066, [(0, 510), (0.05, 480), (0.10, 440)]))[i]
    return underwater(blub(rng, vowel, span, pitch))


def fish_panic(rng, i):
    """Telaş: hızlanan, tizleşen heceler ve fokurtu."""
    out, at = np.zeros(int(1.35 * RATE)), 0.0
    for k, vowel in enumerate(("uouaoeü", "oaouüaeu")[i]):
        base = 480 + 30 * k + rng.uniform(-20, 20)
        put(out, (0.75 + 0.05 * k) * blub(rng, vowel, 0.055, [(0, base), (0.05, base * 1.16), (0.09, base * 1.02)], 0.12), at)
        at += 0.128 - 0.004 * k
    for moment in rng.uniform(0.05, 1.0, 16):
        put(out, rng.uniform(0.15, 0.4) * bubble(rng.uniform(550, 1500), 0.35, 1.4), moment)
    return underwater(out)


def bubbles(rng, i):
    """Yüzeye çıkan bir iki kabarcık."""
    out, at = np.zeros(int(0.60 * RATE)), 0.0
    for size in ((560, 760), (690, 880, 1150), (480, 910, 730, 1240))[i]:
        put(out, rng.uniform(0.6, 1) * (600 / size) ** 0.4 * bubble(size, 0.65, 2.1), at + 0.001)
        at += rng.uniform(0.055, 0.115)
    return underwater(out, 0.14)


# --- Fındık ----------------------------------------------------------------------------------------------------------

MOUSE = {"tract": 1.46, "tremor": 0.0, "wander": 0.008, "tilt": 2600, "noise_floor": 0.13}


def mouse(rng, sounds, pitch, wet=0.08, top=3900, **options):
    """Duvardaki fare: ağzı küçücük, sesi incecik ama yumuşak. Tizleri kısılır ki "cik cik" kulak tırmalamasın."""
    return room(apply(speak(rng, sounds, pitch, **{**MOUSE, **options}), high(330), low(top, 0.62)), wet)


def mouse_talk(rng, i):
    """Anlamsız heceler; oyun bunları art arda çalıp cümle kurar. Hepsi yukarı kıvrılır: Fındık hep heveslidir."""
    sounds, pitch = (
        ([("p", 0.018), ("i", 0.072)], [(0, 560), (0.05, 640), (0.10, 660)]),
        ([("m", 0.030), ("i", 0.070)], [(0, 540), (0.06, 600), (0.11, 676)]),
        ([("n", 0.028), ("u", 0.074)], [(0, 610), (0.05, 590), (0.11, 540)]),
        ([("t", 0.018), ("o", 0.076)], [(0, 600), (0.05, 628), (0.10, 566)]),
        ([("y", 0.030), ("a", 0.074)], [(0, 530), (0.06, 616), (0.11, 600)]),
        ([("l", 0.028), ("ü", 0.072)], [(0, 588), (0.05, 560), (0.105, 640)]),
        ([("p", 0.018), ("e", 0.052), ("y", 0.034)], [(0, 640), (0.05, 612), (0.11, 548)]),
        ([("m", 0.028), ("ı", 0.050), ("n", 0.036)], [(0, 552), (0.05, 584), (0.12, 648)]),
    )[i]
    return mouse(rng, sounds, pitch, 0.06, glide=0.036, tail=0.032)


def mouse_cheer(rng, i):
    """Sevinç: birincisi hoplaya hoplaya "hi-hi-hiii!", ikincisi "yu-huu!"."""
    if i == 0:
        sounds, pitch, accent, at = [], [], [], 0.0
        for span, top, power in ((0.062, 600, 0.8), (0.064, 660, 0.9), (0.200, 740, 1.0)):
            sounds += [("h", 0.044), ("i", span)]
            begin, end = at + 0.044, at + 0.044 + span
            pitch += [(at + 0.02, top * 0.88), (begin + 0.6 * span, top), (end, top * (0.90 if span < 0.1 else 0.84))]
            accent += [(at, 0.6 * power), (begin + 0.018, power)]
            at = end
        return mouse(rng, sounds, pitch, 0.13, 2300, accent=accent + [(at, 0.15)], glide=0.034, tilt=1900, noise_floor=0.10)
    return mouse(rng, [("y", 0.036), ("u", 0.090), ("h", 0.046), ("u", 0.270)],
                 [(0, 520), (0.10, 590), (0.17, 640), (0.27, 748), (0.44, 590)],
                 0.13, 2600, accent=[(0, 0.7), (0.08, 1.0), (0.15, 0.7), (0.23, 1.1), (0.44, 0.15)], glide=0.040, tilt=2100)


def cuckoo(rng, i):
    """Guguklu saatin iki minik düdüğü: körük üfler, ikinci nota üç ses aşağıdadır."""
    out, tune_ = np.zeros(int(0.95 * RATE)), (1.0, 0.985)[i]
    for at, freq, length in ((0.0, 830.6, 0.24), (0.34, 659.3, 0.42)):
        t = seconds(length)
        swell = curve(t, (0, 0), (0.022, 1.0), (length * 0.55, 0.82), (length, 0))
        # Düdük tam otururken perdesi azıcık yükselir.
        turn = 2 * np.pi * np.cumsum(freq * tune_ * curve(t, (0, 0.965), (0.05, 1.0), (length, 0.992))) / RATE
        pipe = np.sin(turn) + 0.22 * np.sin(2 * turn) + 0.10 * np.sin(3 * turn)
        breath = hiss(rng, length, band(freq * 2.0, 2.2))[:len(t)]
        put(out, swell * (pipe + 0.10 * breath), at)
        put(out, knock(rng, 0.05, [(310, 0.5, 0.012), (940, 0.3, 0.007)], contact=0.0008) * 0.35, at)
    return room(out, 0.22)


def wings(rng, i):
    """Uğur böceğinin havalanışı: kapaklar açılır, kanatlar pır pır eder ve uzaklaşır."""
    length = 0.62
    t = seconds(length)
    beat = 2 * np.pi * np.cumsum(curve(t, (0, 62), (0.18, 96), (length, 118)) * (1.0, 1.08)[i]) / RATE
    flap = np.clip(np.sin(beat), 0, 1) ** 1.5
    air = hiss(rng, length, high(900), low(5200))[:len(t)]
    hum = np.sin(beat * 2) + 0.5 * np.sin(beat * 4) + 0.3 * np.sin(beat * 6)
    return curve(t, (0, 0), (0.05, 1.0), (0.32, 0.7), (length, 0)) * (air * flap + 0.35 * hum)


def mouse_door(rng, i):
    """Kalpli kapak: mandalı "tık" der, minicik menteşesi cikler, üstündeki çıngırak iki kez çınlar."""
    length = 0.95
    out = 0.50 * knock(rng, length, [(freq * 1.9, power, decay * 0.6) for freq, power, decay in LATCH]
                       + grain(rng, 1400, 6000, 12, 0.2, 0.005), contact=0.0004, snap=0.12)
    rate, notes = (([(0.03, 150), (0.16, 300), (0.30, 240)], (88, 93)), ([(0.03, 260), (0.14, 190), (0.30, 330)], (91, 86)))[i]
    hinge = [(1150, 0.8, 0.007), (1720, 1.0, 0.006), (2350, 0.6, 0.004), (3100, 0.25, 0.003)]
    out += 0.10 * creak(rng, length, rate, [(0.03, 0), (0.09, 0.8), (0.18, 0.4), (0.24, 0.6), (0.32, 0)], vary(rng, hinge))
    # Çıngırak küçüktür: keçeli tokmak, çabuk sönen iki nota
    for at, note, power in ((0.10, notes[0], 0.34), (0.215, notes[1], 0.26)):
        bell = chime(rng, note, length - at, 0.0012)
        put(out, power * bell * np.exp(-seconds(len(bell) / RATE) / 0.22), at)
    return room(apply(out, low(5200, 0.65)), 0.16)


def rain(rng, i):
    """Verandanın saçağına ve taşlara yağan yağmur; arada oluktan iri damlalar düşer."""
    length = 6.0
    out = hiss(rng, length, low(5200, 0.6), high(700, 0.6), loop=True) * (1 + 0.15 * hiss(rng, length, low(0.8), loop=True))
    out += 0.35 * hiss(rng, length, low(500), high(110), loop=True)
    for modes, count in (([(2600, 1, 0.0010), (4100, 0.5, 0.0007)], 1500), ([(1300, 1, 0.0022), (2100, 0.5, 0.0013)], 500),
                         ([(620, 1, 0.006), (1180, 0.6, 0.004)], 70)):
        part = apply(taps(rng, length, scattered(rng, length, count, 0.8), 0.0003, 0.4, True), body(modes), loop=True)
        out += 0.5 * part / part.std()
    for at in rng.uniform(0, length, 16):
        put(out, 1.8 * rng.uniform(0.3, 1) * bubble(rng.uniform(700, 1700), 0.3, 1.6), at, True)
    return room(out, 0.12, True)


def thunder(rng, i):
    """Uzakta gürleyen gök: yuvarlanarak sönen kalın bir uğultu."""
    length = 5.0
    t = seconds(length)
    roll = 1 + 0.55 * hiss(rng, length, low(5.5), high(1.2))
    out = hiss(rng, length, low(170), high(38)) * curve(t, (0, 0), (0.25, 1), (0.8, 0.62), (1.6, 0.85), (2.9, 0.35), (5.0, 0))
    out += 0.35 * hiss(rng, length, low(520), high(140)) * curve(t, (0, 0), (0.12, 1), (0.6, 0.35), (1.7, 0.4), (3.2, 0))
    return room(out * np.clip(roll, 0.15, 2.4), 0.4)


def applause(rng, i):
    """Nine'nin sevinçle el çırpması: yumuşak avuçların düzensiz şaklaması."""
    length = 1.9
    out = np.zeros(int(length * RATE))
    at = 0.01
    while at < 1.55:
        cup = rng.uniform(780, 1080)
        clap = knock(rng, 0.10, [(cup, 1, 0.0065), (cup * 1.7, 0.7, 0.004), (cup * 2.9, 0.4, 0.0022), (300, 0.5, 0.009)], contact=0.0012)
        put(out, rng.uniform(0.6, 1) * clap, at)
        at += rng.uniform(0.150, 0.195)
    return room(out, 0.3)


def rap(rng, i):
    """Ahşap kapıya vuran yumuşak pati: iki kısa tok ses."""
    out = np.zeros(int(0.6 * RATE))
    for at, power in ((0.005, 0.8), (0.19, 1.0)):
        put(out, power * knock(rng, 0.3, [(128, 1, 0.030), (236, 0.8, 0.022), (410, 0.5, 0.013), (690, 0.25, 0.008)], contact=0.004), at)
    return room(out, 0.25)


def cloth(rng, i):
    """Giyinme: kumaşın iki kısa hışırtısı."""
    length = 0.42
    t = seconds(length)
    rustle = hiss(rng, length, low(5200, 0.8), high(900, 0.8)) * (0.6 + 0.8 * np.abs(hiss(rng, length, low(38))))
    shape = curve(t, (0, 0), (0.035, 1), (0.13, 0.16), (0.18, 0.75), (0.24, 0.6), (0.42, 0))
    return room(rustle * shape, 0.12)


# ad -> (kopya sayısı, üreten işlev, algılanan yükseklik (LUFS, en yüksek 0.4 sn), döngü mü)
SOUNDS = {
    "saat_dit": (1, watch_beep, -27, False),
    "saat_titre": (1, watch_buzz, -27, False),
    "gorev_adim": (1, quest_step, -27, False),
    "gorev_bitti": (1, quest_done, -20, False),
    "gorev_yeni": (1, quest_new, -24, False),
    "anahtar": (1, keys, -22, False),
    "dugme": (2, button, -22, False),
    "kilit": (2, padlock, -21, False),
    "deklansor": (1, shutter, -23, False),
    "menu_sec": (1, menu_pick, -26, False),
    "menu_gez": (1, menu_move, -31, False),
    "kapi_ac": (2, door_open, -23, False),
    "kapi_kapan": (1, door_close, -19, False),
    "tirmala": (4, scratch, -22, False),
    "tiktak": (1, wall_clock, -30, True),
    "soba": (1, stove, -29, True),
    "su_ak": (1, tap_water, -25, True),
    "su_sicra": (2, splash, -21, False),
    "kopuk": (1, foam, -32, True),
    "alarm": (1, alarm, -20, True),
    "telefon": (2, telephone, -20, False),
    "radyo": (1, radio, -23, False),
    "kagit_ac": (2, unroll, -25, False),
    "tuy": (2, feathers, -21, False),
    "un": (1, flour, -23, False),
    "vicik": (4, squish, -23, False),
    "isir": (2, bite, -22, False),
    "plastik_vur": (3, plastic_hit, -26, False),
    "ordek": (3, duck, -19, False),
    "balon": (1, pop, -21.5, False),
    "zemberek": (1, windup, -24, False),
    "yaprak": (2, leaves, -26, False),
    "sarkac_dur": (1, pendulum_stop, -20, False),
    "konfeti": (1, confetti, -22.5, False),
    "gicirda": (1, rocking_chair, -30, True),
    "tikirda": (3, needles, -28, False),
    "mirilti": (1, purr, -25, True),
    "tisla": (1, hiss_cat, -19, False),
    "yala": (2, lick, -28, False),
    "nine_konus": (10, nine_talk, -19, False),
    "nine_hmm": (2, nine_hmm, -20, False),
    "nine_sasir": (3, nine_surprise, -17, False),
    "nine_kizgin": (4, nine_angry, -18, False),
    "nine_gul": (2, nine_laugh, -19, False),
    "nine_horla": (1, nine_snore, -26, True),
    "nine_mirilda": (1, nine_hum, -25, True),
    "nine_adim": (4, slippers, -29, False),
    "lokma_konus": (8, fish_talk, -21, False),
    "lokma_panik": (2, fish_panic, -20, False),
    "findik_konus": (8, mouse_talk, -20.5, False),
    "findik_sevin": (2, mouse_cheer, -20, False),
    "findik_kapi": (2, mouse_door, -26, False),
    "guguk": (2, cuckoo, -20, False),
    "pirpir": (2, wings, -25, False),
    "kabarcik": (3, bubbles, -26, False),
    "yagmur": (1, rain, -25, True),
    "gok": (2, thunder, -21, False),
    "alkis": (2, applause, -22, False),
    "kapi_tikla": (1, rap, -20, False),
    "giy": (3, cloth, -25, False),
}


# --- Düzey eşitleme, denetim ve yazma --------------------------------------------------------------------------------

def loudness(x, loop=False, window=0.4):
    """Kulağın duyarlığına göre (BS.1770 K ağırlığı) en yüksek 0.4 saniyenin yüksekliği, LUFS."""
    def ear(f):
        shelf, rumble = 1j * f / 1681.97, 1j * f / 38.135
        return ((1.5849 * shelf ** 2 + 1.2585 / 0.7072 * shelf + 1) / (shelf ** 2 + shelf / 0.7072 + 1)
                * rumble ** 2 / (rumble ** 2 + rumble / 0.5003 + 1))
    size = int(window * RATE)
    heard = apply(x, ear, loop=loop) if loop else apply(np.pad(x, (0, size)), ear)
    power = np.concatenate([[0], np.cumsum((np.concatenate([heard, heard[:size]]) if loop else heard) ** 2)])
    if len(power) <= size:
        return -0.691 + 10 * np.log10(power[-1] / size + 1e-12)
    return -0.691 + 10 * np.log10((power[size:] - power[:-size]).max() / size + 1e-12)


def finish(x, target, loop):
    """Gürlemeyi ve 9 kHz üstünü alır, uçları yumuşatır, sesi hedef yüksekliğe getirir."""
    x = apply(x, high(45, 0.6), low(9200, 0.54), low(9200, 1.31), loop=loop)
    if not loop:
        rise, fall = int(0.0008 * RATE), min(int(0.030 * RATE), len(x) // 4)
        x[:rise] *= np.sin(np.linspace(0, np.pi / 2, rise)) ** 2
        x[-fall:] *= np.cos(np.linspace(0, np.pi / 2, fall)) ** 2
    else:
        x = x - x.mean()
        # Godot'un sıkıştırıcısı dosyanın ilk birkaç örneğinde kabadır; döngü sessiz başlamıyorsa en sakin yerinden başlatılır.
        calm = np.convolve(np.concatenate([x[-44:], x, x[:44]]) ** 2, np.ones(89) / 89, "valid") ** 0.5
        if calm[0] > 0.02 * np.abs(x).max():
            x = np.roll(x, -int(np.argmin(calm)))
    x = x * 10 ** ((target - loudness(x, loop)) / 20)
    peak = np.abs(x).max()
    return x * 0.89 / peak if peak > 0.89 else x


def write(path, x, loop):
    # Döngünün sonuna başının ilk örnekleri de yazılır: çalar perde değiştirirken bir sonraki örneğe de bakar.
    samples = np.round((np.concatenate([x, x[:64]]) if loop else x) * 32767).astype("<i2").tobytes()
    chunks = [b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, RATE, RATE * 2, 2, 16), b"data" + struct.pack("<I", len(samples))
              + samples]
    if loop:
        chunks.append(b"smpl" + struct.pack("<I9I6I", 60, 0, 0, 1000000000 // RATE, 60, 0, 0, 0, 1, 0, 0, 0, 0, len(x), 0, 0))
    content = b"WAVE" + b"".join(chunks)
    path.write_bytes(b"RIFF" + struct.pack("<I", len(content)) + content)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = Path(arguments[0]), arguments[1:]
    folder.mkdir(parents=True, exist_ok=True)
    for name, (count, build, target, loop) in SOUNDS.items():
        if wanted and name not in wanted:
            continue
        for i in range(count):
            rng = np.random.default_rng(zlib.crc32(f"{name}_{i + 1}".encode()))
            x = finish(build(rng, i), target, loop)
            path = folder / f"{name}_{i + 1}.wav"
            write(path, x, loop)
            print(f"{path.stem:16} {len(x) / RATE:5.2f} sn  tepe {np.abs(x).max():.2f}  {loudness(x, loop):6.1f} LUFS",
                  "döngü" if loop else "")


if __name__ == "__main__":
    main()
