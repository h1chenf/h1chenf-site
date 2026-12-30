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
const BURST: float = -0.04           ## 敌人挨刀，轮廓往外炸开四厘米（见 shade/body.gdshader）。负的：鹤那份网格的法线全是朝里的，量过
const BACK: Array[float] = [0.7, 0.42, 0.2]      ## 挨完以后一格一格收回来，还剩几成

var main: Node3D
var sheen: float = 0.42              ## 人身上反光多强，0 = 纯影子
var _done: Array = []                # [材质（只是指着，不攥着，敌人没了它也跟着没）, 原来的 shader]
var _gold: Color
var _known: Dictionary[int, Array] = {}          # 敌人的编号 → 它身上的网格
var _torn: Dictionary[int, int] = {}             # 正炸着毛边的材质（编号）→ 收到第几格了，0 = 还在挨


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
				_tear(m, signf(f.global_position.x - main.hero.position.x))
	for id: int in _known.keys():
		if not alive.has(id):
			_known.erase(id)
	if _done.size() > 64:                    # 敌人倒下重来换过好多回：已经没了的材质不用再记着
		_done = _done.filter(func(q: Array) -> bool: return q[0].get_ref() != null)


## 挨刀的那几格灰模是把 tint 调亮，这里认的就是它：亮着就炸开，暗下去以后几格收回来。几块网格共用一份材质，一格只算一回。
func _tear(m: ShaderMaterial, away: float) -> void:
	var id: int = m.get_instance_id()
	var tint: Variant = m.get_shader_parameter("tint") if m.shader == BODY else null
	if tint is Vector3 and tint.x > 0.15:
		_torn[id] = 0
	elif not _torn.has(id):
		return
	var tick: int = Engine.get_physics_frames()
	if m.get_meta("torn", -1) == tick:
		return
	m.set_meta("torn", tick)
	var k: int = _torn[id]
	m.set_shader_parameter("burst", BURST if k == 0 else (BURST * BACK[k - 1] if k <= BACK.size() else 0.0))
	m.set_shader_parameter("roll", float(tick % 97))
	m.set_shader_parameter("away", away)
	_torn[id] = k + 1
	if k > BACK.size():
		_torn.erase(id)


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
