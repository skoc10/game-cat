@tool
extends EditorPlugin
## LightmapGI ışık hesabını komut satırından başlatır.
##
## Godot bu işlevi betiklere açmıyor, yalnızca editördeki "Bake Lightmaps" düğmesi çalıştırabiliyor.
## Bu eklenti sahneyi açıp o düğmeye basar. Komut verilmezse hiçbir şey yapmaz.
## Kullanım: godot --editor --path . -- --isik-pisir res://game/world/oda.tscn

const FLAG := "--isik-pisir"


func _enter_tree() -> void:
	var args := OS.get_cmdline_user_args()
	var at := args.find(FLAG)
	if at != -1 and at + 1 < args.size():
		_run.call_deferred(args[at + 1])


func _run(scene_path: String) -> void:
	var problem := await _bake(scene_path)
	print("ışık hesabı: ", problem if problem else "tamam")
	get_tree().quit(1 if problem else 0)


## Boş metin döndürürse iş tamamdır.
func _bake(scene_path: String) -> String:
	while EditorInterface.get_resource_filesystem().is_scanning():
		await get_tree().process_frame
	await _wait(20)
	EditorInterface.open_scene_from_path(scene_path)
	await _wait(20)

	var scene := EditorInterface.get_edited_scene_root()
	if scene == null or scene.scene_file_path != scene_path:
		return "sahne açılamadı: " + scene_path
	var found := scene.find_children("*", "LightmapGI", true, false)
	if found.is_empty():
		return "sahnede LightmapGI yok"
	var lightmap: LightmapGI = found[0]

	# Kayıt yeri belli olmazsa editör dosya penceresi açar ve burada takılırız.
	var data_path := scene_path.get_basename() + ".lmbake"
	var data := LightmapGIData.new()
	var saved := ResourceSaver.save(data, data_path)
	if saved != OK:
		return "%s yazılamadı: %s" % [data_path, error_string(saved)]
	data.take_over_path(data_path)
	lightmap.light_data = data

	EditorInterface.edit_node(lightmap)
	await _wait(10)
	var button := _find_bake_button(EditorInterface.get_base_control())
	if button == null:
		return "editördeki ışık hesaplama düğmesi bulunamadı"

	var started := Time.get_ticks_msec()
	button.pressed.emit()
	await _wait(10)
	var parts := lightmap.light_data.get_user_count() if lightmap.light_data else 0
	if parts == 0:
		return "hesap sonuç üretmedi"
	print("süre: %.1f sn, aydınlatılan parça: %d" % [(Time.get_ticks_msec() - started) / 1000.0, parts])
	saved = EditorInterface.save_scene()
	return "" if saved == OK else "sahne kaydedilemedi: " + error_string(saved)


## Düğmeyi yazısından değil bağlı olduğu eklentiden tanır; editörün dili değişince bozulmaz.
func _find_bake_button(node: Node) -> Button:
	var button := node as Button
	if button:
		for connection in button.pressed.get_connections():
			var owner_object: Object = (connection.callable as Callable).get_object()
			if owner_object and owner_object.get_class() == "LightmapGIEditorPlugin":
				return button
	for child in node.get_children(true):
		var result := _find_bake_button(child)
		if result:
			return result
	return null


func _wait(frames: int) -> void:
	for i in frames:
		await get_tree().process_frame
