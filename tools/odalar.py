"""Odaların içi: hangi eşya nerede duruyor. Çalıştırılan dosya oda_diz.py'dir."""

import house_plan as plan

DOWN, UP, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)  # güney, kuzey, batı, doğu
KITAPLIK = [0.0995, 0.4695, 0.8395, 1.2095, 1.5795]  # kitaplığın raf yükseklikleri; üstü 1.978


def walls(name):
    """Odanın iç duvar yüzleri: batı, doğu, kuzey, güney."""
    (x0, x1), (z0, z1), _ = plan.ROOMS[name]
    return x0 + plan.INNER, x1 - plan.INNER, z0 + plan.INNER, z1 - plan.INNER


def salon(Room):
    r = Room("salon")
    w, e, n, s = walls("salon")
    # --- Oturma köşesi: kanepe televizyona bakar
    r.put("hali", 1.72, 0, 1.46, 90)
    r.put("kanepe", 0.54, 0, 1.46, 90, "nane", name="Kanepe")
    r.put("sehpa", 1.60, 0, 1.46, 90)
    r.put("koltuk", 2.40, 0, 2.30, 200, "hardal", name="Koltuk1")
    r.put("alcak_dolap", e - 0.23, 0, 1.42, -90)
    # Ayıcık pufa çıkan kedi televizyonla göz göze gelir (balık yakalama oyunu).
    r.put("ayi_puf", 2.68, 0, 1.37, -90, "krem")
    # --- Soba başı: Nine'nin örgüsü ve satrancı
    r.put("soba", 1.97, 0, n + 0.25, 0, name="Soba")
    r.put("sallanan_sandalye", 2.84, 0, -1.72, -52, name="SallananSandalye")
    r.put("koltuk", 1.08, 0, -1.32, 90, "lila", name="Koltuk2")
    chess = (1.85, -1.32)
    r.put("yuvarlak_sehpa", chess[0], 0, chess[1], name="SatrancSehpasi")
    r.put("ayakli_saat", 0.95, 0, n + 0.16, 0, name="AyakliSaat")
    case = (-0.10, n + 0.19)
    r.put("kitaplik", case[0], 0, case[1], 0)
    r.put("komodin", -2.66, 0, n + 0.21, 0)
    # --- Yemek masası
    table = (-1.78, -0.92)
    r.put("masa", table[0], 0, table[1], 90, name="Masa")
    for dx, dz, yaw, name in ((0, 1.02, 178, "Sandalye1"), (0, -1.02, 3, "Sandalye2"), (0.71, -0.28, -86, "Sandalye3"), (0.71, 0.36, -94, "Sandalye4")):
        r.put("sandalye", table[0] + dx, 0, table[1] + dz, yaw, name=name)
    # --- Güneybatı: konsol, kedi dolabı ve vazo rafı
    dresser = (w + 0.23, 2.02)
    r.put("konsol", dresser[0], 0, dresser[1], 90)
    r.put("kedi_dolabi", -1.02, 0, s - 0.19, 180, "gok", name="KediDolabi")
    r.put("raf", -0.36, 1.02, s - 0.12, 180, name="VazoRafi")
    r.put("tirmalama_diregi", -1.66, 0, s - 0.31, 160, name="TirmalamaDiregi")
    r.put("bitki_buyuk", -2.96, 0, s - 0.31, 0)
    # --- Kedi yolu: mantardan ya da ayıcığın başından yuvarlak deliğe, oradan kedi odasına
    r.put("pelus_dev", w + 0.43, 0, -2.18, 90, name="DevAyicik")
    r.put("kedi_mantar", w + 0.33, 0, -0.55, 90, "pembe", name="Mantar")
    r.put("kedi_basamak", w + 0.14, 0.92, -1.02, 90, "nane")
    r.put("kedi_basamak", w + 0.14, 1.25, -0.52, 90, "hardal")
    r.put("kedi_rafi", w + 0.15, 1.55, -1.45, 90, "pembe", name="DelikRafi")
    # --- Robot süpürge ve yuvası
    r.put("robot_yuvasi", -1.16, 0, n + 0.08, 0)
    r.put("robot_supurge", -1.16, 0, n + 0.395, 0, name="RobotSupurge")
    # --- Duvardaki beş tablo
    for k, (prop, x, y, z, yaw, tint) in enumerate((("tablo_manzara", w + 0.013, 1.44, 2.12, 90, "kahve"), ("tablo_balik", e - 0.013, 1.14, 2.22, -90, "hardal"), ("tablo_cicek", 2.78, 1.36, s - 0.013, 180, "erik"),
                                                    ("tablo_balik", -2.62, 1.04, n + 0.013, 0, "turkuaz"), ("tablo_cicek", -1.02, 1.36, s - 0.013, 180, "krem"))):
        r.put(prop, x, y, z, yaw, tint, name=f"Tablo{k + 1}", group="Tablolar", grip=1)
    r.put("kasnak", -0.36, 1.62, s - 0.015, 180, grip=1)
    r.put("poster_kedi", -3.42, 1.62, n + 0.002, 0, grip=1)
    r.put("duvar_tabagi", e - 0.015, 1.62, -1.10, -90, "lacivert")
    r.put("duvar_tabagi", e - 0.015, 1.42, -1.45, -90, "kirmizi")
    r.put("bulut_lamba", e, 1.80, 1.42, -90, name="BulutLamba")
    r.put("raf_bulut", e - 0.11, 1.10, -0.72, -90)
    r.put("saksi", e - 0.11, 1.10, -0.90, 40, "somon")
    r.put("isikli_tavsan", e - 0.11, 1.10, -0.56, -90)
    # --- Masanın üstü (0.75; x ±0.43, z ±0.75)
    t = 0.75
    def at(dx, dz):
        return table[0] + dx, table[1] + dz
    for dx, dz in ((-0.20, -0.40), (0.24, -0.28), (0.22, 0.34), (-0.18, 0.48)):
        r.put("tabak", at(dx, dz)[0], t, at(dx, dz)[1])
    for dx, dz in ((-0.04, -0.58), (0.30, -0.08), (0.32, 0.54), (-0.34, 0.32)):
        r.put("bardak", at(dx, dz)[0], t, at(dx, dz)[1])
    for prop, dx, dz, yaw, tint in (("vazo_yuvarlak", 0, 0.02, 0, "gok"), ("surahi", -0.30, 0, 30, "pembe"), ("tuzluk", -0.04, 0.22, 0, "nane"), ("kase", 0.28, 0.13, 0, None), ("elma", -0.20, 0.19, 40, None),
                                    ("portakal", -0.12, -0.18, 0, None), ("kupa", -0.32, -0.64, 200, "somon"), ("ekmek", -0.04, 0.65, 12, None), ("donut", -0.20, -0.40, 0, "pembe"), ("donut", 0.22, 0.34, 30, "lila")):
        x, z = at(dx, dz)
        r.put(prop, x, t + (0.021 if prop == "donut" else 0), z, yaw, tint)
    # --- Sehpa (0.43)
    c = 0.426
    r.put("dergi", 1.52, c, 1.17, 14, "gok")
    r.put("dergi", 1.53, c + 0.0075, 1.18, -8, "pembe")
    r.put("fincan", 1.72, c, 1.31, 40, "nane")
    r.put("fincan", 1.44, c, 1.69, 210, "pembe")
    r.put("kumbara", 1.76, c, 1.79, 120, "pembe")
    r.put("kar_kuresi", 1.62, c, 1.53, 0, "lacivert")
    r.put("samdan", 1.52, c, 1.43)
    r.put("mum", 1.79, c, 1.11, 0, "krem")
    # --- Satranç: Nine hamlesini düşünüyor
    y, step, bx, bz = 0.503, 0.0435, *chess
    r.put("satranc_tahtasi", bx, y, bz, 90, name="Tahta")
    y += 0.0245
    def square(column, row):
        return bx + (row - 3.5) * step, bz + (column - 3.5) * step
    white = (("kale", 0, 0), ("fil", 2, 0), ("vezir", 3, 0), ("sah", 4, 0), ("at", 5, 2), ("piyon", 0, 1), ("piyon", 2, 2), ("piyon", 4, 3), ("piyon", 6, 1))
    black = (("kale", 7, 7), ("fil", 5, 7), ("vezir", 3, 5), ("sah", 4, 7), ("at", 1, 5), ("piyon", 1, 6), ("piyon", 3, 4), ("piyon", 5, 6), ("piyon", 7, 5))
    for side, pieces, yaw in (("krem", white, 90), ("pembe", black, -90)):
        for prop, column, row in pieces:
            x, z = square(column, row)
            r.put(prop, x, y, z, yaw, side, group="Taslar")
    # --- Televizyon dolabı (0.46) ve önündeki oyun köşesi
    d = 0.461
    r.put("televizyon", e - 0.22, d, 1.37, -90, "pembe", name="Televizyon")
    r.put("cerceve", e - 0.20, d, 1.88, -80)
    r.put("porselen_kedi", e - 0.32, d, 0.96, -60)
    r.put("atari", 2.76, 0.0, 0.80, -80)
    r.put("oyun_kolu", 2.50, 0.0, 0.70, -60)
    r.put("oyun_kolu", 2.46, 0.0, 0.94, -110)
    r.put("donut_minder", 2.14, 0, 1.66, 0)
    # --- Konsol (0.82; önü doğuya bakar). Lokma'nın fanusu güney ucunda durur.
    d = 0.822
    r.on(dresser, 90, "gramofon", 0.40, d, -0.02, 0, name="Gramofon")
    r.on(dresser, 90, "dunya_kuresi", 0.030, d, -0.07, 20)
    r.on(dresser, 90, "cerceve", -0.19, d, -0.06, 0)
    r.on(dresser, 90, "porselen_kedi", 0.01, d, 0.14, 30)
    r.mark("Lokma", dresser[0], d, dresser[1] + 0.42, 90)
    # --- Kitaplık
    r.books(case, 0, KITAPLIK[0], -0.48, -0.02)
    r.on(case, 0, "radyo", 0.24, KITAPLIK[0], 0.03, 0, "somon")
    r.books(case, 0, KITAPLIK[1], -0.48, 0.48)
    end = r.books(case, 0, KITAPLIK[2], -0.48, 0.02)
    for k, tint in enumerate(("erik", "krem", "lacivert")):
        x, z = case[0] + end + 0.255, case[1] + 0.03
        r.put("kitap_kalin", x, KITAPLIK[2] + 0.0225 + 0.0460 * k, z, (k - 1) * 7, tint, "yatik")
    r.on(case, 0, "kar_kuresi", 0.41, KITAPLIK[2], 0.06, tint="kirmizi")
    for side, tint in ((-0.42, "yesil"), (-0.33, "somon"), (-0.24, "hardal")):
        r.on(case, 0, "teneke", side, KITAPLIK[3], 0.05, side * 90, tint)
    r.on(case, 0, "vazo_yuvarlak", -0.04, KITAPLIK[3], 0.03, tint="erik")
    r.on(case, 0, "sise_gemi", 0.27, KITAPLIK[3], 0.05)
    for side, tint in ((-0.42, "somon"), (-0.29, "yesil"), (0.40, "erik")):
        r.on(case, 0, "kupa", side, KITAPLIK[4], 0.05, side * 200, tint)
    r.on(case, 0, "cerceve", -0.10, KITAPLIK[4], 0.02, 8)
    r.on(case, 0, "samdan", 0.08, KITAPLIK[4], 0.05)
    r.on(case, 0, "kumbara", 0.26, KITAPLIK[4], 0.04, 60, "turkuaz")
    r.on(case, 0, "vazo_uzun", -0.36, 1.978, 0.02, tint="turkuaz")
    r.on(case, 0, "sapka_kutusu", 0.02, 1.978, 0.0, 15, "pembe")
    r.on(case, 0, "saksi", 0.38, 1.978, 0.02, 30, "kirmizi")
    # --- Komodin (0.52)
    r.put("abajur", -2.78, 0.521, n + 0.12, 0, "hardal")
    r.put("kitap_kalin", -2.57, 0.521 + 0.024, n + 0.30, 8, "lacivert", "yatik")
    # --- Vazo rafı: dördü tek vuruşluk mesafede
    for k, (prop, tint) in enumerate((("vazo_uzun", "kirmizi"), ("vazo_yuvarlak", "hardal"), ("vazo_uzun", "lacivert"), ("vazo_yuvarlak", "nane"))):
        r.put(prop, -0.65 + 0.195 * k, 1.02, s - 0.12, 0, tint, name=f"Vazo{k + 1}", group="Vazolar")
    # --- Soba (üstü 0.655): çalar saatin arkasında anahtar durur
    r.put("caydanlik", 1.82, 0.656, n + 0.33, 200, "kirmizi")
    r.put("calar_saat", 2.10, 0.656, n + 0.35, 0, "turkuaz", name="SobaSaati")
    r.mark("Anahtar", 2.10, 0.657, n + 0.22, 20)
    # --- Pencere önleri (0.75)
    for x, prop, tint in ((-2.92, "saksi", "hardal"), (-2.36, "saksi", "gok"), (0.68, "saksi", "somon"), (0.96, "porselen_kedi", None), (1.92, "saksi", "turkuaz")):
        r.put(prop, x, 0.75, 2.97, x * 70 if prop == "saksi" else 170, tint)
    r.put("vazo_uzun", -2.64, 0.75, 2.96, 0, "somon")
    # --- Yerdekiler
    r.put("ayakli_lamba", 3.16, 0, 2.66, 0, "krem")
    r.put("sepet", 2.52, 0, n + 0.22, 0, name="YunSepeti")
    r.put("yumak", 2.47, 0.013, n + 0.20, 0, "lila")
    r.put("yumak", 2.59, 0.013, n + 0.26, 0, "hardal")
    r.put("yumak", 2.30, 0, -1.92, 0, "kirmizi", name="Yumak")
    r.put("minder", -0.72, 0, 1.58, 24, "kirmizi", name="KediMinderi")
    r.put("yuvarlak_hali", 0.06, 0, -1.02, 0, "hardal")
    r.put("yapboz", 0.10, 0.0105, -1.18, 14, name="Yapboz")
    r.put("yildiz_minder", -0.26, 0.011, -0.72, 20, "hardal")
    r.put("kalp_minder", 0.28, 0.011, -0.58, -30, "pembe")
    r.put("oyuncak_ayi", -0.30, 0.011, -1.44, 50)
    r.put("top", 0.70, 0, 0.05, 0, "gok")
    r.put("top", 2.95, 0, 0.62, 0, "kirmizi")
    r.put("zilli_top", -2.62, 0, 0.62)
    r.put("oyuncak_fare", -2.44, 0, 1.30, 70, "gok")
    r.put("terlik", 1.55, 0, -0.62, 30, "lila")
    r.put("terlik", 1.70, 0, -0.57, 22, "lila")
    r.put("dergi", 1.10, 0.005, 2.42, 40, "nane")
    r.put("kutu", -2.66, 0, -1.55, 80, name="Kutu")
    r.put("puf", -2.30, 0, 2.60, 0, "erik")
    # --- Fındık'ın kalpli kapısı: hol kapısının yanında; odanın çoğundan, hol kapısından ve kemerden görünür
    r.put("findik_kapisi", e, 0, -0.66, -90, name="FindikKapisi")
    # --- Nine'nin durakları
    r.spot("Knit", "knit", 2.84, -1.72, (-0.79, 0.62), 0.48)
    r.spot("Doze", "doze", 1.20, -1.32, RIGHT, 0.44)
    r.spot("Think", "think", 1.20, -1.32, RIGHT, 0.44)
    r.spot("Sweep", "sweep", -0.35, 0.24, LEFT)
    r.spot("Look", "look_around", 2.55, 0.20, LEFT)
    r.spot("Plants", "idle", -2.15, 1.70, (-0.2, 0.98))
    # --- Gizli düğmeler
    for spot in ((-2.65, 0.0, n + 0.09), (1.97, 0.03, n + 0.09), (0.45, 0.03, 1.35), (-0.10, 1.98, n + 0.10), (e - 0.07, 0.0, 2.10), (e - 0.06, 0.46, 1.68), (-1.96, 0.75, 2.96), (-1.02, 0.76, s - 0.15)):
        r.button(*spot)
    r.curtain("perde", "salon_guney", 1.07, tint="pembe")
    r.curtain("perde", "salon_guney2", 1.07, tint="pembe")
    r.decor("avize", 1.70, plan.HEIGHT, 0.30, tint="pembe", name="Lamp")
    r.decor("avize", -1.80, plan.HEIGHT, -0.10, tint="pembe", name="Lamp2")
    r.write()


def kedi(Room):
    r = Room("kedi")
    w, e, n, s = walls("kedi")
    r.put("yuvarlak_hali", -6.95, 0, 0.18, 0, "pembe")
    # --- Kuzeydoğu: deliğin rafı, kedi ağacı, top havuzu
    r.put("kedi_rafi", e - 0.15, 1.55, -1.45, -90, "nane", name="DelikRafi")
    r.put("kedi_agaci", -5.12, 0, n + 0.38, 0, name="KediAgaci")
    r.put("top_havuzu", -5.35, 0, -0.58, 0, name="Havuz")
    # --- Kuzey duvarı boyunca tavana yakın yol: köprü, raf, uzun raf; batıda hamak
    r.put("kedi_kopru", -6.35, 1.62, n + 0.14, 0, name="Kopru")
    r.put("kedi_rafi", -7.30, 1.70, n + 0.15, 0, "hardal", name="Raf1")
    r.put("kedi_rafi_uzun", -8.30, 1.42, n + 0.15, 0, name="Raf2")
    r.put("kedi_hamak", w + 0.18, 1.05, -0.95, 90, name="Hamak")
    # --- Zilli çanlar: yolun üç yerinde, küçük bulut rafların altında asılı
    for k, (x, y, z, yaw) in enumerate(((e - 0.11, 2.36, -1.82, -90), (-7.30, 2.42, n + 0.11, 0), (-8.60, 2.16, n + 0.11, 0))):
        r.put("raf_bulut", x, y, z, yaw)
        r.put("kedi_cani", x, y - 0.16, z, 0, name=f"Can{k + 1}", group="Canlar")
    # --- Kuzey duvarının dibi: kazı-kazan panosu, kaktüs, karton şato
    r.put("kazi_kazan", -6.55, 0, n + 0.05, 0, name="KaziKazan")
    r.put("tirmalama_kaktus", -7.62, 0, n + 0.24, 10, name="Kaktus")
    r.put("karton_sato", w + 0.48, 0, n + 0.32, 0, name="Sato")
    # --- Batı: piyano; güneybatı: sahne ve karaoke
    piano = (w + 0.26, 0.40)
    r.put("piyano", piano[0], 0, piano[1], 90, name="Piyano")
    for k, tint in enumerate(("kirmizi", "somon", "hardal", "yesil", "nane", "gok", "lacivert", "lila")):
        r.on(piano, 90, "piyano_tusu", -0.42 + 0.12 * k, 0.05, 0.03, 0, tint, name=f"Tus{k + 1}", group="Tuslar")
    r.put("kedi_sahnesi", w + 0.63, 0, s - 0.41, 180, name="Sahne")
    r.put("karaoke", w + 0.56, 0.14, s - 0.23, 180, name="Karaoke")
    r.put("mikrofon", w + 0.80, 0.14, s - 0.62, 180, name="Mikrofon")
    # --- Güney penceresinin önü: yataklar
    r.put("yatak_cilek", -7.05, 0, s - 0.29, 180, name="CilekYatak")
    r.put("yatak_donut", -6.20, 0, s - 0.36, 0, name="DonutYatak")
    r.put("kedi_minderi", -7.62, 0, s - 0.34, 172, "hardal", name="Minder")
    # --- Güneydoğu: koşu tekeri; kemerin yanında mama ve su
    r.put("kedi_tekeri", -4.88, 0, s - 0.31, 180, name="Teker")
    r.put("paspas", e - 0.36, 0, 1.62, 90, "nane")
    r.put("mama_makinesi", e - 0.17, 0.0, 1.44, -90, name="MamaMakinesi")
    r.put("su_pinari", e - 0.20, 0.0, 1.82, -90, name="SuPinari")
    # --- Ortalık: tünel, trambolin, kartonlar
    r.put("kedi_tuneli", -5.98, 0, 1.30, 12, name="Tunel")
    r.put("trambolin", -7.45, 0, 1.18, 0, name="Trambolin")
    for name, prop, x, z, yaw in (("KutuKucuk", "karton_kucuk", -8.24, 1.50, 30), ("KutuOrta", "karton_orta", -5.10, 1.88, -14), ("KutuBuyuk", "karton_buyuk", w + 0.42, -1.10, 90)):
        r.put(prop, x, 0, z, yaw, name=name, group="Kartonlar")
    # --- Oyuncaklar
    r.put("tuylu_olta", -6.58, 0, 2.02, 0, name="Olta")
    for prop, x, z, yaw, tint in (("oyuncak_fare", -6.10, 0.52, 40, "gok"), ("oyuncak_fare", -7.10, -0.32, -70, "pembe"), ("oyuncak_balik", -6.62, 0.98, 20, None), ("zilli_top", -5.62, 0.52, 0, None),
                                  ("zilli_top", -7.95, -0.62, 0, None), ("yarasa_oyuncak", -4.72, 0.86, 0, None), ("yumak", -7.35, 0.22, 0, "turkuaz"), ("top", -6.62, -0.40, 0, "hardal"), ("top", -8.10, 0.72, 0, "gok")):
        r.put(prop, x, 0, z, yaw, tint)
    r.put("oyuncak_fare", -6.20, 0.059, s - 0.36, 200, "krem")
    # --- Duvarlar ve pencere önleri
    r.put("neon_kedi", w, 1.86, -1.02, 90, name="NeonKedi")
    r.put("bulut_lamba", -4.88, 2.02, s, 180, name="BulutLamba")
    r.put("foto_ipi", e, 1.86, 2.10, -90)
    r.put("poster_kedi", -8.46, 1.60, s - 0.002, 180, grip=1)
    r.put("poster_uzay", w + 0.002, 1.55, 1.62, 90, grip=1)
    for x, prop, tint in ((-7.52, "saksi", "pembe"), (-5.70, "saksi", "nane")):
        r.put(prop, x, 0.60, 2.97, x * 40, tint)
    r.put("pelus_civciv", -7.22, 0.60, 2.96, 190)
    r.put("isikli_tavsan", -9.21, 0.80, 0.96, 80)
    # --- Fındık'ın kalpli kapısı: kemerin karşısındaki duvarda, piyanoyla sahnenin arasında
    r.put("findik_kapisi", w, 0, 1.62, 90, name="FindikKapisi")
    # --- Nine'nin durakları
    r.spot("Look", "look_around", -6.95, -0.72, RIGHT)
    r.spot("Sweep", "sweep", -4.95, 0.62, LEFT)
    r.spot("Play", "idle", -7.75, 0.42, (-1, 0.1))
    r.mark("Lokma", w + 0.12, 0.42, 0.72, 90)
    for spot in ((e - 0.09, 1.56, -1.24), (-6.95, 0.047, s - 0.20), (w + 0.12, 0.0, n + 0.10), (-8.70, 1.43, n + 0.09), (-5.98, 0.03, 1.30), (w + 0.08, 0.0, 1.12), (-5.32, 0.06, n + 0.33), (w + 0.12, 0.15, s - 0.10)):
        r.button(*spot)
    r.curtain("perde", "kedi_guney", 1.45, tint="gok", drop=1.08)
    r.curtain("perde", "kedi_bati", 1.0, tint="gok")
    r.decor("avize_bulut", -6.85, plan.HEIGHT, 0.45, name="Lamp")
    for x in (-8.05, -5.95):
        r.decor("isik_dizisi", x, 2.62, n + 0.03, 0)
    r.write()


def mutfak(Room):
    r = Room("mutfak")
    w, e, n, s = walls("mutfak")
    # --- Kuzey duvarı boyunca tezgâh (0.88)
    z, t = n + 0.315, 0.881
    fridge = (-3.09, n + 0.32)
    r.put("buzdolabi", *(fridge[0], 0, fridge[1]), 0, name="Buzdolabi")
    r.on(fridge, 0, "buzdolabi_kapi", -0.335, 0.13, 0.30, name="BuzdolabiKapi")
    for x in (-2.45, -1.85, -1.25, 0.25, 1.45, 2.05):
        r.put("tezgah", x, 0, z, 0, "nane")
    r.put("tezgah_evye", -0.50, 0, z, 0, "nane", name="Evye")
    r.put("ocak", 0.85, 0, z - 0.005, 0, "pembe", name="Ocak")
    r.put("tava_askisi", 0.84, 1.52, n + 0.095, 0, name="TavaAskisi")
    # --- Tırmanma rafları: tezgâhtan en üst rafa
    r.put("raf", 2.86, 1.24, n + 0.12, 0)
    r.put("raf", e - 0.12, 1.64, n + 0.81, -90)
    r.put("raf", 2.48, 2.02, n + 0.12, 0, name="EnUstRaf")
    # --- Masa, sandalyeler ve yanındaki küçük sehpada blender
    table = (-0.55, -5.35)
    r.put("masa", table[0], 0, table[1], 0, name="Masa")
    for dx, dz, yaw in ((-0.40, 0.67, 176), (0.40, 0.68, 184), (-0.35, -0.67, 5)):
        r.put("sandalye", table[0] + dx, 0, table[1] + dz, yaw)
    r.put("yuvarlak_sehpa", table[0] + 1.05, 0, table[1], name="BlenderSehpasi")
    r.put("blender_makinesi", table[0] + 1.03, 0.503, table[1], 20, name="Blender")
    # --- Batı duvarı: pastaların soğuduğu konsol; güneyde kiler rafı
    cakes = (w + 0.23, -5.40)
    r.put("konsol", cakes[0], 0, cakes[1], 90)
    pantry = (-3.33, s - 0.19)
    r.put("kitaplik", pantry[0], 0, pantry[1], 180)
    low = (0.10, s - 0.22)
    r.put("alcak_dolap", low[0], 0, low[1], 180)
    side = (1.72, s - 0.23)
    r.put("konsol", side[0], 0, side[1], 180)
    r.put("paspas", -0.50, 0, n + 0.98, 0, "pembe")
    # --- Tezgâhın üstü
    r.put("tost_makinesi", -2.58, t, n + 0.17, 10, "pembe")
    r.put("kurabiye_kavanozu", -2.30, t, n + 0.24, 0, "gok")
    r.put("kupa", -2.58, t, n + 0.47, 40, "hardal")
    r.put("kupa", -2.44, t, n + 0.50, 130, "yesil")
    r.put("kurabiye_tepsisi", -1.86, t, n + 0.36, 0, name="KurabiyeTepsisi")
    r.put("kesme_tahtasi", -1.32, t, n + 0.42, 8)
    r.put("ekmek", -1.32, t + 0.016, n + 0.42, 14)
    r.mark("Lokma", -1.10, t, n + 0.16, 0)
    r.put("sunger", -0.14, t, n + 0.44, 20)
    r.put("bez", 0.12, t, n + 0.48, -10, "gok")
    r.put("kavanoz", 0.14, t, n + 0.18, 0, "kirmizi", name="Recel")
    r.put("kavanoz", 0.28, t, n + 0.13, 0, "hardal")
    for dx, dz in ((0.36, 0.41), (0.43, 0.35), (0.29, 0.36)):
        r.put("yumurta", dx, t, n + dz)
    r.put("un_cuvali", 1.60, t, n + 0.30, 12, name="UnCuvali")
    r.put("oklava", 1.42, t, n + 0.53, 4)
    r.put("baharatlik", 1.24, t, n + 0.12, 0, "kirmizi")
    r.put("baharatlik", 1.33, t, n + 0.10, 0, "yesil")
    r.put("karabiber", 1.24, t, n + 0.28, 0, name="Karabiber")
    r.put("misir_makinesi", 2.08, t, n + 0.22, 0, name="MisirMakinesi")
    # --- Ocağın üstü
    r.put("tencere", 0.71, 0.905, n + 0.45, 180, "lacivert", name="Corba")
    r.put("caydanlik", 1.03, 0.905, n + 0.29, 200, "turkuaz")
    # --- Askıdaki tava ve kapaklar; tek vuruşta düşerler
    for k, (prop, dx, tint) in enumerate((("tava", -0.52, None), ("kapak", -0.27, "kirmizi"), ("tava", -0.02, None), ("kapak", 0.23, "lacivert"), ("tencere", 0.48, "hardal"))):
        height, depth = HANGING[prop]
        r.put(prop, 0.84 + dx, height, n + depth, 0, tint, "asili", name=f"Aski{k + 1}", group="Askidakiler", hung=True)
    # --- Raflar
    for x, prop, tint in ((2.56, "kavanoz", "somon"), (2.70, "teneke", "kirmizi"), (3.20, "kavanoz", "yesil")):
        r.put(prop, x, 1.24, n + 0.12, 0, tint)
    for dz, prop, tint in ((0.51, "teneke", "hardal"), (1.07, "baharatlik", "lila"), (1.14, "baharatlik", "nane")):
        r.put(prop, e - 0.10, 1.64, n + dz, 0, tint)
    r.put("kurabiye_kavanozu", 2.78, 2.02, n + 0.12, 0, "somon")
    r.put("kavanoz", 2.16, 2.02, n + 0.13, 0, "hardal", name="AnahtarKavanozu")
    # --- Buzdolabının içi (rafları 0.16 / 0.48 / 0.80): dördü görevin yiyecekleri
    for k, (prop, x, y, dz, yaw) in enumerate((("balik_tabagi", -0.06, 0.80, 0.02, 0), ("jole", 0.14, 0.48, 0.05, 0), ("sosis_dizi", -0.08, 0.16, 0.14, 8), ("karpuz", -0.14, 0.48, 0.06, 20))):
        r.on(fridge, 0, prop, x, y, dz, yaw, name=f"Yiyecek{k + 1}", group="Buzdolabindakiler")
    r.on(fridge, 0, "sut_kutusu", 0.20, 0.80, 0.06, 0, "gok")
    r.on(fridge, 0, "peynir", 0.18, 0.16, 0.02, 30)
    r.on(fridge, 0, "dondurma", 0.0, 0.48, -0.08, 90, "pembe")
    # --- Masanın üstü (x ±0.75, z ±0.43)
    m = 0.75
    def at(dx, dz):
        return table[0] + dx, table[1] + dz
    for prop, dx, dz, yaw, tint, name in (("surahi", -0.61, 0.18, 180, "krem", "SutSurahisi"), ("tabak", -0.05, 0.02, 0, None, "KruvasanTabagi"), ("fincan", -0.37, 0.30, 30, "pembe", None), ("fincan", 0.35, 0.28, 200, "nane", None),
                                          ("kase", 0.57, -0.16, 0, None, None), ("ananas", 0.10, -0.30, 160, None, "Ananas"), ("limon", 0.21, -0.10, 40, None, None), ("peynir", -0.37, -0.24, 70, None, None),
                                          ("cilek_tane", 0.40, -0.02, 0, None, "Cilek"), ("tuzluk", 0.13, 0.25, 0, "gok", None), ("vazo_yuvarlak", 0.36, -0.26, 0, "pembe", None)):
        x, zz = at(dx, dz)
        r.put(prop, x, m, zz, yaw, tint, name=name)
    r.put("kase", table[0] - 1.07, 0, table[1] + 0.18, 0, name="SutKasesi")
    for k, (dx, dz, yaw) in enumerate(((-0.110, 0.07, 0), (0.010, 0.07, 0), (-0.050, -0.050, 180))):
        r.put("kruvasan", *at(dx, dz)[:1], m + 0.020, at(dx, dz)[1], yaw, name=f"Kruvasan{k + 1}")
    # --- Pastalar soğuyor
    r.put("pasta", cakes[0] + 0.06, 0.822, cakes[1] - 0.32, 90, name="Pasta1")
    r.put("pasta", cakes[0] + 0.06, 0.822, cakes[1] + 0.32, 90, name="Pasta2")
    r.put("bez", cakes[0] + 0.08, 0.822, cakes[1], 80, "somon")
    r.put("saksi", -3.97, 0.90, cakes[1] - 0.55, 30, "somon")
    r.put("saksi", -3.97, 0.90, cakes[1] + 0.55, 80, "nane")
    # --- Evyenin arkasındaki pencere (1.08)
    for x, tint in ((-1.14, "kirmizi"), (0.14, "hardal")):
        r.put("saksi", x, 1.08, -7.97, x * 60, tint)
    r.put("porselen_kedi", -0.72, 1.08, -7.96, 10)
    # --- Kiler rafı: kavanoz ve konserveler
    r.on(pantry, 180, "meyve_kasasi", -0.24, KITAPLIK[0], 0.02)
    for k, (dx, depth, prop) in enumerate(((-0.36, 0.07, "elma"), (-0.24, 0.00, "elma"), (-0.12, 0.07, "portakal"), (-0.35, -0.08, "portakal"), (-0.13, -0.08, "elma"))):
        r.on(pantry, 180, prop, dx, KITAPLIK[0] + 0.018, 0.02 + depth * 0.8, 40 * k)
    r.on(pantry, 180, "sut_kutusu", 0.10, KITAPLIK[0], 0.05, 0, "gok")
    r.on(pantry, 180, "sut_kutusu", 0.20, KITAPLIK[0], 0.03, 20, "pembe")
    r.on(pantry, 180, "sise", 0.33, KITAPLIK[0], 0.05)
    r.on(pantry, 180, "sise", 0.43, KITAPLIK[0], 0.02)
    tints = ("kirmizi", "hardal", "yesil", "erik", "somon", "turkuaz", "lacivert", "nane")
    for k in range(7):
        r.on(pantry, 180, "kavanoz", -0.42 + 0.138 * k, KITAPLIK[1], 0.05 + 0.02 * (k % 2), 0, tints[k % 8])
    for k in range(8):
        r.on(pantry, 180, "teneke", -0.43 + 0.122 * k, KITAPLIK[2], 0.05 + 0.015 * (k % 3), 50 * k, tints[(k * 3 + 1) % 8])
    for k in range(4):
        r.on(pantry, 180, "tabak", -0.33, KITAPLIK[3] + 0.0215 * k, 0.0)
    r.on(pantry, 180, "kase", -0.10, KITAPLIK[3], 0.04)
    r.on(pantry, 180, "kase", 0.08, KITAPLIK[3], 0.02)
    for k, tint in enumerate(("kirmizi", "gok", "hardal")):
        r.on(pantry, 180, "kupa", 0.195 + 0.128 * k, KITAPLIK[3], 0.05, 0, tint)
    r.on(pantry, 180, "surahi", -0.38, KITAPLIK[4], 0.03, 30, "lila")
    r.on(pantry, 180, "caydanlik", -0.12, KITAPLIK[4], 0.03, 10, "hardal")
    r.on(pantry, 180, "kurabiye_kavanozu", 0.14, KITAPLIK[4], 0.03, 0, "nane")
    r.on(pantry, 180, "vazo_uzun", 0.36, KITAPLIK[4], 0.03, 0, "erik")
    r.on(pantry, 180, "sepet", -0.26, 1.978, 0.0)
    r.on(pantry, 180, "saksi", 0.30, 1.978, 0.0, 0, "yesil")
    # --- Alçak dolap (0.46) ve üstünde mikserle kek fanusunun durduğu konsol (0.82)
    r.on(low, 180, "radyo", -0.26, 0.461, 0.0, -10, "turkuaz", name="Radyo")
    r.on(low, 180, "cerceve", 0.12, 0.461, 0.0, 10)
    r.on(low, 180, "kumbara", 0.40, 0.461, 0.04, -80, "hardal")
    r.on(side, 180, "mikser", 0.42, 0.822, 0.0, 10)
    r.on(side, 180, "kek_fanusu", 0.0, 0.822, 0.02, 0)
    r.on(side, 180, "tost_makinesi", -0.42, 0.822, 0.0, -8, "gok")
    # --- Kahvaltı köşesi
    nook = (2.72, -3.62)
    r.put("yuvarlak_sehpa", nook[0], 0, nook[1])
    r.put("tabure_cilek", 2.08, 0, -3.92, 40)
    r.put("tabure_cilek", 3.10, 0, -4.12, -20)
    r.put("tabak", nook[0], 0.503, nook[1] + 0.04)
    for dx, dz, yaw, tint in ((-0.055, 0.06, 0, "pembe"), (0.060, 0.02, 40, "hardal"), (0.0, 0.10, 80, "lila")):
        r.put("donut", nook[0] + dx, 0.524 + (0.036 if tint == "lila" else 0), nook[1] + dz - (0.04 if tint == "lila" else 0), yaw, tint)
    r.put("fincan", nook[0] - 0.17, 0.503, nook[1] - 0.10, 60, "nane")
    r.put("jole", nook[0] + 0.12, 0.503, nook[1] - 0.15)
    # --- Yer
    r.put("mama_kabi", -1.34, 0, s - 0.16, 0, "kirmizi", name="MamaKabi")
    r.put("mama_kabi", -1.10, 0, s - 0.20, 0, "gok", name="SuKabi")
    r.put("cop_kovasi", -3.68, 0, n + 0.24, 0, "pembe")
    crate = (3.14, n + 0.35)
    r.put("meyve_kasasi", crate[0], 0, crate[1], 85)
    for dx, dz, prop in ((-0.04, -0.10, "elma"), (0.04, 0.0, "elma"), (-0.05, 0.08, "elma"), (0.05, 0.12, "portakal")):
        r.put(prop, crate[0] + dx, 0.019, crate[1] + dz)
    r.put("kova", 2.60, 0, s - 0.20, 20, "gok")
    r.put("kutu", -3.42, 0, -4.05, 12)
    r.put("havuc", 0.95, 0, -6.12, 70)
    r.put("havuc", 2.96, 0, n + 0.66, 20)
    r.put("aci_biber", 1.55, 0, -5.00, 60)
    # --- Duvarlar
    r.put("duvar_saati", 0.90, 1.95, s - 0.015, 180, "kirmizi", name="DuvarSaati")
    r.put("takvim", -1.22, 1.55, s - 0.010, 180, grip=1)
    r.put("tutacak", 1.55, 1.42, n + 0.022, 0, "gok")
    r.put("supurge", e - 0.03, 1.45, -4.42, -90, name="Supurge")
    r.put("poster_cilek", e - 0.002, 1.60, -3.60, -90, grip=1)
    for x, y, tint in ((-0.16, 1.42, "lacivert"), (0.18, 1.62, "kirmizi"), (0.50, 1.40, "yesil")):
        r.put("duvar_tabagi", x, y, s - 0.015, 180, tint)
    r.put("askili_saksi", -3.52, plan.HEIGHT - 0.04, -6.75, 0, "somon")
    # --- Fındık'ın kalpli kapısı: hol kapısının yanında, boş duvarın dibinde
    r.put("findik_kapisi", e, 0, -6.25, -90, name="FindikKapisi")
    # --- Nine
    r.spot("Cook", "cook", 0.80, n + 0.97, UP)
    r.spot("Wash", "cook", -0.50, n + 0.97, UP)
    r.spot("Table", "idle", -0.55, -4.02, UP)
    r.spot("Sweep", "sweep", 1.55, -4.55, LEFT)
    r.spot("Look", "look_around", 1.30, -3.90, LEFT)
    for spot in ((-3.09, 1.63, n + 0.23), (-0.50, 0.03, n + 0.38), (e - 0.08, 0.0, n + 0.07), (e - 0.12, 1.65, n + 0.83), (0.10, 0.0, s - 0.03), (-0.55, 0.02, -5.35), (w + 0.62, 0.0, -6.16), (w + 0.05, 0.0, s - 0.06)):
        r.button(*spot)
    r.curtain("perde_kisa", "mutfak_kuzey", 1.30, "pembe")
    r.curtain("perde_kisa", "mutfak_bati", 1.14, "pembe")
    r.decor("avize", -0.55, plan.HEIGHT, -5.35, tint="hardal", name="Lamp")
    r.write()


# Askıdaki eşyanın yüksekliği ve duvardan uzaklığı: sapı yukarıda, içi odaya dönük. Kancalar 1.47 m'dedir.
HANGING = {"tava": (1.185, 0.07), "kapak": (1.365, 0.07), "tencere": (1.335, 0.035)}


def hol(Room):
    r = Room("hol")
    w, e, n, s = walls("hol")
    middle = (w + e) / 2
    r.put("yolluk", middle, 0, -0.95, 0, "pembe")
    r.put("yolluk", middle, 0, -4.55, 0, "pembe")
    r.put("paspas", middle, 0, 2.42, 0, "hardal")
    # --- Giriş: ayakkabılık, portmanto, posta kutusu
    shoes = (w + 0.175, 1.75)
    r.put("ayakkabilik", shoes[0], 0, shoes[1], 90)
    r.put("portmanto", w + 0.005, 1.62, 1.75, 90)
    for dx, prop, tint in ((-0.36, "ayakkabi", "kahve"), (-0.26, "ayakkabi", "kahve"), (0.06, "ayakkabi", "kirmizi"), (0.16, "ayakkabi", "kirmizi"), (0.33, "terlik", "gok"), (0.43, "terlik", "gok")):
        r.on(shoes, 90, prop, dx, SHELF, 0.02, 0, tint)
    r.on(shoes, 90, "sapka", -0.22, 0.501, 0.0, 0, "yesil")
    r.on(shoes, 90, "saksi", 0.30, 0.501, 0.0, 0, "somon")
    r.put("bot", w + 0.23, 0, 2.40, 80, "hardal")
    r.put("bot", w + 0.23, 0, 2.57, 96, "hardal")
    r.put("posta_kutusu", e, 1.22, 2.36, -90, name="PostaKutusu")
    r.put("semsiyelik", e - 0.20, 0, 2.70, 0, "lacivert")
    r.put("semsiye", e - 0.20, 0.381, 2.70, 0, "kirmizi", "yuzustu")
    r.put("okul_cantasi", w + 0.20, 0, 0.98, 80)
    # --- Batı duvarı: telefon konsolu, ev kitaplık; en kuzeyde oyuncak makinesi
    phone = (w + 0.23, -2.10)
    r.put("konsol", phone[0], 0, phone[1], 90)
    r.on(phone, 90, "telefon", 0.45, 0.822, 0.0, 0, "pembe", name="Telefon")
    r.on(phone, 90, "sise_gemi", -0.075, 0.822, 0.08, 0)
    r.on(phone, 90, "vazo_uzun", -0.42, 0.822, 0.0, 0, "turkuaz")
    r.on(phone, 90, "mektup", 0.22, 0.822, 0.12, 8)
    r.on(phone, 90, "mektup", 0.20, 0.822, -0.08, -14)
    r.on(phone, 90, "cerceve", -0.20, 0.822, -0.06, -10)
    house = (w + 0.18, -3.38)
    r.put("kitaplik_ev", house[0], 0, house[1], 90)
    for dx, y, prop, tint in ((-0.28, 0.74, "kar_kuresi", None), (0.0, 0.74, "pelus_penguen", None), (0.28, 0.74, "kumbara", "gok"), (0.26, 0.40, "oyuncak_ayi", None), (-0.30, 0.06, "sapka_kutusu", "pembe"), (0.08, 0.06, "top", "gok"), (0.26, 0.06, "yumak", "lila")):
        r.on(house, 90, prop, dx, y + 0.001, 0.01, 0, tint)
    r.books(house, 90, 0.401, -0.41, 0.08, 0.02)
    r.put("pence_makinesi", w + 0.46, 0, n + 0.46, 0, name="PenceMakinesi")
    r.put("kutu", w + 0.40, 0, -6.28, 90)
    # --- Doğu duvarı: sandık, taşıma kutusu
    chest = (e - 0.235, -1.20)
    r.put("sandik", chest[0], 0, chest[1], -90, "turkuaz", name="HolSandigi")
    r.put("sapka_kutusu", chest[0], 0.485, chest[1] - 0.20, 10, "lila")
    r.put("oyuncak_ayi", chest[0] + 0.01, 0.485, chest[1] + 0.20, -80)
    box = (e - 0.30, -5.05)
    r.put("tasima_kutusu", box[0], 0, box[1], -90, "kafes", name="TasimaKutusu")
    r.mark("Kutu", box[0], 0.062, box[1], 90)
    r.put("saksi_buyuk", e - 0.46, 0, n + 0.42, 0, "somon")
    r.put("top", 4.95, 0, 0.30, 0, "hardal")
    r.put("semsiye_acik", 5.14, 0, -0.30, 0, "pembe", name="SemsiyeAcik")
    # --- Duvarlar ve pencere önü
    for x, y, z, yaw, prop, tint in ((w + 0.013, 1.45, -2.52, 90, "tablo_manzara", "hardal"), (w + 0.013, 1.42, -1.62, 90, "tablo_cicek", "krem"), (e - 0.013, 1.35, -0.92, -90, "tablo_balik", "kahve"), (e - 0.015, 1.62, -1.50, -90, "kasnak", None)):
        r.put(prop, x, y, z, yaw, tint, grip=1)
    r.put("bulut_lamba", w, 1.92, -3.38, 90)
    r.put("poster_uzay", e - 0.002, 1.55, -5.05, -90, grip=1)
    r.put("saksi", 4.62, 0.95, n - 0.06, 0, "kirmizi")
    r.put("saksi", 4.98, 0.95, n - 0.06, 60, "gok")
    # --- Fındık'ın kalpli kapısı: mutfak kapısının karşısında; kapı kanatları buraya açılmaz
    r.put("findik_kapisi", e, 0, -4.40, -90, name="FindikKapisi")
    # --- Nine
    r.spot("Phone", "phone", phone[0] + 0.55, phone[1] + 0.10, LEFT)
    r.spot("Sweep", "sweep", middle, -0.35, UP)
    r.spot("Door", "look_around", middle, 1.70, DOWN)
    r.spot("Locked", "idle", 5.02, -6.62, RIGHT)
    for spot in ((w + 0.06, 0.0, s - 0.07), (e - 0.05, 0.0, s - 0.07), (w + 0.08, 0.0, phone[1]), (e - 0.05, 0.0, -1.76), (e - 0.08, 0.0, n + 0.09), (w + 0.06, 0.0, n + 1.03), (box[0], 0.43, box[1]), (w + 0.06, 0.0, -2.84)):
        r.button(*spot)
    r.decor("avize", middle, plan.HEIGHT, -0.60, tint="krem", name="Lamp")
    r.decor("avize", middle, plan.HEIGHT, -4.90, tint="krem", name="Lamp2")
    r.write()


SHELF = 0.241


def banyo(Room):
    r = Room("banyo")
    w, e, n, s = walls("banyo")
    tub = (9.00, n + 0.405)
    r.put("kuvet", tub[0], 0, tub[1], 0, name="Kuvet")
    basin = 7.35
    r.put("lavabo", basin, 0, s - 0.262, 180, name="Lavabo")
    r.put("ayna", basin, 1.46, s - 0.018, 180, name="Ayna")
    r.put("klozet", 8.34, 0, s - 0.365, 180)
    washer = (6.36, n + 0.30)
    r.put("camasir_makinesi", washer[0], 0, washer[1], 0, name="CamasirMakinesi")
    shelf = (7.62, n + 0.155)
    r.put("banyo_rafi", shelf[0], 0, shelf[1], 0)
    r.put("paspas", tub[0] - 0.20, 0, n + 1.18, 0, "gok", name="BanyoPaspasi")
    r.put("raf", e - 0.12, 0.72, -2.98, -90)
    r.put("camasir_sepeti", w + 0.28, 0, s - 0.30, 90, name="CamasirSepeti")
    # --- Yeni oyuncaklar: tartı, dev diş macunu, fön, köpük balonu makinesi, bornoz
    r.put("baskul", 9.20, 0, s - 0.24, 180, name="Baskul")
    r.put("dis_macunu", 7.88, 0, s - 0.30, 100, name="DisMacunu")
    r.put("fon_makinesi", e - 0.24, 0, s - 0.28, -135, name="FonMakinesi")
    r.put("balon_makinesi", e - 0.19, 0, n + 0.24, -50, name="BalonMakinesi")
    r.put("bornoz", 6.72, 1.62, s, 180, name="Bornoz")
    # --- Dört şampuan: üçü küvetin kenarına yakın rafta
    boards = [0.159, 0.539, 0.919, 1.299]
    for k, (dx, board, tint) in enumerate(((0.24, 2, "pembe"), (0.12, 2, "yesil"), (0.24, 1, "hardal"), (0.10, 1, "lila"))):
        r.on(shelf, 0, "sampuan", dx, boards[board], 0.03, 20 * k, tint, name=f"Sampuan{k + 1}", group="Sampuanlar")
    # --- Beş ördek
    for k, (x, y, z, yaw) in enumerate(((shelf[0] - 0.20, boards[2], shelf[1] + 0.02, 30), (shelf[0] - 0.22, boards[1], shelf[1] + 0.02, 60), (shelf[0] + 0.12, boards[3], shelf[1] + 0.02, 40), (e - 0.13, 0.72, -3.15, -90), (8.10, 0.0, -2.95, 200))):
        r.put("ordek", x, y, z, yaw, name=f"Ordek{k + 1}", group="Ordekler")
    r.on(shelf, 0, "havlu", -0.12, boards[0], 0.02, 0, "nane")
    r.on(shelf, 0, "tuvalet_kagidi", 0.18, boards[0], 0.03)
    r.on(shelf, 0, "parfum", -0.02, boards[3], 0.03, 0, "lila")
    r.on(shelf, 0, "parfum", -0.13, boards[3], 0.03, 30, "somon")
    r.on(shelf, 0, "mum", -0.24, boards[3], 0.03, 0, "krem")
    # --- Çamaşır makinesinin üstündeki temiz havlular (0.85)
    top = 0.851
    for k, tint in enumerate(("gok", "krem", "somon")):
        r.put("havlu", washer[0] - 0.10, top + 0.0715 * k, washer[1] - 0.02, 4 * k, tint, name=f"Havlu{k + 1}", group="Havlular")
    r.put("sampuan", washer[0] + 0.18, top, washer[1] - 0.08, 0, "turkuaz")
    r.mark("Lokma", washer[0] + 0.18, top, washer[1] + 0.12, 0)
    r.put("tuvalet_kagidi", 8.04, 0, s - 0.20, 0, name="Rulo")
    r.put("tuvalet_kagidi", 8.04, 0.101, s - 0.20, 40)
    # --- Lavabo ve pencere
    r.put("sabun", basin - 0.20, 0.729, s - 0.26, 10, "pembe")
    r.put("dis_fircalik", basin + 0.20, 0.730, s - 0.24, 0, "turkuaz")
    r.put("mum", e - 0.13, 0.72, -2.72, 0, "pembe")
    r.put("parfum", e - 0.13, 0.72, -2.88, -90, "gok")
    r.put("saksi", 10.97, 1.20, -4.02, 0, "nane")
    r.put("saksi", 10.97, 1.20, -3.18, 60, "somon")
    r.put("pelus_ahtapot", 10.96, 1.20, -3.60, -90)
    r.put("kova", 6.92, 0, n + 0.23, 0, "gok")
    # --- Yer
    r.put("terlik", 7.62, 0, -3.02, 70, "pembe")
    r.put("terlik", 7.65, 0, -3.16, 84, "pembe")
    r.put("sabun", 7.05, 0, -3.20, 40, "yesil", name="YarisSabunu")
    for x, z, tint in ((9.92, -2.36, "pembe"), (10.06, -2.52, "gok"), (9.98, -4.96, "hardal"), (8.02, -4.90, "lila")):
        r.put("banyo_topu", x, 0, z, x * 90, tint)
    r.put("corap", 6.55, 0, -2.30, 130, "kirmizi")
    r.put("corap", 6.66, 0, -2.62, 20, "lacivert")
    # --- Duvarlar
    r.put("takvim", w + 0.010, 1.45, -4.62, 90, grip=1)
    r.put("tablo_balik", 7.00, 1.62, n + 0.013, 0, "turkuaz", grip=1)
    r.put("duvar_tabagi", 8.34, 1.60, s - 0.015, 180, "turkuaz")
    r.put("askili_saksi", 10.45, plan.HEIGHT - 0.04, -2.50, 0, "nane")
    # --- Fındık'ın kalpli kapısı: kapıdan girenin tam karşısında, pistin dışında
    r.put("findik_kapisi", e, 0, -4.20, -90, name="FindikKapisi")
    # --- Nine
    r.spot("Wipe", "wipe", tub[0] - 0.22, n + 1.10, UP)
    r.spot("Wash", "idle", basin, s - 0.75, DOWN)
    r.spot("Laundry", "cook", washer[0], n + 0.90, UP)
    r.spot("Look", "look_around", 6.90, -3.50, RIGHT)
    for spot in ((w + 0.05, 0.0, n + 0.64), (tub[0], 0.03, n + 0.41), (basin, 0.0, s - 0.09), (shelf[0], 0.18, n + 0.07), (e - 0.07, 0.0, s - 0.07), (shelf[0] + 0.16, 1.43, n + 0.13), (e - 0.09, 0.73, -3.29), (7.08, 0.0, n + 0.07)):
        r.button(*spot)
    r.curtain("perde_kisa", "banyo_dogu", 0.94, "gok")
    r.decor("avize", 8.35, plan.HEIGHT, -3.62, tint="gok", name="Lamp")
    r.write()


def yatak(Room):
    r = Room("yatak")
    w, e, n, s = walls("yatak")
    bed = (8.65, s - 1.03)
    r.put("yuvarlak_hali", 7.30, 0, 0.10, 0, "pembe")
    r.put("yatak", bed[0], 0, bed[1], 180, "pembe", name="Yatak")
    for x, name in ((bed[0] - 1.05, "Komodin1"), (bed[0] + 1.05, "Komodin2")):
        r.put("komodin", x, 0, s - 0.215, 180, name=name)
    closet = 6.56
    r.put("gardirop", closet, 0, n + 0.315, 0, name="Gardirop")
    vanity = 8.02
    r.put("makyaj_masasi", vanity, 0, n + 0.24, 0, name="MakyajMasasi")
    r.put("puf", vanity, 0, n + 0.81, 0, "pembe")
    r.put("raf", w + 0.12, 0.96, n + 1.07, 90, name="TirmanmaRafi")
    r.put("bavul_acik", 9.05, 0, n + 0.32, 0, "nane", name="Bavul")
    chest = (e - 0.235, 2.08)
    r.put("sandik", chest[0], 0, chest[1], -90, "erik", name="SapkaSandigi")
    # --- Pencerenin önünde çalışma masası; dizüstü, kulaklık, gece lambası
    desk = (e - 0.28, 0.50)
    r.put("calisma_masasi", desk[0], 0, desk[1], -90, name="CalismaMasasi")
    r.put("oyuncu_koltugu", desk[0] - 0.66, 0, desk[1], 90, name="OyuncuKoltugu")
    r.on(desk, -90, "laptop", 0.0, 0.721, 0.02, name="Laptop")
    r.on(desk, -90, "ay_lamba", 0.42, 0.721, -0.02, -14)
    r.on(desk, -90, "kulaklik", -0.40, 0.718, -0.05, 20)
    r.on(desk, -90, "cep_telefonu", -0.27, 0.721, 0.14, 12)
    r.on(desk, -90, "kupa", 0.24, 0.721, 0.17, 0, "pembe")
    # --- Oyun çadırı ve peluş rafı
    tent = (w + 0.68, s - 0.68)
    r.put("cadir", tent[0], 0, tent[1], 180, "pembe", name="Cadir")
    plush = (e - 0.18, -1.12)
    r.put("pelus_rafi", plush[0], 0, plush[1], -90, name="PelusRafi")
    for k, (prop, dx, y, depth) in enumerate((("pelus_tavsan", -0.38, 0.30, -0.08), ("pelus_kurbaga", 0.0, 0.30, -0.08), ("pelus_penguen", 0.38, 0.30, -0.08), ("pelus_civciv", -0.30, 0.12, 0.09), ("pelus_ahtapot", 0.22, 0.12, 0.09), ("pelus_panda", 0.44, 0.12, 0.09))):
        r.on(plush, -90, prop, dx, y, depth, 0, name=f"Pelus{k + 1}", group="Peluslar")
    # --- Yastıklar: patlatılacak üçü ve Nine'nin yastığı
    r.put("yastik", bed[0] - 0.35, 0.570, bed[1] + 0.72, 0, "beyaz", name="NineYastigi")
    for k, (x, y, z, yaw, tint) in enumerate(((bed[0] + 0.35, 0.570, bed[1] + 0.72, 5, "pembe"), (bed[0] + 0.17, 0.593, bed[1] - 0.72, 14, "gok"), (7.18, 0, 0.92, 60, "hardal"))):
        r.put("yastik", x, y, z, yaw, tint, name=f"Yastik{k + 1}", group="Yastiklar")
    r.put("battaniye", chest[0], 0.485, chest[1] - 0.21, -90, "lila", name="Battaniye")
    # --- Beş şapka
    for k, (x, y, z, yaw, tint) in enumerate(((chest[0], 0.485, chest[1] + 0.22, 0, "hardal"), (vanity, 0.342, n + 0.81, 40, "kirmizi"), (9.55, 0.0, -0.35, 0, "yesil"), (vanity + 0.24, 0.72, n + 0.36, 0, "lila"), (w + 0.137, 0.956, n + 0.87, 0, "gok"))):
        r.put("sapka", x, y, z, yaw, tint, name=f"Sapka{k + 1}", group="Sapkalar")
    # --- Dolabın tepesindeki dört kutu
    for k, (dx, dz, tint) in enumerate(((-0.42, 0.23, "pembe"), (-0.08, 0.27, "turkuaz"), (0.26, 0.23, "hardal"), (-0.08, 0.27, "lila"))):
        r.put("sapka_kutusu", closet + dx, 1.961 if k < 3 else 1.961 + 0.153, n + dz, 15 * k, tint, name=f"Kutu{k + 1}", group="Kutular")
    # --- Komodinler (0.52) ve makyaj masası (0.72)
    r.put("abajur", bed[0] + 1.13, 0.521, s - 0.15, 0, "pembe")
    r.put("calar_saat", bed[0] + 0.95, 0.521, s - 0.35, 190, "kirmizi", name="CalarSaat")
    r.mark("Lokma", bed[0] - 1.07, 0.521, s - 0.23, 180)
    r.put("parfum", vanity - 0.34, 0.721, n + 0.31, 0, "pembe")
    r.put("parfum", vanity - 0.24, 0.721, n + 0.23, 40, "turkuaz")
    r.put("porselen_kedi", vanity - 0.40, 0.721, n + 0.15, 20)
    r.put("kar_kuresi", vanity - 0.11, 0.721, n + 0.35, 0, "erik")
    # --- Müzik kutusu, içinde dönen kedi ve kolu
    music = (vanity + 0.36, n + 0.13)
    r.put("muzik_kutusu", music[0], 0.721, music[1], -12, name="MuzikKutusu")
    r.on(music, -12, "balerin_kedi", 0.0, 0.721 + 0.075, 0.0, name="Balerin")
    r.on(music, -12, "muzik_kolu", 0.10, 0.721 + 0.060, 0.0, name="MuzikKolu")
    # --- Yatağın üstünde tavandan sarkan altı yıldız
    for k, (dx, dz) in enumerate(((-0.55, -0.62), (0.05, -0.72), (0.58, -0.45), (-0.38, 0.02), (0.30, 0.10), (-0.02, 0.52))):
        r.put("yildiz_asili", bed[0] + dx, plan.HEIGHT - 0.52, bed[1] + dz, 25 * k - 60, name=f"Yildiz{k + 1}", group="Yildizlar")
    # --- Pencere önleri
    r.put("saksi", 10.97, 0.80, 1.10, 0, "kirmizi")
    r.put("saksi", 7.72, 1.15, 2.97, 0, "gok")
    r.put("saksi", 9.08, 1.15, 2.97, 50, "hardal")
    r.put("vazo_uzun", 8.05, 1.15, 2.96, 0, "pembe")
    # --- Yer
    r.put("terlik", 7.62, 0, 1.18, 90, "pembe")
    r.put("terlik", 7.64, 0, 1.32, 82, "pembe")
    r.put("corap", 6.32, 0, 1.28, 200, "turkuaz")
    r.put("corap", 9.75, 0, 1.52, -70, "hardal")
    r.put("kitap_kalin", 7.42, 0.036, -0.32, 40, "yesil", "yatik")
    r.put("oyuncak_ayi", bed[0] + 0.27, 0.596, bed[1] + 0.35, 200)
    r.put("yumak", 6.95, 0.011, -0.42, 0, "turkuaz")
    r.put("kalp_minder", 7.80, 0.011, 0.12, 30, "lila")
    r.put("bavul", 10.42, 0, 2.70, 0, "hardal")
    r.put("sepet", 10.28, 0, n + 0.22, 0)
    # --- Duvarlar
    r.put("foto_ipi", e, 1.78, 2.05, -90)
    for x, y, z, yaw, prop, tint in ((9.05, 1.45, n + 0.013, 0, "tablo_cicek", "pembe"), (w + 0.015, 1.60, -0.10, 90, "kasnak", None), (e - 0.013, 1.40, -0.86, -90, "tablo_manzara", "krem"), (e - 0.013, 1.52, -1.40, -90, "tablo_balik", "gok")):
        r.put(prop, x, y, z, yaw, tint, grip=1)
    r.put("poster_uzay", 7.27, 1.62, s - 0.002, 180, grip=1)
    # Guguklu saat komodinin üstünde: kediye komodinden zıplayınca da duvara tırmanınca da yakındır
    r.put("guguklu_saat", 9.78, 1.72, s, 180, "nane", name="GugukluSaat")
    # --- Fındık'ın kalpli kapısı: hol kapısının yanında, gardırobun kapaklarından uzakta
    r.put("findik_kapisi", w, 0, -0.30, 90, name="FindikKapisi")
    # --- Nine
    r.spot("Sleep", "sleep", bed[0] - 0.35, bed[1] + 0.20, UP, 0.0, 0.625)
    r.spot("Mirror", "idle", vanity, n + 1.38, UP)
    r.spot("Wardrobe", "look_around", closet + 0.23, n + 1.08, UP)
    r.spot("Pack", "idle", 9.05, n + 0.98, UP)
    r.spot("Plush", "look_around", plush[0] - 0.80, plush[1], RIGHT)
    for spot in ((e - 0.07, 0.0, s - 0.07), (bed[0] - 1.05, 0.0, s - 0.33), (bed[0], 0.0, bed[1] - 0.20), (closet, 0.02, n + 0.13), (closet + 0.42, 1.97, n + 0.13), (vanity, 0.0, n + 0.07), (bed[0] + 1.05, 0.0, s - 0.33), (w + 0.05, 0.0, s - 0.09)):
        r.button(*spot)
    r.curtain("perde", "yatak_dogu", 1.0, "lila")
    r.curtain("perde", "yatak_guney", 1.13, "lila", 0.10)
    r.decor("avize_ay", 7.30, plan.HEIGHT, 0.30, name="Lamp")
    r.decor("isik_dizisi", 7.95, 2.56, n + 0.03, 0)
    r.write()


def gizli(Room):
    r = Room("gizli")
    w, e, n, s = walls("gizli")
    # Alçak masa ve balık pasta kapıdan giren kediye bakar; Nine tam arkasında bekler. Masanın güneyinde,
    # fotoğraf duvarının önünde hem kedinin hem Nine'nin geçeceği yol açık kalır.
    table = (8.20, -6.92)
    r.put("yuvarlak_hali", table[0], 0, table[1] + 0.21, 0, "pembe")
    r.put("parti_masasi", table[0], 0, table[1], -90, "pembe", name="PastaMasasi")
    r.put("balik_pasta", table[0] + 0.04, 0.300, table[1], -90, name="BalikPasta")
    for k, tint in enumerate(("gok", "pembe", "hardal", "lila", "nane", "somon")):
        r.put("kapkek", table[0] - 0.37, 0.300, table[1] - 0.59 + 0.15 * k + (0.42 if k > 2 else 0), 40 * k, tint, group="Kapkekler")
    r.put("samdan", table[0] + 0.34, 0.300, table[1] - 0.62)
    r.put("samdan", table[0] + 0.34, 0.300, table[1] + 0.62)
    r.put("koltuk", w + 0.68, 0, n + 0.68, 45, "hardal")
    r.put("yuvarlak_sehpa", 7.32, 0, n + 0.29, 0)
    r.put("kedi_evi", 10.25, 0, -7.13, -40, "turkuaz", name="KediEvi")
    for x, z, yaw in ((9.15, n + 0.32, 90), (w + 0.32, -5.72, 0), (e - 0.32, -5.98, 0)):
        r.put("balonlar", x, 0, z, yaw)
    r.put("hediye_buyuk", 6.95, 0, s - 0.22, 20, "kirmizi")
    r.put("hediye", 6.95, r.fixed_top("hediye_buyuk"), s - 0.22, 50, "hardal")
    r.put("hediye_buyuk", 9.98, 0, s - 0.24, -8, "gok")
    r.put("hediye", 9.70, 0, s - 0.20, 30, "pembe")
    r.put("hediye", 6.42, 0, s - 0.18, 10, "yesil")
    r.put("hediye", 9.62, 0, n + 0.20, 40, "lila")
    r.put("pelus_tavsan", 9.28, 0, s - 0.22, 190)
    r.put("pelus_panda", w + 0.74, 0.414, n + 0.74, 45)
    r.put("yumak", 9.12, 0, -7.10, 0, "kirmizi")
    r.put("top", 7.42, 0, s - 0.20, 0, "hardal")
    r.put("neon_kedi", e, 1.72, -6.62, -90)
    for x, z, yaw in ((7.05, n + 0.07, 0), (9.65, n + 0.07, 0), (7.05, s - 0.05, 180), (9.65, s - 0.05, 180)):
        r.decor("flama", x, 2.60, z, yaw)
    for x in (7.05, 9.65):
        r.decor("isik_dizisi", x, 2.44, n + 0.04, 0)
    # Fındık'ın kalpli kapısı: en alttaki fotoğrafların altında kalır, girişten görünür.
    r.put("findik_kapisi", 7.95, 0, s, 180, name="FindikKapisi")
    r.mark("Lokma", 7.32, 0.500, n + 0.29, -30)
    r.spot("Party", "idle", table[0] + 0.78, table[1] + 0.15, LEFT)
    r.curtain("perde_kapali", "gizli_kuzey", 0.98, "erik", drop=0.90)
    r.decor("avize_ay", 8.30, plan.HEIGHT, -6.60, name="Lamp")
    r.write()


def build(Room):
    for room in (salon, mutfak, hol, banyo, yatak, gizli, kedi):
        room(Room)
