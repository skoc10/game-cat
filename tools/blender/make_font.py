"""Oyunun yuvarlak yazı tipini üretir: assets/fonts/pamuk.ttf

Kullanım: blender --background --factory-startup --python tools/blender/make_font.py -- assets/fonts

Tarayıcı bilgisayardaki yazı tiplerini göremez, Mac'tekini de dağıtamayız; o yüzden oyunun kendi yazı tipi var.

Her harf, ucu yuvarlak kalın bir kalemin geçtiği yoldur. Yollar birleştirilir, köşeleri hafifçe doldurulur, dış
çizgileri çıkarılır. Harflerin arasındaki boşluğu ve özel çiftleri (To, Ya, LT) betik kendisi ayarlar.

Yol dili (kalemin ortası, 1000 birimlik harf boyu): M x y başla · L x y düz git · C x1 y1 x2 y2 x y kıvrıl ·
O x y rx ry halka · A x y rx ry a b yay (derece) · D x y r nokta · W oran sonraki yolların kalınlığı · P … dolu çokgen
"""

import math
import struct
import sys
from pathlib import Path

import numpy as np

NAME = "Pamuk"
EM = 1000
#: Dosyadaki sayılar bu kat büyük yazılır; yuvarlama gözükmez.
FINE = 2
PEN = 118
#: İki yolun birleştiği köşenin yumuşaklığı.
MELT = 30
STEP = 5

BASE, MID, CAP, TALL, DEEP = 60, 452, 652, 690, -168
#: Satırın en üstü ve en altı. Menüler bu boya göre dizildi.
ASCENT, DESCENT = 1110, -290

LOWER = {
	"a": "O 168 256 168 200 M 336 452 L 336 150 C 336 92 356 60 404 64",
	"b": "M 0 690 L 0 60 O 172 256 172 200",
	"c": "A 172 256 172 200 48 312",
	"d": "O 172 256 172 200 M 344 690 L 344 60",
	"e": "M 6 252 L 334 268 C 338 380 262 456 170 456 C 74 456 0 368 0 254 C 0 138 78 56 182 56 C 246 56 296 82 326 126",
	"f": "M 268 654 C 214 706 112 700 112 566 L 112 60 M 0 436 L 232 446",
	"g": "O 168 256 168 200 M 336 452 L 336 -8 C 336 -128 266 -176 172 -176 C 104 -176 50 -152 18 -110",
	"h": "M 0 690 L 0 60 M 0 288 C 16 392 92 456 176 456 C 266 456 318 396 318 296 L 318 60",
	"ı": "M 0 452 L 0 60",
	"j": "M 96 452 L 96 -40 C 96 -138 44 -178 -40 -166",
	"k": "M 0 690 L 0 60 M 276 446 L 4 226 M 104 304 L 292 60",
	"l": "M 0 690 L 0 152 C 0 92 28 60 84 64",
	"m": "M 0 452 L 0 60 M 0 300 C 12 396 74 456 146 456 C 220 456 258 400 258 312 L 258 60 M 258 300 C 270 396 334 456 406 456 "
			"C 480 456 520 400 520 312 L 520 60",
	"n": "M 0 452 L 0 60 M 0 288 C 16 392 92 456 176 456 C 266 456 318 396 318 296 L 318 60",
	"o": "O 178 256 178 200",
	"p": "M 0 452 L 0 -172 O 172 256 172 200",
	"q": "O 172 256 172 200 M 344 452 L 344 -172",
	"r": "M 0 452 L 0 60 M 0 280 C 18 392 100 462 206 442",
	"s": "M 262 380 C 232 440 184 458 138 458 C 66 458 20 420 20 366 C 20 236 272 292 272 160 C 272 96 214 54 136 54 C 78 54 28 78 0 128",
	"t": "M 112 604 L 112 168 C 112 88 158 42 244 74 M 0 440 L 236 450",
	"u": "M 0 452 L 0 214 C 0 114 56 54 142 54 C 230 54 302 120 316 226 M 316 452 L 316 150 C 316 92 336 60 384 64",
	"v": "M 0 452 L 158 64 L 316 452",
	"w": "M 0 452 L 122 64 L 246 398 L 370 64 L 492 452",
	"x": "M 6 452 L 290 60 M 286 452 L 0 60",
	"y": "M 0 452 L 164 84 M 318 452 L 130 -40 C 96 -130 44 -178 -34 -164",
	"z": "M 14 446 L 282 446 L 0 66 L 294 66",
}

UPPER = {
	"A": "M 0 60 L 226 656 L 452 60 M 84 258 L 368 258",
	"B": "M 0 652 L 0 60 M 0 652 L 176 652 C 334 652 338 380 176 376 L 0 376 M 176 376 C 400 372 396 60 186 60 L 0 60",
	"C": "A 270 356 270 300 46 314",
	"D": "M 0 652 L 0 60 M 0 652 L 144 652 C 334 652 446 530 446 356 C 446 182 334 60 144 60 L 0 60",
	"E": "M 338 652 L 0 652 L 0 60 L 350 60 M 0 364 L 296 364",
	"F": "M 338 652 L 0 652 L 0 60 M 0 350 L 288 350",
	"G": "M 452 568 C 408 624 346 656 270 656 C 116 656 0 526 0 356 C 0 186 116 56 270 56 C 400 56 490 136 498 300 L 308 300",
	"H": "M 0 652 L 0 60 M 416 652 L 416 60 M 0 362 L 416 362",
	"I": "M 0 652 L 0 60",
	"J": "M 264 652 L 264 238 C 264 116 212 54 128 54 C 58 54 10 96 0 172",
	"K": "M 0 652 L 0 60 M 376 652 L 6 300 M 136 424 L 392 60",
	"L": "M 0 652 L 0 60 L 326 60",
	"M": "M 0 60 L 34 652 L 268 216 L 502 652 L 536 60",
	"N": "M 0 60 L 0 652 L 404 60 L 404 652",
	"O": "O 288 356 288 300",
	"P": "M 0 60 L 0 652 L 178 652 C 390 652 390 308 178 308 L 0 308",
	"Q": "O 288 356 288 300 M 350 196 L 540 22",
	"R": "M 0 60 L 0 652 L 178 652 C 384 652 384 316 178 316 L 0 316 M 182 316 L 372 60",
	"S": "M 374 548 C 344 622 280 658 206 658 C 106 658 30 604 30 514 C 30 302 404 420 404 214 C 404 116 316 54 206 54 C 104 54 26 96 0 186",
	"T": "M 0 652 L 452 652 M 226 652 L 226 60",
	"U": "M 0 652 L 0 258 C 0 126 82 54 202 54 C 322 54 404 126 404 258 L 404 652",
	"V": "M 0 652 L 214 62 L 428 652",
	"W": "M 0 652 L 154 62 L 316 560 L 478 62 L 632 652",
	"X": "M 8 652 L 396 60 M 390 652 L 0 60",
	"Y": "M 0 652 L 212 336 L 424 652 M 212 336 L 212 60",
	"Z": "M 18 650 L 394 650 L 0 62 L 410 62",
}

DIGITS = {
	"0": "O 196 356 196 300",
	"1": "M 0 530 L 152 652 L 152 60",
	"2": "M 8 506 C 26 606 96 658 186 658 C 286 658 354 596 354 504 C 354 360 92 226 0 62 L 374 62",
	"3": "M 16 578 C 56 630 110 658 172 658 C 262 658 326 606 326 522 C 326 432 250 380 138 380 C 272 380 356 324 356 222 "
			"C 356 120 276 54 168 54 C 88 54 30 88 0 146",
	"4": "M 288 60 L 288 652 L 0 212 L 388 212",
	"5": "M 336 652 L 56 652 L 30 372 C 72 410 122 426 176 426 C 288 426 362 352 362 246 C 362 128 282 54 170 54 C 90 54 30 88 0 142",
	"6": "M 292 650 C 118 588 0 436 0 246 O 188 244 188 188",
	"7": "M 0 652 L 370 652 L 132 60",
	"8": "O 184 512 146 144 O 184 214 184 158",
	"9": "M 84 60 C 258 122 376 278 376 468 O 188 468 188 188",
}

SIGNS = {
	" ": "",
	".": "D 0 70 74",
	",": "M 14 74 L -26 -54",
	":": "D 0 70 74 D 0 380 74",
	";": "M 14 74 L -26 -54 D 0 380 74",
	"!": "M 0 652 L 0 260 D 0 70 74",
	"?": "M 0 518 C 14 604 78 658 166 658 C 262 658 326 602 326 514 C 326 392 168 398 168 252 D 168 70 74",
	"'": "M 0 666 L 0 540",
	'"': "M 0 666 L 0 540 M 168 666 L 168 540",
	"`": "M 0 690 L 96 592",
	"(": "M 124 716 C -42 540 -42 128 124 -48",
	")": "M 0 716 C 166 540 166 128 0 -48",
	"[": "M 136 710 L 0 710 L 0 -44 L 136 -44",
	"]": "M 0 710 L 136 710 L 136 -44 L 0 -44",
	"{": "M 164 712 C 60 712 84 610 84 524 C 84 420 66 352 0 334 C 66 316 84 248 84 144 C 84 58 60 -44 164 -44",
	"}": "M 0 712 C 104 712 80 610 80 524 C 80 420 98 352 164 334 C 98 316 80 248 80 144 C 80 58 104 -44 0 -44",
	"|": "M 0 728 L 0 -62",
	"/": "M 0 -8 L 262 716",
	"\\": "M 0 716 L 262 -8",
	"-": "M 0 262 L 194 262",
	"_": "M 0 -84 L 400 -84",
	"+": "M 0 306 L 336 306 M 168 474 L 168 138",
	"=": "M 0 396 L 336 396 M 0 206 L 336 206",
	"*": "M 128 676 L 128 424 M 18 612 L 238 488 M 238 612 L 18 488",
	"<": "M 296 486 L 0 306 L 296 126",
	">": "M 0 486 L 296 306 L 0 126",
	"^": "M 0 520 L 142 668 L 284 520",
	"~": "M 0 270 C 60 372 124 344 184 306 C 244 268 306 240 368 342",
	"%": "W 0.86 O 104 530 104 126 O 464 182 104 126 M 446 652 L 122 60",
	"#": "W 0.86 M 150 640 L 92 72 M 356 640 L 298 72 M 10 462 L 454 462 M -6 250 L 438 250",
	"$": "M 374 532 C 344 600 280 632 206 632 C 106 632 30 584 30 504 C 30 306 404 418 404 222 C 404 132 316 78 206 78 C 104 78 26 116 0 198 "
			"M 206 742 L 206 632 M 206 78 L 206 -30",
	"&": "M 476 60 L 122 444 C 34 552 100 658 208 658 C 320 658 374 548 290 456 C 220 386 0 356 0 206 C 0 116 72 54 180 54 C 318 54 430 156 446 318",
	"@": "W 0.8 O 308 300 118 126 M 430 420 L 430 236 C 430 156 566 156 566 320 C 566 520 448 640 292 640 C 124 640 0 506 0 304 C 0 96 134 -40 316 -40 "
			"C 392 -40 452 -20 500 14",
	"…": "D 0 70 72 D 226 70 72 D 452 70 72",
	"–": "M 0 262 L 316 262",
	"—": "M 0 262 L 560 262",
	"’": "M 26 668 L -12 548",
	"‘": "M -12 668 L 26 548",
	"“": "M -12 668 L 26 548 M 152 668 L 190 548",
	"”": "M 26 668 L -12 548 M 190 668 L 152 548",
	"·": "D 0 306 74",
	"•": "D 0 306 112",
	"°": "W 0.8 O 104 566 104 104",
	"×": "M 0 440 L 268 172 M 268 440 L 0 172",
	"÷": "M 0 306 L 336 306 D 168 500 66 D 168 112 66",
	"€": "A 276 356 262 300 48 312 M -26 430 L 300 430 M -26 288 L 280 288",
	"₺": "M 128 652 L 128 60 C 300 60 426 170 426 330 M -14 372 L 300 488 M -14 236 L 300 352",
	"←": "M 0 306 L 480 306 M 190 498 L 0 306 L 190 114",
	"→": "M 0 306 L 480 306 M 290 498 L 480 306 L 290 114",
	"↑": "M 192 60 L 192 590 M 0 400 L 192 592 L 384 400",
	"↓": "M 192 60 L 192 590 M 0 250 L 192 58 L 384 250",
	"↻": "A 252 330 252 252 62 372 M 262 640 L 384 546 L 262 442",
	"✓": "M 0 300 L 164 110 L 480 570",
	"★": "S 330 340 340 156",
	"♥": "W 1.2 M 300 72 C 150 190 20 320 20 460 C 20 640 250 660 300 480 C 350 660 580 640 580 460 C 580 320 450 190 300 72 "
			"P 300 90 60 360 60 520 180 590 300 470 420 590 540 520 540 360",
	"♪": "M 164 160 L 164 640 C 210 560 350 550 336 400 W 1.5 O 92 130 48 34",
}

#: Üste ve alta eklenenler, ortaları 0'da.
DOT = "D 0 {y} 76"
PAIR = "D -100 {y} 68 D 100 {y} 68"
BREVE = "W 0.86 M -112 {hi} C -92 {lo} 92 {lo} 112 {hi}"
HAT = "W 0.86 M -104 {lo} L 0 {hi} L 104 {lo}"
ACUTE = "W 0.9 M -38 {lo} L 56 {hi}"
GRAVE = "W 0.9 M 38 {lo} L -56 {hi}"
TAIL = "W 0.74 M 0 50 L -8 -46 C 92 -44 92 -168 -46 -160"


def moved(road: str, dx: float) -> str:
	"""Yolu yana kaydırır."""
	out, words, i = [], road.split(), 0
	while i < len(words):
		what = words[i]
		i += 1
		out.append(what)
		numbers = []
		while i < len(words) and not words[i].isalpha():
			numbers.append(float(words[i]))
			i += 1
		if what in "MLCP":
			numbers = [n + dx if k % 2 == 0 else n for k, n in enumerate(numbers)]
		elif what in "OADS":
			numbers[0] += dx
		out += [str(n) for n in numbers]
	return " ".join(out)


def with_marks() -> dict[str, str]:
	"""Bütün harfler; noktalı ve şapkalı olanlar parçalarından kurulur."""
	every = {**LOWER, **UPPER, **DIGITS, **SIGNS}
	low = {"y": 652, "lo": 588, "hi": 684}
	high = {"y": 850, "lo": 790, "hi": 886}
	every["i"] = every["ı"] + " " + moved(DOT.format(**low), 0)
	every["j"] += " " + moved(DOT.format(**low), 96)
	every["İ"] = every["I"] + " " + DOT.format(**high)
	centres = {"a": 180, "o": 178, "u": 164, "g": 172, "ı": 0, "e": 170, "n": 164, "A": 226, "O": 288, "U": 202, "G": 276, "I": 0, "E": 172, "N": 202}
	for mark, letters in {PAIR: {"ä": "a", "ö": "o", "ü": "u", "ë": "e", "ï": "ı", "Ä": "A", "Ö": "O", "Ü": "U"}, BREVE: {"ğ": "g", "Ğ": "G"},
			HAT: {"â": "a", "î": "ı", "û": "u", "ê": "e", "ô": "o", "Â": "A", "Î": "I", "Û": "U"},
			ACUTE: {"é": "e", "á": "a", "ó": "o", "í": "ı", "ú": "u", "É": "E"}, GRAVE: {"è": "e", "à": "a", "ò": "o", "ù": "u"}}.items():
		for made, plain in letters.items():
			every[made] = every[plain] + " " + moved(mark.format(**(high if plain.isupper() else low)), centres[plain])
	for made, plain, at in [("ç", "c", 180), ("ş", "s", 138), ("Ç", "C", 280), ("Ş", "S", 204)]:
		every[made] = every[plain] + " " + moved(TAIL, at)
	wave = "W 0.86 M -118 {lo} C -70 {top} -20 {hi} 0 {mid} C 30 {lo2} 74 {lo} 118 {hi}"
	for made, plain, place in [("ñ", "n", low), ("Ñ", "N", high)]:
		mid = (place["lo"] + place["hi"]) / 2
		every[made] = every[plain] + " " + moved(wave.format(lo=place["lo"], hi=place["hi"], top=place["hi"] + 40, mid=mid, lo2=place["lo"] - 20), centres[plain])
	every["ß"] = "M 0 60 L 0 520 C 0 640 70 694 158 694 C 246 694 306 640 306 560 C 306 470 220 452 220 390 C 220 310 356 312 356 176 C 356 92 282 48 196 70"
	return every


# --- Yoldan noktalara ---

def roads(text: str) -> tuple[list[tuple[np.ndarray, float]], list[np.ndarray]]:
	"""Her yol: noktalar ve kalemin yarıçapı. İkinci dönen: dolu çokgenler."""
	paths, solids, width, i = [], [], 1.0, 0
	words = text.split()
	here: list[tuple[float, float]] = []

	def close() -> None:
		nonlocal here
		if here:
			paths.append((np.array(here if len(here) > 1 else here * 2), PEN * width / 2))
		here = []

	def ring(x: float, y: float, rx: float, ry: float, a: float, b: float) -> list[tuple[float, float]]:
		count = max(6, int(abs(b - a) / 5))
		return [(x + rx * math.cos(math.radians(a + (b - a) * k / count)), y + ry * math.sin(math.radians(a + (b - a) * k / count))) for k in range(count + 1)]

	while i < len(words):
		what = words[i]
		i += 1
		n = []
		while i < len(words) and not words[i].isalpha():
			n.append(float(words[i]))
			i += 1
		if what == "M":
			close()
			here = [(n[0], n[1])]
		elif what == "L":
			here.append((n[0], n[1]))
		elif what == "C":
			(x0, y0), (x1, y1, x2, y2, x3, y3) = here[-1], n
			for k in range(1, 25):
				t = k / 24
				s = 1 - t
				here.append((s ** 3 * x0 + 3 * s * s * t * x1 + 3 * s * t * t * x2 + t ** 3 * x3, s ** 3 * y0 + 3 * s * s * t * y1 + 3 * s * t * t * y2 + t ** 3 * y3))
		elif what == "O":
			close()
			here = ring(*n, 0, 360)
			close()
		elif what == "A":
			close()
			here = ring(*n)
			close()
		elif what == "D":
			close()
			paths.append((np.array([(n[0], n[1])] * 2), n[2]))
		elif what == "W":
			close()
			width = n[0]
		elif what == "P":
			close()
			solids.append(np.array(n).reshape(-1, 2))
		elif what == "S":
			# Beş köşeli yıldız: orta, dış ve iç yarıçap.
			close()
			solids.append(np.array([(n[0] + (n[2] if k % 2 == 0 else n[3]) * 0.86 * math.sin(k * math.pi / 5), n[1] + (n[2] if k % 2 == 0 else n[3]) * 0.86 * math.cos(k * math.pi / 5)) for k in range(10)]))
	close()
	return paths, solids


def far(points: np.ndarray, road: np.ndarray) -> np.ndarray:
	"""Her noktanın yola uzaklığı."""
	a, b = road[:-1], road[1:]
	way = b - a
	long = np.maximum((way ** 2).sum(1), 1e-9)
	off = points[:, None, :] - a[None]
	t = np.clip((off * way[None]).sum(2) / long, 0.0, 1.0)
	return np.sqrt(((off - t[..., None] * way[None]) ** 2).sum(2)).min(1)


def field(text: str) -> tuple[np.ndarray, float, float]:
	"""Harfin çevresindeki ızgarada kenara uzaklık; harfin içi eksi."""
	paths, solids = roads(text)
	every = np.concatenate([road for road, _ in paths] + solids)
	x0, y0 = np.floor((every.min(0) - 130) / STEP) * STEP
	x1, y1 = every.max(0) + 130
	xs, ys = np.arange(x0, x1 + STEP, STEP), np.arange(y0, y1 + STEP, STEP)
	grid = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
	got = None
	for road, radius in paths:
		one = far(grid, road) - radius
		if got is None:
			got = one
		else:
			# İki yolun kavuştuğu köşe dolar, birbirine değmeyenler etkilenmez.
			near = np.clip(MELT - np.abs(got - one), 0.0, None) / MELT
			got = np.minimum(got, one) - near * near * MELT / 4 * (np.maximum(got, one) < MELT)
	for solid in solids:
		loop = np.concatenate([solid, solid[:1]])
		inside = np.zeros(len(grid), bool)
		for (ax, ay), (bx, by) in zip(loop[:-1], loop[1:]):
			cross = (ay > grid[:, 1]) != (by > grid[:, 1])
			inside ^= cross & (grid[:, 0] < (bx - ax) * (grid[:, 1] - ay) / (by - ay + 1e-12) + ax)
		one = far(grid, loop) * np.where(inside, -1, 1) - 34
		got = one if got is None else np.minimum(got, one)
	return got.reshape(len(ys), len(xs)), x0, y0


# --- Izgaradan dış çizgiye ---

#: Hücrenin hangi köşeleri harfin içindeyse çizgi hangi kenardan girip hangisinden çıkar (içi hep sağda kalır).
TURNS = {1: "LB", 2: "BR", 3: "LR", 4: "RT", 5: "LBRT", 6: "BT", 7: "LT", 8: "TL", 9: "TB", 10: "BRTL", 11: "TR", 12: "RL", 13: "RB", 14: "BL"}


def outline(text: str) -> list[list[tuple[int, int]]]:
	if not text:
		return []
	got, x0, y0 = field(text)
	inside = got < 0
	kinds = inside[:-1, :-1] + 2 * inside[:-1, 1:] + 4 * inside[1:, 1:] + 8 * inside[1:, :-1]
	follow = {}
	for j, i in zip(*np.nonzero((kinds > 0) & (kinds < 15))):
		sides = {"B": ("h", i, j), "T": ("h", i, j + 1), "L": ("v", i, j), "R": ("v", i + 1, j)}
		turn = TURNS[int(kinds[j, i])]
		for k in range(0, len(turn), 2):
			follow[sides[turn[k]]] = sides[turn[k + 1]]

	def place(side: tuple) -> tuple[float, float]:
		what, i, j = side
		a = got[j, i]
		b = got[j, i + 1] if what == "h" else got[j + 1, i]
		t = a / (a - b)
		return (x0 + (i + t) * STEP, y0 + j * STEP) if what == "h" else (x0 + i * STEP, y0 + (j + t) * STEP)

	loops = []
	while follow:
		start = next(iter(follow))
		loop, side = [], start
		while side in follow:
			loop.append(place(side))
			side = follow.pop(side)
		loops.append([(round(x * FINE), round(y * FINE)) for x, y in thinned(np.array(loop))])
	return [loop for loop in loops if len(loop) > 2]


def thinned(loop: np.ndarray, slack: float = 0.45) -> list[tuple[float, float]]:
	"""Düz giden yerdeki fazla noktaları atar (Douglas-Peucker)."""
	half = int(((loop - loop[0]) ** 2).sum(1).argmax())

	def walk(points: np.ndarray) -> list:
		if len(points) < 3:
			return [tuple(points[0])]
		a, way = points[0], points[-1] - points[0]
		away = np.abs(way[0] * (points[:, 1] - a[1]) - way[1] * (points[:, 0] - a[0])) / max(float(np.hypot(*way)), 1e-9)
		at = int(away.argmax())
		return [tuple(a)] if away[at] < slack else walk(points[:at + 1]) + walk(points[at:])

	return walk(loop[:half + 1]) + walk(np.concatenate([loop[half:], loop[:1]]))


# --- Aralıklar ---

#: Dik iki kenarın arası bunun iki katı. Yuvarlak ve eğik kenarlar yaklaşır.
SIDE = 67
SPACE = 300
#: Bir harfin kenarındaki girinti en çok bu kadar sayılır.
HOLLOW = 150


def profile(loops: list, low: float, high: float) -> tuple[np.ndarray, np.ndarray]:
	"""Her satırda mürekkebin sol ve sağ ucu; boş satır: sonsuz."""
	rows = np.arange(low, high, 10.0)
	left, right = np.full(len(rows), np.inf), np.full(len(rows), -np.inf)
	for loop in loops:
		for (ax, ay), (bx, by) in zip(loop, loop[1:] + loop[:1]):
			ax, ay, bx, by = ax / FINE, ay / FINE, bx / FINE, by / FINE
			if ay == by:
				continue
			hit = (rows >= min(ay, by)) & (rows <= max(ay, by))
			at = ax + (rows[hit] - ay) / (by - ay) * (bx - ax)
			left[hit] = np.minimum(left[hit], at)
			right[hit] = np.maximum(right[hit], at)
	return left, right


def spaced(shapes: dict[str, list]) -> tuple[dict[str, tuple[float, float]], dict[tuple[str, str], int]]:
	"""Her harfin solundaki kayma ve genişliği; bir de birbirine yaklaşan çiftler."""
	place, edge = {}, {}
	for letter, loops in shapes.items():
		if not loops:
			place[letter] = (0.0, SPACE)
			continue
		low = letter.islower()
		left, right = profile(loops, 0, 512 if low else 712)
		x0 = min(x for loop in loops for x, _ in loop) / FINE
		x1 = max(x for loop in loops for x, _ in loop) / FINE
		if not letter.isalnum():
			# Noktalamanın yalnızca mürekkepli satırları sayılır; yoksa virgül önceki harfe yapışırdı.
			left, right = profile(loops, -200, 912)
			left, right = left[np.isfinite(left)], right[np.isfinite(right)]
		body = np.isfinite(left)
		if low:
			# İ'nin noktası, ğ'nin yayı harfi genişletmez.
			x0, x1 = left[body].min(), right[body].max()
		start = SIDE - 0.62 * np.minimum(left - x0, HOLLOW).mean()
		end = SIDE - 0.62 * np.minimum(x1 - right, HOLLOW).mean()
		place[letter] = (max(start, 6) - x0, max(start, 6) + x1 - x0 + max(end, 6))
	# Rakamlar aynı genişlikte: sayaç değişirken yazı oynamaz.
	wide = max(place[one][1] for one in DIGITS)
	for one in DIGITS:
		start, width = place[one]
		place[one] = (start + (wide - width) / 2, wide)
	letters = [one for one in shapes if one.isalpha() or one in ".,'’!?-…"]
	full = {one: profile(shapes[one], -200, 912) for one in letters}
	for one in letters:
		start, width = place[one]
		edge[one] = (np.minimum(full[one][0] + start, 400), np.minimum(width - full[one][1] - start, 400))
	rows = np.arange(-200, 912, 10.0)
	pairs = {}
	for a in letters:
		for b in letters:
			zone = (rows >= 0) & (rows < (512 if a.islower() or b.islower() else 712))
			for one, side in ((a, 1), (b, 0)):
				if not one.isalpha():
					zone = edge[one][side] < 400
			gap = np.minimum(edge[a][1], HOLLOW + 60) + np.minimum(edge[b][0], HOLLOW + 60)
			loose = gap[zone].mean() - (2 * SIDE + 34)
			tight = (edge[a][1] + edge[b][0]).min() - 58
			move = -min(0.62 * loose, tight, 120)
			if move < -9:
				pairs[a, b] = round(move * FINE)
	return place, pairs


# --- Dosya ---

def written(shapes: dict[str, list], place: dict, pairs: dict) -> bytes:
	letters = [None] + sorted(shapes)
	number = {letter: i for i, letter in enumerate(letters)}
	empty_box = [[(100, 0), (100, 1300), (900, 1300), (900, 0)], [(200, 100), (800, 100), (800, 1200), (200, 1200)]]
	glyf, loca, hmtx, boxes, most = b"", [0], b"", [], [0, 0]
	for letter in letters:
		if letter is None:
			loops, start, width = empty_box, 0.0, 500.0
		else:
			loops, (start, width) = shapes[letter], place[letter]
		loops = [[(x + round(start * FINE), y) for x, y in loop] for loop in loops]
		left = 0
		if loops:
			xs, ys = [x for loop in loops for x, _ in loop], [y for loop in loops for _, y in loop]
			box = (min(xs), min(ys), max(xs), max(ys))
			boxes.append(box)
			left = box[0]
			data = struct.pack(">hhhhh", len(loops), *box)
			end = -1
			for loop in loops:
				end += len(loop)
				data += struct.pack(">H", end)
			data += struct.pack(">H", 0)
			points = [point for loop in loops for point in loop]
			data += bytes([1]) * len(points)
			for axis in (0, 1):
				before = 0
				for point in points:
					data += struct.pack(">h", point[axis] - before)
					before = point[axis]
			most = [max(most[0], len(points)), max(most[1], len(loops))]
			glyf += data + b"\0" * (-len(data) % 4)
		loca.append(len(glyf))
		hmtx += struct.pack(">Hh", round(width * FINE), left)
	em, count = EM * FINE, len(letters)
	low_x, low_y, high_x, high_y = min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)
	widest = max(round(width * FINE) for _, width in place.values())

	codes = sorted(ord(letter) for letter in shapes)
	runs: list[list[int]] = []
	for code in codes:
		if runs and code == runs[-1][1] + 1:
			runs[-1][1] = code
		else:
			runs.append([code, code])
	runs.append([0xFFFF, 0xFFFF])
	# Sıra numaraları harflerin kodlarıyla aynı sırada; her kesintisiz dizi tek bir kaymayla yazılır.
	shifts = [(number[chr(a)] - a) % 65536 if a != 0xFFFF else 1 for a, _ in runs]
	size = 2 ** int(math.log2(len(runs)))
	table = struct.pack(">HHHH", len(runs) * 2, size * 2, int(math.log2(size)), (len(runs) - size) * 2)
	table += b"".join(struct.pack(">H", b) for _, b in runs) + b"\0\0" + b"".join(struct.pack(">H", a) for a, _ in runs)
	table += b"".join(struct.pack(">H", s) for s in shifts) + b"\0\0" * len(runs)
	table = struct.pack(">HHH", 4, len(table) + 6, 0) + table
	cmap = struct.pack(">HHHHLHHL", 0, 2, 0, 3, 20, 3, 1, 20) + table

	rows = sorted((number[a], number[b], move) for (a, b), move in pairs.items())
	size = 2 ** int(math.log2(max(len(rows), 1)))
	kern = struct.pack(">HHHHHHHHH", 0, 1, 0, 14 + len(rows) * 6, 1, len(rows), size * 6, int(math.log2(size)), (len(rows) - size) * 6)
	kern += b"".join(struct.pack(">HHh", *row) for row in rows)

	words = {0: "CC0", 1: NAME, 2: "Bold", 3: f"{NAME} Bold 1.0", 4: f"{NAME} Bold", 5: "Version 1.0", 6: f"{NAME}-Bold"}
	text, index = b"", b""
	for key, word in words.items():
		data = word.encode("utf-16-be")
		index += struct.pack(">HHHHHH", 3, 1, 0x409, key, len(data), len(text))
		text += data
	name = struct.pack(">HHH", 0, len(words), 6 + len(index)) + index + text

	tables = {
		"OS/2": struct.pack(">HhHHHhhhhhhhhhhh10s4L4sHHHhhhHH2LhhHHH", 4, round(widest * 0.6), 700, 5, 0, 1300, 1200, 0, 280, 1300, 1200, 0, 960, 100, 500, 0,
				bytes(10), 0x0000000F, 0, 0, 0, b"KEDI", 0x20, codes[0], min(codes[-1], 0xFFFF), ASCENT * FINE, DESCENT * FINE, 0, ASCENT * FINE, -DESCENT * FINE, 1, 0,
				512 * FINE, 712 * FINE, 0, 32, 2),
		"cmap": cmap,
		"glyf": glyf,
		"head": struct.pack(">LLLLHHQQhhhhHHhhh", 0x10000, 0x10000, 0, 0x5F0F3CF5, 0b1011, em, 3850000000, 3850000000, low_x, low_y, high_x, high_y, 1, 8, 2, 1, 0),
		"hhea": struct.pack(">LhhhHhhhhhhhhhhhH", 0x10000, ASCENT * FINE, DESCENT * FINE, 0, widest, low_x, 0, high_x, 1, 0, 0, 0, 0, 0, 0, 0, count),
		"hmtx": hmtx,
		"kern": kern,
		"loca": b"".join(struct.pack(">L", at) for at in loca),
		"maxp": struct.pack(">LHHHHHHHHHHHHHH", 0x10000, count, *most, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0),
		"name": name,
		"post": struct.pack(">LLhhLLLLL", 0x30000, 0, -200, 100, 0, 0, 0, 0, 0),
	}

	def total(data: bytes) -> int:
		data += b"\0" * (-len(data) % 4)
		return sum(struct.unpack(f">{len(data) // 4}L", data)) & 0xFFFFFFFF

	size = 2 ** int(math.log2(len(tables)))
	head = struct.pack(">LHHHH", 0x10000, len(tables), size * 16, int(math.log2(size)), (len(tables) - size) * 16)
	at, body = 12 + 16 * len(tables), b""
	for tag, data in sorted(tables.items()):
		head += tag.encode() + struct.pack(">LLL", total(data), at + len(body), len(data))
		body += data + b"\0" * (-len(data) % 4)
	whole = head + body
	spot = whole.index(tables["head"]) + 8
	return whole[:spot] + struct.pack(">L", (0xB1B0AFBA - total(whole)) & 0xFFFFFFFF) + whole[spot + 4:]


def main() -> None:
	folder = Path(sys.argv[sys.argv.index("--") + 1])
	folder.mkdir(parents=True, exist_ok=True)
	shapes = {letter: outline(road) for letter, road in with_marks().items()}
	place, pairs = spaced(shapes)
	data = written(shapes, place, pairs)
	(folder / "pamuk.ttf").write_bytes(data)
	print(f"pamuk.ttf: {len(shapes)} harf, {len(pairs)} özel çift, {len(data) / 1024:.0f} KB")


main()
