"""Kawaii evin yeni seslerini üretir: oyuncaklar, yeni görevler, 15 yaşındaki Mina ve müzik kutusu.

make_more_sounds.py'nin devamıdır; araçlar (vuruş, hışırtı, konuşma sentezi, oda yankısı) ve yükseklik ayarı oradan
gelir. Burada da kayıt yoktur, her ses hesaplanır:
- Çan, piyano ve çınlamalar: kipleri tam akortlu çubuklar. Oyun bunların perdesini kaydırıp ezgi çalar.
- Toplar, mısır, meyve, macun: çok sayıda küçük vuruş, kabarcık ve ıslak hışırtı.
- Motorlar, fön, rüzgâr: döngüde tam sayıda dönen titreşimler; sondan taşan ses başa eklenir, ek yeri yoktur.
- Mina: Nine ile aynı gırtlak ve ağız; perdesi daha yüksek, ağız boşluğu daha küçük, ezgisi daha zıplak.

Her ses kendi dosya adından türeyen rastgele sayılarla üretilir: aynı ad hep aynı sesi verir.

Kullanım (ad verilmezse hepsi üretilir):
    blender --background --factory-startup --python tools/blender/make_toy_sounds.py -- assets/audio [ad ...]
"""

import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_more_sounds import (  # noqa: E402
    RATE, STEP, apply, band, body, bubble, bump, curve, finish, grain, hertz, high, hiss, knock, loudness, low, mixed, painted,
    put, room, seconds, smooth, speak, taps, tune, vary, voice, write)
from make_music import music_box, notes  # noqa: E402


# --- Ortak araçlar ---------------------------------------------------------------------------------------------------

def ring(rng, length, modes, hits=((0.0005, 1.0),), contact=0.0005, rough=0.2, loop=False):
    """Akortlu cisim. knock() gibidir ama kiplerin perdesiyle oynamaz."""
    out = apply(taps(rng, length, hits, contact, rough, loop), body(modes), loop=loop)
    return out if loop else out * np.clip((length - seconds(length)) / (0.3 * length), 0, 1) ** 1.5


def scaled(modes, size):
    """Aynı cismin 'size' kat küçüğü: bütün kipleri tizleşir ve çabuk söner."""
    return [(freq * size, power, decay / size ** 0.5) for freq, power, decay in modes]


def level(x):
    """Tepesi 1 olan kopya; parçalar böylece bilinen oranlarla karıştırılır."""
    return x / np.abs(x).max()


def fade(x, share=0.45):
    """Uzun çınlayan ses süresi dolunca kesilmez, son 'share' payında sönerek biter."""
    length = len(x) / RATE
    return x * curve(seconds(length), (0, 1), ((1 - share) * length, 1), (length, 0))


def hum(length, freq, powers, sway=0.0, turns=1, phase=0.0):
    """Döngülük motor uğultusu: perde döngüye tam sayıda titreşim sığacak kadar kaydırılır, 'turns' kez hafifçe dalgalanır."""
    t = seconds(length)
    turn = 2 * np.pi * round(freq * length) / length * t + sway * np.sin(2 * np.pi * turns * t / length + phase)
    return sum(power * np.sin(k * turn + 1.7 * k * k) for k, power in enumerate(powers, start=1))


def wave(length, turns, phase=0.0):
    """Döngüde 'turns' kez gidip gelen salınım (-1..1)."""
    return np.sin(2 * np.pi * turns * seconds(length) / length + phase)


# --- Oyuncaklar ------------------------------------------------------------------------------------------------------

def gold_bell(rng, i):
    """Küçük altın çan: ikiz kipler hafifçe dalgalanır, sallanan tokmak bir kez daha usulca değer."""
    freq = hertz((88, 91, 93)[i])
    dome = [(freq * 0.5, 0.10, 0.10), (freq, 1.0, 0.24), (freq + 5.5, 0.22, 0.30), (freq * 2.0, 0.40, 0.15),
            (freq * 2.0 + 7, 0.16, 0.13), (freq * 3.01, 0.26, 0.08), (freq * 4.2, 0.14, 0.04)]
    out = ring(rng, 0.9, dome, ((0.0005, 1.0), (0.122 + 0.013 * i, 0.26)), contact=0.00022)
    return fade(room(out, 0.16), 0.3)


def toy_piano(rng, freq, length=1.6):
    """Oyuncak piyano: plastik çekiç, dibinden tutturulmuş ince çelik çubuk, tahta tuşun küçük tıkı."""
    slow = (523.25 / freq) ** 0.5
    rod = [(freq, 1.0, 0.26 * slow), (freq, 0.28, 0.70 * slow), (freq * 2, 0.24, 0.20 * slow), (freq * 3, 0.15, 0.12 * slow),
           (freq * 5.02, 0.10, 0.07 * slow), (freq * 6.27, 0.34, 0.045 * slow), (freq * 6.31, 0.12, 0.035 * slow)]
    tone = level(ring(rng, length, [mode for mode in rod if mode[0] < 9000], contact=0.00022, rough=0.1))
    wood = [(290, 0.8, 0.012), (570, 1.0, 0.008), (1190, 0.7, 0.005), (2300, 0.35, 0.003)]
    return fade(mixed(tone, 0.24 * level(knock(rng, 0.12, wood, contact=0.0005, amount=0.0))), 0.5)


def piano_key(rng, i):
    """Tam do5 (523.25 Hz); oyun gamın öbür seslerini perdesini kaydırarak çalar."""
    return toy_piano(rng, 440 * 2 ** (3 / 12))


def singing_meow(rng, i):
    """Şarkı söyleyen kedi: "mi-yaa-v". Perde la4'te (440 Hz) sabit durur, ezgiyi ağzın açılıp kapanması tatlandırır.
    Ağız çabuk açılır ki oyuncu vuruşa basınca ses de vuruşta duyulsun."""
    length = 0.6
    frames = np.arange(int(np.ceil(length / STEP)) + 2) * STEP
    pitch = 440 * 2 ** (curve(frames, (0, -35), (0.045, 0), (0.6, 0)) / 1200)
    power = curve(frames, (0, 0), (0.014, 0.55), (0.034, 0.64), (0.072, 1.0), (0.20, 1.0), (0.36, 0.84), (0.50, 0.36), (0.585, 0))
    mouth = np.stack([curve(frames, (0, 430), (0.03, 470), (0.075, 700), (0.155, 1230), (0.33, 1180), (0.47, 700), (0.6, 560)),
                      curve(frames, (0, 1700), (0.03, 2050), (0.07, 2550), (0.155, 2080), (0.33, 1980), (0.47, 1250), (0.6, 1050)),
                      curve(frames, (0, 2800), (0.07, 3500), (0.155, 3350), (0.47, 2900), (0.6, 2800)),
                      np.full(len(frames), 4700.0)], axis=1)
    width = np.tile((150.0, 200.0, 300.0, 420.0), (len(frames), 1))
    out = voice(rng, length, pitch, power, mouth, width, 0.05 * power, wander=0.0, tilt=3600, noise_floor=0.05)
    return room(apply(out, high(260)), 0.10)


BALL = [(470, 0.8, 0.012), (745, 1.0, 0.010), (1180, 0.7, 0.007), (1890, 0.36, 0.0045), (2950, 0.15, 0.003)]


def ball_pool(rng, i):
    """Boş plastik toplar: kedi aralarına girince önce sık, sonra seyrek tıkırdaşırlar; altta yumuşak bir hışırtı."""
    length = 0.5
    out = np.zeros(int(length * RATE))
    late = 0.05 + np.minimum(rng.exponential(0.11, 13), rng.uniform(0.2, 0.33, 13))
    for at in np.concatenate([rng.uniform(0.001, 0.12, 9), late]):
        ball = scaled(BALL, rng.uniform(0.80, 1.45))
        put(out, np.exp(rng.normal(-0.5, 0.5) - at / 0.28) * knock(rng, 0.10, ball, contact=0.0007, amount=0.0), at)
    rub = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.05, 1), (0.22, 0.45), (0.46, 0)) * bump(f, 1900, 1.0), hop=128)
    rub *= 1 + 0.5 * hiss(rng, length, low(45))
    push = knock(rng, length, [(118, 1, 0.030), (205, 0.6, 0.022)], contact=0.009)
    return room(level(out) + 0.22 * level(rub) + 0.24 * level(push), 0.14)


def boing(rng, i):
    """Çizgi film "boinnk"u: gerilen yay yukarı kayar, titreyerek durulur; tınısı ağız gibi açılıp kapanır."""
    length = 0.7
    t = seconds(length)
    start, end, rate = ((124, 250, 14.5), (142, 292, 16.0))[i]
    shake = np.sin(2 * np.pi * np.cumsum(curve(t, (0, rate), (0.7, 0.62 * rate))) / RATE)
    shake *= curve(t, (0, 0), (0.08, 1), (0.7, 1)) * np.exp(-t / 0.27)
    pitch = curve(t, (0, start), (0.085, 0.9 * end), (0.7, end)) * (1 + 0.105 * shake)
    turn = 2 * np.pi * np.cumsum(pitch) / RATE
    mouth = curve(t, (0, 380), (0.10, 980), (0.7, 700)) * (1 + 0.36 * shake)
    out = sum((bump(k * pitch, mouth, 0.70) + 0.5 * (k == 1)) * np.sin(k * turn + k * k) for k in range(1, 14))
    out *= curve(t, (0, 0), (0.010, 1), (0.17, 0.66), (0.42, 0.24), (0.69, 0))
    skin = knock(rng, length, [(82, 1, 0.045), (138, 0.7, 0.032), (236, 0.35, 0.02)], contact=0.008, amount=0.03)
    puff = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.012, 1), (0.10, 0)) * bump(f, 700, 1.0), hop=128)
    return room(level(out) + 0.55 * level(skin) + 0.10 * level(puff), 0.12)


def wheel(rng, i):
    """Keçe kaplı koşu tekeri: bir döngü bir turdur. Yatak alçaktan vınlar, kaplamanın dikişleri hafifçe tıkırdar."""
    length = 2.0
    axle = hum(length, 92, [0.55, 1.0, 0.45, 0.28, 0.10, 0.08], 1.1) * (1 + 0.16 * wave(length, 1) + 0.10 * wave(length, 3, 1.0))
    felt = painted(rng, length, lambda t, f: (1 + 0.35 * np.sin(2 * np.pi * t / length + 2.0))
                   * bump(f, 460 * (1 + 0.22 * np.sin(4 * np.pi * t / length)), 1.15), True)
    seams = [(k * length / 8 + rng.uniform(-0.006, 0.006) + 0.06, power * rng.uniform(0.85, 1.1))
             for k, power in enumerate((1.0, 0.45, 0.62, 0.40, 0.80, 0.42, 0.58, 0.38))]
    board = [(172, 1.0, 0.020), (318, 0.9, 0.015), (590, 0.6, 0.009), (1080, 0.3, 0.004)]
    ticks = knock(rng, length, board, seams, contact=0.0026, loop=True)
    return room(0.10 * axle / axle.std() + 0.115 * felt / felt.std() + 0.42 * level(ticks), 0.14, True)


def blip(first, last, span, scoop=0.80):
    """Küçük hoparlörden kısa, yuvarlak bir bip; başında dudaktan çıkmış gibi alttan kayar."""
    t = seconds(span + 0.03)
    pitch = curve(t, (0, first), (span, last)) * (1 - (1 - scoop) * np.exp(-t / 0.011))
    turn = 2 * np.pi * np.cumsum(pitch) / RATE
    shape = curve(t, (0, 0), (0.007, 1), (0.6 * span, 0.85), (span, 0.45), (span + 0.03, 0))
    return shape * (np.sin(turn) + 0.10 * np.sin(2 * turn) + 0.15 * np.sin(3 * turn) + 0.04 * np.sin(5 * turn))


def robot(rng, i):
    """Robot süpürgenin selamı: tiz bir "bip", pes bir "bup"; ikincisinde sorar gibi yukarı kıvrılır."""
    out = np.zeros(int(0.5 * RATE))
    for at, first, last, span, power in (((0.002, 1047, 1080, 0.095, 0.85), (0.165, 698, 640, 0.150, 1.0)),
                                         ((0.002, 698, 672, 0.090, 0.9), (0.135, 880, 850, 0.070, 0.75),
                                          (0.245, 1047, 1290, 0.130, 0.9)))[i]:
        put(out, power * blip(first, last, span), at)
        put(out, 0.10 * level(knock(rng, 0.05, BALL, contact=0.0004)), at)
    return room(apply(out, high(300), body([(620, 0.0016, 0.004), (1350, 0.0012, 0.003)], direct=1.0)), 0.12)


def robot_motor(rng, i):
    """Uslu, küçük süpürge motoru: mırlar gibi titreyen bir vınlama ve yumuşak hava sesi."""
    length = 2.0
    purr = 1 + 0.22 * wave(length, 46) + 0.08 * wave(length, 2)
    rotor = hum(length, 131, [0.7, 1.0, 0.42, 0.34, 0.14, 0.12, 0.05, 0.06], 0.9, 2) * purr
    fan = hum(length, 131 * 7, [1.0, 0.12], 1.6, 4)
    air = hiss(rng, length, low(1500, 0.6), low(3200), high(430, 0.6), loop=True) * (1 + 0.10 * wave(length, 2, 1.0))
    return room(0.10 * rotor / rotor.std() + 0.014 * fan / fan.std() + 0.042 * air, 0.12, True)


def card_scratch(rng, i):
    """Kazı-kazan kartını kazıyan tırnak: ince tabaka tırtık tırtık kalkar."""
    length = 0.3
    t = seconds(length)
    end = rng.uniform(0.19, 0.24)
    first, last = ((190, 330), (340, 210), (240, 380), (380, 250))[i]
    stroke = [(0, 0), (0.016, 0.9), (end * 0.6, 1.0), (end, 0)]
    film = [(860, 0.6, 0.0050), (1480, 1.0, 0.0036), (2260, 0.9, 0.0025), (3300, 0.5, 0.0016), (4600, 0.18, 0.0010)]
    out = np.zeros_like(t)
    for claw in range(2):
        speed = curve(t, (0, first), (end, last)) * rng.uniform(0.88, 1.12)
        hits = np.flatnonzero(np.diff(np.floor(np.cumsum(speed) / RATE))) / RATE
        hits = hits + rng.normal(0, 0.0005, len(hits))
        power = curve(hits - 0.008 * claw, *stroke) * np.exp(rng.normal(0, 0.40, len(hits)))
        out += apply(taps(rng, length, zip(hits, power), 0.0005, 0.5), body(vary(rng, film, 0.10)))
    rub = painted(rng, length, lambda t, f: curve(t, *stroke) * bump(f, curve(t, (0, 6 * first), (end, 6 * last)), 0.9), hop=128)
    paper = knock(rng, length, [(165, 1, 0.018), (310, 0.7, 0.012)], contact=0.004)
    return room(level(out) + 0.34 * level(rub) + 0.14 * level(paper), 0.10)


def domino(rng, i):
    """Devrilen iri domino taşı: tok, kısa bir "tık"."""
    size = (1.0, 1.12, 0.90, 1.22)[i]
    tile = scaled([(330, 0.55, 0.013), (610, 1.0, 0.013), (1090, 0.85, 0.009), (1780, 0.5, 0.006), (2700, 0.22, 0.0035)], size)
    out = knock(rng, 0.15, tile + grain(rng, 700, 4200, 12, 0.10, 0.005), contact=0.0008, amount=0.0, snap=0.06)
    out += 0.4 * knock(rng, 0.15, [(150, 1, 0.022), (262, 0.7, 0.015)], contact=0.003)
    return room(out, 0.12)


def dust_bunny(rng, i):
    """Süpürülen toz tavşanı: minicik bir "piyuv!" ve ardından küçük bir toz pufu."""
    top, end = ((1010, 560), (1140, 640), (930, 520))[i]
    sounds = [("p", 0.012), ("i", 0.050), ("y", 0.040), ("u", 0.115), ("v", 0.040)]
    out = speak(rng, sounds, [(0, 0.70 * top), (0.065, top), (0.115, 0.94 * top), (0.255, end)], 1.75, glide=0.06, tail=0.04,
                accent=[(0, 0.8), (0.05, 1.0), (0.13, 0.85), (0.20, 0.45), (0.26, 0.2)], tremor=0.0, wander=0.006, tilt=2400,
                noise_floor=0.05)
    puff = painted(rng, 0.4, lambda t, f: curve(t, (0.10, 0), (0.17, 1), (0.24, 0.4), (0.38, 0)) * bump(f, 1500, 1.1), hop=128)
    return room(mixed(level(apply(out, low(2900, 0.7), low(3900, 0.6))), 0.10 * level(puff)), 0.14)


def right(rng, i):
    """Doğru: yükselen iki nota."""
    return fade(room(tune(rng, 0.5, [(0.0, 84, 0.75), (0.105, 89, 1.0), (0.107, 77, 0.35)], soft=0.0005), 0.16))


def wrong(rng, i):
    """Yanlış: kimseyi üzmeyen, yumuşak ve biraz komik bir "bup-bum"."""
    out = np.zeros(int(0.5 * RATE))
    lips = [(210, 1, 0.016), (420, 0.7, 0.010), (820, 0.3, 0.005)]
    for at, note, span, power in ((0.001, 62, 0.13, 0.9), (0.165, 58, 0.26, 1.0)):
        t = seconds(span + 0.05)
        turn = 2 * np.pi * np.cumsum(hertz(note) * 2 ** (curve(t, (0, 1.4), (0.045, 0), (span, -1.6)) / 12)) / RATE
        shape = curve(t, (0, 0), (0.010, 1), (0.35 * span, 0.7), (span, 0.12), (span + 0.05, 0))
        tone = np.sin(turn) + 0.42 * np.sin(2 * turn) + 0.20 * np.sin(3 * turn) + 0.06 * np.sin(4 * turn)
        put(out, power * shape * tone, at)
        put(out, 0.22 * power * level(knock(rng, 0.1, lips, contact=0.002)), at)
    return room(out, 0.14)


def count_tick(rng, i):
    """Geri sayım: küçük tahta tık, içinde do."""
    freq = hertz(84)
    out = ring(rng, 0.2, [(freq, 1.0, 0.040), (freq * 0.5, 0.35, 0.030), (freq * 2.76, 0.18, 0.010)], contact=0.0006)
    return room(out + 0.35 * np.abs(out).max() * level(knock(rng, 0.2, [(420, 0.8, 0.010), (860, 1, 0.007), (1650, 0.5, 0.004)],
                                                             contact=0.0006, amount=0.0)), 0.12)


def start(rng, i):
    """Başla: geri sayımın do'sundan fa'ya sıçrayan, parlayan bir akor."""
    out = tune(rng, 0.8, [(0.0, 84, 0.55), (0.055, 89, 0.70), (0.110, 93, 0.75), (0.165, 96, 0.80), (0.167, 89, 0.70),
                          (0.169, 77, 0.55)], soft=0.0004)
    put(out, 0.20 * level(knock(rng, 0.2, [(262, 1, 0.022), (524, 0.8, 0.014), (1050, 0.4, 0.007)], contact=0.0012)), 0.165)
    return fade(room(out, 0.2))


def finished(rng, i):
    """Bitti: üç çınlama, sonuncusu eve döner."""
    out = tune(rng, 1.0, [(0.0, 89, 0.75), (0.002, 84, 0.45), (0.120, 89, 0.75), (0.122, 84, 0.45), (0.260, 93, 0.95),
                          (0.262, 89, 0.65), (0.264, 84, 0.45), (0.266, 77, 0.50)], soft=0.0004)
    return fade(room(out, 0.2), 0.5)


def star(rng, i):
    """Yıldız toplama: yukarı tırmanan pırıltı, üstünde simler."""
    climb = ((84, 89, 93, 96), (86, 91, 94, 98), (81, 86, 89, 93))[i]
    out = tune(rng, 0.6, [(0.045 * k, note, 0.55 + 0.13 * k) for k, note in enumerate(climb)], soft=0.0004)
    for at in 0.10 + rng.exponential(0.09, 9):
        freq = hertz(rng.choice((101, 105, 108)) + rng.uniform(-0.1, 0.1))
        put(out, 0.050 * np.abs(out).max() * np.exp(-at / 0.3) * level(ring(rng, 0.16, [(freq, 1, 0.045)], contact=0.0003)), at)
    return fade(room(out, 0.2), 0.5)


def combo(rng, i):
    """Kombo: tek, kısa ve tam akortlu bir çınlama (fa5); oyun her başarıda perdesini yükseltir."""
    freq = hertz(77)
    bar = [(freq, 1.0, 0.085), (freq * 2, 0.45, 0.070), (freq * 3, 0.12, 0.035), (freq * 5.4, 0.08, 0.010)]
    out = level(ring(rng, 0.4, bar, contact=0.0005))
    return room(out + 0.10 * level(knock(rng, 0.4, BALL, contact=0.0005)), 0.12)


def box_sit(rng, i):
    """Karton kutuya oturan kedi: oluklu karton esner, çıtırdar, kapağı hışırdar."""
    length = 0.4
    t = seconds(length)
    panel = [(98, 1.0, 0.030), (166, 0.9, 0.026), (274, 0.6, 0.018), (455, 0.35, 0.010)]
    out = knock(rng, length, panel, ((0.001, 1.0), (0.085 + 0.02 * i, 0.55), (0.19, 0.25)), contact=0.006, amount=0.08)
    hits = np.sort(np.concatenate([rng.normal(0.03, 0.018, 16), rng.normal(0.13 + 0.02 * i, 0.05, 26)])).clip(0.002, 0.34)
    crisp = apply(taps(rng, length, [(at, np.exp(rng.normal(-1, 0.6))) for at in hits], 0.0007, 0.6),
                  body([(430, 0.8, 0.006), (820, 1.0, 0.0045), (1430, 0.8, 0.003), (2350, 0.35, 0.0018)]))
    rub = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.03, 0.7), (0.08, 0.35), (0.15 + 0.02 * i, 1), (0.33, 0))
                  * bump(f, curve(t, (0, 700), (0.15, 1350), (0.35, 900)), 1.0), hop=128)
    rub *= 1 + 0.5 * hiss(rng, length, band(38, 0.8))
    return room(0.55 * level(out) + 0.80 * level(crisp) * curve(t, (0, 1), (0.25, 0.8), (0.37, 0)) + 0.40 * level(rub), 0.12)


# --- Mutfak ----------------------------------------------------------------------------------------------------------

def popcorn(rng, i):
    """Patlayan mısır: kabuk çıt diye yarılır, içi bir anda kabarır; tombul bir "pıt", ardından tepsiye düşen tane."""
    size = (1.0, 1.16, 0.88, 1.30, 1.07)[i]
    shell = scaled([(760, 0.8, 0.005), (1350, 1.0, 0.0035), (2300, 0.6, 0.002)], size)
    out = np.zeros(int(0.2 * RATE))
    put(out, bubble(440 * size, 1.0, 0.40), 0.0012)
    put(out, 0.50 * level(knock(rng, 0.08, shell, contact=0.0005, amount=0.0)), 0.0)
    puff = painted(rng, 0.2, lambda t, f: curve(t, (0, 0), (0.005, 1), (0.05, 0)) * bump(f, 950 * size, 1.1), hop=64)
    put(out, 0.26 * level(puff), 0.001)
    for at, power in ((rng.uniform(0.085, 0.105), 0.13), (rng.uniform(0.125, 0.145), 0.06)):
        put(out, power * level(knock(rng, 0.05, scaled(BALL, 1.25 * size), contact=0.0008)), at)
    return room(out, 0.12)


def popcorn_machine(rng, i):
    """Mısır makinesi: ısıtıcının mırıltısı, kazanın dibini sıyıran kol, takırdayan taneler, kapağın altında boğuk patlamalar."""
    length = 2.5
    motor = hum(length, 112, [0.6, 1.0, 0.40, 0.24, 0.10, 0.06], 0.8, 2) * (1 + 0.15 * wave(length, 5))
    fan = hiss(rng, length, low(1300), high(300), loop=True) * (1 + 0.14 * wave(length, 5, 1.2))
    corn = [(940, 0.6, 0.005), (1580, 1.0, 0.0035), (2450, 0.6, 0.0022)]
    kernels, pops = np.zeros(len(motor)), np.zeros(len(motor))
    for turn in range(5):                                    # kol her turda taneleri bir kez karıştırır
        hits = [(turn * length / 5 + rng.normal(0.15, 0.055), np.exp(rng.normal(-1, 0.6))) for _ in range(16)]
        kernels += knock(rng, length, corn, hits, contact=0.0005, loop=True)
    for at in (np.arange(8) + rng.uniform(0.1, 0.9, 8)) * length / 8:
        put(pops, rng.uniform(0.45, 1.0) * bubble(rng.uniform(340, 560), 0.8, 0.5), at, True)
    pops = apply(pops, low(1200), loop=True)
    return room(0.070 * motor / motor.std() + 0.030 * fan + 0.13 * level(kernels) + 0.34 * level(pops), 0.16, True)


def blender(rng, i):
    """Blender: koyu bir karışımı çeviren bıçak. Tiz çığlık yok; tok, neşeli bir "vırrr"."""
    length = 1.5
    load = 1 + 0.24 * wave(length, 19) + 0.13 * wave(length, 31, 1.0) + 0.10 * wave(length, 2, 2.0)
    motor = hum(length, 148, [0.45, 1.0, 0.85, 0.55, 0.50, 0.32, 0.24, 0.18, 0.11, 0.08, 0.05, 0.03], 2.0, 3) * load
    whine = hum(length, 148 * 6, [1.0, 0.15], 6.0, 3)
    turn = 2 * np.pi / length
    slosh = painted(rng, length, lambda t, f: bump(f, 640 * (1 + 0.30 * np.sin(3 * turn * t)), 0.85), True) * load ** 2
    return room(0.11 * motor / motor.std() + 0.014 * whine / whine.std() + 0.060 * slosh / slosh.std(), 0.12, True)


def lid_pop(rng, i):
    """Blenderin kapağı atar: mantar tıpa gibi dolgun bir "pop", arkasından plastik kapağın tıkırtısı."""
    t = seconds(0.3)
    neck = 2 * np.pi * np.cumsum(curve(t, (0, 215), (0.020, 430), (0.060, 520), (0.3, 540))) / RATE
    out = np.sin(neck) * np.exp(-t / 0.026) * (1 - np.exp(-t / 0.0009))
    out += 0.45 * level(knock(rng, 0.3, [(142, 1, 0.032), (268, 0.7, 0.020), (470, 0.3, 0.010)], contact=0.0025, amount=0.0))
    puff = painted(rng, 0.3, lambda t, f: curve(t, (0, 0), (0.006, 1), (0.03, 0.3), (0.09, 0)) * bump(f, 1100, 1.3), hop=64)
    out += 0.16 * level(puff)
    for at, power in ((0.135, 0.24), (0.185, 0.14), (0.218, 0.07)):
        put(out, power * level(knock(rng, 0.08, scaled(BALL, 0.9), contact=0.0008)), at)
    return room(out, 0.16)


BOTTLE = [(1420, 1.0, 0.050), (2310, 0.5, 0.032), (3640, 0.2, 0.016)]


def fridge_open(rng, i):
    """Buzdolabı açılır: mıknatıslı lastik "fıp" diye kopar, serin hava süzülür, kapıdaki şişeler tıngırdar."""
    length = 0.7
    rubber = [(230, 0.8, 0.009), (470, 1.0, 0.007), (880, 0.7, 0.005), (1500, 0.35, 0.003)]
    peel = [(0.002 + 0.060 * (1 - (1 - k / 13) ** 1.7), 0.25 + 0.75 * (k / 13) ** 2) for k in range(14)]
    out = 0.60 * level(knock(rng, length, rubber, peel, contact=0.0014))
    put(out, 0.85 * bubble(186, 1.1, 0.8), 0.058)
    out += 0.45 * level(knock(rng, length, [(104, 1, 0.036), (172, 0.8, 0.028)], ((0.060, 1.0),), contact=0.006))
    out += 0.26 * level(painted(rng, length, lambda t, f: curve(t, (0.05, 0), (0.13, 1), (0.32, 0.45), (0.66, 0))
                                * bump(f, curve(t, (0.05, 620), (0.2, 1350), (0.66, 800)), 1.0)))
    for at, size, power in ((0.170, 1.0, 1.0), (0.214, 1.19, 0.6), (0.292, 0.94, 0.55), (0.371, 1.19, 0.25)):
        put(out, 0.17 * power * level(ring(rng, 0.3, scaled(BOTTLE, size), contact=0.0004)), at)
    return room(out, 0.16)


def fridge_close(rng, i):
    """Kapak lastiğinin üstüne yumuşakça oturur: "fump". Şişeler bir kez daha tıngırdar."""
    length = 0.4
    door = [(78, 0.8, 0.040), (124, 1.0, 0.034), (205, 1.0, 0.024), (345, 0.7, 0.015), (590, 0.35, 0.009)]
    out = level(knock(rng, length, door, contact=0.0045, amount=0.0))
    puff = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.012, 1), (0.05, 0.35), (0.14, 0)) * bump(f, 620, 1.2), hop=128)
    out += 0.30 * level(puff)
    put(out, 0.24 * level(knock(rng, 0.1, [(420, 1, 0.010), (910, 0.7, 0.006), (1600, 0.3, 0.003)], contact=0.0012)), 0.016)
    for at, size, power in ((0.034, 1.0, 1.0), (0.071, 1.19, 0.5), (0.118, 0.94, 0.3)):
        put(out, 0.10 * power * level(ring(rng, 0.2, scaled(BOTTLE, size), contact=0.0004)), at)
    return room(out, 0.16)


def dough(rng, i):
    """Hamura basan pati: tok, yumuşak bir "puf"; kalkarken hamur azıcık yapışır."""
    lump = [(132, 1.0, 0.020), (224, 1.0, 0.016), (380, 0.65, 0.011), (640, 0.28, 0.006)]
    out = level(knock(rng, 0.2, lump, contact=0.0055, amount=0.09))
    squish = painted(rng, 0.2, lambda t, f: curve(t, (0, 0), (0.012, 1), (0.045, 0.30), (0.10, 0)) * bump(f, 660, 0.9), hop=64)
    put(out, 0.55 * level(squish), 0.0)
    put(out, 0.32 * bubble(rng.uniform(300, 390), 0.9, 1.0), rng.uniform(0.098, 0.115))
    return room(out, 0.10)


def swish(rng, i):
    """Havayı kesen pati kılıcı: kısa, tüy gibi bir "fişş", ucunda belli belirsiz bir parıltı."""
    size, peak = (1.0, 1.13, 0.90)[i], (0.080, 0.070, 0.090)[i]
    def sweep(t, f):
        path = size * curve(t, (0, 900), (peak, 2650), (0.24, 1350))
        return curve(t, (0, 0), (peak, 1), (peak + 0.055, 0.42), (0.235, 0)) * (bump(f, path, 0.60) + 0.45 * bump(f, 780 * size, 0.7))
    out = level(painted(rng, 0.25, sweep, hop=64))
    blade = [(2090 * size, 1.0, 0.050), (3140 * size, 0.5, 0.040)]
    put(out, 0.055 * level(ring(rng, 0.19, blade, contact=0.0015)), peak - 0.02)
    return room(out, 0.12)


def juicy_cut(rng, i):
    """Sulu kesik: kabuk "kıt" diye yarılır, içi şapırdar, birkaç damla sıçrar."""
    length, top = 0.35, rng.uniform(1250, 1650)
    peel = [(610, 0.7, 0.006), (1130, 1.0, 0.0045), (1900, 0.8, 0.003), (2950, 0.35, 0.0018)]
    hits = [(rng.uniform(0.0, 0.016), rng.uniform(0.4, 1.0)) for _ in range(7)]
    out = 0.75 * level(knock(rng, length, peel, hits, contact=0.0006, amount=0.12))
    out += 0.50 * level(knock(rng, length, [(172, 1, 0.020), (305, 0.7, 0.014)], contact=0.004))
    def flesh(t, f):
        smack = bump(f, curve(t, (0, 560), (0.05, top), (0.09, 720), (0.2, 0.9 * top)), 0.38) + 0.16 * bump(f, 2700, 0.5)
        return curve(t, (0.006, 0), (0.026, 1), (0.065, 0.35), (0.105, 0.75), (0.21, 0)) * smack
    out += 0.62 * level(painted(rng, length, flesh, hop=64))
    for at in np.sort(rng.uniform(0.035, 0.25, 9)):
        put(out, rng.uniform(0.12, 0.42) * np.exp(-at / 0.3) * bubble(rng.uniform(620, 1700), rng.uniform(0.2, 0.7), 1.3), at)
    return room(out, 0.12)


def flag(rng, i):
    """Bayrak dikilir: direği tık diye oturur, kumaşı birkaç kez "fılap" eder."""
    length = 0.4
    pole = [(236, 1.0, 0.022), (415, 0.9, 0.016), (770, 0.5, 0.009), (1340, 0.25, 0.005)]
    out = 0.75 * level(knock(rng, length, pole, contact=0.0012, amount=0.06))
    for at, power in ((0.040, 1.0), (0.118 - 0.008 * i, 0.72), (0.200 + 0.006 * i, 0.46), (0.275, 0.24)):
        center = rng.uniform(560, 760)
        flap = level(painted(rng, 0.095, lambda t, f: curve(t, (0, 0), (0.014, 1), (0.040, 0.28), (0.09, 0))
                             * bump(f, curve(t, (0, center), (0.02, 1.7 * center), (0.09, center)), 0.95), hop=64))
        put(out, power * (0.55 * flap + 0.40 * level(knock(rng, 0.095, [(136, 1, 0.014), (248, 0.7, 0.010)], contact=0.005))), at)
    return room(out, 0.13)


def letter(rng, i):
    """Posta kutusundan düşen zarf: kapak "tık" eder, zarf havada iki kez salınır, yere "pıt" diye konup azıcık kayar."""
    length, land = 0.5, (0.29, 0.26, 0.32)[i]
    air = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.05, 0.8), (land - 0.03, 1), (land + 0.02, 0)) * bump(f, 1500, 0.9),
                  hop=128)
    out = 0.30 * level(air * (0.35 + np.sin(np.pi * (0.4 + 2.2 * seconds(length) / land)) ** 2))
    put(out, 0.18 * level(knock(rng, 0.1, [(640, 1, 0.012), (1180, 0.8, 0.008), (2050, 0.4, 0.004)], contact=0.0008)), 0.0)
    paper = [(205, 1.0, 0.016), (350, 1.0, 0.012), (640, 0.7, 0.008), (1200, 0.4, 0.004)]
    out += 0.70 * level(knock(rng, length, paper, ((land, 1.0), (land + 0.045, 0.32)), contact=0.0020, amount=0.08))
    slap = painted(rng, 0.10, lambda t, f: curve(t, (0, 0), (0.004, 1), (0.03, 0.25), (0.09, 0)) * bump(f, 1900, 1.0), hop=64)
    put(out, 0.28 * level(slap), land)
    slide = painted(rng, length, lambda t, f: curve(t, (land + 0.01, 0), (land + 0.05, 1), (0.47, 0)) * bump(f, 1650, 0.8), hop=128)
    return room(out + 0.12 * level(slide), 0.14)


# --- Banyo -----------------------------------------------------------------------------------------------------------

def spin_cycle(rng, i):
    """Sıkma yapan çamaşır makinesi: dengesiz tambur saniyede sekiz kez gövdeyi dürter, saclar takırdar, motor söylenir."""
    length, turns = 3.0, 24
    tub = [(66, 0.7, 0.036), (102, 1.0, 0.030), (163, 0.9, 0.022), (255, 0.6, 0.014)]
    sheet = [(290, 0.8, 0.012), (465, 1.0, 0.010), (770, 0.8, 0.007), (1260, 0.45, 0.0045), (2050, 0.2, 0.0028)]
    swell = 1 + 0.28 * np.sin(2 * np.pi * 2 * np.arange(turns) / turns)
    pushes = [((k + 0.3) * length / turns + rng.normal(0, 0.002), swell[k] * rng.uniform(0.85, 1.1)) for k in range(turns)]
    shakes = [(at + late + rng.normal(0, 0.003), power * share * rng.uniform(0.5, 1.0))
              for at, power in pushes for late, share in ((0.012, 1.0), (0.030, 0.55), (0.050, 0.25))]
    drum = knock(rng, length, tub, pushes, contact=0.007, loop=True)
    panel = knock(rng, length, sheet, shakes, contact=0.0011, loop=True)
    buttons = [(rng.uniform(0, length), rng.uniform(0.3, 1)) for _ in range(9)]
    zipper = knock(rng, length, scaled(BOTTLE, 1.1), buttons, contact=0.0005, loop=True)
    motor = hum(length, 172, [0.5, 1.0, 0.5, 0.3, 0.16, 0.10, 0.05], 1.3, 2) * (1 + 0.25 * wave(length, turns))
    water = hiss(rng, length, low(1100), high(240), loop=True) * (1 + 0.55 * wave(length, turns, 1.0))
    parts = 0.62 * level(drum) + 0.50 * level(panel) + 0.040 * level(zipper) + 0.030 * motor / motor.std() + 0.018 * water
    return room(parts, 0.14, True)


def toothpaste(rng, i):
    """Tüpten fışkıran macun: sıkışan hava "pırrt" diye kaçar, sonunda tombul bir "plop"."""
    length, stop = 0.45, (0.27, 0.23, 0.30)[i]
    out, at, first = np.zeros(int(length * RATE)), 0.003, rng.uniform(330, 400)
    while at < stop:
        share = at / stop
        power = (0.55 + 0.45 * np.sin(np.pi * share ** 0.7)) * rng.uniform(0.6, 1.0)
        put(out, power * bubble(first * (1 + 0.95 * share) * rng.uniform(0.86, 1.16), rng.uniform(0.3, 0.8), 0.62), at)
        at += rng.uniform(0.85, 1.2) / (44 + 34 * share)
    squeeze = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.03, 1), (0.7 * stop, 0.8), (stop + 0.02, 0))
                      * (bump(f, curve(t, (0, 720), (stop, 1500)), 0.55) + 0.12 * bump(f, 2700, 0.5)), hop=64)
    out = level(out) + 0.30 * level(squeeze * (0.45 + 0.55 * np.clip(np.abs(hiss(rng, length, band(52, 0.9))), 0, 2)))
    put(out, 0.95 * bubble((285, 320, 262)[i], 1.0, 1.35), stop + 0.045)
    return room(out, 0.10)


def hair_dryer(rng, i):
    """Fön: ılık, yumuşak bir üfleme; içinde küçük pervanenin vınlaması."""
    length = 2.0
    air = painted(rng, length, lambda t, f: bump(f, 690, 1.25) + 0.30 * bump(f, 2100, 0.8) + 0.4 * bump(f, 240, 0.8), True)
    air *= 1 + 0.05 * hiss(rng, length, low(9), loop=True)
    fan = hum(length, 228, [1.0, 0.55, 0.40, 0.18, 0.12, 0.06], 1.3, 2) * (1 + 0.07 * wave(length, 14))
    whine = hum(length, 228 * 5, [1.0], 3.0, 2)
    return room(0.090 * air / air.std() + 0.034 * fan / fan.std() + 0.005 * whine / whine.std(), 0.10, True)


def scale(rng, i):
    """Banyo tartısı: üstüne basılınca tablası çöker, yayı "tınn" eder."""
    size, t = (1.0, 1.15)[i], seconds(0.3)
    plate = [(156, 1.0, 0.024), (275, 1.0, 0.018), (490, 0.7, 0.011), (900, 0.35, 0.006)]
    out = 0.80 * level(knock(rng, 0.3, plate, ((0.0005, 1.0), (0.052, 0.4)), contact=0.0018, amount=0.05))
    spring = 2 * np.pi * np.cumsum(590 * size * (1 + 0.035 * np.sin(2 * np.pi * 27 * t) * np.exp(-t / 0.08))) / RATE
    shape = curve(t, (0.004, 0), (0.012, 1), (0.3, 1)) * np.exp(-t / 0.075)
    out += 0.38 * shape * (np.sin(spring) + 0.35 * np.sin(2 * spring) + 0.16 * np.sin(3.02 * spring))
    return fade(room(out, 0.12), 0.35)


def umbrella(rng, i):
    """Şemsiye: halka direkte "zıp" diye kayar, kumaş bir anda gerilip "fopp" der, telleri tıngırdar."""
    length, snap = 0.6, 0.085
    slide = painted(rng, length, lambda t, f: curve(t, (0, 0), (0.03, 0.6), (snap - 0.005, 1), (snap + 0.012, 0))
                    * bump(f, curve(t, (0, 900), (snap, 2300)), 0.6), hop=64)
    skin = [(108, 0.7, 0.036), (182, 1.0, 0.028), (310, 1.0, 0.019), (540, 0.7, 0.011), (930, 0.4, 0.006)]
    out = 0.18 * level(slide)
    out += level(knock(rng, length, skin, ((snap, 1.0), (snap + 0.062, 0.22)), contact=0.0026, amount=0.0))
    def cloth(t, f):
        swell = curve(t, (snap - 0.002, 0), (snap + 0.010, 1), (snap + 0.045, 0.30), (snap + 0.16, 0.08), (0.5, 0))
        return swell * bump(f, curve(t, (0, 900), (snap + 0.02, 1200), (0.4, 600)), 1.15)
    out += 0.55 * level(painted(rng, length, cloth, hop=64))
    rib = [(1180, 1, 0.035), (1890, 0.7, 0.028), (2960, 0.3, 0.015)]
    for k, late in enumerate((0.004, 0.019, 0.031, 0.050)):
        put(out, 0.10 * 0.75 ** k * level(ring(rng, 0.25, scaled(rib, rng.uniform(0.9, 1.15)), contact=0.0005)), snap + late)
    return room(out, 0.18)


def wind(rng, i):
    """Şemsiyeyle süzülürken kulağın yanından geçen yumuşak rüzgâr; ıslığı uzaktan, ninni gibi iner çıkar."""
    length = 3.0
    turn = 2 * np.pi / length
    breeze = painted(rng, length, lambda t, f: (1 + 0.30 * np.sin(turn * t) + 0.14 * np.sin(3 * turn * t + 1.0))
                     * (bump(f, 430 * (1 + 0.28 * np.sin(turn * t - 0.5)), 1.0)
                        + 0.14 * (1 + 0.5 * np.sin(turn * t)) * bump(f, 1500 * (1 + 0.2 * np.sin(turn * t)), 0.8)), True)
    whistle = painted(rng, length, lambda t, f: (1 + 0.5 * np.sin(turn * t + 0.4))
                      * bump(f, 690 * 2 ** (0.36 * np.sin(turn * t - 0.3) + 0.10 * np.sin(2 * turn * t + 1.0)), 0.055), True, hop=512)
    return room(0.085 * breeze / breeze.std() + 0.017 * whistle / whistle.std(), 0.14, True)


def bubble_machine(rng, i):
    """Köpük balonu makinesi: küçük bir motor, üfleyen hava ve art arda doğan balonların "blup blup"u."""
    length = 2.0
    motor = hum(length, 118, [0.6, 1.0, 0.45, 0.30, 0.12, 0.08], 0.9, 2) * (1 + 0.18 * wave(length, 30))
    air = hiss(rng, length, low(1500), high(420), loop=True) * (1 + 0.16 * wave(length, 4))
    out = np.zeros(int(length * RATE))
    for k in range(14):
        blup = bubble(rng.uniform(380, 900), rng.uniform(0.5, 1.1), 1.7)
        put(out, rng.uniform(0.35, 1.0) * blup, (k + rng.uniform(0.05, 0.75)) * length / 14, True)
    for at in rng.uniform(0, length, 40):
        put(out, 0.16 * rng.uniform(0.3, 1.0) * bubble(rng.uniform(1100, 2300), 0.3, 1.2), at, True)
    return room(0.042 * motor / motor.std() + 0.019 * air + 0.38 * level(out), 0.14, True)


# --- Yatak odası ve hol ----------------------------------------------------------------------------------------------

def typing(rng, i):
    """Dizüstünün tuşu: pati değer, tuş dibe oturur, sonra yerine kalkar."""
    size = (1.0, 1.10, 0.92, 1.19, 1.04, 0.86)[i]
    cap = scaled([(330, 0.35, 0.009), (720, 0.8, 0.008), (1250, 1.0, 0.0065), (2100, 0.75, 0.0045), (3200, 0.30, 0.0022)], size)
    hits = ((0.0008, 0.30), (rng.uniform(0.009, 0.013), 1.0), (rng.uniform(0.060, 0.074), 0.24))
    out = level(knock(rng, 0.12, cap + grain(rng, 900, 4500, 14, 0.12, 0.004), hits, contact=0.0007, amount=0.0))
    out += 0.22 * level(knock(rng, 0.12, [(190, 1, 0.012), (330, 0.8, 0.009)], hits[1:2], contact=0.003))
    return room(out, 0.08)


def notice(rng, i):
    """Bildirim: kabarcık gibi bir "bup", ardından iki notalık "ti-ling"."""
    out = tune(rng, 0.6, [(0.060, 86, 0.75), (0.150, 93, 1.0), (0.152, 81, 0.30)], soft=0.0004)
    put(out, 0.55 * np.abs(out).max() * bubble(520, 1.1, 1.1), 0.0)
    return fade(room(out, 0.18), 0.5)


def wind_up(rng, i):
    """Müzik kutusunu kurmak: küçük dişlinin "cırrt"ı, sonunda yay gerilir."""
    length, count = 0.35, (8, 7)[i]
    pawl = scaled([(310, 0.25, 0.010), (690, 0.7, 0.009), (1240, 1.0, 0.007), (1980, 0.8, 0.005), (2950, 0.4, 0.003)], (1.0, 1.09)[i])
    steps = np.cumsum(1 / curve(np.arange(count) / (count - 1), (0, (26, 24)[i]), (0.5, 36), (1, 28))) - 0.036
    teeth = [(at, rng.uniform(0.7, 1) * (0.7 + 0.05 * k)) for k, at in enumerate(steps)]
    t = seconds(length)
    coil = np.sin(2 * np.pi * np.cumsum(curve(t, (0, 210), (0.26, 330), (0.35, 330))) / RATE)
    coil *= curve(t, (0, 0), (0.08, 0.6), (0.24, 1), (0.33, 0))
    return room(level(knock(rng, length, pawl, teeth, contact=0.0006, amount=0.0)) + 0.055 * coil, 0.12)


LULLABY = "F4 A4 D5 | C5:3 | G4 Bb4 E5 | D5:2 C5 | A4 D5 F5 | G5:2 F5 | D5 Bb4 E5 | F5:3"
LULLABY_UNDER = "F4 C5? A4? | F4 A4? C5? | G4 E5? Bb4? | F4 A4? C5? | D4 A4? F4? | Bb4 D5? F5? | G4 D5? C5? | F4 A4? C5?"


def music_box_loop(rng, i):
    """Teneke taraklı müzik kutusu: oyunun ana ezgisinin ninni hali. Silindirin dişleri tarağa her turda aynı yerden dokunur."""
    beat = 60 / 90
    length = 24 * beat
    out = np.zeros(int(round(length * RATE)))
    for line, up, share in ((LULLABY, 12, 1.0), (LULLABY_UNDER, 0, 0.42)):
        for at, _, pitches, _, accent in notes(line, 3):
            for note in pitches:
                power = share * accent * rng.uniform(0.9, 1.08)
                pin = level(music_box(rng, note + up, float(np.clip(power, 0.25, 1.2)), 1.0))
                put(out, power * pin, at * beat + 0.12 + rng.normal(0, 0.007), True)
    tin = body([(870, 0.0009, 0.006), (1640, 0.0008, 0.004), (2700, 0.0005, 0.003)], direct=1.0)
    out = apply(out, tin, high(240), low(6500, 0.6), loop=True)
    ratchet = [(k / 15 + rng.uniform(-0.004, 0.004), rng.uniform(0.4, 1.0)) for k in range(int(15 * length))]
    gear = knock(rng, length, [(820, 0.8, 0.004), (1450, 1.0, 0.003), (2300, 0.5, 0.002)], ratchet, contact=0.0006, loop=True)
    return room(level(out) + 0.010 * level(gear), 0.24, True)


def paint_paw(rng, i):
    """Islak boyaya basan pati: küçük bir "şlap", kalkarken yapış yapış bir öpücük."""
    length, top = 0.3, rng.uniform(1000, 1350)
    out = 0.65 * level(knock(rng, length, [(165, 1.0, 0.018), (295, 0.9, 0.014), (500, 0.5, 0.009)], contact=0.004, amount=0.08))
    def splat(t, f):
        wet = bump(f, curve(t, (0, 700), (0.03, top), (0.1, 620)), 0.45) + 0.14 * bump(f, 2500, 0.5)
        return curve(t, (0, 0), (0.010, 1), (0.040, 0.35), (0.10, 0)) * wet
    out += 0.66 * level(painted(rng, length, splat, hop=64))
    for at in rng.uniform(0.008, 0.09, 6):
        put(out, rng.uniform(0.10, 0.30) * bubble(rng.uniform(600, 1600), rng.uniform(0.2, 0.5), 1.0), at)
    lift = rng.uniform(0.135, 0.160)
    put(out, 0.42 * bubble(rng.uniform(480, 600), 1.0, 1.1), lift)
    put(out, 0.18 * bubble(rng.uniform(950, 1250), 0.6, 1.0), lift + 0.016)
    return room(out, 0.10)


def claw_motor(rng, i):
    """Pençe makinesinin kolu: küçük motor "vıııı" der, zinciri usulca tıkırdar."""
    length = 1.5
    motor = hum(length, 196, [0.7, 1.0, 0.55, 0.40, 0.22, 0.16, 0.08, 0.06], 1.6, 3) * (1 + 0.10 * wave(length, 33))
    gear = hum(length, 196 * 4, [1.0, 0.25], 4.0, 3) * (1 + 0.25 * wave(length, 9))
    links = [((k + 0.4) * length / 9 + rng.uniform(-0.004, 0.004), (1.0, 0.6, 0.75)[k % 3] * rng.uniform(0.85, 1.1))
             for k in range(9)]
    link = [(520, 0.8, 0.010), (960, 1.0, 0.007), (1700, 0.6, 0.004), (2700, 0.25, 0.002)]
    chain = knock(rng, length, link, links, contact=0.0010, loop=True)
    air = hiss(rng, length, low(1600), high(420), loop=True)
    parts = 0.070 * motor / motor.std() + 0.018 * gear / gear.std() + 0.21 * level(chain) + 0.013 * air
    return room(parts, 0.14, True)


def claw_close(rng, i):
    """Pençe kapanır: mıknatıs "tok" der, üç metal parmak art arda birbirine değer."""
    out = 0.70 * level(knock(rng, 0.3, [(176, 1.0, 0.026), (318, 0.9, 0.018), (560, 0.5, 0.010)], contact=0.0020, amount=0.0))
    finger = [(905, 0.8, 0.030), (1490, 1.0, 0.034), (2260, 0.6, 0.024), (3350, 0.25, 0.012)]
    for at, size, power in ((0.022, 1.0, 1.0), (0.039, 1.12, 0.7), (0.052, 0.93, 0.55), (0.105, 1.05, 0.18)):
        put(out, 0.42 * power * level(ring(rng, 0.19, scaled(finger, size), contact=0.0006)), at)
    return room(out, 0.16)


def pulse(note, span, duty=0.25, slide=0.0):
    """Eski oyun aletlerinin darbeli dalgası, tizleri yumuşatılmış."""
    t, freq = seconds(span), hertz(note)
    turn = 2 * np.pi * np.cumsum(freq * 2 ** (slide * np.exp(-t / 0.012) / 12)) / RATE
    shape = curve(t, (0, 0), (0.004, 1), (0.05, 0.72), (max(0.06, span - 0.02), 0.55), (span, 0))
    return shape * sum(np.sin(np.pi * k * duty) / k / (1 + (k * freq / 2600) ** 2) * np.cos(k * turn)
                       for k in range(1, int(6000 / freq) + 1))


def prize(rng, i):
    """Ödül: oyuncak makinesinin küçük hoparlöründen zıplayan bir sevinç ezgisi."""
    out = np.zeros(int(1.2 * RATE))
    song = ((0, 0.085, 72), (0.095, 0.085, 77), (0.190, 0.085, 81), (0.285, 0.170, 84), (0.475, 0.085, 82), (0.570, 0.085, 84))
    for at, span, note in song:
        put(out, pulse(note, span, 0.25, -0.8), at + 0.002)
    put(out, pulse(89, 0.42, 0.5, -0.8), 0.667)
    for k in range(9):                                       # son nota parıldar: akorun sesleri hızla döner
        put(out, 0.40 * (1 - k / 9.3) * pulse((77, 81, 84)[k % 3], 0.050, 0.25), 0.665 + 0.045 * k)
    for at, span, note in ((0, 0.16, 53), (0.190, 0.16, 57), (0.380, 0.08, 58), (0.475, 0.17, 60), (0.665, 0.36, 53)):
        put(out, 0.75 * pulse(note, span, 0.5), at + 0.002)
    speaker = (high(330, 0.8), low(3000, 0.8), body([(760, 0.0018, 0.004), (1450, 0.0014, 0.003)], direct=1.0))
    out = np.tanh(1.2 * level(apply(out, *speaker)))
    return fade(room(out, 0.16), 0.2)


# --- Hapşırık --------------------------------------------------------------------------------------------------------

def frication(rng, span, center, width=0.5):
    """Islıklı ünsüz (ş, ç): dişlerin arasından üflenen hava."""
    return painted(rng, span, lambda t, f: curve(t, (0, 0), (0.22 * span, 1), (0.6 * span, 0.8), (span, 0)) * bump(f, center, width),
                   hop=64)


def sneeze(rng, sounds, pitch, accent, center, gasp, **options):
    """Hapşırık: anlamsız heceler, sondaki susta "ş", ondan hemen önce telaşla çekilen bir nefes."""
    out = speak(rng, sounds, pitch, accent=accent, **options)
    peak, at = np.abs(out).max(), 0.0
    for order, (letter, span) in enumerate(sounds):
        if letter == "-" and sounds[order - 1][0] == "p":    # p'den sonraki sus: ş
            put(out, 0.62 * peak * level(frication(rng, span + 0.045, center)), at - 0.012)
        elif letter == "-":                                  # öbür suslar: içeri çekilen nefes
            breath = painted(rng, span + 0.02, lambda t, f: curve(t, (0, 0), (0.7 * span, 1), (span + 0.02, 0))
                             * bump(f, curve(t, (0, 0.6 * gasp), (span, gasp)), 0.7), hop=64)
            put(out, 0.11 * (0.5 + at) * peak * level(breath), at)
        at += span
    return out


def nine_sneeze(rng, i):
    """Nine hapşırır: "ha... haa... hapşuu!" İkincisinde gelmeyecek sanırken gelir."""
    sounds, pitch, accent = (
        ([("h", 0.045), ("a", 0.100), ("-", 0.095), ("h", 0.045), ("a", 0.170), ("-", 0.125), ("h", 0.030), ("a", 0.065),
          ("p", 0.028), ("-", 0.092), ("u", 0.345)],
         [(0, 246), (0.12, 284), (0.24, 270), (0.45, 338), (0.58, 350), (0.67, 392), (0.78, 380), (0.90, 336), (1.18, 206)],
         [(0, 0.42), (0.14, 0.50), (0.24, 0.55), (0.46, 0.80), (0.58, 1.25), (0.74, 1.25), (0.88, 1.05), (1.02, 0.70), (1.18, 0.12)]),
        ([("h", 0.040), ("ı", 0.080), ("-", 0.065), ("h", 0.040), ("a", 0.220), ("-", 0.180), ("h", 0.030), ("a", 0.060),
          ("p", 0.028), ("-", 0.087), ("u", 0.320)],
         [(0, 252), (0.10, 276), (0.18, 268), (0.44, 356), (0.61, 344), (0.70, 402), (0.81, 372), (0.91, 330), (1.18, 214)],
         [(0, 0.38), (0.12, 0.42), (0.19, 0.55), (0.44, 0.85), (0.62, 1.30), (0.76, 1.25), (0.89, 1.05), (1.02, 0.65), (1.18, 0.10)]),
    )[i]
    out = sneeze(rng, sounds, pitch, accent, 2700, 1500, tremor=0.014, wander=0.007, tilt=5200, noise_floor=0.13, glide=0.045)
    return room(apply(out, high(150)), 0.16)


# --- Mina ------------------------------------------------------------------------------------------------------------

GIRL = {"tract": 1.20, "tremor": 0.0, "wander": 0.005, "tilt": 4400, "noise_floor": 0.10}


def mina(rng, sounds, pitch, wet=0.10, **options):
    """15 yaşında, neşeli, biraz soluklu bir kız sesi: ağız boşluğu küçük, perdesi titremez ama zıplar."""
    return room(apply(speak(rng, sounds, pitch, **{**GIRL, **options}), high(170), low(6200, 0.65)), wet)


def mina_talk(rng, i):
    """Anlamsız heceler; oyun bunları art arda çalıp cümle kurar. Her birinin kendi küçük ezgisi vardır."""
    sounds, pitch = (
        ([("n", 0.034), ("i", 0.084)], [(0, 296), (0.06, 338), (0.12, 330)]),
        ([("y", 0.034), ("a", 0.090)], [(0, 318), (0.06, 346), (0.13, 290)]),
        ([("m", 0.038), ("i", 0.082)], [(0, 284), (0.07, 306), (0.125, 344)]),
        ([("p", 0.020), ("o", 0.092)], [(0, 340), (0.05, 330), (0.12, 282)]),
        ([("v", 0.030), ("a", 0.088)], [(0, 286), (0.065, 334), (0.12, 312)]),
        ([("l", 0.032), ("i", 0.084)], [(0, 328), (0.06, 344), (0.12, 300)]),
        ([("y", 0.036), ("u", 0.086)], [(0, 298), (0.07, 312), (0.125, 342)]),
        ([("n", 0.032), ("e", 0.060), ("y", 0.038)], [(0, 312), (0.06, 340), (0.135, 284)]),
        ([("k", 0.022), ("ü", 0.082)], [(0, 344), (0.05, 338), (0.11, 296)]),
        ([("m", 0.030), ("a", 0.062), ("n", 0.042)], [(0, 280), (0.06, 318), (0.14, 346)]),
    )[i]
    return mina(rng, sounds, pitch, 0.07, glide=0.042, tail=0.035)


def mina_hmm(rng, i):
    """Önce merakla kıvrılan bir "hım?", sonra düşünürken ezgi tutturan bir "hmm-mm"."""
    if i == 0:
        return mina(rng, [("h", 0.040), ("ı", 0.075), ("m", 0.300)], [(0, 292), (0.12, 276), (0.26, 318), (0.42, 408)],
                    accent=[(0, 0.9), (0.12, 1.0), (0.28, 1.5), (0.42, 0.5)])
    return mina(rng, [("h", 0.035), ("m", 0.250), ("ı", 0.030), ("m", 0.300)],
                [(0, 288), (0.12, 330), (0.26, 300), (0.33, 344), (0.46, 356), (0.62, 284)],
                accent=[(0, 0.9), (0.12, 1.5), (0.25, 0.8), (0.31, 0.9), (0.42, 1.5), (0.62, 0.4)])


def mina_surprise(rng, i):
    """Şaşırma: kısacık bir "a!", hayran bir "ooo", inanamayan bir "eee?"."""
    sounds, pitch, accent = (
        ([("a", 0.27)], [(0, 316), (0.07, 452), (0.15, 430), (0.28, 322)], [(0, 0.5), (0.05, 1.2), (0.15, 1.0), (0.27, 0.2)]),
        ([("o", 0.44)], [(0, 286), (0.13, 372), (0.29, 424), (0.45, 352)], [(0, 0.4), (0.08, 1.0), (0.30, 1.1), (0.44, 0.2)]),
        ([("e", 0.42), ("y", 0.05)], [(0, 330), (0.10, 306), (0.24, 326), (0.47, 474)],
         [(0, 0.5), (0.05, 1.0), (0.24, 0.9), (0.40, 1.1), (0.47, 0.3)]),
    )[i]
    return mina(rng, sounds, pitch, 0.15, accent=accent, tilt=5000, noise_floor=0.12)


def mina_angry(rng, i):
    """Mina'nın kızması kimseyi korkutmaz: mızmızlanır, söylenir, "hıh!" deyip surat asar."""
    if i == 2:
        out = np.zeros(int(0.85 * RATE))
        cluck = [(1420, 0.8, 0.005), (2250, 0.9, 0.0055), (3300, 0.35, 0.003), (640, 0.5, 0.007)]
        tongue = ((0.0005, 1.0), (0.005, 0.45), (0.012, 0.2))
        for at, power in ((0.0, 0.47), (0.155, 0.56)):
            put(out, power * level(knock(rng, 0.12, cluck, tongue, contact=0.0005)), at)
        pout = mina(rng, [("h", 0.060), ("ı", 0.105), ("m", 0.100)], [(0, 318), (0.08, 388), (0.17, 330), (0.27, 262)],
                    accent=[(0, 1.3), (0.09, 1.2), (0.17, 0.9), (0.26, 0.4)], tilt=5400)
        put(out, level(pout), 0.375)
        return out
    sounds, pitch = (
        ([("y", 0.040), ("a", 0.075), ("y", 0.035), ("a", 0.075), ("y", 0.035), ("a", 0.200)],
         [(0, 318), (0.075, 384), (0.13, 322), (0.19, 392), (0.245, 330), (0.32, 412), (0.46, 288)]),
        ([("h", 0.035), ("e", 0.090), ("y", 0.045), ("n", 0.030), ("a", 0.065), ("p", 0.026), ("ı", 0.060), ("y", 0.035),
          ("o", 0.075), ("n", 0.060)],
         [(0, 330), (0.07, 402), (0.17, 296), (0.24, 352), (0.33, 318), (0.40, 366), (0.53, 268)]),
        None,
        ([("n", 0.032), ("a", 0.052)] * 3 + [("n", 0.032), ("a", 0.185)],
         [(0, 350), (0.055, 398), (0.09, 344), (0.14, 384), (0.175, 332), (0.225, 368), (0.26, 322), (0.33, 386), (0.47, 262)]),
    )[i]
    end = sum(span for _, span in sounds)
    accent = [(0, 0.8), (0.08, 1.1), (end * 0.7, 1.05), (end, 0.45)]
    return mina(rng, sounds, pitch, accent=accent, tilt=5400, rough=0.06, glide=0.042)


def mina_laugh(rng, i):
    """Kıkırdama: birincisi "hihihi", ikincisi ağzını eliyle kapatmış gibi "ehehe"."""
    vowel, beats, top, breath, span = (("i", 6, 436, 0.050, 0.060), ("e", 5, 398, 0.054, 0.070))[i]
    sounds, pitch, accent, at = [], [], [], 0.0
    for k in range(beats):                                   # her "hi" biraz daha pes, biraz daha uzun ve hafif
        power = (1.0 - 0.12 * k) * (0.86 if k % 2 else 1.0)
        fall = top * (1 - 0.04 * k) * (1.045 if k % 2 else 1.0)
        begin, end = at + breath, at + breath + span + 0.007 * k
        sounds += [("h", breath), (vowel, end - begin)]
        pitch += [(at + 0.02, fall * 0.98), (begin + 0.45 * span, fall), (end, fall * 0.86)]
        accent += [(at, 0.75 * power), (begin + 0.020, power)]
        at = end
    return mina(rng, sounds, pitch, 0.13, accent=accent, noise_floor=0.17, tilt=4000, glide=0.036)


def mina_snore(rng, i):
    """Uyku: tüy gibi bir "suu" ile nefes alır, minicik bir "pü" ve incecik bir "piii" ile verir."""
    length = 4.0
    t = seconds(length)
    draw = curve(t, (0.20, 0), (0.70, 0.75), (1.25, 1), (1.55, 0))
    out = 0.50 * painted(rng, length, lambda t, f: bump(f, curve(t, (0.2, 1050), (1.5, 1650)), 0.75)) * draw
    nose = 2 * np.pi * np.cumsum(curve(t, (0.4, 248), (1.0, 282), (1.5, 300))) / RATE
    flutter = 1 + 0.45 * np.sin(2 * np.pi * np.cumsum(curve(t, (0.4, 21), (1.5, 26))) / RATE)
    purr = apply(np.sin(nose) + 0.5 * np.sin(2 * nose) + 0.22 * np.sin(3 * nose), low(900))
    out += 0.20 * purr * flutter * curve(t, (0.55, 0), (0.95, 1), (1.5, 0))
    put(out, 0.55 * bubble(640, 0.7, 1.3), 2.02)
    blow = curve(t, (2.02, 0), (2.10, 1), (2.5, 0.45), (3.3, 0.18), (3.6, 0))
    out += 0.36 * painted(rng, length, lambda t, f: bump(f, curve(t, (2.0, 1100), (2.3, 1500), (3.6, 1050)), 0.7)) * blow
    lips = curve(t, (2.12, 880), (2.40, 1175), (2.95, 1108), (3.5, 830)) * (1 + 0.010 * np.sin(2 * np.pi * 5.8 * t))
    whistle = np.sin(2 * np.pi * np.cumsum(lips) / RATE) * (1 + 0.10 * hiss(rng, length, low(24)))
    return room(out + 0.42 * whistle * curve(t, (2.12, 0), (2.42, 1), (2.9, 0.65), (3.5, 0)), 0.18, True)


def mina_hum(rng, i):
    """Oyun konsoluyla oynarken tutturduğu ezgi: ana ezginin zıplayan ritmi, önce ağzı kapalı "hım hım", sonra "na na na"."""
    beat, start, length = 0.60, 0.10, 9.6
    song = ("C4:.5 F4:.5 A4 G#4:.5 A4:.5 F4 | G4:1.5 E4:.5 C4:1.4 -:.6 |"
            "D4:.5 G4:.5 Bb4 A4:.5 Bb4:.5 G4 | A4:1.5 G4:.5 F4:1.4 -:.6")
    count = int(np.ceil(length / STEP)) + 2
    frames = np.arange(count) * STEP
    pitch, power, wide = np.full(count, float(hertz(60))), np.zeros(count), np.zeros(count)
    for at, span, (note,), _, _ in notes(song, 4):
        begin, end = start + at * beat, start + (at + span) * beat
        pitch[frames >= begin - 0.022] = hertz(note)
        stop = end - (0.05 if span < 1 else 0.10)
        swell = curve(frames, (begin - 0.015, 0), (begin + 0.045, 1), (max(begin + 0.05, stop - 0.09), 0.78), (stop + 0.03, 0))
        power = np.maximum(power, swell * (1.0 if span >= 1 else 0.85))
        if at >= 8:                                          # ikinci yarı: "n"den açılan "a"
            opened = curve(frames, (begin + 0.010, 0), (begin + 0.080, 1), (stop - 0.03, 1), (stop + 0.04, 0))
            wide = np.maximum(wide, opened)
    vibrato = 0.10 * np.sin(2 * np.pi * 5.6 * frames) * np.clip(power - 0.75, 0, 1) / 12
    pitch = np.exp(smooth(np.log(pitch), 0.060)) * 2 ** vibrato
    nose, mouth = np.array((290, 1180, 2300, 3500, 4700)) * 1.20, np.array((760, 1420, 2700, 3850, 4700)) * 1.20
    formants = np.exp(np.log(nose) * (1 - wide[:, None]) + np.log(mouth) * wide[:, None])
    widths = np.array((240, 280, 340, 420, 450)) * (1 - 0.45 * wide[:, None])
    out = voice(rng, length, pitch, power * (1 - 0.72 * wide), formants, widths, np.zeros(count), wander=0.005, tilt=3300,
                noise_floor=0.10)
    inhale = sum(curve(seconds(length), (at, 0), (at + 0.12, 1), (at + 0.22, 0)) for at in (start + 7.5 * beat, length - 0.27))
    breath = painted(rng, length, lambda t, f: bump(f, 1900, 0.8)) * inhale
    return room(apply(out / out.std() + 0.05 * breath, high(170), loop=True), 0.16, True)


def light_steps(rng, i):
    """Tavşanlı terlikle hafif adım: topuk usulca değer, parmak ucu hemen ardından seker."""
    length = 0.26
    out = level(knock(rng, length, [(138, 1.0, 0.020), (236, 0.9, 0.016), (398, 0.6, 0.010), (690, 0.3, 0.006)],
                      ((0.001, 1.0), (rng.uniform(0.042, 0.056), 0.55)), contact=0.0042, amount=0.10))
    drag = painted(rng, length, lambda t, f: curve(t, (0.004, 0), (0.022, 1), (0.06, 0.55), (0.13, 0))
                   * bump(f, curve(t, (0, 950), (0.06, 1700), (0.13, 1200)), 1.0), hop=128)
    return room(out + 0.24 * level(drag), 0.13)


def mina_sneeze(rng, i):
    """Mina hapşırır: yavru kedi gibi. "Hi... hii... hapşi!"; ikincisinde utanıp "hihi" der."""
    sounds, pitch, accent = (
        ([("h", 0.035), ("i", 0.075), ("-", 0.075), ("h", 0.035), ("i", 0.140), ("-", 0.120), ("h", 0.024), ("a", 0.050),
          ("p", 0.024), ("-", 0.075), ("i", 0.150)],
         [(0, 318), (0.09, 366), (0.19, 344), (0.36, 440), (0.48, 430), (0.54, 520), (0.62, 505), (0.70, 460), (0.80, 330)],
         [(0, 0.40), (0.11, 0.45), (0.19, 0.55), (0.35, 0.75), (0.47, 1.25), (0.58, 1.25), (0.67, 1.0), (0.80, 0.15)]),
        ([("h", 0.040), ("a", 0.120), ("-", 0.150), ("h", 0.022), ("a", 0.045), ("p", 0.022), ("-", 0.070), ("i", 0.110),
          ("-", 0.150), ("h", 0.035), ("i", 0.045), ("h", 0.035), ("i", 0.055)],
         [(0, 300), (0.15, 392), (0.30, 410), (0.36, 508), (0.45, 480), (0.55, 350), (0.70, 372), (0.76, 404), (0.80, 380),
          (0.89, 330)],
         [(0, 0.45), (0.15, 0.70), (0.30, 1.25), (0.39, 1.25), (0.48, 1.0), (0.57, 0.12), (0.70, 0.40), (0.77, 0.50), (0.83, 0.42),
          (0.90, 0.20)]),
    )[i]
    out = sneeze(rng, sounds, pitch, accent, 3300, 2000, **GIRL, glide=0.040)
    return room(apply(out, high(170), low(6500, 0.7)), 0.14)


# ad -> (kopya sayısı, 0 ise dosya adı numarasızdır; üreten işlev; algılanan yükseklik (LUFS, en yüksek 0.4 sn); döngü mü)
SOUNDS = {
    "can": (3, gold_bell, -21, False),
    "piyano": (0, piano_key, -20, False),
    "miyav_nota": (0, singing_meow, -18, False),
    "top_havuzu": (4, ball_pool, -24, False),
    "trambolin": (2, boing, -21, False),
    "teker": (0, wheel, -24, True),
    "robot": (2, robot, -24, False),
    "robot_motor": (0, robot_motor, -25, True),
    "kazima": (4, card_scratch, -25, False),
    "domino": (4, domino, -26, False),
    "toz_tavsani": (3, dust_bunny, -22, False),
    "dogru": (0, right, -22, False),
    "yanlis": (0, wrong, -23, False),
    "say": (0, count_tick, -26, False),
    "basla": (0, start, -21, False),
    "bitti": (0, finished, -20, False),
    "yildiz": (3, star, -22, False),
    "kombo": (0, combo, -23, False),
    "kutu_otur": (2, box_sit, -24, False),
    "misir_pat": (5, popcorn, -24, False),
    "misir_makinesi": (0, popcorn_machine, -27, True),
    "blender": (0, blender, -23, True),
    "kapak_pat": (0, lid_pop, -21, False),
    "buzdolabi_ac": (0, fridge_open, -23, False),
    "buzdolabi_kapan": (0, fridge_close, -22, False),
    "hamur": (3, dough, -25, False),
    "kilic": (3, swish, -26, False),
    "meyve": (4, juicy_cut, -22, False),
    "bayrak": (2, flag, -23, False),
    "mektup": (3, letter, -26, False),
    "camasir_don": (0, spin_cycle, -23, True),
    "macun": (3, toothpaste, -22, False),
    "kurutma": (0, hair_dryer, -24, True),
    "terazi": (2, scale, -24, False),
    "semsiye": (0, umbrella, -21, False),
    "ruzgar": (0, wind, -27, True),
    "kopuk_makinesi": (0, bubble_machine, -26, True),
    "klavye": (6, typing, -29, False),
    "bildirim": (0, notice, -23, False),
    "kurma": (2, wind_up, -26, False),
    "muzik_kutusu": (0, music_box_loop, -23, True),
    "boya": (3, paint_paw, -24, False),
    "pence_motor": (0, claw_motor, -25, True),
    "pence_kapan": (0, claw_close, -23, False),
    "odul": (0, prize, -21, False),
    "nine_hapsu": (2, nine_sneeze, -18, False),
    "mina_konus": (10, mina_talk, -19, False),
    "mina_hmm": (2, mina_hmm, -20, False),
    "mina_sasir": (3, mina_surprise, -17.5, False),
    "mina_kizgin": (4, mina_angry, -18, False),
    "mina_gul": (2, mina_laugh, -19, False),
    "mina_horla": (1, mina_snore, -28, True),
    "mina_mirilda": (1, mina_hum, -25, True),
    "mina_adim": (4, light_steps, -30, False),
    "mina_hapsu": (2, mina_sneeze, -18, False),
}


# --- Yazma -----------------------------------------------------------------------------------------------------------

def seal(path, x):
    """Oyun döngüyü dosyanın sonuna kadar çalar, yani write()'ın eklediği 64 örneklik kuyruk da duyulur. Kuyruk burada döngünün
    başından sonuna doğru kaydırılır: hem dosyanın sonundan hem asıl döngü noktasından başa ek yeri olmadan dönülür."""
    blend = np.sin(np.linspace(0, np.pi / 2, 64)) ** 2
    tail = np.round((x[:64] * (1 - blend) + x[-64:] * blend) * 32767).astype("<i2").tobytes()
    content, at = bytearray(path.read_bytes()), 44 + 2 * len(x)
    content[at:at + len(tail)] = tail
    path.write_bytes(content)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = Path(arguments[0]), arguments[1:]
    unknown = [name for name in wanted if name not in SOUNDS]
    if unknown:
        raise SystemExit(f"Böyle bir ses yok: {', '.join(unknown)}")
    folder.mkdir(parents=True, exist_ok=True)
    for name, (count, build, target, loop) in SOUNDS.items():
        if wanted and name not in wanted:
            continue
        for i in range(max(1, count)):
            stem = f"{name}_{i + 1}" if count else name
            rng = np.random.default_rng(zlib.crc32(stem.encode()))
            x = finish(build(rng, i), target, loop)
            write(folder / f"{stem}.wav", x, loop)
            if loop:
                seal(folder / f"{stem}.wav", x)
            print(f"{stem:16} {len(x) / RATE:5.2f} sn  tepe {np.abs(x).max():.2f}  {loudness(x, loop):6.1f} LUFS",
                  "döngü" if loop else "")


if __name__ == "__main__":
    main()
