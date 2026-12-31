extends Node
## 游戏里的声音。都是音频总监给的，脚本算出来的，没有录音。
## 每样放多大、剪断在第几秒、什么样的地方用哪种雨和脚步，都在 sfx/sfx_table.json，那是一整套对好的，别单独改哪一个。
## 地方只认样子，不认房间名：房间在 airs 里填 street、open、ledge、eaves、indoor、boards、deck、stage、shore、shore_eaves，见 rooms/room.gd。没填就没有雨。
## 挨着一大片水的填 shore，从水边的亭子跟前走过填 shore_eaves（头顶是檐口，脚下还是湿石板）：雨有一半落在水面上，石头底下的水隔几秒轻轻涌一下。合起来跟空地上一样响。
## 风、廊桥底下淌走的雨水也照地方换，跟雨走一条总线：碎了一起闷下去，他把雨调小，它们也小。灯火只有走到跟前才听得见。
## 镜头放开、整座塔露出来的时候，跟前的雨和风退远，谷里的风雨涌上来，镜头收回来它们也回来：退多少写在表里的 away，放开了几成问镜头。
## 架住、砍中、挥刀、挨打、碎掉、落地先放的是推荐的那种；挑了别的，同名盖过去就行，个数要一样。hit、swing、hurt、shatter 这几个文件夹导入时设成不压缩（compress/mode=0）。
## 主角招里的动静也照动作响：脚踩下去、滑出去、刀砍进地里、线绷紧，第几格响什么在 hero/data/cues.json，跟着动作一起重算，这边只管放哪个、放多大（表里的 limbs）。
## 怪的声音照时间表响：它的动作走到第几格响哪一声，都在表里的 foes 那一段。能架的招，亮金芒那一格有一声灯芯爆；架不住的，水先贴着地往回吸，裁缝那儿换成她的绸子。
## 不跟着动作的（金芒、断一针、八音盒走一齿）由它自己到点叫 mark，也在同一段表里。
## 总音量放小几分贝，末了挂一个硬限幅，只有两下重的叠在一起才碰得到。别挂压缩、别把限幅的门槛往下拉：打铁声的头几毫秒会被压小。

const Loop: GDScript = preload("res://core/loop.gd")
const DIR: String = "res://core/sfx/"
const HITS: Dictionary[String, int] = {"parry": 4, "cut": 5, "heavy": 3}
const RAINS: PackedStringArray = ["indoor", "street", "open", "eaves"]
const GROUNDS: PackedStringArray = ["wet", "dry", "shell", "wood"]
const PACE: PackedStringArray = ["walk_l", "walk_r", "run_l", "run_r", "land"]
const SNIPS: Dictionary[String, int] = {"first": 4, "wake": 4, "burst": 4}
const RAIN_BUS: StringName = &"雨"
const UNDER_BUS: StringName = &"黑下去"
const CLEAR: float = 20500.0         ## 低通开到这儿就等于没有
const HUSH: Vector2 = Vector2(400.0, -11.0)      ## 碎了、黑下去、只剩一点火：雨闷到多少赫兹以下、再小几分贝。别收到没有，雨声骤停留给假开场和真结局
const PAPER: Vector3 = Vector3(2400.0, -5.0, 0.4)          ## 停住那页、地图开着，外头退到一层纸后头：闷到多少赫兹以下、再小几分贝、灯火剩几成
const SHEET: int = 18                ## 退过去、回来，各用几格
const CROSS: int = 30                ## 换一种雨，两段叠几格
const DRIFT: Dictionary[String, int] = {"wind": 90, "stream": 90, "flame": 20, "valley": 150, "hall": 90, "water": CROSS}          ## 四周的声音从没有到最大，用几格。谷里的比镜头慢一点，画面先开，风后到
const FLICKER: Vector3 = Vector3(4.0, 9.0, 0.8)          ## 灯火一段才十六秒，噼啪又脆：一处放几秒到几秒就换，叠几秒。别的照 loop.gd 里写的
const OFF: int = 40                  ## 镜头一下子跳到放开的样子（醒在灯边、选好档那一幕亮起来），雨最快用这么多格退过去；镜头自己推拉都比这慢
const BURST_LATE: int = 3            ## 架崩：打铁声以后几格线才绷断
const CREW: int = 12                 ## 怪另有这么多个放声音的，不跟主角抢
const LEAP: float = 8.0              ## 怪的动作一格里往后跳过去一截，只补最后这么多格里的声音

var on: bool = true
var heard: Array[String] = []        ## 刚放过哪些，自检看这个。关着声音也记
var air: String = ""                 ## 现在是哪种地方
var hush: bool = false
var sheet: bool = false              ## 正隔着一层纸
var alone: bool = false              ## 挑中了一个档，全黑里只剩一点火
var rain_db: float = 0.0             ## 他在设置里把雨调小了几分贝
var away: float = 0.0                ## 镜头放开了几成，0 = 平时，1 = 整座塔都在里面。main 每一格照镜头填
var table: Dictionary = {}
var _snd: Dictionary[String, Array] = {}
var _last: Dictionary[String, Array] = {}
var _players: Array[AudioStreamPlayer] = []
var _i: int = 0
var _side: int = 0                   # 下一步是哪只脚
var _crew: Array[AudioStreamPlayer] = []
var _j: int = 0
var _at: Dictionary[int, Dictionary] = {}        # 每只怪上一格放到哪段动作的第几格
var _ringing: Array[Dictionary] = []             # 怪还响着的，还有主角挥刀的风声、招里那几样长的（id 是 0）
var _later: Array[Dictionary] = []   # 过几格再放的
var _rain: Dictionary[String, AudioStreamPlayer] = {}
var _amount: Dictionary[String, float] = {}      # 每种雨放着几成
var _bed: Dictionary[String, AudioStreamPlayer] = {}
var _bed_amount: Dictionary[String, float] = {}  # 风、水、灯火，放着几成
var _near: float = 0.0               # 离得最近的那团灯火，该有几成
var _steel: AudioStreamPlayer = AudioStreamPlayer.new()        # 拔刀收刀的
var _paper: AudioStreamPlayer = AudioStreamPlayer.new()        # 菜单的
var _chart: AudioStreamPlayer = AudioStreamPlayer.new()        # 地图的
var _fallen: AudioStreamPlayer = AudioStreamPlayer.new()       # 碎开时掉在地上那把刀的
var _thread: AudioStreamPlayer = AudioStreamPlayer.new()       # 剪线的
var _cross: float = 1.0 / CROSS
var _bus: int = -1
var _pass: AudioEffectLowPassFilter = AudioEffectLowPassFilter.new()
var _dull: AudioEffectLowPassFilter = AudioEffectLowPassFilter.new()
var _open: StringName = &"Master"    # 身上手边的平时走哪条总线。分路录音的脚本会换掉它
var _under: float = 0.0              # 碎了、黑下去走到几成
var _under_by: float = 1.0
var _away: float = 0.0               # 退到哪儿了
var _veil: Vector2 = Vector2(log(CLEAR), 0.0)    # 闷到哪儿了：低通开到多少（取对数，听着才匀）、小了几分贝
var _veil_to: Vector2 = _veil
var _veil_by: Vector2 = Vector2.ZERO


func _ready() -> void:
	table = JSON.parse_string(FileAccess.get_file_as_string(DIR + "sfx_table.json"))
	for k: String in HITS:
		_gather(k, "hit/%s_" % k, HITS[k])
	for k: String in table["swing"]["n"]:
		_gather("swing/" + k, "swing/%s_" % k, int(table["swing"]["n"][k]))
	for k: String in ["hurt", "shatter"]:
		for s: int in (table["step"]["wet"] as Array).size():
			_gather("%s/%d" % [k, s], "%s/%d/%s_" % [k, s, k], int(table[k]["n"]))
	for k: String in SNIPS:
		var list: Array = []
		for ear: String in ["l", "r"]:
			for i: int in SNIPS[k]:
				list.append(load("%ssnip/%s_%s_%d.wav" % [DIR, k, ear, i + 1]))
		_snd[k] = list
	for g: String in GROUNDS:
		for s: int in (table["step"][g] as Array).size():
			for how: String in PACE:
				_gather("%s/%d/%s" % [g, s, how], "step/%s/%d/%s_" % [g, s, how], int(table["step"]["n"][g][how.get_slice("_", 0)]), "ogg")
	for k: String in table["foes"]["n"]:
		_gather("foe/" + k, "foes/%s_" % k, int(table["foes"]["n"][k]), "ogg")
	for k: String in table["acts"]["n"]:
		_gather("act/" + k, "acts/%s_" % k, int(table["acts"]["n"][k]), "ogg")
	for k: String in table["limbs"]["n"]:
		_gather("limb/" + k, "limbs/%s_" % k, int(table["limbs"]["n"][k]), "ogg")
	for i: int in 12 + CREW:
		var p: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(p)
		(_players if i < 12 else _crew).append(p)
	add_child(_steel)
	add_child(_paper)
	add_child(_chart)
	var top: AudioEffectHardLimiter = AudioEffectHardLimiter.new()
	top.ceiling_db = table["master"]["limiter_ceiling_db"]
	top.pre_gain_db = table["master"]["db"]                  # 总线自己的音量排在限幅后头，在那儿减的话，单独一下重的也会先碰顶
	AudioServer.add_bus_effect(0, top)
	_bus = AudioServer.bus_count
	AudioServer.add_bus(_bus)
	AudioServer.set_bus_name(_bus, RAIN_BUS)
	_pass.cutoff_hz = CLEAR
	AudioServer.add_bus_effect(_bus, _pass)
	AudioServer.add_bus(_bus + 1)
	AudioServer.set_bus_name(_bus + 1, UNDER_BUS)
	AudioServer.add_bus_effect(_bus + 1, _dull)
	_fallen.bus = UNDER_BUS
	add_child(_fallen)
	add_child(_thread)
	for k: String in RAINS:
		_rain[k] = _round("rain/" + k, RAIN_BUS)
		_amount[k] = 0.0
	for k: String in table["beds"]:
		_bed[k] = _round("around/" + k, &"Master" if k == "flame" else RAIN_BUS)          # 屋里那条总线整个小下去一截，灯火就在屋里，不能跟着小
		_bed_amount[k] = 0.0
	_bed["flame"].stay = Vector2(FLICKER.x, FLICKER.y)
	_bed["flame"].over = FLICKER.z


## 头尾接得上、一直放着的。隔一阵自己换到别处接着放，不会听出在转圈。
func _round(path: String, bus: StringName) -> AudioStreamPlayer:
	var s: AudioStreamOggVorbis = load("%s%s.ogg" % [DIR, path])
	s.loop = true
	var p: AudioStreamPlayer = Loop.new()
	p.stream = s
	p.bus = bus
	add_child(p)
	return p


func _gather(k: String, from: String, n: int, ext: String = "wav") -> void:
	var list: Array = []
	for i: int in n:
		list.append(load("%s%s%d.%s" % [DIR, from, i + 1, ext]))
	_snd[k] = list


## 每个物理帧走一格。慢镜、停住的时候雨照样下。
func step() -> void:
	for d: Dictionary in _later:
		d["wait"] -= 1
		if d["wait"] < 0:                   # 放进来的那一格自己也走到这儿，不算
			(d["go"] as Callable).call()
	_later = _later.filter(func(d: Dictionary) -> bool: return d["wait"] >= 0)
	_fade()
	_veil.x = move_toward(_veil.x, _veil_to.x, _veil_by.x)
	_veil.y = move_toward(_veil.y, _veil_to.y, _veil_by.y)
	var off: Dictionary = table["away"]
	_away = move_toward(_away, away, 1.0 / OFF)
	var hz: float = minf(_veil.x, lerpf(log(CLEAR), log(off["lowpass_hz"]), _away))
	_pass.cutoff_hz = exp(hz)
	AudioServer.set_bus_effect_enabled(_bus, 0, hz < log(CLEAR) - 0.001)
	AudioServer.set_bus_volume_db(_bus, _veil.y + rain_db + off["rain_db"] * _away)
	_under = move_toward(_under, float(hush), _under_by)
	_dull.cutoff_hz = exp(lerpf(log(CLEAR), log(HUSH.x), _under))
	AudioServer.set_bus_volume_db(_bus + 1, HUSH.y * _under)
	if _under >= 1.0:                       # 全黑了就断：再过两格是剪断的那一下，极轻，前头不留东西
		_fallen.stop()
		for p: AudioStreamPlayer in _players:
			if p.bus == UNDER_BUS:
				p.stop()
	var want: String = _place().get("rain", "")
	for k: String in RAINS:
		_amount[k] = move_toward(_amount[k], float(k == want), _cross)
		_rain[k].keep(table["rain"]["db"], sqrt(_amount[k]), on)                          # 两段雨互不相干，这么叠着换，听着一直一样大
	var beds: Dictionary = _place().get("beds", {})
	for k: String in _bed:
		var to: float = db_to_linear(beds[k]) if beds.has(k) else 0.0
		if k == "flame":
			to = 0.0 if hush else 1.0 if alone else _near * db_to_linear(beds.get(k, 0.0)) * (PAPER.z if sheet else 1.0)          # 屋里静，同样一团火听着响得多，得收一截
		elif k == "valley":
			to = away if beds.has("wind") else 0.0                    # 听得见风的地方才看得出去；屋里、巷子里镜头拉远一点，外头不变
		_bed_amount[k] = move_toward(_bed_amount[k], to, 1.0 / DRIFT[k])
		_bed[k].keep(table["beds"][k]["db"], _bed_amount[k], on)


func _place() -> Dictionary:
	return table["places"].get(air, {})


## 他在设置里调的，0 到 10，10 就是对好的那么大。总音量在限幅后头减，不改别的。
func set_loud(all: int, rain: int) -> void:
	AudioServer.set_bus_volume_db(0, _db(all))
	AudioServer.set_bus_mute(0, all <= 0)
	rain_db = _db(rain)


static func _db(n: int) -> float:
	return maxf(linear_to_db(pow(clampf(n / 10.0, 0.0, 1.0), 2.0)), -80.0)


## 走到哪种地方了，用几格换过去。
func enter(place: String, frames: int = CROSS) -> void:
	if place == air:
		return
	air = place
	_cross = 1.0 / frames
	_aim(frames)


## 离最近的灯火几米远，没有就是 INF。走到跟前听得见它烧着，远一点就没了。
func warm(away: float) -> void:
	var f: Dictionary = table["beds"]["flame"]
	_near = pow(clampf(inverse_lerp(f["far_m"], f["near_m"], away), 0.0, 1.0), 2.0)


## 碎了：雨闷下去；放开：慢慢回来。还没响完的也跟着闷：披着大衣散开的尾巴、最后一脚溅起来的水，都长到盖得住剪线。
func veil(down: bool, frames: int) -> void:
	hush = down
	_under_by = 1.0 / maxf(frames, 1.0)
	if down:
		for p: AudioStreamPlayer in _players:
			p.bus = UNDER_BUS
	_aim(frames)


## 停住那页、地图开着：外头的声音退到一层纸后头，合上再回来。标题和设置不用：标题就是要听雨，设置里他正拖着雨声，得听见真有多大。
func behind(on: bool) -> void:
	if on == sheet:
		return
	sheet = on
	_aim(SHEET)


## 选档那一页挑中了一个：别的灯灭了，全黑里只剩一点火。雨跟着闷下去，那点火就在耳朵边上；那一幕亮起来，雨再回来。
func only_flame(on: bool, frames: int) -> void:
	if on == alone:
		return
	alone = on
	_aim(frames)


func _aim(frames: int) -> void:
	var at: Dictionary = _place()
	var hz: float = at.get("lowpass_hz", CLEAR)
	var db: float = at.get("rain_db", 0.0)
	if sheet:
		hz = minf(hz, PAPER.x)
		db += PAPER.y
	if hush or alone:
		hz = minf(hz, HUSH.x)
		db = minf(db, HUSH.y)
	_veil_to = Vector2(log(hz), db)
	_veil_by = (_veil_to - _veil).abs() / maxf(frames, 1.0)


## 碰上的那一下：架住 parry、轻刀砍中 cut、重刀砍中 heavy。刀停在那儿了，挥过来的风声几格里收掉，不然正好盖在打铁声、砍中声上头：
## 自己这一刀的一定收；架住的，怪那一刀的也收（换了动作的本来就收，裁缝架住了还接着跳，得在这儿收）。
func play(k: String) -> void:
	var met: Array = table["foes"]["fade_met"] if k == "parry" else []
	_let_go(func(r: Dictionary) -> bool: return r["k"] == "swing" or r["id"] != 0 and r["k"] in met)
	_put(k, _fresh(k), table["hit"][k], _pitch("hit"))


## 挥刀。风声先起来，最响的一刻要落在能砍中人的第一格上，所以提前 swing_lead 格放；提前不了那么多的，跳过开头 skip 格。
func swing(heavy: bool, skip: int = 0) -> void:
	var k: String = "swing/" + ("heavy" if heavy else "light")
	var db: float = table["swing"]["db"]
	var p: AudioStreamPlayer = _put(k, _fresh(k), db, _pitch("swing"), float(skip) / Engine.physics_ticks_per_second)
	if p != null:
		_ringing.append({"on": p, "id": 0, "turn": 0, "k": "swing", "db": db, "fade": -1})


func swing_lead(heavy: bool) -> int:
	return roundi(float(table["swing"]["peak_at"]["heavy" if heavy else "light"]) * Engine.physics_ticks_per_second)


## 自己挨打，shell = 壳的第几段。架崩的那一下晚几格、小一点，不然盖着打铁声发闷；要了命的那一下也小一点，让碎掉的声音出来。
func hurt(shell: int, broke: bool, fatal: bool) -> void:
	var h: Dictionary = table["hurt"]
	var db: float = float(h["db"]) + (float(h["guard_break"]["db"]) if broke else 0.0) + (float(h["fatal_db"]) if fatal else 0.0)
	var k: String = "hurt/%d" % shell
	_after(roundi(float(h["guard_break"]["late"]) * Engine.physics_ticks_per_second) if broke else 0, func() -> void: _put(k, _fresh(k), db, _pitch("hurt")))


## 碎了。shell 是碎之前身上那一段。
func shatter(shell: int) -> void:
	var k: String = "shatter/%d" % shell
	_put(k, _fresh(k), table["shatter"]["db"], _pitch("shatter"))


## 碎开时掉下来的刀磕着地了。hard = 碰着地的那一头往下多快（米每秒），越快越响；flat = 刀已经躺平，是整条拍下去，不是一头磕上去。
## 刀就一把，拍下去那声顶掉前头磕的那声：一挨平，铁就哑了。也跟着闷下去；全黑以后才碰着地的不响。
func fell(hard: float, flat: bool) -> void:
	if _under >= 1.0:
		return
	var f: Dictionary = table["limbs"]["fell"]
	cue("flat" if flat else "knock", 0, minf(f["db_per_10x"] * log(hard / f["at_mps"]) / log(10.0), f["most_db"]), _fallen)


## 身上、手边别的动静：raise 刀举起来架着、dash 影穿、graze 擦着刀躲开、jump 起跳、window 翻窗、light 灯点着、sway 灯火晃一下、gasp 点不着、
## sew 黑屏里血条上缝一块，盖上去、三针收紧。dash 和 jump 分壳，shell = 第几段；sew 分料子，0 粗布、1 皮子、2 大衣；别的不分。
func act(k: String, shell: int = -1, more: float = 0.0) -> void:
	_act(k if shell < 0 else "%s_%d" % [k, shell], null, more)


## 招里头、站在原地那几段里的动静，动作走到那一格 hero.gd 来叫。more = 再大小几分贝。
##   walk、run、land  脚踩下去，就是走路跑步那几套       jump  离地
##   skid、slip  脚贴着地滑一长道、蹭一下                 slam  断岳那一刀砍进地里：都分脚底下是什么地，壳越厚越响
##   ram  回针拿肩膀撞上去                               rise  碎了再醒，从地上站起来，分壳
##   fling、whirl、yank、catch  飞梭：脱手、抡一圈、拽回来、接住       taut、tug  穿针：线绷紧、猛地一拽
##   knock、flat  碎开时掉下来的刀：一头磕上去、整条拍下去，由 fell() 来叫，带着它自己那个放声音的
func cue(k: String, shell: int, more: float = 0.0, own: AudioStreamPlayer = null) -> void:
	if k in ["walk", "run", "land"]:
		tread(shell, k == "run", k == "land", more)
		return
	if k == "jump":
		act(k, shell, more)
		return
	var l: Dictionary = table["limbs"]
	var by: Dictionary = l["by"][k]
	var row: Array = by.get(_place().get("step", "dry"), by.values()[0])
	var e: Array = row[mini(shell, row.size() - 1)]
	var db: float = float(e[1]) + more
	var p: AudioStreamPlayer = _put("limb/" + str(e[0]), _fresh("limb/" + str(e[0])), db, _pitch("limbs"), 0.0, own)
	if p != null and k in l["fade"]:
		_ringing.append({"on": p, "id": 0, "turn": 0, "k": k, "db": db, "fade": -1})


## 主角手上这一段停了、换成别的：滑步、抡着的刀、绷着的线、起身，还在响的几格收掉。
func drop() -> void:
	_let_go(func(r: Dictionary) -> bool: return r["id"] == 0 and r["k"] != "swing")


## 拔刀收刀：draw 没人催、慢慢拔，quick 一把抽出来，sheathe 收回背上。刀就一把，后一声顶掉前一声；写空的就是手松开了，不拔了。
func blade(k: String) -> void:
	if k == "":
		_steel.stop()
	else:
		_act(k, _steel)


## 慢慢拔，手搭上刀柄之前有一段抓背带的，要提前这么多格放。
func draw_lead() -> int:
	return roundi(float(table["acts"]["lead"]["draw"]) * Engine.physics_ticks_per_second)


## 菜单：open 打开、move 换一个、press 定了、back 退回去；选档那三扇窗：kindle 空的那扇里灯点上、out 清掉一个灯灭了、ember 只剩一点火挪过来。
## 后一声顶掉前一声，按一下带出好几样来，听见的只有最后那样。
func menu(k: String) -> void:
	_act("menu_" + k, _paper)


## 地图那张白蜡纸，比菜单大一张：open 摊开、wide 整张铺开、turn 凑近一处、back 合上。后一声顶掉前一声，摊到一半反悔也收得住。
## 不跟菜单合用一个：刚铺开就换地区，轻轻那一下（menu 的 move）不该把还没落定的纸声掐断。
func chart(k: String) -> void:
	_act("map_" + k, _chart)


func _act(k: String, p: AudioStreamPlayer = null, more: float = 0.0) -> void:
	_put("act/" + k, _fresh("act/" + k), float(table["acts"]["db"][k]) + more, _pitch("acts"), 0.0, p)


func _pitch(k: String) -> float:
	var j: float = table[k]["pitch"]
	return 1.0 + randf_range(-j, j)


## 一只脚沾地。shell = 壳的第几段；land = 跳下来落地，不分左右脚；more = 再大小几分贝。左右脚轮着来，同一个声音不连着放两次。
func tread(shell: int, run: bool, land: bool, more: float = 0.0) -> void:
	var g: String = _place().get("step", "dry")
	var row: Array = table["step"]["land"][g] if land else table["step"][g]
	if not land:
		_side = 1 - _side
	var k: String = "%s/%d/%s" % [g, shell, "land" if land else ("run_" if run else "walk_") + "lr"[_side]]
	var j: Dictionary = table["step"]["jitter"]
	_put(k, _fresh(k), float(row[shell]) + more + randf_range(-j["db"], j["db"]), 1.0 + randf_range(-j["pitch"], j["pitch"]))


## 剪线：first 头一次碎、wake 以后每次碎、burst 架刀被打崩。wait = 过几格再放。
func snip(k: String, wait: int = 0) -> void:
	_after(wait, func() -> void: _put(k, _fresh(k), table["snip"][k]["db"], 1.0, 0.0, _thread))


func _after(wait: int, go: Callable) -> void:
	if wait <= 0:
		go.call()
	else:
		_later.append({"wait": wait, "go": go})


## 架刀被打崩：铁还是撞上了，紧跟着线绷断。
func burst() -> void:
	play("parry")
	snip("burst", BURST_LATE)


## 剪断的那一刻在文件的第几格，要提前这么多开始放。
func lead(k: String) -> int:
	return roundi(float(table["snip"][k]["cut_at"]) * Engine.physics_ticks_per_second)


## 随便挑一个，最近放过的那一半先不挑：跑着的时候一只脚一分钟踩一百下，来回就那两个，听得出来。
func _fresh(k: String) -> AudioStream:
	var was: Array = _last.get_or_add(k, [])
	var i: int = range(_snd[k].size()).filter(func(j: int) -> bool: return not j in was).pick_random()
	was.append(i)
	if was.size() > _snd[k].size() >> 1:
		was.pop_front()
	return _snd[k][i]


func _put(k: String, s: AudioStream, db: float, pitch: float, from: float = 0.0, p: AudioStreamPlayer = null) -> AudioStreamPlayer:
	heard.append(k)
	if heard.size() > 64:
		heard.pop_front()
	if not on:
		return null
	if p == null:
		_i = (_i + 1) % _players.size()
		p = _players[_i]
		p.bus = _open
	_ringing = _ringing.filter(func(r: Dictionary) -> bool: return r["on"] != p)          # 这个播放器换了东西放，原来那声不用再管
	p.stream = s
	p.volume_db = db
	p.pitch_scale = pitch
	p.play(from)
	return p


# ---------------- 怪 ----------------

## 每走一格看一遍：每只怪在哪段动作的第几格，响表上那一格的。慢镜、顿住的时候动作慢了，声音跟着晚，不会抢先。
## 一段没放完就换了（被架住、被打断），这一段里的声音几格收掉；自己放完的，尾巴让它响完。碎了、黑下去的时候全收掉。
func follow(foes: Array[Node]) -> void:
	var f: Dictionary = table["foes"]
	var now: Dictionary[int, Dictionary] = {}
	for foe: Node3D in foes:
		var c: Dictionary = foe.cue()
		if c.is_empty():
			continue
		var id: int = foe.get_instance_id()
		var s: Dictionary = _at.get(id, {"clip": "", "t": -1.0, "n": 0.0, "turn": 0, "bead": randf_range(20.0, 130.0)})
		now[id] = s
		if c["clip"] != s["clip"]:
			var cut: bool = s["t"] < s["n"] - 3.0
			_let_go(func(r: Dictionary) -> bool: return r["id"] == id and (r["k"] in f["fade_always"] or cut and r["turn"] == s["turn"] and not r["k"] in f["fade_never"]))
			s["turn"] += 1
			s["t"] = _before(c["t"])
		elif c["t"] < s["t"]:
			s["t"] = _before(c["t"])            # 一圈放完，又从头来
		else:
			s["t"] = maxf(s["t"], c["t"] - LEAP)
		if not hush:
			for e: Array in f[c["who"]].get(c["clip"], []):
				if e[0] > s["t"] and e[0] <= c["t"]:
					_ring(foe, s["turn"], e)
			if f["bead"].has(c["clip"]):        # 站着、挂着，喙尖隔一阵滴一滴墨，腿发抖的时候滴得密。第三样写的是别的声音：裁缝等着的时候，绸子蹭绸子
				var b: Array = f["bead"][c["clip"]]
				s["bead"] = minf(s["bead"], b[1]) - 1.0
				if s["bead"] <= 0.0:
					s["bead"] = randf_range(b[0], b[1])
					_ring(foe, s["turn"], [0, b[2] if b.size() > 2 else "bead"])
		s.merge(c, true)
	_at = now
	_let_go(func(r: Dictionary) -> bool: return hush or r["id"] != 0 and not now.has(r["id"]))


## 这段动作刚接到第 t 格，前一格算第几格。从头放的，第 0 格上的也响；从半当中接进来的，前头的早过去了，不补，不然一股脑全响。
static func _before(t: float) -> float:
	return -1.0 if t < 3.0 else t - 1.0


## 不在固定哪一格的，那一刻叫一声：从半空摔到地上、刃尖亮金芒。表里头一个数是再等几格。
func mark(foe: Node3D, what: String) -> void:
	var id: int = foe.get_instance_id()
	for e: Array in table["foes"][foe.cue()["who"]][what]:
		_after(int(e[0]), func() -> void:
			if is_instance_id_valid(id):              # 等的那几格里可能已经换了房间
				_ring(instance_from_id(id), -1, e))


## e 是表里的一项：[第几格, 哪一样, 再大小几分贝]。离得远小一点。
func _ring(foe: Node3D, turn: int, e: Array) -> void:
	var f: Dictionary = table["foes"]
	var far: float = (absf(foe.position.x - foe.player.position.x) - f["far"]["from_m"]) * f["far"]["db_per_m"]
	var db: float = f["db"][e[1]] + (e[2] if e.size() > 2 else 0.0) + clampf(far, f["far"]["most_db"], 0.0)
	_j = (_j + 1) % CREW
	var p: AudioStreamPlayer = _crew[_j]
	_put("foe/" + str(e[1]), _fresh("foe/" + str(e[1])), db, _pitch("foes"), 0.0, p)
	_ringing.append({"on": p, "id": foe.get_instance_id(), "turn": turn, "k": e[1], "db": db, "fade": -1})


func _let_go(which: Callable) -> void:
	for r: Dictionary in _ringing:
		if r["fade"] < 0 and which.call(r):
			r["fade"] = int(table["foes"]["fade_ticks"])


func _fade() -> void:
	for r: Dictionary in _ringing:
		if r["fade"] > 0:
			r["fade"] -= 1
			r["on"].volume_db = r["db"] + linear_to_db(r["fade"] / float(table["foes"]["fade_ticks"]))
			if r["fade"] == 0:
				r["on"].stop()
	_ringing = _ringing.filter(func(r: Dictionary) -> bool: return r["on"].playing)
