class_name PhotoWall
extends Node3D
## Kilitli odanın duvarı: ipe mandallanmış, oyuncunun kendi yaramazlıklarının fotoğrafları.

const ROWS := 3
const COLUMNS := 12
const WIDTH := 3.52
const TOP := 1.50
const GAP := 0.42
const CARD := Vector2(0.236, 0.268)
const PICTURE := Vector2(0.208, 0.156)
const SAG := 0.055


## ids: biten görevler, bitiş sırasıyla. İpler yerel X boyunca uzanır, fotoğraflar +Z yönüne bakar.
func fill(ids: Array[StringName]) -> void:
	for child in get_children():
		child.queue_free()
	var paper := StandardMaterial3D.new()
	paper.albedo_color = Color(0.985, 0.975, 0.945)
	paper.roughness = 0.6
	var card := BoxMesh.new()
	card.size = Vector3(CARD.x, CARD.y, 0.0016)
	card.material = RoomLight.adapt(paper)
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color(0.82, 0.62, 0.40)
	var peg := BoxMesh.new()
	peg.size = Vector3(0.013, 0.040, 0.012)
	peg.material = RoomLight.adapt(wood)
	var picture := QuadMesh.new()
	picture.size = PICTURE
	for row in ROWS:
		_string(row)
	for i in mini(ids.size(), ROWS * COLUMNS):
		var row := i / COLUMNS
		var column := i % COLUMNS
		var share := (column + 0.5) / COLUMNS
		var hook := Vector3((share - 0.5) * WIDTH, _height(row, share), 0.010)
		var photo := Node3D.new()
		# Her fotoğraf biraz başka asılmıştır.
		var lean := sin(i * 2.4) * 0.055
		photo.transform = Transform3D(Basis(Vector3.BACK, lean) * Basis(Vector3.RIGHT, -0.03), hook)
		add_child(photo)
		photo.add_child(_mesh(card, Vector3(0.0, -CARD.y / 2.0 + 0.012, 0.0)))
		photo.add_child(_mesh(peg, Vector3(0.0, 0.004, 0.004)))
		var image := _mesh(picture, Vector3(0.0, -PICTURE.y / 2.0 - 0.004, 0.0013))
		image.material_override = RoomLight.adapt(_develop(ids[i]))
		photo.add_child(image)
		var words := Label3D.new()
		words.text = "M_" + String(ids[i]).to_upper()
		words.font = Ui.TITLE_FONT
		words.font_size = 40
		words.pixel_size = 0.00052
		words.outline_size = 0
		words.modulate = Color(0.28, 0.20, 0.17)
		words.shaded = true
		words.position = Vector3(0.0, -CARD.y + 0.052, 0.0016)
		photo.add_child(words)


func _height(row: int, share: float) -> float:
	return TOP - row * GAP - SAG * 4.0 * share * (1.0 - share)


func _mesh(mesh: Mesh, at: Vector3) -> MeshInstance3D:
	var made := MeshInstance3D.new()
	made.mesh = mesh
	made.position = at
	return made


## İp: aralarında hafif açı olan kısa, ince silindirler.
func _string(row: int) -> void:
	var twine := StandardMaterial3D.new()
	twine.albedo_color = Color(0.72, 0.56, 0.38)
	for i in 24:
		var a := Vector3((i / 24.0 - 0.5) * WIDTH, _height(row, i / 24.0), 0.006)
		var b := Vector3(((i + 1) / 24.0 - 0.5) * WIDTH, _height(row, (i + 1) / 24.0), 0.006)
		var piece := CylinderMesh.new()
		piece.top_radius = 0.0021
		piece.bottom_radius = 0.0021
		piece.height = a.distance_to(b) + 0.002
		piece.radial_segments = 6
		piece.rings = 1
		piece.material = RoomLight.adapt(twine)
		var made := _mesh(piece, (a + b) / 2.0)
		made.basis = Basis(Quaternion(Vector3.UP, (b - a).normalized()))
		add_child(made)


func _develop(id: StringName) -> StandardMaterial3D:
	var paint := StandardMaterial3D.new()
	paint.roughness = 0.35
	var path := PhotoBooth.path_of(id)
	var image := Image.load_from_file(path) if FileAccess.file_exists(path) else null
	if image:
		image.generate_mipmaps()
		paint.albedo_texture = ImageTexture.create_from_image(image)
		# Akşam ışığında da seçilsin.
		paint.emission_enabled = true
		paint.emission_texture = paint.albedo_texture
		paint.emission_energy_multiplier = 0.12
	else:
		paint.albedo_color = Color(0.80, 0.72, 0.62)
		paint.albedo_texture = load("res://assets/textures/pati_izi.png")
		paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	return paint
