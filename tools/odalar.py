"""Odaların içi: hangi eşya nerede duruyor. Çalıştırılan dosya oda_diz.py'dir."""

DOWN, UP, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)  # güney, kuzey, batı, doğu


def salon(Room):
    r = Room("salon")
    # --- Mobilya
    r.put("hali", 1.02, 0, 0.92, 90)
    sofa = (0.10, 0.95)
    r.put("kanepe", *(sofa[0], 0, sofa[1]), 90, "yesil", name="Kanepe")
    r.put("sehpa", 1.28, 0, 0.95, 90)
    r.put("koltuk", 1.38, 0, 1.915, 180, "hardal", name="Koltuk1")
    r.put("koltuk", 0.55, 0, -1.08, 90, "kirmizi", name="Koltuk2")
    r.put("yuvarlak_sehpa", 1.32, 0, -1.08, name="SatrancSehpasi")
    r.put("alcak_dolap", 2.69, 0, 1.18, -90)
    r.put("soba", 1.42, 0, -2.16, 0, name="Soba")
    r.put("sallanan_sandalye", 2.36, 0, -1.55, -52, name="SallananSandalye")
    r.put("ayakli_saat", 0.56, 0, -2.27, 0, name="AyakliSaat")
    r.put("kitaplik", -0.45, 0, -2.235, 0)
    r.put("komodin", -2.56, 0, -2.205, 0)
    r.put("masa", -1.98, 0, -0.62, 90)
    for x, z, yaw, name in ((-1.98, 0.40, 178, "Sandalye1"), (-1.98, -1.64, 3, "Sandalye2"), (-1.27, -0.90, -86, "Sandalye3"), (-1.27, -0.26, -94, "Sandalye4")):
        r.put("sandalye", x, 0, z, yaw, name=name)
    dresser = (-2.68, 1.20)
    r.put("konsol", dresser[0], 0, dresser[1], 90)
    r.put("kedi_dolabi", -0.78, 0, 2.20, 180, "gok", name="KediDolabi")
    r.put("raf", 0.08, 1.02, 2.31, 180, name="VazoRafi")
    # --- Duvardaki beş tablo
    for k, (prop, x, y, z, yaw, tint) in enumerate((("tablo_manzara", -2.917, 1.44, 1.16, 90, "kahve"), ("tablo_balik", 2.917, 1.14, 1.98, -90, "hardal"), ("tablo_cicek", 1.38, 1.36, 2.417, 180, "erik"),
                                                    ("tablo_balik", -2.50, 1.04, -2.417, 0, "turkuaz"), ("tablo_cicek", -0.80, 1.36, 2.417, 180, "krem"))):
        r.put(prop, x, y, z, yaw, tint, name=f"Tablo{k + 1}", group="Tablolar", grip=1)
    r.put("kasnak", -0.42, 1.62, 2.415, 180, grip=1)
    r.put("duvar_tabagi", 2.915, 1.62, -0.95, -90, "lacivert")
    r.put("duvar_tabagi", 2.915, 1.42, -1.25, -90, "kirmizi")
    # --- Masa (üstü 0.75; x -2.40..-1.56, z -1.37..0.13)
    t = 0.75
    for x, z in ((-2.18, -1.02), (-1.74, -0.90), (-1.76, -0.28), (-2.16, -0.14)):
        r.put("tabak", x, t, z)
    for x, z in ((-2.02, -1.20), (-1.68, -0.70), (-1.66, -0.08), (-2.32, -0.30)):
        r.put("bardak", x, t, z)
    r.put("vazo_yuvarlak", -1.98, t, -0.60, 0, "gok")
    r.put("surahi", -2.28, t, -0.62, 30)
    r.put("tuzluk", -2.02, t, -0.40)
    r.put("kase", -1.70, t, -0.49)
    r.put("elma", -2.18, t, -0.43, 40)
    r.put("portakal", -2.10, t, -0.80)
    r.put("kupa", -2.30, t, -1.26, 200, "somon")
    r.put("ekmek", -2.02, t, 0.03, 12)
    # --- Sehpa (0.43)
    c = 0.426
    r.put("dergi", 1.20, c, 0.66, 14)
    r.put("dergi", 1.21, c + 0.0125, 0.67, -8)
    r.put("fincan", 1.40, c, 0.80, 40)
    r.put("fincan", 1.12, c, 1.18, 210)
    r.put("kumbara", 1.44, c, 1.28, 120, "pembe")
    r.put("kar_kuresi", 1.30, c, 1.02, 0, "lacivert")
    r.put("samdan", 1.20, c, 0.92)
    r.put("mum", 1.47, c, 0.60, 0, "krem")
    # --- Satranç: Nine hamlesini düşünüyor
    y, step, bx, bz = 0.503, 0.0435, 1.32, -1.08
    r.put("satranc_tahtasi", bx, y, bz, 90, name="Tahta")
    y += 0.0245
    def square(column, row):
        return bx + (row - 3.5) * step, bz + (column - 3.5) * step
    white = (("kale", 0, 0), ("fil", 2, 0), ("vezir", 3, 0), ("sah", 4, 0), ("at", 5, 2), ("piyon", 0, 1), ("piyon", 2, 2), ("piyon", 4, 3), ("piyon", 6, 1))
    black = (("kale", 7, 7), ("fil", 5, 7), ("vezir", 3, 5), ("sah", 4, 7), ("at", 1, 5), ("piyon", 1, 6), ("piyon", 3, 4), ("piyon", 5, 6), ("piyon", 7, 5))
    for side, pieces, yaw in (("krem", white, 90), ("kahve", black, -90)):
        for prop, column, row in pieces:
            x, z = square(column, row)
            r.put(prop, x, y, z, yaw, side, group="Taslar")
    # --- Televizyon dolabı (0.46)
    s = 0.461
    r.put("televizyon", 2.70, s, 1.13, -90, "kahve")
    r.put("cerceve", 2.72, s, 1.62, -80)
    r.put("porselen_kedi", 2.60, s, 0.72, -60)
    # --- Konsol (0.82; önü doğuya bakar). Lokma'nın fanusu güney ucunda durur.
    d = 0.822
    r.on(dresser, 90, "gramofon", 0.40, d, -0.02, 0, name="Gramofon")
    r.on(dresser, 90, "dunya_kuresi", 0.045, d, -0.07, 20)
    r.on(dresser, 90, "cerceve", -0.17, d, -0.06, 0)
    r.on(dresser, 90, "porselen_kedi", 0.01, d, 0.14, 30)
    r.mark("Lokma", -2.68, d, 1.62, 90)
    # --- Kitaplık (rafları 0.085 / 0.455 / 0.825 / 1.195 / 1.565, üstü 1.977)
    case = (-0.45, -2.235)
    boards = [0.0995, 0.4695, 0.8395, 1.2095, 1.5795]
    r.books(case, 0, boards[0], -0.48, -0.02)
    r.on(case, 0, "radyo", 0.24, boards[0], 0.03, 0, "somon")
    r.books(case, 0, boards[1], -0.48, 0.48)
    end = r.books(case, 0, boards[2], -0.48, 0.02)
    for k, tint in enumerate(("erik", "krem", "lacivert")):
        x, z = case[0] + end + 0.255, case[1] + 0.03
        r.put("kitap_kalin", x, boards[2] + 0.024 + 0.0475 * k, z, (k - 1) * 7, tint, "yatik")
    r.on(case, 0, "kar_kuresi", 0.41, boards[2], 0.06, tint="kirmizi")
    for side, tint in ((-0.42, "yesil"), (-0.33, "somon"), (-0.24, "hardal")):
        r.on(case, 0, "teneke", side, boards[3], 0.05, side * 90, tint)
    r.on(case, 0, "vazo_yuvarlak", -0.04, boards[3], 0.03, tint="erik")
    r.on(case, 0, "sise_gemi", 0.27, boards[3], 0.05)
    for side, tint in ((-0.42, "somon"), (-0.29, "yesil"), (0.40, "erik")):
        r.on(case, 0, "kupa", side, boards[4], 0.05, side * 200, tint)
    r.on(case, 0, "cerceve", -0.10, boards[4], 0.02, 8)
    r.on(case, 0, "samdan", 0.08, boards[4], 0.05)
    r.on(case, 0, "kumbara", 0.23, boards[4], 0.04, 60, "turkuaz")
    r.on(case, 0, "vazo_uzun", -0.36, 1.978, 0.02, tint="turkuaz")
    r.on(case, 0, "sapka_kutusu", 0.02, 1.978, 0.0, 15, "pembe")
    r.on(case, 0, "saksi", 0.38, 1.978, 0.02, 30, "kirmizi")
    # --- Komodin (0.52)
    r.put("abajur", -2.69, 0.521, -2.30, 0, "hardal")
    r.put("kitap_kalin", -2.52, 0.521 + 0.024, -2.12, 8, "lacivert", "yatik")
    # --- Vazo rafı: dördü tek vuruşluk mesafede
    for k, (prop, tint) in enumerate((("vazo_uzun", "kirmizi"), ("vazo_yuvarlak", "hardal"), ("vazo_uzun", "lacivert"), ("vazo_yuvarlak", "nane"))):
        r.put(prop, -0.21 + 0.195 * k, 1.02, 2.31, 0, tint, name=f"Vazo{k + 1}", group="Vazolar")
    # --- Soba (üstü 0.655): çalar saatin arkasında anahtar durur
    r.put("caydanlik", 1.27, 0.656, -2.08, 200, "kirmizi")
    r.put("calar_saat", 1.55, 0.656, -2.06, 0, "turkuaz", name="SobaSaati")
    r.mark("Anahtar", 1.55, 0.657, -2.19, 20)
    # --- Pencere önleri (0.80)
    for z, tint in ((-1.12, "kirmizi"), (-0.62, "somon"), (0.02, "turkuaz")):
        r.put("saksi", -2.96, 0.80, z, z * 90, tint)
    r.put("porselen_kedi", -2.93, 0.80, -0.32, 70)
    for x, tint in ((-2.40, "hardal"), (-1.42, "gok")):
        r.put("saksi", x, 0.80, 2.46, x * 70, tint)
    r.put("vazo_uzun", -1.90, 0.80, 2.45, 0, "somon")
    # --- Yerdekiler
    r.put("ayakli_lamba", 2.60, 0, 2.08, 0, "krem")
    r.put("saksi_buyuk", -1.92, 0, 1.93, 0, "turkuaz")
    r.put("sepet", 1.90, 0, -2.18, 0, name="YunSepeti")
    r.put("yumak", 1.85, 0.030, -2.20, 0, "lila")
    r.put("yumak", 1.97, 0.030, -2.14, 0, "hardal")
    r.put("yumak", 1.80, 0, -1.72, 0, "kirmizi", name="Yumak")
    r.put("minder", -0.62, 0, 1.30, 24, "kirmizi", name="KediMinderi")
    r.put("top", -0.20, 0, -0.25, 0, "gok")
    r.put("top", 1.95, 0, 0.35, 0, "kirmizi")
    r.put("terlik", 0.98, 0, -0.60, 30, "lila")
    r.put("terlik", 1.13, 0, -0.55, 22, "lila")
    r.put("oyuncak_ayi", 1.40, 0.45, 2.00, 190)
    r.put("dergi", 0.35, 0.0125, 1.55, 40)
    r.put("kutu", -2.50, 0, -1.62, 80, name="Kutu")
    r.put("puf", 2.05, 0, 1.35, 0, "erik")
    # --- Nine'nin durakları
    r.spot("Knit", "knit", 2.36, -1.55, (-0.79, 0.62), 0.48)
    r.spot("Doze", "doze", 0.67, -1.08, RIGHT, 0.44)
    r.spot("Think", "think", 0.67, -1.08, RIGHT, 0.44)
    r.spot("Sweep", "sweep", -0.55, 0.10, LEFT)
    r.spot("Look", "look_around", 2.15, 0.10, LEFT)
    r.spot("Plants", "idle", -1.35, 1.35, (-0.5, 0.86))
    # --- Gizli düğmeler
    for spot in ((-2.55, 0.0, -2.32), (1.42, 0.03, -2.33), (0.10, 0.03, 0.80), (-0.45, 1.98, -2.32), (2.86, 0.0, 0.52), (2.86, 0.46, 1.42), (-2.93, 0.80, 0.24), (-0.78, 0.76, 2.24)):
        r.button(*spot)
    r.curtain("perde", "salon_bati", tint="kirmizi")
    r.curtain("perde", "salon_guney", 0.94, tint="kirmizi")
    r.decor("avize", 0.0, 2.6, 0.25, tint="turkuaz", name="Lamp")
    r.write()


def mutfak(Room):
    r = Room("mutfak")
    n = -6.43
    # --- Kuzey duvarı boyunca tezgâh (0.88)
    z = n + 0.315
    r.put("buzdolabi", -2.58, 0, n + 0.32, 0, "nane")
    for x in (-1.93, -1.32):
        r.put("tezgah", x, 0, z, 0, "krem")
    r.put("tezgah_evye", -0.56, 0, z, 0, "krem", name="Evye")
    r.put("tezgah", 0.20, 0, z, 0, "krem")
    r.put("ocak", 0.81, 0, z - 0.005, 0, "kirmizi", name="Ocak")
    r.put("tezgah", 1.42, 0, z, 0, "krem")
    r.put("tava_askisi", 0.80, 1.52, n + 0.095, 0, name="TavaAskisi")
    # --- Tırmanma rafları: tezgâhtan en üst rafa
    r.put("raf", 2.36, 1.24, n + 0.12, 0)
    r.put("raf", 2.81, 1.64, -5.62, -90)
    r.put("raf", 1.98, 2.02, n + 0.12, 0, name="EnUstRaf")
    # --- Masa ve sandalyeler
    r.put("masa", -0.55, 0, -4.20, 0)
    for x, zz, yaw in ((-0.95, -3.53, 176), (-0.15, -3.52, 184), (-0.90, -4.87, 5), (0.44, -4.24, -88)):
        r.put("sandalye", x, 0, zz, yaw)
    # --- Batı duvarı: pastaların soğuduğu konsol; güneyde kiler rafı
    r.put("konsol", -2.68, 0, -4.10, 90)
    pantry = (-2.32, -2.755)
    r.put("kitaplik", pantry[0], 0, pantry[1], 180)
    r.put("alcak_dolap", 0.10, 0, -2.795, 180)
    r.put("paspas", -0.56, 0, -5.45, 0)
    # --- Tezgâhın üstü
    t = 0.881
    r.put("tost_makinesi", -1.98, t, -6.28, 10, "kirmizi")
    r.put("kesme_tahtasi", -1.42, t, -6.08, 8)
    r.put("ekmek", -1.42, t + 0.024, -6.08, 14)
    r.put("kurabiye_kavanozu", -2.08, t, -6.00, 0, "gok")
    r.put("kupa", -1.74, t, -5.96, 40, "hardal")
    r.put("kupa", -1.68, t, -6.12, 130, "yesil")
    r.mark("Lokma", -1.26, t, -6.29, 0)
    r.put("sunger", -0.20, t, -6.00, 20)
    r.put("bez", 0.06, t, -5.96, -10, "gok")
    r.put("kavanoz", 0.10, t, -6.25, 0, "kirmizi", name="Recel")
    r.put("kavanoz", 0.24, t, -6.30, 0, "hardal")
    r.put("yumurta", 0.33, t, -6.02)
    r.put("yumurta", 0.40, t, -6.08)
    r.put("yumurta", 0.26, t, -6.07)
    r.put("un_cuvali", 1.56, t, -6.13, 12, name="UnCuvali")
    r.put("oklava", 1.36, t, -5.91, 4)
    r.put("baharatlik", 1.22, t, -6.30, 0, "kirmizi")
    r.put("baharatlik", 1.29, t, -6.33, 0, "yesil")
    r.put("baharatlik", 1.20, t, -6.20, 0, "hardal")
    # --- Ocağın üstü
    r.put("tencere", 0.67, 0.905, -5.98, 180, "lacivert", name="Corba")
    r.put("caydanlik", 0.96, 0.905, -6.12, 200, "turkuaz")
    # --- Askıdaki tava ve kapaklar; tek vuruşta düşerler
    for k, (prop, x, tint) in enumerate((("tava", 0.28, None), ("kapak", 0.53, "kirmizi"), ("tava", 0.78, None), ("kapak", 1.03, "lacivert"), ("tencere", 1.28, "hardal"))):
        r.put(prop, x, *HANGING[prop], 0, tint, "asili", name=f"Aski{k + 1}", group="Askidakiler", hung=True)
    # --- Raflar
    for x, prop, tint in ((2.06, "kavanoz", "somon"), (2.20, "teneke", "kirmizi"), (2.70, "kavanoz", "yesil")):
        r.put(prop, x, 1.24, n + 0.12, 0, tint)
    for zz, prop, tint in ((-5.92, "teneke", "hardal"), (-5.36, "baharatlik", "lila"), (-5.29, "baharatlik", "nane")):
        r.put(prop, 2.83, 1.64, zz, 0, tint)
    r.put("kurabiye_kavanozu", 2.28, 2.02, n + 0.12, 0, "somon")
    r.put("kavanoz", 1.66, 2.02, n + 0.13, 0, "hardal", name="AnahtarKavanozu")
    # --- Masanın üstü (x -1.30..0.20, z -4.625..-3.775)
    m = 0.75
    r.put("surahi", -1.16, m, -4.02, 180, name="SutSurahisi")
    r.put("kase", -1.62, 0, -4.02, 0, name="SutKasesi")
    r.put("tabak", -0.60, m, -4.18, name="KruvasanTabagi")
    for k, (x, zz, yaw) in enumerate(((-0.660, -4.13, 0), (-0.540, -4.13, 0), (-0.600, -4.250, 180))):
        r.put("kruvasan", x, m + 0.020, zz, yaw, name=f"Kruvasan{k + 1}")
    r.put("fincan", -0.92, m, -3.90, 30)
    r.put("fincan", -0.20, m, -3.92, 200)
    r.put("kase", 0.02, m, -4.36)
    r.put("domates", 0.06, m, -4.00)
    r.put("domates", 0.12, m, -4.08, 60)
    r.put("limon", -0.32, m, -4.46, 40)
    r.put("peynir", -0.92, m, -4.44, 70)
    r.put("muz", -0.30, m, -4.28, 100)
    r.put("tuzluk", -0.42, m, -3.95)
    r.put("vazo_yuvarlak", -0.14, m, -4.16, 0, "pembe")
    # --- Pastalar soğuyor
    r.put("pasta", -2.66, 0.822, -4.42, 90, name="Pasta1")
    r.put("pasta", -2.66, 0.822, -3.78, 90, name="Pasta2")
    r.put("bez", -2.60, 0.822, -4.10, 80, "somon")
    r.put("saksi", -2.95, 0.90, -4.45, 30, "somon")
    r.put("saksi", -2.95, 0.90, -3.75, 80, "nane")
    # --- Evyenin arkasındaki pencere (1.08)
    for x, tint in ((-1.02, "kirmizi"), (-0.10, "hardal")):
        r.put("saksi", x, 1.08, -6.49, x * 60, tint)
    r.put("porselen_kedi", -0.56, 1.08, -6.46, 10)
    # --- Kiler rafı: kavanoz ve konserveler
    boards = [0.0995, 0.4695, 0.8395, 1.2095, 1.5795]
    r.on(pantry, 180, "meyve_kasasi", -0.24, boards[0], 0.02)
    for k, (side, depth, prop) in enumerate(((-0.36, 0.07, "elma"), (-0.24, 0.00, "elma"), (-0.12, 0.07, "portakal"), (-0.35, -0.08, "portakal"), (-0.13, -0.08, "elma"))):
        r.on(pantry, 180, prop, side, boards[0] + 0.024, 0.02 + depth * 0.8, 40 * k)
    r.on(pantry, 180, "sut_kutusu", 0.10, boards[0], 0.05, 0, "gok")
    r.on(pantry, 180, "sut_kutusu", 0.20, boards[0], 0.03, 20, "gok")
    r.on(pantry, 180, "sise", 0.33, boards[0], 0.05)
    r.on(pantry, 180, "sise", 0.43, boards[0], 0.02)
    tints = ("kirmizi", "hardal", "yesil", "erik", "somon", "turkuaz", "lacivert", "nane")
    for k in range(7):
        r.on(pantry, 180, "kavanoz", -0.42 + 0.138 * k, boards[1], 0.05 + 0.02 * (k % 2), 0, tints[k % 8])
    for k in range(8):
        r.on(pantry, 180, "teneke", -0.43 + 0.122 * k, boards[2], 0.05 + 0.015 * (k % 3), 50 * k, tints[(k * 3 + 1) % 8])
    for k in range(4):
        r.on(pantry, 180, "tabak", -0.33, boards[3] + 0.0215 * k, 0.0)
    r.on(pantry, 180, "kase", -0.10, boards[3], 0.04)
    r.on(pantry, 180, "kase", 0.08, boards[3], 0.02)
    for k, tint in enumerate(("kirmizi", "gok", "hardal")):
        r.on(pantry, 180, "kupa", 0.195 + 0.128 * k, boards[3], 0.05, 0, tint)
    r.on(pantry, 180, "surahi", -0.38, boards[4], 0.03, 30)
    r.on(pantry, 180, "caydanlik", -0.12, boards[4], 0.03, 10, "hardal")
    r.on(pantry, 180, "kurabiye_kavanozu", 0.14, boards[4], 0.03, 0, "nane")
    r.on(pantry, 180, "vazo_uzun", 0.36, boards[4], 0.03, 0, "erik")
    r.on(pantry, 180, "sepet", -0.26, 1.978, 0.0)
    r.on(pantry, 180, "saksi", 0.30, 1.978, 0.0, 0, "yesil")
    # --- Alçak dolap (0.46)
    s = 0.461
    r.put("radyo", 0.36, s, -2.80, 170, "turkuaz", name="Radyo")
    r.put("cerceve", -0.02, s, -2.76, 190)
    r.put("kumbara", -0.30, s, -2.84, 100, "hardal")
    # --- Yer
    r.put("mama_kabi", -0.92, 0, -2.86, 0, "kirmizi", name="MamaKabi")
    r.put("mama_kabi", -0.70, 0, -2.90, 0, "gok", name="SuKabi")
    r.put("cop_kovasi", 1.93, 0, -6.22, 0, "yesil")
    r.put("meyve_kasasi", 2.60, 0, -5.98, 85)
    for x, zz, prop in ((2.56, -6.08, "elma"), (2.64, -5.98, "elma"), (2.55, -5.90, "elma"), (2.65, -5.86, "portakal")):
        r.put(prop, x, 0.028, zz, 0 if prop != "havuc" else 0)
    r.put("kova", 1.20, 0, -2.86, 20, "gok")
    r.put("sut_kutusu", 2.46, 0, -5.55, 30, "gok")
    r.put("kutu", 2.42, 0, -3.05, 12)
    r.put("havuc", 0.75, 0, -4.95, 70)
    r.put("havuc", 2.44, 0, -5.75, 20)
    # --- Duvarlar
    r.put("duvar_saati", 1.35, 1.95, -2.585, 180, "kirmizi", name="DuvarSaati")
    r.put("takvim", -1.05, 1.55, -2.58, 180, grip=1)
    r.put("tutacak", 1.55, 1.42, n + 0.022, 0, "gok")
    r.put("supurge", 2.90, 1.45, -3.60, -90, name="Supurge")
    for x, y, tint in ((0.10, 1.35, "lacivert"), (0.42, 1.52, "kirmizi"), (-0.22, 1.55, "yesil")):
        r.put("duvar_tabagi", x, y, -2.585, 180, tint)
    r.put("askili_saksi", -2.55, 2.56, -5.35, 0, "somon")
    # --- Nine
    r.spot("Cook", "cook", 0.76, -5.46, UP)
    r.spot("Wash", "cook", -0.56, -5.46, UP)
    r.spot("Table", "idle", -0.55, -3.05, UP)
    r.spot("Sweep", "sweep", 1.55, -4.45, LEFT)
    r.spot("Look", "look_around", 1.35, -3.65, LEFT)
    for spot in ((-2.58, 1.63, -6.20), (-0.56, 0.03, -6.05), (2.85, 0.0, -6.36), (2.81, 1.65, -5.60), (0.10, 0.0, -2.62), (-0.55, 0.02, -4.20), (-2.45, 0.0, -4.86), (-2.88, 0.0, -2.64)):
        r.button(*spot)
    r.curtain("perde_kisa", "mutfak_kuzey", 1.12, "kirmizi")
    r.curtain("perde_kisa", "mutfak_bati", 0.98, "kirmizi")
    r.decor("avize", -0.55, 2.6, -4.2, tint="hardal", name="Lamp")
    r.write()


# Askıdaki eşyanın yüksekliği ve z'si: sapı yukarıda, içi odaya dönük. Kancalar 1.47 m'dedir.
HANGING = {"tava": (1.185, -6.36), "kapak": (1.365, -6.36), "tencere": (1.335, -6.395)}


def hol(Room):
    r = Room("hol")
    r.put("yolluk", 4.0, 0, -0.95, 0, "kirmizi")
    r.put("yolluk", 4.0, 0, -3.95, 0, "kirmizi")
    r.put("paspas", 4.0, 0, 2.10, 0, "yesil")
    r.put("ayakkabilik", 3.245, 0, 1.30, 90)
    r.put("portmanto", 3.075, 1.62, 1.30, 90)
    phone = (3.31, -2.15)
    r.put("konsol", phone[0], 0, phone[1], 90)
    r.put("sandik", 4.69, 0, -0.75, -90, "turkuaz", name="HolSandigi")
    r.put("tasima_kutusu", 4.63, 0, -4.00, -90, "gok", name="TasimaKutusu")
    r.on(phone, 90, "telefon", 0.45, 0.822, 0.0, 0, "kirmizi", name="Telefon")
    r.on(phone, 90, "sise_gemi", -0.075, 0.822, 0.08, 0)
    r.on(phone, 90, "vazo_uzun", -0.42, 0.822, 0.0, 0, "turkuaz")
    r.on(phone, 90, "mektup", 0.22, 0.822, 0.12, 8)
    r.on(phone, 90, "mektup", 0.20, 0.822, -0.08, -14)
    r.on(phone, 90, "cerceve", -0.20, 0.822, -0.06, -10)
    shoes = (3.245, 1.30)
    for side, prop, tint in ((-0.36, "ayakkabi", "kahve"), (-0.26, "ayakkabi", "kahve"), (-0.02, "ayakkabi", "kirmizi"), (0.08, "ayakkabi", "kirmizi"), (0.32, "terlik", "gok"), (0.42, "terlik", "gok")):
        r.on(shoes, 90, prop, side, SHELF, 0.02, 0, tint)
    r.on(shoes, 90, "sapka", -0.22, 0.501, 0.0, 0, "yesil")
    r.on(shoes, 90, "saksi", 0.30, 0.501, 0.0, 0, "somon")
    r.put("bot", 3.30, 0, 1.98, 80, "yesil")
    r.put("bot", 3.30, 0, 2.13, 96, "yesil")
    r.put("semsiyelik", 4.72, 0, 2.18, 0, "lacivert")
    r.put("semsiye", 4.72, 0.390, 2.18, 0, "kirmizi", "yuzustu")
    r.put("top", 4.30, 0, 0.30, 0, "hardal")
    r.put("kutu", 3.44, 0, -5.47, 90)
    r.put("saksi_buyuk", 4.42, 0, -6.02, 0, "somon")
    r.put("sepet", 3.36, 0, -6.14, 0)
    r.put("sapka_kutusu", 4.69, 0.485, -0.95, 10, "lila")
    r.put("oyuncak_ayi", 4.70, 0.485, -0.55, -80)
    for x, y, z, yaw, prop, tint in ((3.085, 1.45, -2.60, 90, "tablo_manzara", "hardal"), (3.085, 1.42, -1.72, 90, "tablo_cicek", "krem"), (4.915, 1.35, -0.45, -90, "tablo_balik", "kahve"), (4.915, 1.62, -1.05, -90, "kasnak", None)):
        r.put(prop, x, y, z, yaw, tint, grip=1)
    r.put("saksi", 3.75, 0.95, -6.49, 0, "kirmizi")
    r.put("saksi", 4.28, 0.95, -6.49, 60, "gok")
    r.spot("Phone", "phone", 3.86, -2.05, LEFT)
    r.spot("Sweep", "sweep", 4.0, -1.3, UP)
    r.spot("Door", "look_around", 4.0, 1.55, DOWN)
    r.spot("Locked", "idle", 4.25, -5.25, RIGHT)
    r.mark("Kutu", 4.63, 0.062, -4.00, 90)
    for spot in ((3.13, 0.0, 2.36), (4.86, 0.0, 2.36), (3.15, 0.0, -2.15), (4.88, 0.0, -1.32), (4.85, 0.0, -6.34), (3.13, 0.0, -6.36), (4.63, 0.43, -4.02), (3.32, 0.0, -3.02)):
        r.button(*spot)
    r.decor("avize", 4.0, 2.6, -0.8, tint="krem", name="Lamp")
    r.decor("avize", 4.0, 2.6, -4.6, tint="krem", name="Lamp2")
    r.write()


SHELF = 0.241


def banyo(Room):
    r = Room("banyo")
    n, s = -3.93, -1.57
    r.put("kuvet", 7.92, 0, n + 0.405, 0, name="Kuvet")
    r.put("lavabo", 6.52, 0, s - 0.262, 180, name="Lavabo")
    r.put("ayna", 6.52, 1.46, s - 0.018, 180, name="Ayna")
    r.put("klozet", 7.32, 0, s - 0.365, 180)
    r.put("camasir_makinesi", 5.42, 0, n + 0.275, 0, name="CamasirMakinesi")
    shelf = (6.70, n + 0.155)
    r.put("banyo_rafi", shelf[0], 0, shelf[1], 0)
    r.put("paspas", 7.70, 0, -2.75, 0, "gok", name="BanyoPaspasi")
    r.put("raf", 8.81, 0.72, -2.45, -90)
    r.put("camasir_sepeti", 5.38, 0, -1.83, 90, name="CamasirSepeti")
    # --- Dört şampuan: üçü küvetin kenarına yakın rafta
    boards = [0.172, 0.552, 0.932, 1.312]
    for k, (side, board, tint) in enumerate(((0.24, 2, "pembe"), (0.12, 2, "yesil"), (0.24, 1, "hardal"), (0.10, 1, "lila"))):
        r.on(shelf, 0, "sampuan", side, boards[board], 0.03, 20 * k, tint, name=f"Sampuan{k + 1}", group="Sampuanlar")
    # --- Beş ördek
    for k, (x, y, z, yaw) in enumerate(((6.50, boards[2], shelf[1] + 0.02, 30), (6.48, boards[1], shelf[1] + 0.02, 60), (6.82, boards[3], shelf[1] + 0.02, 40), (8.80, 0.72, -2.62, -90), (7.05, 0.0, -2.35, 200))):
        r.put("ordek", x, y, z, yaw, name=f"Ordek{k + 1}", group="Ordekler")
    r.on(shelf, 0, "havlu", -0.12, boards[0], 0.02, 0, "nane")
    r.on(shelf, 0, "tuvalet_kagidi", 0.18, boards[0], 0.03)
    r.on(shelf, 0, "parfum", -0.02, boards[3], 0.03, 0, "lila")
    r.on(shelf, 0, "parfum", -0.13, boards[3], 0.03, 30, "somon")
    r.on(shelf, 0, "mum", -0.24, boards[3], 0.03, 0, "krem")
    # --- Çamaşır makinesinin üstündeki temiz havlular (0.85)
    w = 0.851
    for k, tint in enumerate(("gok", "krem", "somon")):
        r.put("havlu", 5.32, w + 0.0715 * k, -3.66, 4 * k, tint, name=f"Havlu{k + 1}", group="Havlular")
    r.put("sampuan", 5.60, w, -3.72, 0, "turkuaz")
    r.mark("Lokma", 5.60, w, -3.52, 0)
    r.put("tuvalet_kagidi", 7.04, 0, -1.78, 0, name="Rulo")
    r.put("tuvalet_kagidi", 7.04, 0.101, -1.78, 40)
    # --- Lavabo ve pencere
    r.put("sabun", 6.32, 0.729, s - 0.26, 10, "pembe")
    r.put("dis_fircalik", 6.72, 0.730, s - 0.24, 0, "turkuaz")
    r.put("mum", 8.80, 0.72, -2.20, 0, "pembe")
    r.put("parfum", 8.80, 0.72, -2.36, -90, "gok")
    r.put("saksi", 8.96, 1.20, -2.72, 0, "nane")
    r.put("saksi", 8.96, 1.20, -2.16, 60, "somon")
    r.put("kova", 6.12, 0, -3.70, 0, "gok")
    r.put("terlik", 6.92, 0, -2.62, 70, "pembe")
    r.put("terlik", 6.95, 0, -2.76, 84, "pembe")
    r.put("sabun", 6.35, 0, -2.75, 40, "yesil", name="YarisSabunu")
    r.put("corap", 5.84, 0, -1.76, 130, "kirmizi")
    r.put("corap", 5.92, 0, -2.02, 20, "lacivert")
    r.put("takvim", 5.085, 1.45, -3.55, 90, grip=1)
    r.put("tablo_balik", 6.10, 1.62, n + 0.015, 0, "turkuaz", grip=1)
    r.put("duvar_tabagi", 7.32, 1.60, s - 0.015, 180, "turkuaz")
    r.put("askili_saksi", 8.62, 2.56, -1.92, 0, "nane")
    r.spot("Wipe", "wipe", 7.70, -2.83, UP)
    r.spot("Wash", "idle", 6.52, -2.32, DOWN)
    r.spot("Laundry", "cook", 5.42, -3.05, UP)
    r.spot("Look", "look_around", 6.10, -2.75, RIGHT)
    for spot in ((5.12, 0.0, -3.36), (7.92, 0.03, -3.52), (6.52, 0.0, -1.66), (6.70, 0.18, -3.86), (8.86, 0.0, -1.64), (6.86, 1.43, -3.80), (8.84, 0.73, -2.76), (5.80, 0.0, -3.86)):
        r.button(*spot)
    r.curtain("perde_kisa", "banyo_dogu", 0.78, "gok")
    r.decor("avize", 6.9, 2.6, -2.7, tint="gok", name="Lamp")
    r.write()


def yatak(Room):
    r = Room("yatak")
    n, s = -1.43, 2.43
    r.put("yuvarlak_hali", 6.35, 0, 0.30, 0, "gok")
    r.put("yatak", 7.45, 0, 1.40, 180, "lila", name="Yatak")
    for x, name in ((6.38, "Komodin1"), (8.52, "Komodin2")):
        r.put("komodin", x, 0, s - 0.215, 180, name=name)
    r.put("gardirop", 5.72, 0, n + 0.315, 0, name="Gardirop")
    r.put("makyaj_masasi", 7.16, 0, n + 0.24, 0, name="MakyajMasasi")
    r.put("sandik", 5.31, 0, 1.62, 90, "erik", name="SapkaSandigi")
    r.put("raf", 5.19, 0.96, -0.36, 90, name="TirmanmaRafi")
    r.put("bavul_acik", 8.50, 0, 0.30, -90, "kahve", name="Bavul")
    r.put("puf", 7.16, 0, -0.62, 0, "pembe")
    # --- Yastıklar: patlatılacak üçü ve Nine'nin yastığı
    r.put("yastik", 7.10, 0.570, 2.12, 0, "beyaz", name="NineYastigi")
    for k, (x, y, z, yaw, tint) in enumerate(((7.80, 0.570, 2.12, 5, "pembe"), (7.62, 0.593, 0.68, 14, "gok"), (6.30, 0, 1.30, 60, "hardal"))):
        r.put("yastik", x, y, z, yaw, tint, name=f"Yastik{k + 1}", group="Yastiklar")
    r.put("battaniye", 5.31, 0.485, 1.42, 90, "kirmizi", name="Battaniye")
    # --- Beş şapka
    for k, (x, y, z, yaw, tint) in enumerate(((5.31, 0.485, 1.84, 0, "hardal"), (7.16, 0.352, -0.62, 40, "kirmizi"), (8.68, 0.150, -1.16, 0, "yesil"), (7.40, 0.72, -1.14, 0, "lila"), (5.19, 0.96, -0.56, 0, "gok"))):
        r.put("sapka", x, y, z, yaw, tint, name=f"Sapka{k + 1}", group="Sapkalar")
    # --- Dolabın tepesindeki dört kutu
    for k, (x, z, tint) in enumerate(((5.30, -1.20, "pembe"), (5.64, -1.16, "turkuaz"), (5.98, -1.20, "hardal"), (6.18, -0.98, "lila"))):
        r.put("sapka_kutusu", x if k < 3 else 5.64, 1.961 if k < 3 else 1.961 + 0.153, z if k < 3 else -1.16, 15 * k, tint, name=f"Kutu{k + 1}", group="Kutular")
    # --- Komodinler (0.52) ve makyaj masası (0.72)
    r.put("abajur", 8.60, 0.521, 2.28, 0, "pembe")
    r.put("calar_saat", 8.42, 0.521, 2.08, 190, "kirmizi", name="CalarSaat")
    r.mark("Lokma", 6.38, 0.521, 2.20, 180)
    r.put("parfum", 6.82, 0.721, -1.12, 0, "pembe")
    r.put("parfum", 6.92, 0.721, -1.20, 40, "turkuaz")
    r.put("porselen_kedi", 6.76, 0.721, -1.28, 20)
    r.put("kar_kuresi", 7.05, 0.721, -1.08, 0, "erik")
    # --- Pencere önleri
    r.put("saksi", 8.96, 0.80, 0.25, 0, "kirmizi")
    r.put("saksi", 7.10, 1.15, 2.47, 0, "gok")
    r.put("saksi", 8.10, 1.15, 2.47, 50, "hardal")
    r.put("vazo_uzun", 7.60, 1.15, 2.46, 0, "pembe")
    # --- Yer
    r.put("terlik", 6.42, 0, 0.72, 90, "pembe")
    r.put("terlik", 6.44, 0, 0.86, 82, "pembe")
    r.put("corap", 5.62, 0, 1.02, 200, "turkuaz")
    r.put("corap", 8.30, 0, 1.02, -70, "hardal")
    r.put("kitap_kalin", 6.62, 0.024, -0.10, 40, "yesil", "yatik")
    r.put("oyuncak_ayi", 7.72, 0.596, 1.75, 200)
    r.put("yumak", 6.10, 0, -0.25, 0, "turkuaz")
    r.put("bavul", 8.72, 0, 1.50, 90, "hardal")
    r.put("sepet", 8.68, 0, -1.16, 0)
    for x, y, z, yaw, prop, tint in ((5.085, 1.45, 1.62, 90, "tablo_cicek", "pembe"), (5.085, 1.55, 2.06, 90, "kasnak", None), (8.915, 1.40, 1.30, -90, "tablo_manzara", "krem"), (8.915, 1.50, 1.85, -90, "tablo_balik", "gok")):
        r.put(prop, x, y, z, yaw, tint, grip=1)
    r.put("duvar_saati", 6.42, 1.75, s - 0.015, 180, "turkuaz")
    # --- Nine
    r.spot("Sleep", "sleep", 7.10, 1.60, UP, 0.0, 0.625)
    r.spot("Mirror", "idle", 7.16, -0.05, UP)
    r.spot("Wardrobe", "look_around", 5.95, -0.35, UP)
    r.spot("Pack", "idle", 7.90, 0.05, (0.95, 0.3))
    for spot in ((8.86, 0.0, 2.36), (6.38, 0.0, 2.10), (7.45, 0.0, 1.20), (5.72, 0.02, -1.30), (6.14, 1.97, -1.30), (7.16, 0.0, -1.36), (8.52, 0.0, 2.10), (5.12, 0.0, 2.32)):
        r.button(*spot)
    r.curtain("perde", "yatak_dogu", 0.82, "lila")
    r.curtain("perde", "yatak_guney", 0.98, "lila", 0.12)
    r.decor("avize", 6.8, 2.6, 0.3, tint="pembe", name="Lamp")
    r.write()


def gizli(Room):
    r = Room("gizli")
    r.put("yuvarlak_hali", 6.98, 0, -5.34, 0, "kirmizi")
    # Alçak masa ve balık pasta kapıdan giren kediye bakar; Nine tam arkasında bekler. Masanın güneyinde,
    # fotoğraf duvarının önünde hem kedinin hem Nine'nin geçeceği yol açık kalır.
    r.put("parti_masasi", 6.98, 0, -5.55, -90, "kirmizi", name="PastaMasasi")
    r.put("balik_pasta", 7.02, 0.300, -5.55, -90, name="BalikPasta")
    for k, tint in enumerate(("gok", "pembe", "hardal", "lila", "nane", "somon")):
        r.put("kapkek", 6.61, 0.300, -6.14 + 0.15 * k + (0.42 if k > 2 else 0), 40 * k, tint, group="Kapkekler")
    r.put("samdan", 7.32, 0.300, -6.17)
    r.put("samdan", 7.32, 0.300, -4.93)
    r.put("yuvarlak_sehpa", 6.03, 0, -6.14, 0)
    r.put("kedi_evi", 8.41, 0, -5.93, -40, "turkuaz", name="KediEvi")
    r.put("balonlar", 5.38, 0, -6.18, 0)
    r.put("balonlar", 5.40, 0, -4.30, 0)
    r.put("balonlar", 7.67, 0, -6.12, 90)
    r.put("koltuk", 8.43, 0, -4.55, -90, "kirmizi")
    r.put("hediye_buyuk", 5.92, 0, -4.29, 20, "kirmizi")
    r.put("hediye", 5.92, r.fixed_top("hediye_buyuk"), -4.29, 50, "hardal")
    r.put("hediye_buyuk", 8.70, 0, -5.22, -8, "gok")
    r.put("hediye", 8.36, 0, -5.20, 30, "pembe")
    r.put("hediye", 5.62, 0, -6.12, 10, "yesil")
    r.put("yumak", 7.72, 0, -5.86, 0, "kirmizi")
    r.put("top", 6.42, 0, -4.13, 0, "hardal")
    for x, z, yaw in ((6.05, -6.36, 0), (8.05, -6.36, 0), (6.1, -4.12, 180), (8.0, -4.12, 180)):
        r.decor("flama", x, 2.42, z, yaw)
    r.mark("Lokma", 6.03, 0.500, -6.14, -30)
    r.spot("Party", "idle", 7.74, -5.40, LEFT)
    r.curtain("perde_kapali", "gizli_kuzey", 0.98, "erik", drop=0.74)
    r.decor("avize", 7.06, 2.6, -5.34, tint="kirmizi", name="Lamp")
    r.write()


def build(Room):
    for room in (salon, mutfak, hol, banyo, yatak, gizli):
        room(Room)
