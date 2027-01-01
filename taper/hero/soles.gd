extends RefCounted
## 脚踩在真的石阶上。动作是照平地编的：腿迈多远、胯多高，都当脚底下是平的。走到石阶上，这里照真的石面把腿重摆一遍：
##   踩着的脚钉死在那一级上，人往前走，它不动；抬起来的那只，一开始就往下一步要踩的那一级上迈，尖不磕着石棱
##   两只脚一高一低，胯就往下坐；踩之前就开始坐，踩稳了再慢慢起来。后头那只腿不够长，脚跟先踮起来
## 只管画出来的样子。人在哪儿、走多快、打不打得着，都不归这里；平地上、半空里什么也不做。
## 每只脚下一步落在哪、还有几格落下去、踩着的还要踩几格，是照动作先算好的（tools/taper/soles.py），一格四个数，跟动作数据一格对一格。

const DATA: String = "res://hero/data/soles.bin.gz"
const NEVER: float = 99.0            ## 表里的正 99 = 看不到它什么时候踩，负 99 = 踩着，就这么站住了
const NEAR: float = 1.7              ## 前后这么远以内有石阶，就管
const HEEL: float = 0.165            ## 脚掌到脚跟、到脚尖多长
const TOE: float = 0.08
const SOLE: float = 0.016            ## 脚放平，脚掌那根骨头离地多高
const ARM: Vector2 = Vector2(-0.110, 0.113)                        ## 脚放平，踝骨在脚掌的后面多远、上面多高
const INSIDE: float = 0.01           ## 脚离上一级的立面至少留多少
const EDGE: float = 0.05             ## 脚掌离石棱至少留多少，不踩在棱上
const SUNK: float = 0.14             ## 踩的那一处比路面那条线低了不止这么多，就是塌了的一级。第一章的石阶最多低这么多
const EASE: float = 4.0              ## 塌了的石阶，脚抬起来、落下去前后各匀几格
const STICK: float = 0.03            ## 换一级踩要能近出这么多才换，不然在两级中间来回变卦
const SLIDE: float = 0.05            ## 已经踩着、却不在该踩的地方，一格最多挪多少
const LET_GO: float = 0.35           ## 钉着的脚离它该在的地方这么远，就不钉了
const SURE: float = 0.25             ## 快落地的脚，该落的地方挪了这么远才另挑一级
const TIP: float = 1.20              ## 脚跟最多踮多高，弧度，连动作自己踮的算在里头
const DEEP: float = 0.18             ## 胯最多坐下去多少。还够不着的，后脚早一点离地，前脚晚一点着地
const REACH: float = 0.35            ## 前脚够下去的时候，脚尖最多往下勾多少
const RISE: float = 0.010            ## 胯坐下去之前、起来的时候，一格大约多快，米
const LEAD: float = 5.0              ## 胯跟得慢，提前几格算
const ROUND: int = 8                 ## 路在坡顶坡脚折一下，人不跟着折：前后这么多格的路匀着走
const AHEAD: int = 16                ## 往前看几格
const NEARER: float = 0.08           ## 下石阶，脚落得离身子近一点
const STRETCH: float = 2.0           ## 挑哪一级踩：够不着的一米，抵得上远这么多米
const FOLD: float = 0.36             ## 抬着的脚，踝骨离胯最近多少，米
const CALM: float = 0.55             ## 下石阶，后脚抬起来比平地上少几成
const BEHIND: float = 0.45           ## 看身后这么远的路高不高：高，就是脸朝下坡
const TRAIL: Vector2 = Vector2(0.22, 0.14)                         ## 下石阶，抬着的后脚拖在身后，过了前一个数就收着，最多再远后一个数：身后的石阶高，拖远了脚就翻到胯那么高
const SPRING: float = 0.35           ## 胯坐下去、起来跟得多紧

var ground: Node3D                   ## 这间房：石阶在哪（rooms/room.gd 的 stairs、tread、along、height）
var rest: Vector2 = Vector2.INF      ## 再过几格、往前走几米，步子才收小；已经收着 = 0
var then: float = 1.0                ## 收到平地的几成（石阶上步子迈得小、迈得密）
var plain: bool = false              ## 这一格是走、跑、停、转身这些，不是闪、不是出招
var gone: float = 0.0                ## 落在两格中间的：过了这一格又往前走了几米，照平地算
var hips: float = 0.0                ## 胯比平地上低多少，负的
var ankles: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]          ## 右脚、左脚的踝骨该在哪：房间里的左右、高低
var tips: Array[float] = [0.0, 0.0]  ## 右脚、左脚比动作里多往下勾多少，弧度：脚跟踮起来是正的
var toes: Array[float] = [0.0, 0.0]  ## 脚尖比动作里多往下勾多少

var _d: PackedFloat32Array
var _low: float = 0.0                # 两条腿要胯低多少
var _sink: float = 0.0               # 它这会儿走多快
var _off: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]            # 脚掌比照平地摆的挪开了多少
var _spot: Array[Vector2] = [Vector2.INF, Vector2.INF]             # 踩着（或者要踩）的那一处：脚掌底下
var _want: Array[float] = [INF, INF]           # 挑这一处的时候，照平地该踩在哪
var _from: Array[Vector2] = [Vector2.INF, Vector2.INF]             # 上一步踩在哪
var _down: Array[bool] = [false, false]
var _step: Array[Vector4] = [Vector4.INF, Vector4.INF]             # 抬着的脚这一步从哪到哪；INF = 说不准
var _humps: Array[PackedVector2Array] = [[], []]                   # 这一步半路上，哪些石头的角冒出了路面那条线
var _broken: Array[bool] = [false, false]      # 这一步踩的、迈过的是不是塌了的石阶
var _since: Array[int] = [99, 99]    # 抬起来几格了
var _raise: Array[float] = [0.0, 0.0]          # 腿不够长，脚跟踮起来多少
var _point: Array[float] = [0.0, 0.0]          # 脚尖跟着勾几成：抬着的整只脚一起勾，踩着的脚尖留在地上
var _even: Array[float] = [0.0, 0.0]           # 这一步放平了落，做到几成
var _calm: Array[float] = [0.0, 0.0]           # 下石阶收着后脚，收到几成
var _last: Array[float] = [0.0, 0.0]           # 上一格脚掌在哪
var _togo: Array[float] = [0.0, 0.0]           # 还有几格落下去
var _face: int = 1
var _kept: float = 1.0               # 上一格步子收到几成
var _was: Vector2 = Vector2.INF      # 上一格人在哪
var _firm: bool = false              # 上一格踩着路没有
var _way: float = 0.0                # 上一格走多快
var _path: PackedFloat64Array        # 前后的路面比脚底下高多少，两格一量


func _init() -> void:
	_path.resize(AHEAD / 2 + ROUND + 1)
	_d = FileAccess.get_file_as_bytes(DATA).decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP).to_float32_array()


func forget() -> void:
	hips = 0.0
	_low = 0.0
	_sink = 0.0
	_was = Vector2.INF
	_firm = false
	_way = 0.0
	_path.fill(0.0)
	for s: int in 2:
		_off[s] = Vector2.ZERO
		_spot[s] = Vector2.INF
		_want[s] = INF
		_from[s] = Vector2.INF
		_down[s] = false
		_since[s] = 99
		_raise[s] = 0.0
		_point[s] = 0.0
		_even[s] = 0.0
		_calm[s] = 0.0


## 换房间，人整个挪了 by。
func carry(by: Vector2) -> void:
	_was += by
	for s: int in 2:
		_spot[s] += by
		_want[s] += by.x
		_from[s] += by


## 动作数据第 f 格，右脚（0）、左脚（1）还有几格踩下去。0 和负的 = 正踩着，还要再踩几格。
func due(f: int, s: int) -> float:
	return _d[f * 4 + s * 2]


## 这一格要不要管：前后有石阶，或者刚从石阶上下来、还没化干净。
func near(root: Vector2) -> bool:
	if ground != null and ground.stairs(root.x - NEAR, root.x + NEAR):
		return true
	if _low == 0.0 and maxf(_off[0].length(), _off[1].length()) < 0.002 and maxf(_calm[0], _calm[1]) == 0.0 and maxf(_raise[0], _raise[1]) < 0.01:
		_was = Vector2.INF
		return false
	return ground != null


## 正往 dir 走，脚底下或者下一步就是石阶。
func climbing(x: float, dir: int) -> bool:
	return ground != null and ground.stairs(minf(x, x + 0.7 * dir), maxf(x, x + 0.7 * dir))


## 照石面重摆：算好 hips、ankles、tips、toes。
## f = 动作数据第几格、part 又往下一格走了几成，last = 这一段放到第几格完（-1 = 一直转圈），root = 人在哪，face = 朝哪，on = 踩着地，long = 腿伸直多长。
## feet[s] = 照平地摆好的 [胯骨头, 踝骨, 脚掌]，都相对人，x 往脸朝的那边。
func fit(f: int, part: float, last: int, root: Vector2, face: int, on: bool, feet: Array[PackedVector3Array], long: float) -> void:
	var fresh: bool = _was == Vector2.INF or absf(root.x - _was.x) > 1.0           # 刚站到这儿的，直接摆好，不用一格一格挪过去
	if fresh:
		forget()
		_was = root
	var keep: float = then if rest.x == 0.0 else 1.0
	var body: float = root.y
	var road: float = ground.height(root.x)
	on = on or _firm and body > road - 0.02 and body < road + 0.08                # 坡顶上人会冲过头几厘米、离地一两格再落回来：画的时候照路面走
	var way: float = 0.0                                                          # 顺着路一格走多远
	if on:
		root.y = road
		way = move_toward(_way, Vector2(_was.x, ground.height(_was.x)).distance_to(root) * signf(root.x - _was.x), 0.01)          # 折过去的那一格会多走一截，不跟着抖
	_was = root
	_way = way
	_look(root, way)
	if on != _firm:
		_low += _soft(0.0) * (-1.0 if on else 1.0)
		_firm = on
	if face != _face:                    # 画面左右一翻。转身转到一半翻的，右脚左脚对调；招里身子已经转过去、收完才翻的，不对调：看哪样脚还在原地
		_face = face
		var here: Array[Vector2] = [_over(root, face * feet[0][2].x * keep), _over(root, face * feet[1][2].x * keep)]
		if absf(here[0].x - _last[1]) + absf(here[1].x - _last[0]) < absf(here[0].x - _last[0]) + absf(here[1].x - _last[1]):
			for a: Array in [_off, _spot, _want, _from, _down, _since, _raise, _point, _even, _calm]:
				a.reverse()
	var moves: float = clampf(absf(way) / 0.02, 0.0, 1.0)
	var behind: float = _over(root, -face * BEHIND).y - root.y          # 身后的路比脚底下高多少
	var rough: bool = ground.stairs(root.x - NEAR, root.x + NEAR)
	var roof: float = 0.0                # 两条腿要胯低到多少
	if on and way != 0.0:
		for k: int in range(0, AHEAD + 1, 2):
			roof = minf(roof, RISE * maxf(k - LEAD, 0.0) - _soft(k))
	var balls: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
	var arms: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
	var flats: Array[float] = [0.0, 0.0]
	var frees: Array[float] = [0.0, 0.0]                              # 抬着的脚离开、要落的那两处多远了：1 = 走在半道上，得让着石棱
	for s: int in 2:
		var hip: Vector3 = feet[s][0]
		var ball: Vector3 = feet[s][2]
		var arm: Vector3 = feet[s][1] - ball
		var leg: Vector3 = Vector3(hip.x * face, hip.y, sqrt(maxf(long * long - pow(feet[s][1].z - hip.z, 2.0), 0.04)))        # 胯骨头在哪、腿在侧面看最多伸多长
		var next: float = due(f, s) if on else NEVER
		var when: float = maxf(next - part, 0.0)
		var left: float = minf(when, rest.x) + maxf(when - rest.x, 0.0) * then                      # 还有几格落下去，真的格数
		var land: float = _d[f * 4 + s * 2 + 1] - gone
		var goal: float = land if when < rest.x else rest.y + (land - rest.y) * then                # 落在身前几米
		var at: Vector2 = _over(root, face * ball.x * keep)
		if _kept != keep:                # 步子忽然放大收小，脚先还在原来那儿
			_off[s] += _over(root, face * ball.x * _kept) - at
		var stands: bool = next <= 0.0 and absf(ball.x - land) < 0.06
		if when < 90.0:
			var x: float = ground.along(root.x, face * goal)
			if ground.height(x) < root.y - 0.06:
				x -= signf(x - root.x) * NEARER * moves
			var aim: Vector2 = _choose(x, face, _spot[s] if not _down[s] or stands else Vector2.INF, _over(root, _ahead(f, s, int(next), last, face, way * left)), leg, moves)
			if absf(_spot[s].x - aim.x) >= LET_GO if stands and _down[s] else left >= 6.0 or absf(x - _want[s]) > SURE:          # 快落地了就认准那一处，不再改主意
				_spot[s] = aim
				_want[s] = x
		if not stands:                   # 从另一级迈过来的，脚放平了落，不是脚跟先着
			var other: bool = when < 90.0 and _from[s] != Vector2.INF and absf(_from[s].y - _spot[s].y) > 0.02
			_even[s] = move_toward(_even[s], 1.0 - smoothstep(0.0, 1.0, left / 9.0) if other else 0.0, 0.25)
		var flat: float = _even[s]
		var bent: float = asin(clampf(arm.y / arm.length(), -1.0, 1.0)) - ARM.angle_to(Vector2(ARM.x, 0.0))          # 脚跟比放平了高多少，弧度；脚尖翘着是负的
		flats[s] = maxf(-bent, 0.0) * flat
		var press: float = flat * smoothstep(0.0, 0.12, -bent)
		var high: float = lerpf(ball.y, minf(ball.y, SOLE), press)
		var down: bool = rough and plain and not stands and when < 90.0 and (behind > 0.05 or _from[s] != Vector2.INF and _spot[s].y < _from[s].y - 0.02)
		_calm[s] = move_toward(_calm[s], CALM if down else 0.0, 0.09)                         # 走着跑着下石阶，后脚不往后甩那么高
		high -= maxf(high - SOLE, 0.0) * _calm[s]
		var trail: float = -ball.x * keep - TRAIL.x
		if _calm[s] > 0.0 and trail > 0.0:
			at = _over(root, -face * (TRAIL.x + lerpf(trail, TRAIL.y * (1.0 - exp(-trail / TRAIL.y)), _calm[s] / CALM)))
		flats[s] -= maxf(bent, 0.0) * _calm[s]
		if stands:
			var to: Vector2 = _spot[s] + Vector2(face * (ball.x - land) * (1.0 - press), 0.0) - at
			_off[s] = to if fresh or _down[s] and _off[s].distance_to(to) < SLIDE or _off[s].distance_to(to) < 0.02 else _off[s].move_toward(to, SLIDE)
			_since[s] = 0
			_from[s] = _spot[s]
		elif when < 90.0:
			_since[s] += 1
			var to: Vector2 = _spot[s] - _over(root, face * land * keep)
			to.x += face * clampf((land - ball.x) * keep, -0.06, 0.06) * press                   # 脚尖翘着落的，压平了脚掌还差一截才到
			var w: float = maxf(left, 1.0)
			_off[s] += ((to - _off[s]) * (1.0 - pow((w - 1.0) / w, 2.0))).limit_length(SLIDE * 1.6)
		else:
			_since[s] += 1
			if not on:
				_off[s] = _off[s].move_toward(Vector2.ZERO, SLIDE * 0.5)
		_down[s] = stands
		balls[s] = at + _off[s] + Vector2(0.0, high)
		arms[s] = Vector2(arm.x, arm.y).rotated(-flats[s])
		if not stands:
			var went: float = maxf(_since[s] / 5.0, absf(balls[s].x - _from[s].x) / 0.12 if _from[s] != Vector2.INF else 1.0)
			var to_go: float = maxf(left / 4.0, absf(balls[s].x - _spot[s].x) / 0.12) if when < 90.0 else 1.0
			_survey(s, when < 90.0)
			frees[s] = smoothstep(0.0, 1.0, minf(_since[s], left) / EASE if _broken[s] else minf(went, to_go))
			balls[s].y += _clear(s, balls[s], arms[s], face) * frees[s]
			var under: float = ground.tread(balls[s].x).z
			if when < 90.0 and under < _spot[s].y + 0.001:
				balls[s].y = maxf(balls[s].y, under + SOLE)
		if when < 90.0:
			leg.z *= lerpf(0.985, 1.0, moves)                          # 站着不动：两只脚都放平，膝盖松一点，不踮着
			roof = minf(roof, _bow(_spot[s], root, _ahead(f, s, int(next), last, face, way * left), left, leg, face, (REACH if land > 0.0 else TIP) * moves))
			if stands and way != 0.0:
				var k: float = minf(-next * keep, AHEAD)
				roof = minf(roof, _bow(_spot[s], root, _ahead(f, s, int(k), last, face, way * k), k, leg, face, TIP))
		_last[s] = balls[s].x
		_togo[s] = left
	_kept = keep
	_sink += (roof - _low) * SPRING * SPRING - _sink * 2.0 * SPRING
	_low = roof if fresh else _low + _sink
	if absf(_low) < 0.001 and absf(roof) < 0.001 and absf(_sink) < 0.001:
		_low = 0.0
		_sink = 0.0
	hips = _low + (_soft(0.0) if on else 0.0)
	for s: int in 2:
		var hip: Vector2 = root + Vector2(face * feet[s][0].x, feet[s][0].y + hips)
		var dz: float = feet[s][1].z - feet[s][0].z
		var tip: float = _tip(balls[s], arms[s], hip, sqrt(maxf(long * long - dz * dz, 0.04)), face)
		_raise[s] = maxf(tip, _raise[s] * 0.75 - 0.002)
		_point[s] = move_toward(_point[s], 0.0 if _down[s] else 1.0, 0.25)
		tips[s] = _raise[s] + flats[s]
		toes[s] = _raise[s] * _point[s] + flats[s]
		var arm: Vector2 = arms[s].rotated(-_raise[s])
		ankles[s] = balls[s] + Vector2(face * arm.x, arm.y)
		var bend: float = Vector2(feet[s][1].x - feet[s][0].x, feet[s][1].y - feet[s][0].y).length()
		if not _down[s] and ankles[s].distance_to(hip) > bend:                               # 抬着的脚拖在后头，够不着也不绷直：腿弯多少照平地上的来
			var far: float = minf(ankles[s].distance_to(hip), long)
			ankles[s] = hip + (ankles[s] - hip).normalized() * lerpf(far, bend, smoothstep(0.0, 1.0, minf(_since[s], _togo[s]) / 6.0))
		if _calm[s] > 0.0 and not _down[s]:                                                  # 下石阶，抬起来的后脚离胯太近，膝盖要折到底了：往外推开一点
			var least: float = minf(FOLD, bend)
			var far: float = ankles[s].distance_to(hip)
			if far < least + 0.08:
				var out: Vector2 = (ankles[s] - hip).normalized() * (least + 0.08 * exp((far - least - 0.08) / 0.08) - far) * _calm[s] / CALM
				ankles[s] += out + Vector2(0.0, _clear(s, balls[s] + out, arms[s], face) * frees[s])          # 推开也别推进石头里
	hips += root.y - body


## 再过 n 格，人往前走几米：这一段里有的，照动作算；放完了的、转圈的，照这会儿走多快 = way。
func _ahead(f: int, s: int, n: int, last: int, face: int, way: float) -> float:
	return face * (_d[f * 4 + s * 2 + 1] - _d[(f + n) * 4 + s * 2 + 1]) if n > 0 and f + n <= last else way


## 人在 root，往右 by 米（照平地量的）那儿，路面在哪。
func _over(root: Vector2, by: float) -> Vector2:
	var x: float = ground.along(root.x, by)
	return Vector2(x, root.y + ground.height(x) - ground.height(root.x))


## 往前往后一格一格看路多高：从 ROUND 格以前，到 AHEAD + ROUND 格以后，两格一量。
func _look(root: Vector2, way: float) -> void:
	for i: int in _path.size():
		_path[i] = ground.height(ground.along(root.x, way * (i * 2 - ROUND))) - root.y if way != 0.0 else 0.0


## k 格以后，路面磨圆了比真的高多少（坡顶是负的，坡脚是正的）。
func _soft(k: float) -> float:
	var i: int = clampi(roundi(k / 2.0), 0, AHEAD / 2)
	var out: float = 0.5 * (_path[i] + _path[i + ROUND])
	for j: int in range(1, ROUND):
		out += _path[i + j]
	return out / ROUND - _path[i + ROUND / 2]


## k 格以后人往前走了 go 米、脚踩在 spot，胯这会儿该低多少：离得还远就先不急。
func _bow(spot: Vector2, root: Vector2, go: float, k: float, leg: Vector3, face: int, tip: float) -> float:
	return maxf(_room(spot, _over(root, go), leg, face, tip), -DEEP) - _soft(k) + RISE * maxf(k - LEAD, 0.0)


## 人在 there、脚踩在 spot，胯最多能比平地上高多少（0 或者负的）。脚跟最多踮 tip。平地上本来就够不着的不算。
func _room(spot: Vector2, there: Vector2, leg: Vector3, face: int, tip: float) -> float:
	var x: float = there.x + leg.x
	return minf(_most(spot, x, leg.z, face, tip) - minf(there.y + leg.y, _most(Vector2(spot.x, there.y), x, leg.z, face, tip)), 0.0)


## 脚掌踩在 spot，胯骨头在 x：胯最高能在多高。
func _most(spot: Vector2, x: float, reach: float, face: int, tip: float) -> float:
	var out: float = -INF
	for e: float in [0.0, 0.5 * tip, tip]:
		var arm: Vector2 = ARM.rotated(-e)
		var dx: float = spot.x + face * arm.x - x
		out = maxf(out, spot.y + SOLE + arm.y + sqrt(maxf(reach * reach - dx * dx, 0.04)))
	return out


## 腿够不着踝骨，脚跟要踮多少才够得着。
func _tip(ball: Vector2, arm: Vector2, hip: Vector2, reach: float, face: int) -> float:
	var to: Vector2 = Vector2((hip.x - ball.x) * face, hip.y - ball.y)
	var r: float = arm.length()
	var d: float = to.length()
	var open: float = acos(clampf((r * r + d * d - reach * reach) / (2.0 * r * d), -1.0, 1.0))
	var most: float = lerpf(REACH, TIP, smoothstep(0.0, 0.25, to.x))
	return clampf(to.angle_to(arm) - open, 0.0, maxf(most - maxf(arm.angle_to(ARM), 0.0), 0.0))


## 脚掌想踩在 x：踩哪一级、踩在那一级的哪儿。整只脚都要在石面上：不顶着上一级的立面，下台阶时脚跟不蹭着后面那一级，脚掌也不踩在棱上。
## was = 原来打算踩的地方。there = 踩下去的时候人在哪，腿够不着的那一级往后排；站着的时候（moves = 0）不许踮脚，排得更靠后。
func _choose(x: float, face: int, was: Vector2, there: Vector2, leg: Vector3, moves: float) -> Vector2:
	var best: Vector2 = Vector2.INF
	var least: float = INF
	var mid: Vector3 = ground.tread(x)
	for t: Vector3 in [mid, ground.tread(mid.x - 0.01), ground.tread(mid.y + 0.01)]:
		var from: float = t.x + _keep_off(ground.tread(t.x + 0.01).z, ground.tread(t.x - 0.01).z, HEEL if face > 0 else TOE)
		var to: float = t.y - _keep_off(ground.tread(t.y - 0.01).z, ground.tread(t.y + 0.01).z, TOE if face > 0 else HEEL)
		var p: Vector2 = Vector2(clampf(x, from, to) if from < to else clampf((from + to) * 0.5, t.x + 0.01, t.y - 0.01), t.z)
		p.y = ground.tread(p.x).z                                      # 石面自己是斜的，挪到哪儿就是哪儿的高低
		var far: float = absf(p.x - x) - (STICK if absf(p.y - was.y) < 0.001 else 0.0)
		far += STRETCH * (2.0 - moves) * maxf(-_room(p, there, leg, face, REACH * moves) - DEEP, 0.0)
		if far < least:
			least = far
			best = p
	return best


## 这一级高 z，旁边那一级高 other：脚掌离那条边要留多少。
func _keep_off(z: float, other: float, part_: float) -> float:
	if other > z + 0.001:
		return INSIDE + part_
	return EDGE if other < z - 0.001 else 0.0


## 抬着的脚要再抬高多少，才不磕着石棱。
func _clear(s: int, ball: Vector2, arm: Vector2, face: int) -> float:
	var turn: float = -arm.angle_to(ARM)
	var out: float = 0.0
	for p: Vector2 in [Vector2(0.0, -SOLE), Vector2(-HEEL, -SOLE), Vector2(TOE, -SOLE)]:
		var q: Vector2 = p.rotated(turn)
		var x: float = ball.x + face * q.x
		out = maxf(out, maxf(ground.height(x), _hump(s, x, face * q.x)) - ball.y - q.y)
	return out


## 这一步从哪迈到哪变了，就把半路上冒出路面那条线的石头角重找一遍。第一章的石阶都合着线，一个也没有。
func _survey(s: int, known: bool) -> void:
	var step: Vector4 = Vector4(_from[s].x, _from[s].y, _spot[s].x, _spot[s].y) if known and _from[s] != Vector2.INF else Vector4.INF
	if step == _step[s]:
		return
	_step[s] = step
	_humps[s] = PackedVector2Array()
	_broken[s] = false
	if step == Vector4.INF:
		return
	var x: float = minf(step.x, step.z) - HEEL
	var end: float = maxf(step.x, step.z) + HEEL
	while x < end:
		var t: Vector3 = ground.tread(x)
		if t.y <= x:                         # 两块石头当中空着，问到的是左边那一块
			x += 0.05
			continue
		for e: float in [maxf(t.x + 0.001, x), minf(t.y - 0.001, end)]:
			var z: float = ground.tread(e).z
			if z > ground.height(e) + 0.01:
				_humps[s].append(Vector2(e, z))
		x = t.y + 0.01
	_broken[s] = not _humps[s].is_empty() or ground.height(step.x) - step.y > SUNK or ground.height(step.z) - step.w > SUNK


## 抬着的脚上，离脚掌 by 米的那一点到了 x，要越过冒出来的石头最低得多高：从抬脚的地方一条直线拉到石头角上，再一条直线拉到落脚的地方。
func _hump(s: int, x: float, by: float) -> float:
	if _step[s] == Vector4.INF:
		return ground.tread(x).z
	var out: float = -INF
	var a: Vector2 = Vector2(_step[s].x + by, _step[s].y)
	var b: Vector2 = Vector2(_step[s].z + by, _step[s].w)
	for c: Vector2 in _humps[s]:
		if (c.x - a.x) * (b.x - c.x) > 0.0:
			var from: Vector2 = a if (x - c.x) * (b.x - a.x) < 0.0 else b
			out = maxf(out, lerpf(from.y, c.y, clampf((x - from.x) / (c.x - from.x), 0.0, 1.0)))
	return maxf(out, ground.tread(clampf(x, minf(a.x, b.x), maxf(a.x, b.x))).z) if out > -INF else out
