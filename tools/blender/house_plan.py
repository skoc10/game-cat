"""Evin ölçüleri: odalar, kapılar, pencereler. docs/ev-plani.svg ile aynıdır.

Sayılar Godot eksenlerindedir: x doğuya, z güneye artar. Oyunun ve tarayıcı ışığının kullandığı sabitler de
buradan üretilir: tools/ev_sahne.py bunları game/world/plan.gd ve plan.gdshaderinc dosyalarına yazar.
"""

HEIGHT = 2.8
INNER = 0.07        # oda yüzünün duvar çizgisinden içeri payı (iç duvarlar 14 cm)
OUTER = 0.30        # dış cephenin duvar çizgisinden dışarı payı
DOOR = (0.83, 2.03)  # kapı boşluğu
CAT_HOLE = (0.27, 0.31)

# ad: (x aralığı, z aralığı, zemin sesi). Sıra kayıtlarda ve görünürlük katmanlarında kullanılır: yeni oda sona eklenir.
ROOMS = {
    "salon": ((-4.0, 3.5), (-2.75, 3.0), "ahsap"),
    "mutfak": ((-4.0, 3.5), (-8.0, -2.75), "seramik"),
    "hol": ((3.5, 5.75), (-8.0, 3.0), "ahsap"),
    "banyo": ((5.75, 11.0), (-5.25, -2.0), "seramik"),
    "yatak": ((5.75, 11.0), (-2.0, 3.0), "ahsap"),
    "gizli": ((5.75, 11.0), (-8.0, -5.25), "ahsap"),
    "kedi": ((-9.25, -4.0), (-2.25, 3.0), "ahsap"),
}

# (duvarın yönü, çizginin yeri, boşluğun ortası). "x": x = sabit duvarı, "z": z = sabit duvarı.
DOORS = {
    "salon_hol": ("x", 3.5, 0.25),
    "mutfak_hol": ("x", 3.5, -5.25),
    "banyo_hol": ("x", 5.75, -3.5),
    "yatak_hol": ("x", 5.75, 0.75),
    "gizli_hol": ("x", 5.75, -6.625),
    "giris": ("z", 3.0, 4.625),
}
PASSAGES = {"mutfak_salon": ("z", -2.75, -2.0), "banyo_yatak": ("z", -2.0, 9.75)}
# Kapısız kemerli geçiş: (yön, çizgi, orta, genişlik, yükseklik)
ARCHES = {"salon_kedi": ("x", -4.0, 0.5, 1.20, 2.12)}
# Kedi rafları için duvarın yukarısındaki yuvarlak delik: (yön, çizgi, orta, alt kenarın yüksekliği, çap)
PORTHOLES = {"kedi_ust": ("x", -4.0, -1.45, 1.62, 0.40)}

# ad: (yön, çizgi, orta, genişlik, alt, yükseklik)
WINDOWS = {
    "salon_guney": ("z", 3.0, -2.30, 1.60, 0.75, 1.45),
    "salon_guney2": ("z", 3.0, 1.30, 1.60, 0.75, 1.45),
    "mutfak_kuzey": ("z", -8.0, -0.50, 1.60, 1.08, 1.10),
    "mutfak_bati": ("x", -4.0, -5.40, 1.40, 0.90, 1.30),
    "hol_kuzey": ("z", -8.0, 4.625, 1.00, 0.95, 1.20),
    "banyo_dogu": ("x", 11.0, -3.60, 1.10, 1.20, 0.90),
    "yatak_dogu": ("x", 11.0, 0.50, 1.50, 0.80, 1.40),
    "yatak_guney": ("z", 3.0, 8.40, 1.70, 1.15, 1.05),
    "gizli_kuzey": ("z", -8.0, 8.40, 1.40, 0.90, 1.25),
    "kedi_guney": ("z", 3.0, -6.60, 2.20, 0.60, 1.60),
    "kedi_bati": ("x", -9.25, 0.40, 1.50, 0.80, 1.40),
}
# Perdesi hep kapalı duran pencere içeriye ışık vermez.
CURTAINED = ("gizli_kuzey",)
# İç yüzü seramik kaplı odalarda sulara kadar çıkan kaplamanın yüksekliği; ötekilerde ahşap lambri.
PANEL = {"salon": 0.90, "mutfak": 1.42, "hol": 0.90, "gizli": 0.70, "banyo": 1.60, "yatak": 0.80, "kedi": 0.70}
TILED = ("mutfak", "banyo")

# Seken ışığın tarayıcı kaydındaki göz boyu (x, y, z); odaların kenarları bunun katıdır.
LIGHT_CELL = (0.25, 0.28, 0.25)
# Aynı kaydın bahçe bölümü: köşeleri (x, y, z) ve kat sayısı. Sütunu ve dilimi evinkiler kadardır.
YARD = ((-16.0, -0.35, -17.0), (19.0, 6.25, 14.0))
YARD_FLOORS = 4


def sides(room):
    """Odanın dört duvarı: (yön, çizgi, içeriye bakan yön, başlangıç, bitiş)."""
    (x0, x1), (z0, z1), _ = ROOMS[room]
    return [("z", z0, 1, x0, x1), ("z", z1, -1, x0, x1), ("x", x0, 1, z0, z1), ("x", x1, -1, z0, z1)]


def openings(axis, line, start, end, trim=0.0):
    """Bu duvardaki boşluklar: (tür, ad, u0, u1, v0, v1). trim kapı ve pencere kasasının payı."""
    found = []

    def add(kind, name, way, at, middle, wide, low, tall):
        if way == axis and at == line and start <= middle <= end:
            under = trim if low > 0 else 0.0
            found.append((kind, name, middle - wide / 2 - trim, middle + wide / 2 + trim, low - under, low + tall + trim))
    for name, (way, at, middle) in DOORS.items():
        add("kapi", name, way, at, middle, DOOR[0], 0.0, DOOR[1])
    for name, (way, at, middle) in PASSAGES.items():
        add("gecit", name, way, at, middle, CAT_HOLE[0], 0.0, CAT_HOLE[1])
    for name, (way, at, middle, wide, tall) in ARCHES.items():
        add("kemer", name, way, at, middle, wide, 0.0, tall)
    for name, (way, at, middle, low, wide) in PORTHOLES.items():
        add("delik", name, way, at, middle, wide, low, wide)
    for name, (way, at, middle, wide, low, tall) in WINDOWS.items():
        add("pencere", name, way, at, middle, wide, low, tall)
    return sorted(found, key=lambda hole: hole[2])


def beyond(axis, line, facing, u):
    """Duvarın öte yanındaki oda; dışarısıysa None. facing odanın içine bakan yön."""
    at = line - facing * 0.01
    x, z = (at, u) if axis == "x" else (u, at)
    return room_at(x, z)


def room_at(x, z):
    return next((name for name, ((x0, x1), (z0, z1), _) in ROOMS.items() if x0 < x < x1 and z0 < z < z1), None)


def spans(axis, line, facing, start, end):
    """Duvarı öte yanı değiştikçe böler: (başlangıç, bitiş, dışarısı mı)."""
    cuts = {start, end}
    for (x0, x1), (z0, z1), _ in ROOMS.values():
        near, edges = ((x0, x1), (z0, z1)) if axis == "x" else ((z0, z1), (x0, x1))
        if line in near:
            cuts |= {edge for edge in edges if start < edge < end}
    cuts, made = sorted(cuts), []
    for a, b in zip(cuts, cuts[1:]):
        outer = beyond(axis, line, facing, (a + b) / 2) is None
        if made and made[-1][2] == outer:
            made[-1] = (made[-1][0], b, outer)
        else:
            made.append((a, b, outer))
    return made


def facade():
    """Evin dış duvarları: (yön, çizgi, dışarı bakan yön, başlangıç, bitiş); bitişik odalarınki birleşir."""
    runs = []
    for room in ROOMS:
        for axis, line, facing, start, end in sides(room):
            runs += [(axis, line, -facing, a, b) for a, b, outer in spans(axis, line, facing, start, end) if outer]
    made = []
    for run in sorted(runs):
        if made and made[-1][:3] == run[:3] and made[-1][4] == run[3]:
            made[-1] = made[-1][:4] + (run[4],)
        else:
            made.append(run)
    return made


def facing_of(axis, line, middle):
    """Dış duvardaki pencerenin odaya bakan yönü (+1 artan eksen)."""
    return 1 if beyond(axis, line, -1, middle) else -1


def window_room(name):
    axis, line, middle = WINDOWS[name][:3]
    return beyond(axis, line, -facing_of(axis, line, middle), middle)


def is_outer(axis, line, middle):
    return beyond(axis, line, 1, middle) is None or beyond(axis, line, -1, middle) is None


def bounds():
    xs = [x for room in ROOMS.values() for x in room[0]]
    zs = [z for room in ROOMS.values() for z in room[1]]
    return min(xs), max(xs), min(zs), max(zs)
