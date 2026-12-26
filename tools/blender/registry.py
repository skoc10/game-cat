"""Eşya modüllerinin ortak kaydı ve küçük yardımcıları."""

import math

from mathutils import Matrix, Vector

ITEMS = {}


def item(pieces=0, seed=1, whole=(), **props):
    """Bir eşyayı kaydeder. pieces kırılınca kaç hücreye bölüneceğidir; 0 kırılmaz demektir.

    whole, eşyayla birlikte duran ama kırılmayan kısımları çizen işlevlerdir (saksıdaki bitki, abajurun şapkası);
    eşya kırılınca her biri tek parça olarak düşer.
    """
    def register(build):
        ITEMS[build.__name__] = (build, pieces, seed, whole, props)
        return build
    return register


def turn(axis, degrees, at=(0, 0, 0)):
    return Matrix.Translation(at) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-Vector(at))


def move(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def glazed(outside, inside, bands=()):
    """Dışı başka, içi başka renk sır; bands yüksekliğe göre (alt, üst, renk) kuşaklarıdır."""
    def paint(center, normal):
        if normal.x * center.x + normal.y * center.y < 0:
            return inside
        return next((name for low, high, name in bands if low < center.z < high), outside)
    return paint


def arc(radius, start, end, steps, center=(0, 0, 0), plane="xz"):
    """Çember yayının noktaları (derece)."""
    points = []
    for k in range(steps + 1):
        a = math.radians(start + (end - start) * k / steps)
        u, v = radius * math.cos(a), radius * math.sin(a)
        offset = {"xz": (u, 0, v), "yz": (0, u, v), "xy": (u, v, 0)}[plane]
        points.append(tuple(c + o for c, o in zip(center, offset)))
    return points


def ring(radius, z, count=32, center=(0, 0), wobble=0.0, waves=0):
    """Yatay halka noktaları."""
    points = []
    for k in range(count):
        a = 2 * math.pi * k / count
        r = radius + wobble * math.sin(waves * a)
        points.append((center[0] + r * math.cos(a), center[1] + r * math.sin(a), z))
    return points
