"""Oyunun seslerini hazırlar.

Kısa tıkırtılar (cam, seramik, ahşap, adım...) hesapla üretilir; kırılma ve miyavlamalar gerçek kayıttır,
burada yalnızca baştaki sessizlik kırpılır ve ses düzeyi eşitlenir. Kayıtların kaynağı assets/KAYNAKLAR.csv'de.
Blender yalnızca numpy ve ses okuyucusu içinde hazır geldiği için kullanılır.

Kullanım (kayıtlar klasörü verilmezse yalnızca hesapla üretilenler yazılır):
    blender --background --factory-startup --python tools/blender/make_sounds.py -- assets/audio [kayıtlar_klasörü]
"""

import sys
import wave
from pathlib import Path

import numpy as np

RATE = 44100
rng = np.random.default_rng(7)

# Kayıt -> (çıktı adı, başlangıç, bitiş). Başlangıç sesin duyulduğu andır: kırılma, görüntüyle aynı anda duyulmalı.
RECORDINGS = {
    "0148": ("cam_kir_1", 0.018, 1.80), "1591": ("cam_kir_2", 0.075, 0.95),
    "1643": ("seramik_kir_1", 0.055, 1.30), "1644": ("seramik_kir_2", 0.075, 1.05),
    "1645": ("seramik_kir_3", 0.135, 1.05), "1649": ("seramik_kir_4", 0.045, 1.45),
    "0494": ("miyav_1", 0.045, 0.50), "1473": ("miyav_2", 0.045, 0.92), "1889": ("miyav_3", 1.24, 2.80),
}


def seconds(length):
    return np.arange(int(length * RATE)) / RATE


def ring(length, modes, drive=0.0):
    """Vurulan cismin çınlaması: (frekans, güç, sönme süresi) titreşimlerinin toplamı."""
    t = seconds(length)
    out = np.zeros_like(t)
    for freq, power, decay in modes:
        bend = 1 + drive * np.exp(-t / 0.01)
        out += power * np.exp(-t / decay) * np.sin(2 * np.pi * freq * np.cumsum(bend) / RATE + rng.uniform(0, 0.6))
    return out


def noise(length, low, high, decay=None):
    """low-high arası frekanslarda hışırtı."""
    count = int(length * RATE)
    spectrum = np.fft.rfft(rng.normal(size=count))
    freqs = np.maximum(np.fft.rfftfreq(count, 1 / RATE), 1.0)
    out = np.fft.irfft(spectrum / np.sqrt(1 + (low / freqs) ** 6) / np.sqrt(1 + (freqs / high) ** 6), count)
    out /= np.abs(out).max() + 1e-9
    return out * np.exp(-seconds(length) / decay)[:count] if decay else out


def mixed(*parts):
    out = np.zeros(max(len(part) for part in parts))
    for part in parts:
        out[:len(part)] += part
    return out


def detuned(modes, amount=0.07):
    """Aynı cismin biraz farklı kopyası; her tıkırtı aynı duyulmasın."""
    shift = 1 + rng.uniform(-amount, amount)
    return [(freq * shift * (1 + rng.uniform(-0.02, 0.02)), power * rng.uniform(0.6, 1.2), decay * rng.uniform(0.8, 1.2))
            for freq, power, decay in modes]


def knock(modes, length, click, click_band, click_decay):
    return mixed(ring(length, detuned(modes)), click * noise(length, *click_band, click_decay))


def swish():
    """Havayı yaran pati: hışırtının perdesi önce yükselir, sonra düşer."""
    t = seconds(0.19)
    out = np.zeros_like(t)
    for center, moment in ((650, 0.045), (1050, 0.075), (1500, 0.095), (900, 0.130)):
        out += noise(0.19, center * 0.7, center * 1.4) * np.exp(-((t - moment) / 0.028) ** 2)
    return out


def scrape():
    """Tahtada yavaşça kayan eşya; sonu başına bağlanır, kesintisiz döner."""
    length, fade = 1.8, 0.3
    raw = noise(length + fade, 260, 1500)
    grain = noise(length + fade, 3, 26)
    raw = raw * (0.45 + 0.55 * np.clip(np.abs(grain) * 2.2, 0, 1))
    head, tail = int(length * RATE), int(fade * RATE)
    blend = np.linspace(0, 1, tail)
    out = raw[:head].copy()
    out[:tail] = raw[:tail] * np.sqrt(blend) + raw[head:head + tail] * np.sqrt(1 - blend)
    return out


GLASS = [(2150, 1.0, 0.10), (3420, 0.55, 0.07), (4930, 0.45, 0.05), (6900, 0.25, 0.03), (9300, 0.15, 0.02)]
CERAMIC = [(1180, 1.0, 0.055), (2390, 0.6, 0.045), (3720, 0.45, 0.03), (5350, 0.25, 0.02)]
WOOD = [(210, 0.9, 0.040), (395, 1.0, 0.032), (720, 0.6, 0.020), (1180, 0.35, 0.013), (1900, 0.2, 0.008)]
METAL = [(520, 0.6, 0.10), (1130, 1.0, 0.13), (1840, 0.7, 0.10), (2790, 0.6, 0.09), (4060, 0.4, 0.06), (5900, 0.25, 0.04)]
PAPER = [(125, 1.0, 0.030), (240, 0.5, 0.020)]
SOFT = [(82, 1.0, 0.045), (140, 0.4, 0.030)]

# ad -> (kaç farklı kopya, üreten işlev, en yüksek genlik)
SYNTHS = {
    "cam_vur": (4, lambda: knock(GLASS, 0.42, 0.25, (2500, 9000), 0.004), 0.55),
    "seramik_vur": (4, lambda: knock(CERAMIC, 0.32, 0.35, (900, 5000), 0.006), 0.60),
    "ahsap_vur": (4, lambda: knock(WOOD, 0.26, 0.40, (200, 2200), 0.010), 0.70),
    "metal_vur": (4, lambda: knock(METAL, 0.50, 0.25, (800, 6000), 0.006), 0.50),
    "kagit_vur": (3, lambda: knock(PAPER, 0.22, 0.80, (120, 1500), 0.022), 0.70),
    "yumusak_vur": (3, lambda: knock(SOFT, 0.24, 0.50, (60, 380), 0.035), 0.60),
    "pati_savur": (3, swish, 0.30),
    "pati_vur": (3, lambda: knock([(150, 1.0, 0.022), (260, 0.5, 0.014)], 0.14, 0.60, (150, 1100), 0.014), 0.45),
    "adim": (5, lambda: mixed(knock([(165, 0.8, 0.016)], 0.10, 0.70, (180, 1300), 0.010),
                              0.10 * noise(0.10, 2600, 5200, 0.003)), 0.22),
    "adim_yumusak": (3, lambda: noise(0.10, 70, 420, 0.018), 0.16),
    "inis": (3, lambda: mixed(ring(0.24, detuned([(74, 1.0, 0.055), (128, 0.5, 0.03)]), 0.5), 0.55 * noise(0.24, 90, 700, 0.030)), 0.50),
    "zipla": (2, lambda: noise(0.16, 250, 1300) * np.sin(np.pi * seconds(0.16) / 0.16) ** 2, 0.14),
    "agiz_al": (2, lambda: knock([(230, 1.0, 0.016), (410, 0.5, 0.010)], 0.12, 0.50, (300, 1800), 0.010), 0.35),
    "agiz_birak": (2, lambda: knock([(180, 1.0, 0.014)], 0.10, 0.40, (200, 1100), 0.010), 0.25),
    "surtme": (1, scrape, 0.40),
}


def write(path, samples, peak, fade_out=0.012):
    samples = np.asarray(samples, dtype=np.float64)
    samples = samples / (np.abs(samples).max() + 1e-9) * peak
    if fade_out:
        tail = int(fade_out * RATE)
        samples[-tail:] *= np.linspace(1, 0, tail)
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def cut(path, start, end):
    import aud
    sound = aud.Sound(str(path))
    rate = sound.specs[0]
    data = sound.data()
    data = data.mean(axis=1) if data.ndim > 1 else data
    part = data[int(start * rate):int(end * rate)]
    places = np.arange(int(len(part) * RATE / rate)) * rate / RATE
    part = np.interp(places, np.arange(len(part)), part)
    ramp = int(0.002 * RATE)
    part[:ramp] *= np.linspace(0, 1, ramp)
    return part


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name, (count, build, peak) in SYNTHS.items():
        for i in range(count):
            write(folder / f"{name}_{i + 1}.wav", build(), peak, 0 if name == "surtme" else 0.012)
    if len(arguments) > 1:
        for number, (name, start, end) in RECORDINGS.items():
            source = next(Path(arguments[1]).glob(f"*{number}*"))
            write(folder / f"{name}.wav", cut(source, start, end), 0.80 if "miyav" in name else 0.90, 0.05)
    print("SESLER", len(list(folder.glob("*.wav"))))


main()
