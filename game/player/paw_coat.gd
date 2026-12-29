class_name PawCoat
extends RefCounted
## Birinci şahısta görünen tek patinin üstü: tüyü, kazağının kolu, çorabı ya da eldiveni. Paws iki patisini bununla giydirir.

const SLEEVE := "res://assets/cat/kostum_kol.glb"
const SOCK := "res://assets/cat/kostum_%s_pati.glb"

var _arm: Node3D
var _paint: ShaderMaterial
var _pads: MeshInstance3D
var _sleeve: Node3D
## Kolun ağzı: pati ortasından geriye metre
var _cuff := 1.0
var _sock: MeshInstance3D
var _worn := CatLook.NONE


## arm: pati.glb, fur: üstündeki tüy. side: 1 sağ, -1 sol; benekli tüyde iki patinin lekeleri ayrı yerdedir.
func _init(arm: Node3D, fur: MultiMeshInstance3D, side: int) -> void:
	_arm = arm
	_pads = arm.find_child("yastik")
	_paint = fur.material_override
	_paint.set_shader_parameter("paw_side", float(side))
	_sleeve = (load(SLEEVE) as PackedScene).instantiate()
	_sleeve.hide()
	arm.add_child(_sleeve)
	for part: MeshInstance3D in _sleeve.find_children("*", "MeshInstance3D", true, false):
		_cuff = minf(_cuff, (part.transform * part.get_aabb()).position.z)


## Pati kedinin tüyünün rengini alır; kazağın kolu bileğe kadar iner, çorabın altındaki tüy görünmez.
func wear(look: CatLook) -> void:
	var colors := look.paw_colors()
	for name: String in colors:
		_paint.set_shader_parameter(name, colors[name])
	var cloth: Variant = look.sleeve_color()
	_sleeve.visible = cloth != null
	_paint.set_shader_parameter("cuff", _cuff if _sleeve.visible else 1.0)
	if cloth != null:
		Tint.apply(_sleeve, cloth)
	if _worn != look.picked(&"paws"):
		_put_on(look.picked(&"paws"))


func _put_on(id: StringName) -> void:
	_worn = id
	if _sock:
		_sock.free()
		_sock = null
	var extras := {}
	if id != CatLook.NONE:
		var option := CatLook.entry(&"paws", id)
		var model := (load(SOCK % option.model) as PackedScene).instantiate()
		_sock = model.find_children("*", "MeshInstance3D", true, false)[0]
		_sock.owner = null
		_sock.get_parent().remove_child(_sock)
		model.free()
		_sock.layers = _pads.layers
		CatBody.dye(_sock, option.get("paint", {}))
		_arm.add_child(_sock)
		extras = _sock.get_meta("extras", {})
	var cover: Array = extras.get("cover", [0.0, 0.0])
	_paint.set_shader_parameter("cover_from", cover[0])
	_paint.set_shader_parameter("cover_to", cover[1])
	_pads.visible = not extras.get("sole", false)
