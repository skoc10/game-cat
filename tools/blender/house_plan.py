"""Evin ölçüleri: odalar, kapılar, pencereler. docs/ev-plani.svg ile aynıdır.

Sayılar Godot eksenlerindedir: x doğuya, z güneye artar; salonun ortası (0, 0) noktasıdır.
"""

HEIGHT = 2.6
INNER = 0.07        # oda yüzünün duvar çizgisinden içeri payı (iç duvarlar 14 cm)
OUTER = 0.30        # dış cephenin duvar çizgisinden dışarı payı
DOOR = (0.83, 2.03)  # kapı boşluğu
CAT_HOLE = (0.27, 0.31)

# ad: (x aralığı, z aralığı, zemin sesi)
ROOMS = {
    "salon": ((-3.0, 3.0), (-2.5, 2.5), "ahsap"),
    "mutfak": ((-3.0, 3.0), (-6.5, -2.5), "seramik"),
    "hol": ((3.0, 5.0), (-6.5, 2.5), "ahsap"),
    "gizli": ((5.0, 9.0), (-6.5, -4.0), "ahsap"),
    "banyo": ((5.0, 9.0), (-4.0, -1.5), "seramik"),
    "yatak": ((5.0, 9.0), (-1.5, 2.5), "ahsap"),
}

# (duvarın yönü, çizginin yeri, boşluğun ortası). "x": x = sabit duvarı, "z": z = sabit duvarı.
DOORS = {
    "salon_hol": ("x", 3.0, 0.083),
    "mutfak_hol": ("x", 3.0, -4.417),
    "banyo_hol": ("x", 5.0, -2.75),
    "yatak_hol": ("x", 5.0, 0.417),
    "gizli_hol": ("x", 5.0, -5.25),
    "giris": ("z", 2.5, 4.0),
}
PASSAGES = {"mutfak_salon": ("z", -2.5, -1.5), "banyo_yatak": ("z", -1.5, 8.0)}

# ad: (yön, çizgi, orta, genişlik, alt, yükseklik)
WINDOWS = {
    "salon_bati": ("x", -3.0, -0.55, 1.50, 0.80, 1.30),
    "salon_guney": ("z", 2.5, -1.95, 1.40, 0.80, 1.30),
    "mutfak_kuzey": ("z", -6.5, -0.55, 1.40, 1.08, 1.00),
    "mutfak_bati": ("x", -3.0, -4.10, 1.20, 0.90, 1.20),
    "hol_kuzey": ("z", -6.5, 4.0, 0.90, 0.95, 1.10),
    "banyo_dogu": ("x", 9.0, -2.45, 0.90, 1.20, 0.80),
    "yatak_dogu": ("x", 9.0, -0.15, 1.20, 0.80, 1.30),
    "yatak_guney": ("z", 2.5, 7.60, 1.50, 1.15, 0.95),
    "gizli_kuzey": ("z", -6.5, 7.20, 1.30, 0.90, 1.15),
}
# İç yüzü seramik kaplı odalarda sulara kadar çıkan kaplamanın yüksekliği; ötekilerde ahşap lambri.
PANEL = {"salon": 0.90, "mutfak": 1.42, "hol": 0.90, "gizli": 0.70, "banyo": 1.60, "yatak": 0.80}


def sides(room):
    """Odanın dört duvarı: (yön, çizgi, içeriye bakan yön, başlangıç, bitiş)."""
    (x0, x1), (z0, z1), _ = ROOMS[room]
    return [("z", z0, 1, x0, x1), ("z", z1, -1, x0, x1), ("x", x0, 1, z0, z1), ("x", x1, -1, z0, z1)]


def openings(axis, line, start, end, trim=0.0):
    """Bu duvardaki boşluklar: (tür, ad, u0, u1, v0, v1). trim kapı ve pencere kasasının payı."""
    found = []
    for name, (way, at, middle) in DOORS.items():
        if way == axis and at == line and start <= middle <= end:
            found.append(("kapi", name, middle - DOOR[0] / 2 - trim, middle + DOOR[0] / 2 + trim, 0.0, DOOR[1] + trim))
    for name, (way, at, middle) in PASSAGES.items():
        if way == axis and at == line and start <= middle <= end:
            found.append(("gecit", name, middle - CAT_HOLE[0] / 2 - trim, middle + CAT_HOLE[0] / 2 + trim, 0.0, CAT_HOLE[1] + trim))
    for name, (way, at, middle, wide, low, tall) in WINDOWS.items():
        if way == axis and at == line and start <= middle <= end:
            found.append(("pencere", name, middle - wide / 2 - trim, middle + wide / 2 + trim, low - trim, low + tall + trim))
    return sorted(found, key=lambda hole: hole[2])


def is_outer(axis, line):
    return (axis, line) in {("x", -3.0), ("x", 9.0), ("z", -6.5), ("z", 2.5)}
