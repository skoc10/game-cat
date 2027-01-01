extends Mission
## Kadife İmza: üç koltuğun üçüne de tırnak izi bırak.

const SEATS := ["Kanepe", "Koltuk1", "Koltuk2"]
const SCRATCHES := 3

var _marks := {}
var _at := Vector3.ZERO


func begin() -> void:
	goal = SEATS.size()
	listen(func(deed: Mischief.Deed) -> void:
		if deed.kind != &"scratched" or not SEATS.has(String(deed.what.name)):
			return
		_at = deed.at
		_marks[deed.what] = _marks.get(deed.what, 0) + 1
		if _marks[deed.what] == SCRATCHES:
			add())


func focus() -> Vector3:
	return _at


func where() -> Array[Vector3]:
	var found: Array[Vector3] = []
	for name: String in SEATS:
		var seat := house.fixture(&"salon", name) as Fixture
		if _marks.get(seat, 0) < SCRATCHES:
			found.append(seat.center())
	return found
