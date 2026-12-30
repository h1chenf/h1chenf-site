extends Node3D
## 残石古亭试验房看得见的那一半：地、亭子、前景、远景、灯、天和雾。只管样子，不管能不能站（那在 film_room.gd）。
## 单位米。打斗的面是 z = 0，镜头在 +z 那头，地面顶是 y = 0，亭子正中是 x = 0。
## 素材在 assets/ 里，不进仓库；缺了就用纯色顶着，照样搭得起来。
##
## 现在这份是技术美术搭来试效果的底子，构图和光等主美的定稿来了换掉。

const Kit: GDScript = preload("res://rooms/film/kit.gd")
const EAVE: float = 3.7              ## 檐口离地多高。鹤倒挂要用，和 rooms/crane/ruin.gd 一样

var env: Environment
var sun: DirectionalLight3D          ## 逆光
var lamps: Array[OmniLight3D] = []   ## 火：只有它们带颜色
var kit: Kit


func build() -> void:
	kit = Kit.new()
	_sky()
	_mist()
	_lights()
	_ground()
	_pavilion()
	_rocks()
	_far()


func _sky() -> void:
	env = Environment.new()
	# 天是一圈没有颜色的灰，贴着地平线亮。湿地上屏幕反射够不着的地方，映的就是它
	var sky: Sky = Sky.new()
	var sm: ShaderMaterial = ShaderMaterial.new()
	sm.shader = preload("res://rooms/film/shade/sky.gdshader")
	sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.60, 0.62, 0.65)
	env.ambient_light_energy = 0.03
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0
	# 雾是真的一团一团算的，灯和逆光照得进去。雾只放在人身后和脚边（见 _mist），镜头到人之间那三十米是干净的，不然人的黑会被冲灰
	env.volumetric_fog_enabled = RenderingServer.get_current_rendering_method() == "forward_plus"      # 别的渲染方式没有，开了只会报一句
	env.volumetric_fog_density = 0.0008
	env.volumetric_fog_albedo = Color(0.86, 0.88, 0.90)
	env.volumetric_fog_anisotropy = 0.6
	env.volumetric_fog_length = 100.0
	env.volumetric_fog_detail_spread = 1.0
	env.volumetric_fog_ambient_inject = 0.25
	env.volumetric_fog_sky_affect = 1.0
	# 镜头前一百米以外用普通的远近雾接上，远山和塔靠它一层层淡下去
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_DEPTH
	env.fog_depth_begin = 44.0
	env.fog_depth_end = 300.0
	env.fog_depth_curve = 0.55
	env.fog_light_color = Color(0.19, 0.20, 0.21)
	env.fog_density = 1.0
	env.fog_sky_affect = 1.0
	var we: WorldEnvironment = WorldEnvironment.new()
	we.name = "天"
	we.environment = env
	add_child(we)


## 雾放在哪儿：人身后一大片（逆光把它照亮，人的黑影就衬在上面），脚边薄薄一层。
func _mist() -> void:
	# [名字, 正中, 长宽高, 多浓, 往上淡得多快, 边上收多软]。后雾从正中那个高度往上越来越淡，淡到顶上几乎没有，画面上头自然暗下去
	for q: Array in [["后雾", Vector3(0.0, 1.5, -34.0), Vector3(170.0, 60.0, 62.0), 0.030, 0.22, 0.10], ["地气", Vector3(0.0, 0.45, -1.0), Vector3(90.0, 1.3, 20.0), 0.022, 0.0, 0.4]]:
		var v: FogVolume = FogVolume.new()
		v.name = q[0]
		v.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
		v.position = q[1]
		v.size = q[2]
		var fm: FogMaterial = FogMaterial.new()
		fm.density = q[3]
		fm.height_falloff = q[4]
		fm.edge_fade = q[5]
		fm.albedo = Color(0.9, 0.92, 0.94)
		v.material = fm
		add_child(v)


func _lights() -> void:
	sun = DirectionalLight3D.new()
	sun.name = "逆光"
	sun.light_color = Color(0.93, 0.96, 1.0)
	sun.light_energy = 0.75
	sun.light_volumetric_fog_energy = 1.4
	sun.shadow_enabled = true
	sun.shadow_blur = 1.6
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 90.0
	sun.directional_shadow_blend_splits = true
	# 从右后上方照过来，朝着镜头：人和柱子朝镜头的一面是暗的，边上一线亮
	sun.look_at_from_position(Vector3(9.0, 13.0, -17.0), Vector3(-2.0, 0.0, 2.0))
	add_child(sun)
	var lamp: OmniLight3D = OmniLight3D.new()
	lamp.name = "灯"
	lamp.light_color = Color(1.0, 0.62, 0.26)
	lamp.light_energy = 5.5
	lamp.light_volumetric_fog_energy = 1.0
	lamp.omni_range = 11.0
	lamp.omni_attenuation = 1.35
	lamp.shadow_enabled = true
	lamp.shadow_blur = 1.4
	lamp.light_size = 0.06
	lamp.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	lamp.position = Vector3(-2.3, 2.35, -1.5)
	add_child(lamp)
	lamps.append(lamp)
	add_child(kit.lantern(lamp.position))


func _ground() -> void:
	var g: MeshInstance3D = MeshInstance3D.new()
	g.name = "地"
	var p: PlaneMesh = PlaneMesh.new()
	p.size = Vector2(120.0, 38.0)
	p.subdivide_width = 1
	g.mesh = p
	g.position = Vector3(0.0, 0.0, 1.0)
	g.material_override = kit.ground("monastery_stone_floor", Vector3(2.2, 1.0, 5.2))
	add_child(g)


func _pavilion() -> void:
	var stone: ShaderMaterial = kit.stone("lichen_rock")
	for x: float in [-4.1, -0.4, 3.3]:
		add_child(kit.column(Vector3(x, 0.0, -2.7), 0.23, EAVE + 0.1, stone, int(x * 10.0)))
	for x: float in [-4.6, 3.9]:
		add_child(kit.column(Vector3(x, 0.0, -6.1), 0.23, EAVE + 0.1, stone, int(x * 7.0) + 3))
	# 檐：压在人头顶上的一条，右头塌了一截
	add_child(kit.block(Vector3(-0.3, EAVE + 0.19, -2.2), Vector3(9.6, 0.38, 5.4), stone, 5, 0.05))
	add_child(kit.block(Vector3(-0.6, EAVE + 0.62, -2.6), Vector3(8.2, 0.5, 4.2), stone, 6, 0.07))
	add_child(kit.block(Vector3(-0.9, EAVE + 1.15, -2.9), Vector3(5.6, 0.6, 3.0), stone, 7, 0.08))
	# 右头半截断墙
	add_child(kit.block(Vector3(9.0, 1.0, -3.6), Vector3(8.0, 2.0, 0.9), stone, 8, 0.10))
	add_child(kit.block(Vector3(6.1, 0.45, -3.3), Vector3(1.6, 0.9, 1.1), stone, 9, 0.12))


func _rocks() -> void:
	var rock: ShaderMaterial = kit.stone("mossy_rock", 2.4)
	for q: Array in [[-10.6, 3.1, 1.5], [-12.4, 2.4, 2.3], [11.2, 3.4, 1.7], [13.0, 2.6, 2.6], [-6.6, -3.4, 0.7], [5.4, -2.2, 0.45], [-15.5, -4.0, 2.8]]:
		add_child(kit.rock(Vector3(q[0], 0.0, q[1]), q[2], rock, int(q[0] * 13.0)))


func _far() -> void:
	# 远山和塔只是几片黑影，深浅全靠雾
	var dark: StandardMaterial3D = StandardMaterial3D.new()
	dark.albedo_color = Color(0.012, 0.012, 0.013)
	dark.roughness = 1.0
	dark.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	for q: Array in [[-24.0, 7.0, 3], [-46.0, 15.0, 11], [-80.0, 26.0, 29]]:
		add_child(kit.ridge(q[0], q[1], q[2], dark))
	var tower: MeshInstance3D = MeshInstance3D.new()
	tower.name = "塔影"
	var c: CylinderMesh = CylinderMesh.new()
	c.top_radius = 1.2
	c.bottom_radius = 5.5
	c.height = 150.0
	c.radial_segments = 10
	c.rings = 1
	tower.mesh = c
	tower.position = Vector3(7.5, 60.0, -230.0)
	tower.material_override = dark
	tower.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(tower)
	add_child(kit.backdrop())
