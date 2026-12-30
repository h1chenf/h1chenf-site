extends RefCounted
## 换皮：主角、敌人、墨点、引线的着色器是照 Compatibility 写的（写多少屏幕上就是多少），到 Forward+ 里黑会发灰。
## 这里只换材质上的 shader，uniform 名字照旧，所以挨刀发白、化墨都照常。敌人倒下重来会换新的，所以每一格扫一遍。
## 出这间房时 restore() 全换回去。hero/、foes/、look/、fx/ 里的文件一个不动。

const FLAT: Shader = preload("res://look/silhouette.gdshader")
const MELT: Shader = preload("res://look/melting.gdshader")
const BODY: Shader = preload("res://rooms/film/shade/body.gdshader")
const BODY_MELT: Shader = preload("res://rooms/film/shade/melt.gdshader")
const INK: Shader = preload("res://rooms/film/shade/ink.gdshader")
const STAR_GAIN: float = 3.2         ## 金芒亮过 1 才起光晕

var main: Node3D
var sheen: float = 0.42              ## 人身上反光多强，0 = 纯影子
var _done: Array = []                # [材质（只是指着，不攥着，敌人没了它也跟着没）, 原来的 shader]
var _gold: Color
var _known: Dictionary[int, Array] = {}          # 敌人的编号 → 它身上的网格


func _init(m: Node3D) -> void:
	main = m
	_gold = main.ink._gold.albedo_color
	main.ink._gold.albedo_color = Color(_gold.r * STAR_GAIN, _gold.g * STAR_GAIN, _gold.b * STAR_GAIN, _gold.a)
	sweep()


## 扫一遍，把还是旧 shader 的换掉。每一格叫一次，很便宜：只看几个网格的材质。
func sweep() -> void:
	_change(main.hero.figure.ink, BODY)
	_change(main.thread.material_override, INK)
	for c: Node in main.ink.get_children():
		if c is MultiMeshInstance3D:
			_change(c.material_override, INK)
	var alive: Dictionary[int, bool] = {}
	for f: Node in main.foes():
		var id: int = f.get_instance_id()
		alive[id] = true
		if not _known.has(id):
			_known[id] = f.find_children("*", "MeshInstance3D", true, false)
		for x: Variant in _known[id]:
			if not is_instance_valid(x):
				continue
			var m: ShaderMaterial = x.material_override as ShaderMaterial
			if m != null:
				_change(m, BODY_MELT if m.shader == MELT else BODY)
	for id: int in _known.keys():
		if not alive.has(id):
			_known.erase(id)
	if _done.size() > 64:                    # 敌人倒下重来换过好多回：已经没了的材质不用再记着
		_done = _done.filter(func(q: Array) -> bool: return q[0].get_ref() != null)


func _change(m: Material, to: Shader) -> void:
	var sm: ShaderMaterial = m as ShaderMaterial
	if sm == null or (sm.shader != FLAT and sm.shader != MELT):
		return
	_done.append([weakref(sm), sm.shader])
	sm.shader = to
	if to != INK:
		sm.set_shader_parameter("sheen", sheen)


func set_sheen(v: float) -> void:
	sheen = v
	for q: Array in _done:
		var m: ShaderMaterial = q[0].get_ref() as ShaderMaterial
		if m != null and m.shader in [BODY, BODY_MELT]:
			m.set_shader_parameter("sheen", v)


func restore() -> void:
	for q: Array in _done:
		var m: ShaderMaterial = q[0].get_ref() as ShaderMaterial
		if m != null:
			m.shader = q[1]
	_done.clear()
	_known.clear()
	if is_instance_valid(main) and is_instance_valid(main.ink):
		main.ink._gold.albedo_color = _gold
