extends Node3D
## 雨：斜着落的雨丝，落到哪儿（地、檐、石头）就在哪儿溅起几粒水点；檐底下不漏。雨丝跟着镜头左右走，不用铺满整间房。
## 雨自己不亮，全靠灯和逆光照出来（见 shade/rain.gdshader）。

const SHADER: Shader = preload("res://rooms/film/shade/rain.gdshader")
const TALL: float = 14.0             ## 从多高落下来
const WIND: Vector3 = Vector3(-2.6, -11.5, 0.5)      ## 落多快、往哪边斜，米每秒

var drops: GPUParticles3D
var splash: GPUParticles3D
var roof: GPUParticlesCollisionHeightField3D
var amount: int = 5200
var cam: Camera3D


func _init(many: int = 5200) -> void:
	amount = many
	name = "雨"
	splash = _system(many, 0.26, Vector3(0.010, 0.035, 1.0))
	splash.name = "水点"
	var sp: ParticleProcessMaterial = splash.process_material
	sp.direction = Vector3.UP
	sp.spread = 62.0
	sp.initial_velocity_min = 0.7
	sp.initial_velocity_max = 2.4
	sp.gravity = Vector3(0.0, -9.8, 0.0)
	sp.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_POINT
	splash.emitting = false                  # 只在雨丝落地的时候出
	splash.amount = many * 2
	add_child(splash)
	drops = _system(many, TALL / -WIND.y * 1.25, Vector3(0.0055, 0.42, 1.0))
	drops.name = "雨丝"
	var dp: ParticleProcessMaterial = drops.process_material
	dp.direction = WIND.normalized()
	dp.spread = 1.6
	dp.initial_velocity_min = WIND.length() * 0.9
	dp.initial_velocity_max = WIND.length() * 1.12
	dp.gravity = Vector3.ZERO
	dp.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	dp.emission_box_extents = Vector3(23.0, 0.4, 17.0)
	dp.collision_mode = ParticleProcessMaterial.COLLISION_HIDE_ON_CONTACT
	dp.sub_emitter_mode = ParticleProcessMaterial.SUB_EMITTER_AT_COLLISION
	dp.sub_emitter_amount_at_collision = 2
	drops.position = Vector3(-WIND.x / -WIND.y * TALL * 0.5, TALL, 1.0)
	drops.preprocess = 2.0
	add_child(drops)
	drops.sub_emitter = drops.get_path_to(splash)
	# 从正上方量一遍场景有多高，雨丝碰到就停：檐底下、石头底下不下雨。只量一回，不跟着镜头走：它一挪引擎就把整个布景重画一遍
	roof = GPUParticlesCollisionHeightField3D.new()
	roof.size = Vector3(64.0, TALL + 2.0, 40.0)          # 左右多长看房间，见 cover()
	roof.position = Vector3(0.0, TALL * 0.5, 1.0)
	roof.resolution = GPUParticlesCollisionHeightField3D.RESOLUTION_1024
	roof.update_mode = GPUParticlesCollisionHeightField3D.UPDATE_MODE_WHEN_MOVED
	roof.heightfield_mask = 2            # 只量布景（第 2 层），人和敌人不算
	add_child(roof)


func _system(many: int, life: float, size: Vector3) -> GPUParticles3D:
	var g: GPUParticles3D = GPUParticles3D.new()
	g.amount = many
	g.lifetime = life
	g.local_coords = false
	g.fixed_fps = 0
	g.interpolate = false
	g.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Y_TO_VELOCITY
	g.visibility_aabb = AABB(Vector3(-60, -TALL - 4.0, -40), Vector3(120, TALL + 8.0, 80))
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.layers = 4                         # 第 3 层：不进那张高度图
	var pm: ParticleProcessMaterial = ParticleProcessMaterial.new()
	pm.scale_min = 0.75
	pm.scale_max = 1.25
	g.process_material = pm
	var q: QuadMesh = QuadMesh.new()
	q.size = Vector2(size.x, size.y)
	var m: ShaderMaterial = ShaderMaterial.new()
	m.shader = SHADER
	q.material = m
	g.draw_pass_1 = q
	return g


## 这间从哪儿到哪儿。量高低的那张图两头各多盖十六米：后头的房子镜头看得比打斗的面宽，盖不到的地方雨会穿过屋顶。
func cover(from: float, to: float) -> void:
	roof.size.x = to - from + 32.0
	roof.position.x = (from + to) * 0.5


## 雨丝跟着镜头左右走。
func follow(x: float) -> void:
	drops.position.x = x - WIND.x / -WIND.y * TALL * 0.5


func set_on(yes: bool) -> void:
	visible = yes
	drops.emitting = yes


## 画面放大了几倍画：雨丝的粗细照屏幕上的像素算。
func set_fine(v: float) -> void:
	for g: GPUParticles3D in [drops, splash]:
		((g.draw_pass_1 as QuadMesh).material as ShaderMaterial).set_shader_parameter("fine", v)
