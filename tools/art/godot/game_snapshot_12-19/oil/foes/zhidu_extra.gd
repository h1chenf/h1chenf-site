extends Node2D
## 滞渡另外画的两样东西（挂在 foe_view 下面：在船身之上、主角之下）：
##   木桩：烘好的单帧（zhuang_q 整根 / zhuang 钉进地里那截），同一套 crane_figure 墨剪影材质，带倒影；
##         二阶段钉在世界里不动；断缆后只剩一截桩根。
##   一阶段的缆绳 + 木桩在这里实时模拟（2D Verlet：船尾绳结 → 8 节缆 → 桩头 → 桩脚，地面摩擦），段与段之间连续、转身时被拖着绕过来；
##         只有烘图里“手里攥着木桩”的那几段（停泊、起身拔桩、甩尾、钉桩）按烘好的绳结点 / 桩头桩脚拉过去（PIN 表）。
##   缆绳：湿黑缆（V 1.6–2.4，一道更亮的湿反光）。
##         二阶段从船尾实时拉到桩头：松的时候垂下来躺在地上，绷直时发颤；断了以后甩回来拖在船尾。

const ArtCache: GDScript = preload("res://art_cache.gd")
const ROPE: Color = Color(0.135, 0.145, 0.17)        # V ~1.7
const ROPE_WET: Color = Color(0.215, 0.225, 0.25)    # V ~2.5 顶上一道湿反光（细）
const ROPE_W_M: float = 0.042
const CORE: Color = Color(0.80, 0.765, 0.67)         # V ~7.6 船腹两点核光（很小，暖白）
const MOSS: Color = Color(0.19, 0.235, 0.18)         # V ~2.35 桩头暗苔（docs/08 moss_dark 压一点饱和，免得成了绿点；叠在黑桩上实测 2.0–2.3）
const WAVE: Color = Color(0.17, 0.18, 0.205)         # V ~1.8–2.0 船底墨浪的浪头
## 两点核光相对 core 关键点的位置（米，船身没转时；烘图里两颗 core 小球的位置）
const CORE_OFS: Array = [Vector2(-0.096, -0.174), Vector2(0.134, -0.214)]

var foe: Node2D = null
var view: Node2D = null
var spr: Sprite2D
var refl: Sprite2D
var over: Node2D                                      # 画在木桩图上面的：桩头暗苔、核光、船底浪头
var _sf: Vector2 = Vector2.ZERO                       # 这一帧木桩画在哪（油画米）
var _sh: Vector2 = Vector2.ZERO
var _stump: bool = false
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _cut_end: Vector2 = Vector2.ZERO                  # 断缆那一刻绳头在哪（油画米）

# ---- 一阶段缆绳 + 木桩模拟（油画米） ----
const SEG: float = 0.27
const ST_L: float = 1.05
const SIM_DT: float = 1.0 / 60.0
## 段名 → [拉过去开始, 拉满, 开始放, 放完]（秒）；拉满之前拉向“拉满那一帧”的烘图位置
const PIN: Dictionary = {"idle": [-1.0, 0.0, 99.0, 99.0], "rise": [-1.0, 0.0, 0.80, 0.88],
	"shuaiwei": [0.0, 0.20, 1.20, 1.24], "dingzhuang": [0.0, 0.30, 99.0, 99.0]}
const IM: Array = [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.22, 0.22]
var P: Array = []
var Q: Array = []
var _acc: float = 0.0
var _tie: Vector2 = Vector2.ZERO                      # 绳结（平滑过的：烘图 12 帧/秒一跳一跳，直接拿来拽绳会抽）


func _ready() -> void:
	process_priority = 100
	spr = Sprite2D.new()
	spr.centered = false
	spr.region_enabled = true
	spr.material = (view.body.material as ShaderMaterial).duplicate()
	refl = Sprite2D.new()
	refl.centered = false
	refl.region_enabled = true
	refl.flip_v = true
	refl.material = (view.refl.material as ShaderMaterial).duplicate()
	add_child(refl)
	add_child(spr)
	over = Node2D.new()
	over.draw.connect(_draw_over)
	add_child(over)


func _xm() -> float:
	return (foe.position.x - foe.X0_PX) / foe.PX_PER_M - 9.4


## 这一帧烘出来的关键点（油画米，按船现在画在哪儿、朝哪边）
func _kp(fr: Dictionary, n: String) -> Vector2:
	var a: Array = fr["kp"][n]
	return Vector2(_xm() + float(a[0]) * -float(foe.facing), float(a[1]))


func _process(_delta: float) -> void:
	if foe == null or view == null or view.body.texture == null:
		return
	queue_redraw()
	over.queue_redraw()
	var vis: bool = foe.state != "gone" and foe.melt < 1.0
	spr.visible = vis
	refl.visible = vis
	if not vis:
		return
	var fr: Dictionary = foe.frame_data()
	if fr.is_empty():
		return
	var phase: int = int(foe.get("phase"))
	if phase == 1:
		if not fr["kp"].has("stake_h"):
			spr.visible = false
			refl.visible = false
			return
		_sim(_delta, fr)
		var h: Vector2 = P[8]
		var f: Vector2 = P[9]
		_place("zhuang" if f.y < -0.05 else "zhuang_q", f, h, -float(foe.facing), 0.0)
	else:
		var sx: float = -float(foe.get("stake_face"))
		var foot: float = (float(foe.get("stake_px")) - foe.X0_PX) / foe.PX_PER_M - 9.4
		var sf: Dictionary = foe.D["clips"]["zhuang"]["frames"][0]
		var a: Array = sf["kp"]["stake_h"]
		var b: Array = sf["kp"]["stake_f"]
		var f2: Vector2 = Vector2(foot + float(b[0]) * sx, float(b[1]))
		var h2: Vector2 = Vector2(foot + float(a[0]) * sx, float(a[1]))
		var st: Node2D = foe.get("stake")
		var wob: float = 0.0
		if st != null:
			wob = float(st.get("wobble"))
		# 挨刀时桩头晃一下
		h2.x += sin(float(view.room.clock) * 60.0) * 0.04 * wob
		var stump: float = 0.0
		if phase == 3:
			stump = 0.62                # 断了：只剩下面那截
		_place("zhuang", f2, h2, sx, stump)
		if st != null:
			(spr.material as ShaderMaterial).set_shader_parameter("flash", clampf(float(st.get("flash")) / 0.09, 0.0, 1.0))


## 把一张木桩图摆到桩脚 f、桩头 h（油画米）：按图里桩脚→桩头的方向转过去、按长短伸缩
func _place(c: String, f: Vector2, h: Vector2, sx: float, stump: float) -> void:
	_sf = f
	_sh = h
	_stump = stump > 0.0
	var sc: Dictionary = foe.D["clips"][c]
	var fr: Dictionary = sc["frames"][0]
	var tx: Texture2D = ArtCache.tex("oil/art/foes/%s/%s" % [foe.foe_name, c])
	spr.texture = tx
	refl.texture = tx
	var r: Array = fr["r"]
	var o: Array = fr["o"]
	var rect: Rect2 = Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
	var ox: float = float(o[0])
	var oy: float = float(o[1])
	if stump > 0.0:
		# 只留下面那截：区域从上面切掉
		var cut: float = rect.size.y * stump
		rect.position.y += cut
		rect.size.y -= cut
		oy -= cut
	var pxm: float = float(foe.D["px_per_m"])
	var cs: float = view._ppm / pxm
	var ka: Array = fr["kp"]["stake_h"]
	var kb: Array = fr["kp"]["stake_f"]
	var ref: Vector2 = Vector2((float(ka[0]) - float(kb[0])) * sx, -(float(ka[1]) - float(kb[1]))) * view._ppm
	var pf: Vector2 = view._s(f.x, f.y)
	var ph: Vector2 = view._s(h.x, h.y)
	var now: Vector2 = ph - pf
	var rot: float = now.angle() - ref.angle()
	var k: float = clampf(now.length() / maxf(ref.length(), 0.001), 0.25, 1.6)
	var scl: Vector2 = Vector2(cs * sx, cs * k)
	var foot_local: Vector2 = Vector2(float(kb[0]) * pxm, -float(kb[1]) * pxm) * scl
	var piv: Vector2 = pf - foot_local.rotated(rot)
	spr.region_rect = rect
	spr.offset = Vector2(-ox, -oy)
	spr.position = piv
	spr.rotation = rot
	spr.scale = scl
	var gy: float = view._s(f.x, 0.0).y
	refl.region_rect = rect
	refl.offset = Vector2(-ox, -(rect.size.y - oy))
	refl.position = Vector2(piv.x, 2.0 * gy - piv.y)
	refl.rotation = -rot
	refl.scale = scl
	var m: ShaderMaterial = spr.material
	var top: float = minf(pf.y, ph.y) - 4.0
	m.set_shader_parameter("flash", clampf(float(foe.flash) / 0.09, 0.0, 1.0))
	m.set_shader_parameter("boil", float(int(foe.frame) / 3))
	m.set_shader_parameter("frame_org", rect.position + Vector2(ox, oy))
	m.set_shader_parameter("dissolve", float(foe.melt))
	m.set_shader_parameter("top_y", top)
	m.set_shader_parameter("bot_y", maxf(gy, top + 1.0))
	var rm: ShaderMaterial = refl.material
	var vm: ShaderMaterial = view.refl.material
	rm.set_shader_parameter("clip_y", vm.get_shader_parameter("clip_y"))
	rm.set_shader_parameter("strength", 0.40 * (1.0 - float(foe.melt)))


# ---------------- 一阶段：缆绳 + 木桩模拟 ----------------

func _baked(fr: Dictionary) -> Array:
	var out: Array = []
	for i: int in range(9):
		out.append(_kp(fr, "n%d" % i))
	out.append(_kp(fr, "stake_f"))
	return out


func _sim(delta: float, fr: Dictionary) -> void:
	var tie: Vector2 = _kp(fr, "n0")
	if P.is_empty():
		P = _baked(fr)
		Q = P.duplicate()
		_tie = tie
	var w: float = 0.0
	var tgt: Array = []
	if PIN.has(foe.clip):
		var sp: Array = PIN[foe.clip]
		var t: float = float(foe.t)
		w = (1.0 if sp[0] < 0.0 else smoothstep(sp[0], sp[1], t)) * (1.0 - smoothstep(sp[2], sp[3], t))
		if w > 0.0:
			var c: Dictionary = foe.D["clips"][foe.clip]
			var k: int = clampi(int(maxf(t, sp[1]) * float(c["fps"])), 0, int(c["n"]) - 1)
			tgt = _baked(c["frames"][k])
	_acc = minf(_acc + delta, 0.1)
	while _acc >= SIM_DT:
		_acc -= SIM_DT
		_tie = _tie.lerp(tie, 0.3)
		_step(_tie, w, tgt)


func _step(tie: Vector2, w: float, tgt: Array) -> void:
	var g: Vector2 = Vector2(0.0, -9.8) * SIM_DT * SIM_DT
	for i: int in range(1, 10):
		var v: Vector2 = (P[i] - Q[i]) * (0.975 if i < 8 else 0.985)
		Q[i] = P[i]
		P[i] = P[i] + v + g
	P[0] = tie
	Q[0] = tie
	for it: int in range(24):
		for i: int in range(8):
			_dist(i, i + 1, SEG, true)
		_dist(8, 9, ST_L, false)
		for i: int in range(1, 10):
			var r: float = 0.05 if i >= 8 else 0.025
			if P[i].y < r:
				P[i].y = r
	for i: int in range(1, 10):
		var r2: float = 0.05 if i >= 8 else 0.025
		if P[i].y <= r2 + 0.002:
			Q[i].x = lerpf(Q[i].x, P[i].x, 0.3)       # 地上摩擦
	# 木桩总在船尾后面：刹船 / 平切往前一顶时桩子别顺着惯性滑到船底下去（软推回船尾后 0.5 米，顺带吃掉那点速度）
	var bs: float = -float(foe.facing)
	for i: int in [8, 9]:
		var keep: float = 0.45 if i == 8 else 1.05          # 桩头离船尾近、桩脚更远：推回去时顺势躺倒，不会被推成直立
		var rel: float = ((P[i] as Vector2).x - tie.x) * bs
		if rel < keep:
			var nx: float = lerpf(P[i].x, tie.x + bs * keep, 0.15 * (1.0 - w))
			P[i].x = nx
			Q[i].x = lerpf(Q[i].x, nx, 0.5)
	# 立着的木桩（桩脚着地、桩头正上方）是个不稳的平衡：轻轻推一下桩头让它倒向船尾后方
	var sv: Vector2 = P[8] - P[9]
	if w < 0.5 and P[9].y < 0.08 and absf(sv.x) < 0.25 * absf(sv.y):
		P[8].x += -bs * 0.004
	if w > 0.0:
		for i: int in range(1, 10):
			P[i] = (P[i] as Vector2).lerp(tgt[i], w)


func _dist(a: int, b: int, L: float, slack_ok: bool) -> void:
	var d: Vector2 = P[b] - P[a]
	var l: float = d.length()
	if l < 0.00001 or (slack_ok and l <= L):
		return
	var wa: float = IM[a]
	var wb: float = IM[b]
	if wa + wb <= 0.0:
		return
	var corr: Vector2 = d * ((l - L) / l / (wa + wb))
	P[a] += corr * wa
	P[b] -= corr * wb


# ---------------- 缆绳 ----------------

func _draw() -> void:
	if foe == null or view == null or view.body.texture == null or foe.state == "gone":
		return
	var fr: Dictionary = foe.frame_data()
	if fr.is_empty() or not fr["kp"].has("n0"):
		return
	var a: float = 1.0 - float(foe.melt)
	if a <= 0.0:
		return
	var phase: int = int(foe.get("phase"))
	var pts: Array = []
	if phase == 1 and not P.is_empty():
		pts.append(_kp(fr, "n0"))
		for i: int in range(1, 9):
			pts.append(P[i])
		pts = _smooth(pts, 4)
	elif phase == 2:
		var a0: Vector2 = _kp(fr, "n0")
		var b0: Vector2 = foe.call("stake_head_m")
		var L: float = float(foe.get("rope_len"))
		if foe.state == "beng":
			L = minf(L, a0.distance_to(b0))      # 绷停那一下：缆绳绷得笔直（船被拽回来那 0.3 米也是绳子弹回来的）
		pts = _rope2(a0, b0, L, float(foe.get("taut_t")))
	else:
		pts = _rope3(fr)
	_stroke(pts, a)


func _stroke(pts: Array, a: float) -> void:
	if pts.size() < 2:
		return
	var sp: PackedVector2Array = PackedVector2Array()
	for p: Vector2 in pts:
		sp.append(view._s(p.x, maxf(p.y, 0.012)))
	var w: float = maxf(ROPE_W_M * view._ppm, 1.6)
	var c: Color = ROPE
	c.a = a
	draw_polyline(sp, c, w, true)
	# 湿反光：贴着上沿一道细亮线（只在悬空的那几段，躺在地上的不亮）
	var hi: PackedVector2Array = PackedVector2Array()
	var cw: Color = ROPE_WET
	cw.a = a * 0.85
	for i: int in range(pts.size()):
		var p: Vector2 = pts[i]
		if p.y > 0.06:
			hi.append(sp[i] + Vector2(0.0, -w * 0.28))
		elif hi.size() >= 2:
			draw_polyline(hi, cw, maxf(w * 0.32, 1.0), true)
			hi = PackedVector2Array()
		else:
			hi = PackedVector2Array()
	if hi.size() >= 2:
		draw_polyline(hi, cw, maxf(w * 0.32, 1.0), true)
	# 地上的墨水倒影里也有一道（很淡）
	var rp: PackedVector2Array = PackedVector2Array()
	for p: Vector2 in pts:
		rp.append(view._s(p.x, -maxf(p.y, 0.012)))
	var rc: Color = ROPE
	rc.a = a * 0.22
	draw_polyline(rp, rc, w * 0.9, true)


## Catmull-Rom 加密
func _smooth(p: Array, sub: int) -> Array:
	var out: Array = []
	var n: int = p.size()
	for i: int in range(n - 1):
		var p0: Vector2 = p[maxi(i - 1, 0)]
		var p1: Vector2 = p[i]
		var p2: Vector2 = p[i + 1]
		var p3: Vector2 = p[mini(i + 2, n - 1)]
		for s: int in range(sub):
			var t: float = float(s) / float(sub)
			var t2: float = t * t
			var t3: float = t2 * t
			out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
	out.append(p[n - 1])
	return out


## 二阶段：船尾绳结 a → 桩头 b，绳长 L。松：抛物线垂下、碰地就躺平；紧：拉直、绷停后发颤（衰减）
func _rope2(a: Vector2, b: Vector2, L: float, taut_t: float) -> Array:
	var d: float = a.distance_to(b)
	var slack: float = maxf(L - d, 0.0)
	var sag: float = sqrt(3.0 * maxf(d, 0.1) * slack / 8.0) * 1.15
	var n: int = 28
	var out: Array = []
	var tremble: float = 0.0
	if taut_t >= 0.0 and slack < 0.08:
		tremble = 0.05 * exp(-taut_t * 3.0) + 0.008
	var clock: float = float(view.room.clock)
	var nrm: Vector2 = (b - a).orthogonal().normalized() if d > 0.01 else Vector2.UP
	for i: int in range(n + 1):
		var u: float = float(i) / float(n)
		var p: Vector2 = a.lerp(b, u)
		p.y -= sag * 4.0 * u * (1.0 - u)
		if tremble > 0.0:
			p += nrm * sin(u * PI) * sin(clock * 55.0 + u * 9.0) * tremble
		p.y = maxf(p.y, 0.012)
		out.append(p)
	return out


## 断缆以后：绳头从桩头甩回来，最后拖在船尾后面地上（约 1.8 米，一段软弯）
func _rope3(fr: Dictionary) -> Array:
	var a: Vector2 = _kp(fr, "n0")
	var ct: float = float(foe.get("cut_t"))
	var back: float = float(foe.facing) * -1.0      # 船尾那边
	var rest: Vector2 = Vector2(a.x + back * 1.8, 0.012)
	var head: Vector2 = foe.call("stake_head_m")
	var k: float = clampf(ct / 0.45, 0.0, 1.0) if ct >= 0.0 else 1.0
	var e: float = 1.0 - pow(1.0 - k, 3.0)
	var tip: Vector2 = head.lerp(rest, e)
	tip.y += sin(k * PI) * 0.5
	var mid: Vector2 = a.lerp(tip, 0.5)
	mid.y = maxf(mid.y * 0.4, 0.012)
	var out: Array = []
	var n: int = 18
	for i: int in range(n + 1):
		var u: float = float(i) / float(n)
		var q: Vector2 = (1.0 - u) * (1.0 - u) * a + 2.0 * u * (1.0 - u) * mid + u * u * tip
		# 躺在地上的那段带一点弯
		q.y = maxf(q.y, 0.012)
		q.x += sin(u * 7.0 + 1.3) * 0.05 * u
		out.append(q)
	return out


# ---------------- 盖在上面的小东西 ----------------

func _draw_over() -> void:
	if foe == null or view == null or view.body.texture == null or foe.state == "gone":
		return
	var a: float = 1.0 - float(foe.melt)
	if a <= 0.0:
		return
	var ppm: float = view._ppm
	var clock: float = float(view.room.clock)
	# 桩头暗苔（V 2.0–2.6）：桩头往下 5–20 厘米、桩身两侧几小块
	if spr.visible and not _stump:
		var ax: Vector2 = _sf - _sh
		if ax.length() > 0.05:
			var u: Vector2 = ax.normalized()
			var nn: Vector2 = Vector2(-u.y, u.x)
			# 苔贴着斜断口往下长：一小片连着的、边上散两三点，半透明叠出深浅
			var dabs: Array = [[0.05, 0.012, 0.024, 0.95], [0.085, -0.018, 0.02, 0.92], [0.12, 0.02, 0.016, 0.85],
				[0.07, 0.03, 0.012, 0.7], [0.16, -0.012, 0.011, 0.6], [0.21, 0.02, 0.008, 0.5]]
			for d: Array in dabs:
				var q: Vector2 = _sh + u * float(d[0]) + nn * float(d[1])
				var c: Color = MOSS
				c.a = a * float(d[3])
				over.draw_circle(view._s(q.x, q.y), maxf(float(d[2]) * ppm, 0.9), c)
	var fr: Dictionary = foe.frame_data()
	if fr.is_empty() or not fr["kp"].has("prow"):
		return
	var pr: Vector2 = _kp(fr, "prow")
	var st: Vector2 = _kp(fr, "stern")
	var flat: bool = foe.clip == "fan" or foe.clip == "fan_hold" or foe.clip == "fan_up"
	# 两点核光（V 6.5–8.0，极小；侧翻时翻到底下看不见）
	if not flat and foe.state != "death" and fr["kp"].has("core"):
		var ca: Array = fr["kp"]["core"]
		var pa: Array = fr["kp"]["prow"]
		var sa: Array = fr["kp"]["stern"]
		var ang: float = Vector2(float(sa[0]) - float(pa[0]), float(sa[1]) - float(pa[1])).angle()
		var k: float = 0.92 + 0.08 * sin(clock * 2.3)
		for i: int in range(2):
			var qa: Vector2 = Vector2(float(ca[0]), float(ca[1])) + (CORE_OFS[i] as Vector2).rotated(ang)
			var q: Vector2 = Vector2(_xm() + qa.x * -float(foe.facing), qa.y)
			var p: Vector2 = view._s(q.x, q.y)
			var halo: Color = CORE
			halo.a = a * 0.10 * k
			over.draw_circle(p, maxf(0.04 * ppm, 2.0), halo)
			var c2: Color = CORE
			c2.a = a * k
			over.draw_circle(p, maxf((0.017 if i == 0 else 0.014) * ppm, 1.1), c2)
	# 船底墨浪的浪头（V 1.6–2.4）：沿吃水线几段断开的细浪线，往船尾慢慢流
	var x0: float = minf(pr.x, st.x) - 0.3
	var x1: float = maxf(pr.x, st.x) + 0.3
	var wc: Color = WAVE
	wc.a = a * (0.45 if flat else 0.7)
	var w: float = maxf(0.014 * ppm, 1.0)
	var drift: float = clock * 0.3 * float(foe.facing)
	# 两排浪头，段长 / 间隔按一个固定的伪随机表来，免得排成一条条齐的纹
	var lens: Array = [0.34, 0.22, 0.46, 0.18, 0.3, 0.26, 0.4]
	var gaps: Array = [0.16, 0.3, 0.12, 0.24, 0.2, 0.34, 0.14]
	for row: int in range(2):
		var z: float = 0.035 + 0.035 * float(row)
		var cyc: float = 0.0
		for i: int in range(7):
			cyc += float(lens[i]) + float(gaps[i])
		var x: float = x0 + fposmod(drift * (1.0 + 0.4 * float(row)) + float(row) * 0.37, cyc) - cyc
		var i2: int = row * 3
		while x < x1:
			var L: float = float(lens[i2 % 7]) * (0.8 if row == 1 else 1.0)
			var xa: float = maxf(x, x0 + 0.1 * float(row))
			var xb: float = minf(x + L, x1 - 0.1 * float(row))
			if xb - xa > 0.07:
				var pts: PackedVector2Array = PackedVector2Array()
				for j: int in range(6):
					var xx: float = lerpf(xa, xb, float(j) / 5.0)
					var zz: float = z + 0.008 * sin(float(j) / 5.0 * PI) + 0.005 * sin(clock * 2.6 + xx * 6.0)
					pts.append(view._s(xx, zz))
				over.draw_polyline(pts, wc, w, true)
			x += L + float(gaps[i2 % 7])
			i2 += 1
