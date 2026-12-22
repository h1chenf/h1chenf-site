extends Node2D
## 主角 v4 的像素精灵（12-16）：模型是制作人给的那个（去掉发髻），绑骨、动作、烘焙见仓库
## tools/art/blender/protagonist/v4 和 tools/art/blender/anim。这里只放烘好的三张图：
##   hero/hero_color.png  颜色（三档色板）    hero/hero_normal.png  法线    hero/hero_mask.png  遮罩（R 引线小臂 G 刀身 B 刀刃）
##   hero/hero_sprites.json  每个动作在哪一行、几帧、脚底在格子里的位置
## 60px = 1.75 米。精灵画的是朝右；朝左时整张镜像，灯的方向在 set_lamp 里跟着翻。
## 不平涂纯黑：离灯远是偏冷的深墨色；靠近灯时朝灯的面变实、朝灯那侧出 1px 暖轮廓光（shaders/hero_sprite）。

const SPRITE_SHADER: Shader = preload("res://shaders/hero_sprite.gdshader")
const REFL_SHADER: Shader = preload("res://shaders/hero_reflection.gdshader")
const FX_SHADER: Shader = preload("res://shaders/hero_fx.gdshader")

const HEIGHT_PX: int = 60           # 08 §8-1 已定
const ANIM_FPS: float = 12.0        # 08 §7.2：12–15 fps 跳帧（暂定）
const REFL_TOP: float = 24.0        # 12-22 人离地多少像素以后就没有倒影了

var anims: Dictionary = {}          # 动作名 → {row_y, frame_w, frame_h, origin, frames, loop, events...}
var sprite: Sprite2D
var reflection: Sprite2D
var fx: Sprite2D                    # 刀光（hero_fx.png，和本体同一套格子，画在本体上面）
var fx_mat: ShaderMaterial
var sil: ShaderMaterial             # 本体材质（影穿残影共用）
var anim: String = ""
var pose_i: int = 0
var facing: int = 1
var frozen_pose: int = -1           # >=0 时停在这一帧
var fps_scale: float = 1.0
var finished: bool = false          # 不循环的动作播完了（停在最后一帧）
var packs: Dictionary = {}          # 12-22 招名 → 动作包（act_pack.gd）：这些招不在大图集里，有自己的图
var pack: RefCounted = null         # 现在放的是哪个动作包；null = 放的是大图集里的动作
var loco: RefCounted = null         # 12-22 现在画的是基础动作（hero_loco.gd 自己的图）；null = 不是
var _base: Array = []               # 大图集的四张图 [颜色, 法线, 遮罩, 刀光] 和高
var _base_h: float = 1.0
var _accum: float = 0.0
var _refl: ShaderMaterial
var _up: float = 0.0                # 12-22 现在离地多少像素
var _sheet_h: float = 1.0
var _lamp_dir: Vector2 = Vector2.ZERO
var _lamp_strength: float = 0.0

signal anim_finished(name: String)
## 这一拍身子比上一拍往回收了多少像素（攻击收招时）：主角节点跟着往前挪这么多，脚就不会滑回去。
signal root_pulled(px: float)

var _root_shown: float = 0.0


static func _tex(name: String) -> Texture2D:
	# hero/ 下有 .gdignore，不走编辑器导入，运行时直接读 PNG（和 level.load_tex 一样）
	var img: Image = Image.load_from_file("res://hero/" + name + ".png")
	if img == null:
		push_error("缺图 hero/%s.png，请检查工程是否完整" % name)
		return null
	return ImageTexture.create_from_image(img)


func _ready() -> void:
	var f: FileAccess = FileAccess.open("res://hero/hero_sprites.json", FileAccess.READ)
	if f == null:
		push_error("缺 hero/hero_sprites.json")
		return
	var table: Dictionary = JSON.parse_string(f.get_as_text())
	anims = table["anims"]
	_sheet_h = float(table["sheet_size"][1])
	var color: Texture2D = _tex("hero_color")

	sil = ShaderMaterial.new()
	sil.shader = SPRITE_SHADER
	sil.set_shader_parameter("normal_tex", _tex("hero_normal"))
	sil.set_shader_parameter("mask_tex", _tex("hero_mask"))
	_refl = ShaderMaterial.new()
	_refl.shader = REFL_SHADER
	_refl.set_shader_parameter("body_v", float(HEIGHT_PX) / _sheet_h)

	# 湿地面上的倒影（画在本体下面）
	reflection = _new_sprite(color, _refl)
	reflection.scale = Vector2(1.0, -0.45)
	sprite = _new_sprite(color, sil)
	fx_mat = ShaderMaterial.new()
	fx_mat.shader = FX_SHADER
	fx = _new_sprite(_tex("hero_fx"), fx_mat)
	_base = [color, sil.get_shader_parameter("normal_tex"), sil.get_shader_parameter("mask_tex"), fx.texture]
	_base_h = _sheet_h
	play("idle")
	set_facing(1)


func _new_sprite(tex: Texture2D, mat: ShaderMaterial) -> Sprite2D:
	var s: Sprite2D = Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.region_enabled = true
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	s.material = mat
	add_child(s)
	return s


func has_anim(name: String) -> bool:
	return anims.has(name)


func frame_count(name: String) -> int:
	return int(anims[name]["frames"]) if anims.has(name) else 1


func set_facing(f: int) -> void:
	facing = f
	if sprite == null:
		return
	sprite.scale.x = float(f)
	reflection.scale.x = float(f)
	fx.scale.x = float(f)
	_push_lamp()


## 灯相对主角的方向（画面空间：x 右正，y 上正）和强弱（0 离灯远，1 贴着灯）。
func set_lamp(dir: Vector2, strength: float) -> void:
	_lamp_dir = dir
	_lamp_strength = strength
	_push_lamp()


func _push_lamp() -> void:
	if sil == null:
		return
	# 贴图永远是朝右画的，朝左靠镜像：灯的左右要跟着翻回贴图空间
	sil.set_shader_parameter("lamp_dir", Vector2(_lamp_dir.x * float(facing), _lamp_dir.y))
	sil.set_shader_parameter("lamp_strength", _lamp_strength)


## 引线绷亮：只亮引线缠的右小臂和刀刃。
func set_flash(on: bool, c: Color = Color(1.0, 0.86, 0.44)) -> void:
	sil.set_shader_parameter("flash", 1.0 if on else 0.0)
	sil.set_shader_parameter("flash_color", c)


func play(name: String, restart: bool = false) -> void:
	if not anims.has(name):
		return
	if name == anim and not restart and loco == null:
		return
	anim = name
	pose_i = 0
	_accum = 0.0
	finished = false
	_show()


## 12-22 换一套图：动作包放自己的图集（没有刀光那张），放完换回大图集。
func use_sheet(t: Array, h: float) -> void:
	_sheet_h = h
	sprite.texture = t[0]
	reflection.texture = t[0]
	sil.set_shader_parameter("normal_tex", t[1])
	sil.set_shader_parameter("mask_tex", t[2])
	fx.texture = t[3] if t.size() > 3 else null
	_refl.set_shader_parameter("body_v", float(HEIGHT_PX) / _sheet_h)


## 图集里的一格贴到脚底上。
func place(rect: Rect2, org: Vector2) -> void:
	sprite.region_rect = rect
	sprite.offset = -org
	reflection.region_rect = rect
	reflection.offset = -org
	fx.region_rect = rect
	fx.offset = -org
	_refl.set_shader_parameter("foot_v", (rect.position.y + org.y + _up) / _sheet_h)


## 12-22 离地 h 像素：倒影照着地面翻过来，人越高它越往下、越淡（三级硬台阶），够高了就没有。
func set_height(h: float) -> void:
	_up = h
	reflection.visible = h < REFL_TOP
	reflection.position.y = h * 1.45
	reflection.modulate.a = ceilf(3.0 * (1.0 - minf(h / REFL_TOP, 0.99))) / 3.0


## 放动作包里的第 i 帧（绑到键上的技能；别的动作烘成同一种包也用它）。
func show_pack(a: RefCounted, i: int) -> void:
	pack = a
	loco = null
	anim = "act:" + a.name
	finished = false
	frozen_pose = i
	pose_i = i
	a.show_px(self, i)


## 12-22 走、跑、停、转身、影穿、起跳落地：画基础动作现在这一格。anim 还是报 idle / walk / run / dash / jump_up / jump_top / fall / land 这几个老名字。
func show_loco(l: RefCounted) -> void:
	loco = l
	pack = null
	anim = l.kind()
	finished = false
	frozen_pose = 0
	pose_i = 0
	l.show_px(self)


func _show() -> void:
	if sprite == null or not anims.has(anim):
		return
	if pack != null or loco != null:        # 从动作包、基础动作回到大图集
		pack = null
		loco = null
		use_sheet(_base, _base_h)
	var a: Dictionary = anims[anim]
	var n: int = int(a["frames"])
	var i: int = clampi(frozen_pose if frozen_pose >= 0 else pose_i, 0, n - 1)
	var w: float = float(a["frame_w"])
	var h: float = float(a["frame_h"])
	var rect: Rect2 = Rect2(float(i) * w, float(a["row_y"]), w, h)
	var cols: int = int(a.get("cols", 0))
	if cols > 0:
		rect = Rect2(float(i % cols) * w, float(a["row_y"]) + float(i / cols) * h, w, h)   # 12-21 连续运动的招帧多，一招占几行
	place(rect, Vector2(float(a["origin"][0]), float(a["origin"][1])))
	# 身子往前送了多少（root_px）：变小 = 往回收，通知主角节点往前补上
	var roots: Array = a.get("root_px", [])
	var r: float = float(roots[i]) if i < roots.size() else 0.0
	if r < _root_shown:
		root_pulled.emit(_root_shown - r)
	_root_shown = r


## 手动指定这一拍（蹬地突进、坠刺按时间自己翻帧）。
func show_frame(name: String, i: int) -> void:
	if packs.has(name):
		show_pack(packs[name], i)
		return
	if not anims.has(name):
		return
	if anim != name or loco != null:
		anim = name
		_accum = 0.0
		finished = false
	frozen_pose = i
	pose_i = i
	_show()


## 刀光颜色（平时 = 刀刃色，暴击那一刀换成金色）。
func set_slash_color(c: Color) -> void:
	fx_mat.set_shader_parameter("edge", c)


func _process(delta: float) -> void:
	if not anims.has(anim) or frozen_pose >= 0:
		return
	var a: Dictionary = anims[anim]
	var n: int = int(a["frames"])
	_accum += delta
	var step: float = 1.0 / (ANIM_FPS * fps_scale)
	var changed: bool = false
	while _accum >= step:
		_accum -= step
		if finished:
			continue
		pose_i += 1
		changed = true
		if pose_i >= n:
			if bool(a["loop"]):
				pose_i = 0
			else:
				pose_i = n - 1
				finished = true
				anim_finished.emit(anim)
	if changed:
		_show()
