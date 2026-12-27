#!/usr/bin/env python3
"""assets/KAYNAKLAR.csv dosyasını yeniden yazar: her dosyanın adı, sahibi, lisansı ve hangi betikle üretildiği.

Dışarıdan alınan her dosya RECORDED tablosunda durur. Betiğin tanımadığı bir dosya kendiliğinden "bizim" sayılmaz:
adı aşağıya yazılana dek betik hata verir.

Kullanım: python3 tools/kaynaklar.py
"""

import ast
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SCRIPTS = ROOT / "tools" / "blender"

SITE = "https://bigsoundbank.com/"
# Joseph Sardin'in CC0 kayıtları: dosya -> özgün adı ve sayfası
RECORDED = {
    "cam_kir_1": ("Glass burst", "glass-burst-s0148.html"),
    "cam_kir_2": ("Broken glass of champagne", "broken-glass-of-champagne-s1591.html"),
    "seramik_kir_1": ("Broken plate 1", "broken-plate-1-s1643.html"),
    "seramik_kir_2": ("Broken plate 2", "broken-plate-2-s1644.html"),
    "seramik_kir_3": ("Broken plate 3", "broken-plate-3-s1645.html"),
    "seramik_kir_4": ("Broken plate 7", "broken-plate-7-s1649.html"),
    "miyav_1": ("Little meow of a cat", "little-meow-of-a-cat-s0494.html"),
    "miyav_2": ("Little meow of a cat 3", "little-meow-of-a-cat-3-s1473.html"),
    "miyav_3": ("Meow cat 1", "meow-cat-1-s1889.html"),
}

SOUNDS = {
    "cam_vur": "Cam vuruşu", "seramik_vur": "Seramik vuruşu", "ahsap_vur": "Ahşap vuruşu", "metal_vur": "Metal vuruşu",
    "kagit_vur": "Kâğıt vuruşu", "yumusak_vur": "Yumuşak vuruş", "plastik_vur": "Plastik vuruşu", "pati_savur": "Pati savurma",
    "pati_vur": "Pati vuruşu", "adim": "Adım", "adim_yumusak": "Halıda adım", "inis": "Yere iniş", "zipla": "Zıplama",
    "agiz_al": "Ağızla tutma", "agiz_birak": "Ağızdan bırakma", "surtme": "Sürtünme",
    "saat_dit": "Kol saati dıt dıt", "saat_titre": "Kol saati titreşimi", "gorev_adim": "Görev ilerledi", "gorev_bitti": "Görev bitti çıngırağı",
    "gorev_yeni": "Yeni görev pırıltısı", "anahtar": "Anahtar şıngırtısı", "dugme": "Parlak düğme bulundu", "kilit": "Asma kilit düşüyor",
    "deklansor": "Fotoğraf makinesi deklanşörü", "menu_sec": "Menü seçme", "menu_gez": "Menü gezinme", "kapi_ac": "Kapı açılışı",
    "kapi_kapan": "Kapı kapanışı", "kapi_tikla": "Kapı tıklatma", "tirmala": "Tırmalama", "tiktak": "Duvar saati tik tak", "soba": "Soba ateşi",
    "su_ak": "Akan musluk", "su_sicra": "Su sıçraması", "kopuk": "Köpük fışırtısı", "alarm": "Çift çanlı çalar saat", "telefon": "Eski telefon zili",
    "radyo": "Cızırtılı eski radyo", "kagit_ac": "Kâğıt rulosu açılıyor", "tuy": "Yastık patlaması", "un": "Un bulutu",
    "vicik": "Reçele basan pati", "isir": "Pastadan ısırık", "ordek": "Lastik ördek", "balon": "Balon patlaması", "zemberek": "Saat zembereği",
    "yaprak": "Yaprak hışırtısı", "sarkac_dur": "Sarkaç duruyor", "konfeti": "Konfeti", "gicirda": "Sallanan sandalye gıcırtısı",
    "tikirda": "Örgü şişi tıkırtısı", "giy": "Giysi hışırtısı", "yagmur": "Yağmur", "gok": "Gök gürültüsü", "alkis": "Alkış",
    "mirilti": "Kedi mırlaması", "tisla": "Kedi tıslaması", "yala": "Kedi yalanması", "nine_konus": "Nine konuşma hecesi",
    "nine_hmm": "Nine düşünüyor", "nine_sasir": "Nine şaşırıyor", "nine_kizgin": "Nine söyleniyor", "nine_gul": "Nine kıkırdıyor",
    "nine_horla": "Nine horluyor", "nine_mirilda": "Nine ezgi mırıldanıyor", "nine_adim": "Nine terlik adımı",
    "lokma_konus": "Lokma konuşma hecesi", "lokma_panik": "Lokma telaşlanıyor", "kabarcik": "Kabarcık",
}

MUSIC = {"ev": "Ev müziği", "kovalama": "Kovalama müziği", "gece": "Gece ninnisi", "menu": "Menü müziği", "final": "Kutlama müziği",
         "mini": "Mini oyun müziği", "opening": "Yağmurlu gece açılış müziği", "dongu": "Müziklerin döngü noktaları"}

COSTUMES = {"asci": "aşçı şapkası", "atki": "örgü atkı", "bere": "ponponlu bere", "cicek": "çiçek tacı", "denizci": "denizci kepi",
            "fotr": "fötr şapka", "fular": "fular", "gunes": "güneş gözlüğü", "hasir": "hasır şapka", "inci": "inci kolye",
            "kalp": "kalpli gözlük", "kazak": "kazak", "kol": "birinci şahıstaki pati için kol", "papyon": "papyon", "parti": "parti külahı",
            "pelerin": "pelerin", "tac": "altın taç", "tasma": "çıngıraklı tasma", "tisort": "çizgili tişört", "yagmurluk": "yağmurluk",
            "yelek": "yelek", "yuvarlak": "yuvarlak gözlük"}

# Dosya adında Türkçe harfi eksik kalan sözcükler
WORDS = dict(pair.split(":") for pair in """
acik:açık ahize:ahize alcak:alçak aski:askı askisi:askısı askili:askılı ayakkabi:ayakkabı ayakkabilik:ayakkabılık ayakli:ayaklı ayi:ayı
baharatlik:baharatlık balik:balık bez:bez bisküvi:bisküvi buyuk:büyük buzdolabi:buzdolabı calar:çalar camasir:çamaşır caydanlik:çaydanlık
cerceve:çerçeve cicek:çiçek cop:çöp corap:çorap dis:diş dolabi:dolabı dugme:düğme dunya:dünya duvar:duvar evye:evyeli fayans:fayans fincan:fincan fircalik:fırçalık
gardirop:gardırop gecit:geçit giris:giriş gozluk:gözlük hali:halı havuc:havuç isirik:ısırılmış kagidi:kâğıdı kagit:duvar&kâğıdı kapagi:kapağı kapali:kapalı
kapi:kapı kapisi:kapısı kalin:kalın kabi:kabı parfum:parfüm karo:yer&karosu kasasi:kasası kase:kâse kasik:kaşık kavanozu:kavanozu kedi:kedi kisa:kısa kiremit:kiremit kitaplik:kitaplık klozet:klozet kovasi:kovası
kruvasan:kruvasan kutlama:kutlama kuresi:küresi kutusu:kutusu kuvet:küvet lambri:lambri leke:leke limon:limon makinesi:makinesi masasi:masası mum:mum ocak:ocak
ordek:ördek orgu:örgü parilti:parıltı parti:parti pati:pati piyon:piyon rafi:rafı sah:şah saksi:saksı sallanan:sallanan samdan:şamdan sampuan:şampuan
sandik:sandık sapka:şapka sarkac:sarkaç satranc:satranç sepeti:sepeti semsiye:şemsiye semsiyelik:şemsiyelik sise:şişe siva:sıva su:su sunger:sünger supurge:süpürge surahi:sürahi sut:süt
tabagi:tabağı tahtasi:tahtası tasima:taşıma tezgah:tezgâh tirnak:tırnak&izi top:top tuy:tüy tuvalet:tuvalet unlem:ünlem un:un cim:çim cuvali:çuvalı yastik:yastık yildiz:yıldız
yumurta:yumurta yuvarlak:yuvarlak izi:izi soru:soru&işareti kasalar:kapı&kasaları cephe:evin&dışı bahce:bahçe avize:tavan&lambası fanus:fanus lokma:Lokma
""".split())
PLAIN = set("""
abajur anahtar asma ayna banyo battaniye bavul bot baloncuk balonlar bardak dergi domates ekmek elma ev evi fil flama foto gemi gizli gramofon havlu hediye hol
kale kalp kanepe kapak kapkek kar kasnak kavanoz kesme kilitli kilit kitap kol koltuk komodin konsol kova kumbara kupa kurabiye kutu lamba lavabo lobut
makyaj mama manzara masa mektup meyve minder mutfak muz nokta nota oda oklava oyuncak at parke paspas pasta perde peynir plak porselen portakal
puf radyo raf sabun saat saati salon sandalye sehpa sepet serili soba tablo tahta takvim tava televizyon telefon tencere teneke terlik tost tutacak tuzluk uzun vazo vezir yatak
yolluk yumak dolap portmanto tabak
""".split())


def title(stem):
    """Dosya adını okunur bir ada çevirir; tanımadığı sözcükte durur."""
    words = []
    for word in stem.split("_"):
        if word not in WORDS and word not in PLAIN:
            raise KeyError(word)
        words.append(WORDS.get(word, word).replace("&", " "))
    text = " ".join(words)
    return {"i": "İ"}.get(text[0], text[0].upper()) + text[1:]


def makers():
    """Model ve doku adı -> onu üreten betik."""
    found = {}
    for path in SCRIPTS.glob("*.py"):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.FunctionDef) and node.decorator_list:
                found.setdefault(node.name, path.name)
    return found


def ours(name, made_by):
    return "Proje", "OZGUN", "", f"tools/blender/{made_by} betiğiyle üretildi"


def row(path, made, more_sounds):
    name, stem = path.relative_to(ASSETS).as_posix(), path.stem
    folder = name.split("/")[0]
    if folder == "audio":
        if stem in RECORDED:
            label, page = RECORDED[stem]
            return name, label, "Joseph Sardin", "CC0-1.0", SITE + page, "kırpıldı, ses düzeyi eşitlendi"
        base, number = re.fullmatch(r"(.+?)_(\d+)", stem).groups()
        script = "make_more_sounds.py" if re.search(rf'"{base}"', more_sounds) else "make_sounds.py"
        return name, f"{SOUNDS[base]} {number}", *ours(name, script)
    if folder == "music":
        return name, MUSIC[stem], *ours(name, "make_music.py")
    if folder == "nine":
        return name, "Pamuk Nine", *ours(name, "make_nine.py")
    if folder == "cat":
        if stem.startswith("kostum_"):
            return name, "Kedi kostümü: " + COSTUMES[stem.removeprefix("kostum_")], *ours(name, "make_cat_body.py")
        return name, {"pati": "Kedi patisi", "govde": "Kedinin bütün gövdesi"}[stem], *ours(name, {"pati": "make_cat.py", "govde": "make_cat_body.py"}[stem])
    if folder == "props":
        base = stem.removesuffix("_parcalar")
        return name, title(base) + (" kırıkları" if base != stem else ""), *ours(name, "make_items.py")
    if folder == "house":
        return name, title(stem), *ours(name, "make_house.py")
    if folder == "textures":
        base = stem.removesuffix("_n")
        script = "make_marks.py" if made.get(base) == "make_marks.py" else "make_textures.py"
        return name, title(base) + (" kabartması" if base != stem else ""), *ours(name, script)
    if folder == "web":
        hour = {"sabah": "sabah", "ogle": "öğle", "ikindi": "ikindi", "aksam": "akşam", "gece": "gece", "yagmur": "yağmur"}[stem.removeprefix("isik_")]
        return name, f"Tarayıcı sürümünün ışık kaydı: {hour}", "Proje", "OZGUN", "", "tools/web_isik.sh ile oyundan ölçüldü"
    if name == "sayfa/kapak.jpg":
        return name, "Oyun sayfasının kapağı", "Proje", "OZGUN", "", "oyunun kendi ekran görüntüsü"
    if name == "ui/icon.svg":
        return name, "Oyun simgesi", "Proje", "OZGUN", "", ""
    raise KeyError(name)


def main():
    made = makers()
    more_sounds = (SCRIPTS / "make_more_sounds.py").read_text(encoding="utf-8")
    rows, unknown = [], []
    for path in sorted(ASSETS.rglob("*")):
        if not path.is_file() or path.suffix == ".import" or path.name in {"KAYNAKLAR.csv", ".DS_Store", ".gdignore"}:
            continue
        try:
            rows.append(row(path, made, more_sounds))
        except (KeyError, AttributeError) as error:
            unknown.append(f"{path.relative_to(ASSETS)}: adı bilinmiyor ({error})")
    if unknown:
        print("\n".join(unknown))
        return 1
    with (ASSETS / "KAYNAKLAR.csv").open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, lineterminator="\n").writerows([("dosya", "ad", "sahip", "lisans", "kaynak", "degisiklik"), *rows])
    print(f"{len(rows)} dosya yazıldı")
    return 0


if __name__ == "__main__":
    sys.exit(main())
