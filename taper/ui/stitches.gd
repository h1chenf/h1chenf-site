extends "res://ui/cloth.gd"
## 屏幕底下正中间一排针脚，是 BOSS、精英的命：砍一刀拆一针，拆完他就能走了。小怪没有。
## 打叉的那一针是他换打法的地方（foe.gd 的 turns()）。血光了还没咽气的，比如鹤要等斩颈，最后一针留着不拆。

const MANY: int = 24                 ## 一共几针。血厚血薄都是这么多，一针管几点血跟着变
const STEP: float = 27.0             ## 一针到下一针多远
const SEW: float = 3.0               ## 一针缝上去用几格
const PULL: int = 2                  ## 一下拆好几针的时候，隔几格拆一针
const FLY: float = 16.0              ## 拆下来的那一针飞几格
const FALL: float = 40.0             ## 全拆完以后，线头掉几格
## 拆松了的那截线垂成什么样，从最后一针的线头往外数
const LOOSE: PackedVector2Array = [Vector2(-1, 0), Vector2(9, 5), Vector2(15, 17), Vector2(6, 27), Vector2(-2, 20), Vector2(8, 14), Vector2(27, 24), Vector2(39, 40), Vector2(52, 47)]

var foe: Node3D                      ## 正在打的那一个，没有就是空的
var left: int = MANY                 ## 还剩几针
var _sewn: float = 0.0               # 一开打从左往右缝，缝了几格
var _off: PackedInt32Array = []      # 每一针拆掉几格了，-1 = 还在
var _next: int = 0                   # 再过几格能拆下一针
var _jolt: int = 99
var _free: int = -1                  # 线头掉了几格，-1 = 还连着
var _at: PackedVector2Array = []     # 线头上每个点这会儿在哪、走多快
var _v: PackedVector2Array = []
var _line: Line2D = Line2D.new()


func _init() -> void:
	super()
	stay = 60
	_line.texture = preload("res://ui/data/thread.png")
	_line.texture_mode = Line2D.LINE_TEXTURE_TILE
	_line.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	_line.width = info["thread"]
	_line.joint_mode = Line2D.LINE_JOINT_ROUND
	var thin: Curve = Curve.new()        # 线头越来越细
	for p: Vector2 in [Vector2(0.0, 1.0), Vector2(0.75, 0.92), Vector2(1.0, 0.35)]:
		thin.add_point(p)
	_line.width_curve = thin
	add_child(_line)


func reset() -> void:
	away()
	foe = null


func step() -> void:
	var now: Node3D = null
	for f: Node3D in main.foes():
		if now == null and f.fighting() and f.body != null and f.body.big():
			now = f
	if now != null and now != foe:
		_begin(now)
	if foe == null:
		return
	if main.hero.dead:                       # 他倒下了：不等，马上收
		_stay = 0
	_sewn += 1.0
	for i: int in MANY:
		_off[i] += int(_off[i] >= 0)
	_next -= 1
	if left > _due() and _next <= 0:
		_pull()
	elif left < _due() and left > 0:
		_mend()
	_jolt += 1
	_swing()
	keep(now == foe and not main.hero.dead)
	_line.visible = left < MANY and _free < FALL
	if not visible:
		foe = null


func _begin(f: Node3D) -> void:
	foe = f
	left = _due()
	_sewn = 0.0
	_free = -1
	_off.resize(MANY)
	for i: int in MANY:
		_off[i] = -1 if i < left else 999
	_at = _hang()
	_v.resize(LOOSE.size())
	_v.fill(Vector2.ZERO)


## 照他现在的血，该剩几针。
func _due() -> int:
	return 0 if foe.dead() else maxi(ceili(foe.hp / foe.full * MANY - 0.001), 1)


func _pull() -> void:
	left -= 1
	_off[left] = 0
	_next = PULL
	if left in _turns():
		_jolt = 0


## 血涨回来了：从拆到的地方接着往右缝。
func _mend() -> void:
	_sewn = left + SEW - 1.0
	for i: int in range(left, _due()):
		_off[i] = -1
	left = _due()


## 哪几针打叉。
func _turns() -> Array[int]:
	var out: Array[int] = []
	for k: float in foe.turns():
		out.append(roundi(k * MANY))
	return out


## 第 i 针的正中，从这一排的正中数。
func _spot(i: int) -> Vector2:
	return Vector2((i - (MANY - 1) * 0.5) * STEP, sin(i * 2.3) * 1.1)


## 线头不动的时候该在哪。刚拆开头几针，线还短。
func _hang() -> PackedVector2Array:
	var out: PackedVector2Array = []
	var from: Vector2 = _spot(left - 1) + Vector2(float(info["stitch"]) * 0.5, 0.0)
	for p: Vector2 in LOOSE:
		out.append(from + p * clampf((MANY - left) / 4.0, 0.4, 1.0))
	return out


## 线头跟着最后一针走：越往梢上越软，拆一针就甩一下。全拆完就掉下去。
func _swing() -> void:
	if left <= 0:
		_free += 1
		for i: int in _at.size():
			_v[i] = Vector2(_v[i].x * 0.72, _v[i].y * 0.96 + 0.13)
			_at[i] += _v[i]
	else:
		var to: PackedVector2Array = _hang()
		for i: int in _at.size():
			_v[i] = (_v[i] + (to[i] - _at[i]) * lerpf(0.34, 0.07, i / float(_at.size() - 1))) * 0.80
			_at[i] += _v[i]
		_at[0] = to[0]
	var line: PackedVector2Array = []
	for i: int in _at.size() - 1:
		for k: int in 6:
			line.append(_at[i].cubic_interpolate(_at[i + 1], _at[maxi(i - 1, 0)], _at[mini(i + 2, _at.size() - 1)], k / 6.0))
	line.append(_at[-1])
	_line.points = line
	_line.position = _mid()
	_line.modulate.a = 1.0 - smoothstep(FALL * 0.4, FALL, _free)


func _mid() -> Vector2:
	return Vector2(size.x * 0.5 + 5.0 * sin(_jolt * 1.9) * exp(-_jolt / 6.0), size.y - UP)


func _draw() -> void:
	if foe == null:
		return
	var mid: Vector2 = _mid()
	var half: Vector2 = Vector2(float(info["stitch"]) * 0.5, 0.0)
	var crossed: Array[int] = _turns()
	for i: int in MANY:                      # 拆掉的只剩两个针眼
		if _off[i] >= 0:
			put("eye", mid + _spot(i) - half)
			put("eye", mid + _spot(i) + half)
	for i: int in MANY:
		var at: Vector2 = mid + _spot(i)
		var id: String = "cross" if i in crossed else "stitch%d" % (i % 4)
		var t: float = _off[i]
		if t < 0.0:
			var k: float = clampf((_sewn - i) / SEW, 0.0, 1.0)
			if k > 0.0:
				put(id, at + half * (k - 1.0), k, 0.0, Vector2(k, 1.0))
		elif t < FLY:                        # 拔出来：往上一跳，翻着没了
			put(id, at + Vector2(0.9 * t, -2.6 * t + 0.09 * t * t), 1.0 - t / FLY, 0.11 * t)
