"""Tanıtım videosunu kurar: çekimleri müziğin vuruşlarına dizer, yazıları ekler, sesi dengeler, mp4 yazar.

Kullanım: blender -b --factory-startup --python tools/fragman/kurgu.py -- <tr|en> <çıktı.mp4>
Denetim için: çıktı .wav ise yalnızca ses, uzantısız ise sonda verilen kareler PNG olarak yazılır.
Çekimler build/fragman klasöründen (cek.sh), yazılar build/fragman/yazi klasöründen (yazilar.gd) gelir.
"""
import itertools
import os
import sys
import wave

import bpy
import numpy as np

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILM = os.path.join(KOK, "build", "fragman")
MUZIK = os.path.join(KOK, "assets", "music")
SES = os.path.join(KOK, "assets", "audio")
FPS = 60
HIZ = 48000
KOVALAMA = 4 * 60 / 168 * FPS     # bir ölçü, kare olarak
TEMA = 4 * 60 / 104 * FPS
YUKSEKLIK = -15.0                 # bütün videonun hedef yüksekliği (LUFS)
TAVAN = 10 ** (-1.2 / 20)         # sesin geçemeyeceği tepe
KIRILMA = 128                     # fincanın yere vurduğu kare (kadrajın başından)

dil, cikti, *kareler = sys.argv[sys.argv.index("--") + 1:]


def kadrajlar():
    """Her çekimin kullanılacak ilk ve son karesi."""
    out = {}
    for satir in open(os.path.join(FILM, "kadraj.txt"), encoding="utf-8"):
        ad, bas, son = satir.split()
        out[ad] = (int(bas), int(son))
    return out


KADRAJ = kadrajlar()
sahne = bpy.context.scene
cizim = sahne.render
# Kare hızı şeritlerden önce ayarlanmalı: Blender sesin kaç kare sürdüğünü o anki hıza göre hesaplıyor.
cizim.fps, cizim.fps_base = FPS, 1.0
seritler = sahne.sequence_editor_create().strips
# Her şerit kendi kanalında durur: Blender aynı kanalda üst üste gelen şeritleri kendiliğinden kaydırıyor.
goruntu_kanali, ses_kanali, yazi_kanali = itertools.count(1), itertools.count(30), itertools.count(80)


def film_adi(ad):
    return f"{ad}_{dil}" if f"{ad}_{dil}" in KADRAJ else ad


def anahtar(sey, alan, noktalar):
    """Bir değeri verilen karelerde verilen değerlere bağlar."""
    for kare, deger in noktalar:
        setattr(sey, alan, deger)
        sey.keyframe_insert(alan, frame=kare)


def cekim(ad, bas, boy, atla=0, ses=1.0, belir=0):
    """Çekimi zaman çizgisine koyar. atla: kadrajın ilk karesinden sonra (eksi ise önce) kaç kare geçilecek.
    belir: alttaki görüntünün üstünde kaç karede belirsin."""
    dosya = os.path.join(FILM, film_adi(ad) + ".avi")
    ilk, son = KADRAJ[film_adi(ad)]
    ilk += atla
    bas, boy = round(bas), round(boy)
    if ilk + boy > son:
        print(f"KISA: {ad} {boy} kare istiyor, {son - ilk} kare var")
    goruntu = seritler.new_movie(ad, dosya, next(goruntu_kanali), bas - ilk)
    goruntu.frame_offset_start = ilk
    goruntu.frame_final_duration = boy
    if belir:
        goruntu.blend_type = "ALPHA_OVER"
        anahtar(goruntu, "blend_alpha", [(bas, 0.0), (bas + belir, 1.0)])
    kayit = seritler.new_sound(ad + "_ses", dosya, next(ses_kanali), bas - ilk)
    kayit.frame_offset_start = ilk
    kayit.frame_final_duration = boy
    # Kesmelerde çıtırtı olmasın diye sesin iki ucu yumuşar.
    anahtar(kayit, "volume", [(bas, 0.0), (bas + 3, ses), (bas + boy - 4, ses), (bas + boy, 0.0)])
    return bas + boy


def yazi(ad, bas, boy):
    """Yazı alttan hafifçe yükselerek belirir, sönerek gider."""
    bas, boy = round(bas), round(boy)
    dosya = os.path.join(FILM, "yazi", f"{ad}_{dil}.png")
    serit = seritler.new_image(ad + "_yazi", dosya, next(yazi_kanali), bas, fit_method="ORIGINAL")
    serit.frame_final_duration = boy
    serit.alpha_mode = "PREMUL"
    serit.blend_type = "ALPHA_OVER"
    anahtar(serit, "blend_alpha", [(bas, 0.0), (bas + 9, 1.0), (bas + boy - 10, 1.0), (bas + boy - 1, 0.0)])
    anahtar(serit.transform, "offset_y", [(bas, -34.0), (bas + 14, 0.0)])


def muzik(ad, bas, atla, boy, guc, noktalar):
    """Müziği verilen karede, parçanın verilen yerinden başlatır. noktalar: [(kare, güç)] çizelgesi."""
    bas, atla, boy = round(bas), round(atla), round(boy)
    serit = seritler.new_sound(ad, os.path.join(MUZIK, ad + ".ogg"), next(ses_kanali), bas - atla)
    serit.frame_offset_start = atla
    serit.frame_final_duration = boy
    anahtar(serit, "volume", [(round(k), g * guc) for k, g in noktalar])
    if serit.frame_final_start != bas or atla + boy > serit.content_duration:
        raise SystemExit(f"{ad} müziği yerinde değil ya da kısa: {serit.frame_final_start}, {serit.content_duration}")


def efekt(ad, bas, guc=1.0):
    serit = seritler.new_sound("efekt_" + ad, os.path.join(SES, ad + ".wav"), next(ses_kanali), round(bas))
    serit.volume = guc


def karart(noktalar):
    bas, son = round(noktalar[0][0]), round(noktalar[-1][0])
    perde = seritler.new_effect("perde", "COLOR", 120, bas, length=son - bas + 1)
    perde.color = (0.0, 0.0, 0.0)
    perde.blend_type = "ALPHA_OVER"
    anahtar(perde, "blend_alpha", [(round(k), g) for k, g in noktalar])


# --- Zaman çizgisi ---------------------------------------------------------------------------------------------------

# 1. Yağmurlu gece ve sakin sabah: müzik kutusu
son_yagmur = cekim("yagmur", 1, 354, ses=0.8)
yazi("yagmur", 67, 190)
son_sabah = cekim("sabah", son_yagmur, 234, ses=1.0)
yazi("sabah", son_yagmur + 24, 180)
kirik = son_sabah + KIRILMA
muzik("opening", 1, 0, kirik + 2, 0.62, [(1, 0.0), (20, 1.0), (kirik - 2, 1.0), (kirik + 2, 0.0)])


# 2. Fincan kırılır, kovalama müziği tam o anda girer. Ölçü: 1,43 sn
def olcu(n):
    return kirik + n * KOVALAMA


cekim("fincan", son_sabah, olcu(2) - son_sabah, ses=1.6)
yazi("fincan", olcu(0.42), 1.45 * KOVALAMA)
sira = [
    # çekim, süre (ölçü), kadraj kayması, ses, yazı, yazının girişi ve süresi (ölçü)
    ("vazolar", 2.0, 6, 1.3, "ev", 0.15, 3.7),
    ("tencere", 2.0, 2, 1.2, None, 0, 0),
    ("un", 2.0, -2, 1.4, None, 0, 0),
    ("tuy", 2.0, 6, 1.2, None, 0, 0),
    ("kopuk", 2.0, 6, 1.6, None, 0, 0),
    ("lokma", 1.5, 14, 2.0, "lokma", 0.1, 1.35),
    ("gorev", 2.5, 0, 2.2, "gorev", 0.5, 1.9),
    ("lav", 2.0, 0, 2.0, "mini", 0.2, 3.1),
    ("bowling", 1.5, -15, 1.8, None, 0, 0),
    ("kovala", 1.0, 8, 2.2, "kovala", 0.08, 0.9),
    ("sepet", 2.0, 4, 1.8, "sepet", 0.2, 1.75),
]
n = 2.0
for ad, sure, atla, ses, yazili, giris, yazi_suresi in sira:
    boy = round(olcu(n + sure)) - round(olcu(n))
    if ad == "gorev":
        # "Dıt dıt" ile kutunun belirmesi arasındaki bekleme atlanır; saat ikisinde de aynı yerde.
        cekim(ad, olcu(n), 72, atla, ses)
        cekim(ad, olcu(n) + 62, boy - 62, 112, ses, belir=8)
    else:
        cekim(ad, olcu(n), boy, atla, ses)
    if yazili:
        yazi(yazili, olcu(n + giris), yazi_suresi * KOVALAMA)
    n += sure
assert abs(n - 22.5) < 1e-6, n
kapanis = olcu(n)                                          # müziğin alkışla durduğu an
muzik("kovalama", kirik, 0, kapanis - kirik + 40, 1.5,
      [(kirik, 1.0), (olcu(13.35), 1.0), (olcu(13.5), 0.40), (olcu(15.3), 0.40), (olcu(15.9), 1.0),
       (kapanis + 8, 1.0), (kapanis + 40, 0.0)])

# 3. Barış, kılıklar: ana ezgi. Ölçü: 2,31 sn
ezgi = kapanis + 30
son_kucak = cekim("kucak", kapanis, round(ezgi + 2 * TEMA) - round(kapanis), -8, 1.6)
yazi("kucak", ezgi + 20, 1.6 * TEMA)
son_dolap = cekim("dolap", son_kucak, round(ezgi + 4 * TEMA) - son_kucak, 0, 1.0)
yazi("dolap", son_kucak + 10, 1.85 * TEMA)
muzik("menu", ezgi, 0, 4 * TEMA + 30, 1.25, [(ezgi, 1.0), (son_dolap, 1.0), (son_dolap + 30, 0.0)])

# 4. Kilitli kapı: gecenin müziği. Sonra oyunun adı, ezginin son iki ölçüsü ve bir miyav.
son_kapi = cekim("kapi", son_dolap, 202, 0, 1.0)
yazi("kapi", son_dolap + 34, 160)
muzik("gece", son_dolap, 0, 202, 0.8, [(son_dolap, 1.0), (son_kapi - 14, 1.0), (son_kapi, 0.0)])
SON = round(son_kapi + 2 * TEMA + 104)
cekim("ad", son_kapi, SON - son_kapi, 10, 0.5)
yazi("son", son_kapi + 40, SON - son_kapi - 44)
muzik("menu", son_kapi, 22 * TEMA, 2 * TEMA + 60, 1.35,
      [(son_kapi, 1.0), (son_kapi + 2 * TEMA - 6, 1.0), (son_kapi + 2 * TEMA + 44, 0.0)])
efekt("miyav_1", son_kapi + 2 * TEMA + 8, 1.0)
karart([(1, 1.0), (30, 0.0), (31, 0.0), (SON - 26, 0.0), (SON - 2, 1.0), (SON, 1.0)])
sahne.frame_start, sahne.frame_end = 1, SON


# --- Sesin son işlemi ------------------------------------------------------------------------------------------------

def yukseklik(x):
    """Kapılı bütünleşik yükseklik (BS.1770'e yakın; süzgeçler frekans alanında)."""
    f = np.fft.rfftfreq(len(x), 1 / HIZ)
    raf = 1 + (10 ** (4 / 20) - 1) / (1 + (1500 / np.maximum(f, 1e-3)) ** 4)
    agir = raf / np.sqrt(1 + (38 / np.maximum(f, 1e-3)) ** 4)
    k = np.fft.irfft(np.fft.rfft(x, axis=0) * agir[:, None], len(x), axis=0)
    toplam = np.concatenate([[0.0], np.cumsum((k ** 2).sum(axis=1))])
    bas = np.arange(0, len(x) - int(0.4 * HIZ), int(0.1 * HIZ))
    guc = (toplam[bas + int(0.4 * HIZ)] - toplam[bas]) / int(0.4 * HIZ)
    guc = guc[guc > 10 ** ((-70 + 0.691) / 10)]
    return -0.691 + 10 * np.log10(guc[guc > 0.1 * guc.mean()].mean())


def sinirla(x, adim=64, bakis=5, birakma=0.12):
    """Tepeleri önceden görüp yumuşakça kısar; hiçbir örnek TAVAN'ı geçmez."""
    parca = int(np.ceil(len(x) / adim))
    dolu = np.zeros(parca * adim)
    dolu[:len(x)] = np.abs(x).max(axis=1)
    istenen = np.minimum(1.0, TAVAN / np.maximum(dolu.reshape(parca, adim).max(axis=1), 1e-9))
    dar = np.pad(istenen, bakis, constant_values=1.0)
    dar = np.min([dar[i:i + parca] for i in range(2 * bakis + 1)], axis=0)
    donus = 1 - np.exp(-adim / HIZ / birakma)
    for i in range(1, parca):
        dar[i] = min(dar[i], dar[i - 1] + (1 - dar[i - 1]) * donus)
    pencere = np.hanning(2 * bakis + 1)
    yumusak = np.convolve(np.pad(dar, bakis, mode="edge"), pencere / pencere.sum(), mode="valid")
    kazanc = np.interp(np.arange(len(x)), np.arange(parca) * adim + adim / 2, yumusak)
    return np.clip(x * kazanc[:, None], -TAVAN, TAVAN)


def dengele(yol):
    """Karışımı hedef yüksekliğe getirir, tepeleri sınırlar, aynı dosyaya yazar."""
    with wave.open(yol) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), dtype="<i4").reshape(-1, f.getnchannels()) / 2.0 ** 31
    ham, y = yukseklik(x), x
    for _ in range(4):
        y = sinirla(x * 10 ** ((YUKSEKLIK - ham) / 20))
        ham += yukseklik(y) - YUKSEKLIK
    print(f"SES karışım {yukseklik(x):.1f} -> {yukseklik(y):.1f} LUFS, tepe {20 * np.log10(np.abs(y).max()):.1f} dB")
    with wave.open(yol, "wb") as f:
        f.setnchannels(y.shape[1])
        f.setsampwidth(2)
        f.setframerate(HIZ)
        f.writeframes((y * 32767).astype("<i2").tobytes())


def ses_yaz(yol):
    sahne.render.ffmpeg.audio_mixrate = HIZ
    sahne.render.ffmpeg.audio_channels = "STEREO"
    # Karışım 32 bit yazılır; tepeler taşmasın diye kısık alınır, dengele() yeniden açar.
    for serit in seritler:
        if serit.type == "SOUND":
            serit.mute = False
    sahne.sequence_editor.active_strip = None
    sahne.audio_volume = 0.25
    bpy.ops.sound.mixdown(filepath=yol, container="WAV", codec="PCM", format="S32")
    sahne.audio_volume = 1.0
    dengele(yol)


# --- Yazma -----------------------------------------------------------------------------------------------------------

cizim.resolution_x, cizim.resolution_y, cizim.resolution_percentage = 1920, 1080, 100
cizim.use_sequencer, cizim.use_compositing = True, False
sahne.view_settings.view_transform = "Standard"            # Blender'ın film görünümü renkleri değiştirmesin
sahne.view_settings.look = "None"
sahne.sequencer_colorspace_settings.name = "sRGB"
resim = cizim.image_settings
print(f"SÜRE {SON / FPS:.1f} sn, {SON} kare; kırılma {kirik}, kapanış {round(kapanis)}, kapı {son_dolap}, ad {son_kapi}")
if cikti.endswith(".wav"):
    ses_yaz(cikti)
elif cikti.endswith(".mp4"):
    karisim = os.path.join(FILM, f"ses_{dil}.wav")
    ses_yaz(karisim)
    for serit in list(seritler):
        if serit.type == "SOUND":
            seritler.remove(serit)
    seritler.new_sound("karisim", karisim, 30, 1)
    resim.media_type = "VIDEO"
    resim.file_format = "FFMPEG"
    f = cizim.ffmpeg
    f.format, f.codec, f.constant_rate_factor, f.ffmpeg_preset = "MPEG4", "H264", "HIGH", "GOOD"
    f.gopsize = 30
    f.audio_codec, f.audio_bitrate, f.audio_mixrate, f.audio_channels = "AAC", 256, HIZ, "STEREO"
    cizim.filepath = cikti
    bpy.ops.render.render(animation=True)
else:
    resim.file_format = "PNG"
    for kare in [int(k) for k in kareler]:
        sahne.frame_set(kare)
        cizim.filepath = f"{cikti}_{kare:04d}.png"
        bpy.ops.render.render(write_still=True)
