extends Node
## 给没玩过的人试：跟玩家拿到的一样，从标题进来，原来的键；试玩用的键和开关都不管用。用户自己的三个档、设置、挑的那份文本都不碰；镜头的开关照用户挑的。
##
## 两种开法：
##   在这台电脑上轮流试（命令行 --guest，双击 taper/给别人试.bat）：每开一回算一个人，空的档。存档、设置、一份流水放在他自己的文件夹里：工程旁边的 给别人试/几月几日_几点几分/。
##   打成包发给别人（tools/taper/pack.sh 的“第一章”，包里带着 guest 这个记号）：一台电脑就是一个人，关了再开接着玩。存档、设置放在 exe 旁边的 试玩记录/，每开一回添一份流水，玩完把这个文件夹发回来。
## 旁边写不进去，就放进用户目录。没解压、在压缩包里直接双击的也放进用户目录（它待的地方关掉就清走），标题那页提醒他先解压。
##
## 流水记的是：几分几秒头一回走到哪、在哪儿站住了、跟谁打了多久、碎在哪、哪句提示说了几回才会、按了哪些没用的键、在哪儿按了没反应。看的是哪一步卡住人。
## 只写在这台电脑上，不联网，标题那页写着。别的文件不用替它报信：它自己每一格看一眼，不改游戏里的任何东西。

const Save: GDScript = preload("res://core/save.gd")
const Keys: GDScript = preload("res://core/keys.gd")
const Lamps: GDScript = preload("res://world/lamps.gd")
const PACKED: String = "guest"       ## 打包时给包带上的记号，写在 export_presets.cfg 的 custom_features
const ROOT: String = "给别人试"
const KEEP: String = "试玩记录"
const TELL: String = "试玩：走到哪、倒在哪会记在这台电脑上，不联网"
const LOOSE: String = "还没解压，记录留不住。先退出，解压了再玩"
const WHO: Dictionary[String, String] = {"crane": "濡墨鹤", "waver": "落壁影"}      ## foes/ 底下的文件夹 → 怎么叫
const PAGES: Dictionary[String, String] = {"title": "看标题", "options": "看设置", "pause": "停住", "map": "看地图", "gone": "切到别的窗口"}
const STILL: float = 2.5             ## 在这么几米里打转，算没动地方
const STUCK: int = 20                ## 这么多秒没动地方，记一笔
const SLOW: int = 50                 ## 一秒画不满这么多张，算卡
const END: float = 10.0              ## 残亭里走到这儿往右，就是到头了
const PLAIN: Array[Key] = [KEY_ESCAPE, KEY_F11, KEY_ALT, KEY_META, KEY_PRINT]       ## 按了不算按错的

var main: Node3D
var home: String = ""                ## 这个人的文件夹
var txt: String = "流水.txt"         ## 这一回的流水叫什么
var stays: bool = false              ## 打成包的：下回再开还是这个人
var loose: bool = false              ## 没解压，在压缩包里直接双击的
var on: bool = true                  ## 自检、拍图的时候不写盘
var told: Array[Array] = []          ## 从头到尾，一行一件事：[第几格, 第几件, 什么事]
var over: bool = false               ## 走到头了
var _when: Dictionary = {}
var _n: int = 0                      # 开了多少格
var _open: Dictionary[String, int] = {}          # 哪一页开着 → 从第几格起
var _spent: Dictionary[String, int] = {}         # 哪儿 → 待了几格，照头一回走到的先后
var _at: String = ""                 # 这会儿在哪儿
var _x: float = 0.0                  # 站住的那一点，地图上的左右；那儿叫什么
var _x_at: String = ""
var _stay: int = 0                   # 在那儿站了几格
var _stops: Array[Array] = []        # 站得久的：[几格, 在哪]
var _foe: Node3D                     # 正跟谁打
var _who: String = ""
var _since: int = 0
var _died: Dictionary[String, int] = {}          # 碎在哪、跟谁 → 几回
var _lit: PackedStringArray = []
var _knows: PackedStringArray = []
var _count: Dictionary[String, int] = {}         # 架住、擦着躲开、挨打
var _lost: Dictionary[String, int] = {}          # 没用的键 → 按了几下
var _taken: Dictionary[String, int] = {}         # 被系统拿走、游戏自己补上的键 → 几下
var _ask: Array = []                 # 刚按的点灯、上下石阶：[哪个动作, 第几格]，过几格看有没有反应
var _dud: Dictionary[String, int] = {}           # 按了没反应：在哪儿按什么 → 几下
var _slow: int = 0                   # 有几秒画不满


## 换个地方存。要赶在读设置前头。
func begin(m: Node3D, writes: bool = true, root: String = "", packed: bool = OS.has_feature(PACKED)) -> void:
	main = m
	on = writes
	stays = packed
	loose = packed and OS.has_feature("windows") and fleeting(OS.get_executable_path(), OS.get_temp_dir())
	main.args["title"] = ""              # 一定从标题进来
	_when = Time.get_datetime_dict_from_system()
	home = _own(root) if on else "user://" + ROOT
	Save.keep_in(home)
	main.settings.path = home + "/settings.json"


## 给这个人开一个文件夹。先试工程旁边（打成包的，exe 旁边），看得见，好找好删。
func _own(root: String) -> String:
	var beside: String = ProjectSettings.globalize_path("res://") if OS.has_feature("editor") else OS.get_executable_path().get_base_dir()
	var now: String = "%d月%d日_%02d点%02d分" % [_when["month"], _when["day"], _when["hour"], _when["minute"]]
	var under: String = KEEP if stays else ROOT
	var places: Array = [root] if root != "" else [beside.path_join(under), "user://" + under]
	for r: String in places.slice(1) if loose else places:
		var at: String = r if stays else _unused(r.path_join(now))
		if DirAccess.make_dir_recursive_absolute(at) != OK:
			continue
		if stays:
			txt = _unused(at.path_join("流水_" + now), ".txt").get_file()
		var f: FileAccess = FileAccess.open(at.path_join(txt) if stays else r.path_join(".gdignore"), FileAccess.WRITE)         # 有了 .gdignore，引擎导入的时候不往里看
		if f != null:
			f.close()
			return at
	return "user://" + ROOT


## 在压缩包里直接双击的，解压软件把它放进系统临时的文件夹，关掉就清走。
static func fleeting(exe: String, temp: String) -> bool:
	var at: String = exe.replace("\\", "/").to_lower()
	return at.contains("/appdata/local/temp/") or (temp != "" and at.begins_with(temp.replace("\\", "/").to_lower().trim_suffix("/") + "/"))


## 还没人用的名字：一分钟里开两回的，后头那个添上第几回。
func _unused(at: String, tail: String = "") -> String:
	var to: String = at + tail
	var n: int = 1
	while DirAccess.dir_exists_absolute(to) or FileAccess.file_exists(to):
		n += 1
		to = "%s_第%d回%s" % [at, n, tail]
	return to


## 都搭好了，开始记。
func start() -> void:
	main.picks.keep = false              # 次数从零数，不写进用户那一份
	main.picks.moves.clear()
	main.picks.count.clear()
	main.hero.died.connect(_on_died)
	main.hero.touched.connect(_on_touched)
	main.hero.parried.connect(func(_p: Vector2) -> void: _add("架住"))
	main.hero.grazed.connect(_add.bind("擦着躲开"))
	main.hero.was_hit.connect(_add.bind("挨打"))
	main.add_child(self)


func _add(what: String) -> void:
	_count[what] = _count.get(what, 0) + 1


# ---------------- 每一格看一眼 ----------------

func _physics_process(_delta: float) -> void:
	_n += 1
	_pages()
	if main.title.visible:               # 在标题上挑哪个档，就从那个档接着记：以前会的、点着的不算新的
		_knows = PackedStringArray(main.save.get("knows") if main.save.get("knows") != null else [])
		_lit = main.save.lit.duplicate()
	if _n % 60 == 0 and _n > 300 and Engine.get_frames_per_second() < SLOW:
		_slow += 1
	if main.halted():
		return
	var h: CharacterBody3D = main.hero
	var was: String = _at
	_at = main.room.place(h.position.x) if main.room.place(h.position.x) != "" else main.room.title
	if not _spent.has(_at):
		say("走到" + _at if was != "" else "在%s醒来" % _at)
	_spent[_at] = _spent.get(_at, 0) + 1
	_stand(h.position.x + main.room.origin.x)
	_fight()
	_learn()
	_asks()
	if not over and main.room_id == "pavilion" and main._beaten.has("pavilion") and h.position.x > END:
		over = true
		say("走到头了")


## 开着哪一页，合上的时候记看了多久。
func _pages() -> void:
	for id: String in PAGES:
		var up: bool = main.gone if id == "gone" else main.get(id).visible
		if up and not _open.has(id):
			_open[id] = _n
			_leave()
		elif not up and _open.has(id):
			var from: int = _open[id]
			_open.erase(id)
			say(PAGES[id] + _lasting(_n - from), from)


## 半天没动地方。打着的不算。
func _stand(x: float) -> void:
	if absf(x - _x) < STILL and _at == _x_at and _who == "":
		_stay += 1
		return
	_leave()
	_x = x
	_x_at = _at


func _leave() -> void:
	if _stay >= STUCK * 60:
		var where: String = "%s（地图上 %d 米）" % [_x_at, roundi(_x)]
		_stops.append([_stay, where])
		say("在%s站了%s" % [where, _lasting(_stay)], _n - _stay)
	_stay = 0


func _fight() -> void:
	var h: CharacterBody3D = main.hero
	if _who == "":
		for f: Node3D in main.foes():
			if f.fighting() and not h.dead:
				_leave()
				_foe = f
				_who = _name(f)
				_since = _n
				say("跟%s打起来了，他有 %d 滴血" % [_who, h.hp])
				return
	elif is_instance_valid(_foe) and _foe.dead():
		say("打倒了%s，用了%s，剩 %d 滴血" % [_who, _lasting(_n - _since), h.hp])
		_who = ""
	elif not is_instance_valid(_foe) or not _foe.fighting():         # 换了房间，或者走到它够不着的地方
		say("没跟%s打完，走开了" % _who)
		_who = ""


## 哪几样是新会的。提示没了（ui/teach.gd）也不碍事。
func _learn() -> void:
	var now: Variant = main.save.get("knows")
	if now == null or now.size() == _knows.size():
		return
	for id: String in now:
		if not id in _knows:
			_knows.append(id)
			var n: int = main.hud.teach._told.get(id, 0)
			say("会了%s（%s）" % [_hint(id), "提示写过 %d 回" % n if n > 0 else "没等提示"])


## 按了点灯、上下石阶，什么都没发生：他想在这儿做点什么，或者离得还远。正打着、正出着招的不算。
func _asks() -> void:
	if not _ask.is_empty() and _n >= _ask[1] + 3:
		if main._door < 0 and not main.hero.lighting() and not main.fighting() and main.hero.mv.is_empty():
			var what: String = "在%s按“%s”" % [_at, Keys.SAY[_ask[0]]]
			_dud[what] = _dud.get(what, 0) + 1
		_ask = []
	for a: String in ["use", "up", "down"]:
		if Input.is_action_just_pressed(a):
			_ask = [a, _n]


func _on_died() -> void:
	var where: String = _at
	var how: String = ""
	if _who != "" and is_instance_valid(_foe):
		where += "，" + _who
		how = "，跟%s打了%s，它还剩 %d%% 的血" % [_who, _lasting(_n - _since), ceili(_foe.hp / _foe.full * 100.0)]
	_who = ""
	_died[where] = _died.get(where, 0) + 1
	say("碎了，第 %d 回，在%s%s" % [main.deaths, _at, how])


## 手碰到灯了。正打着的不算，灯没理他。
func _on_touched() -> void:
	if main.fighting():
		return
	var id: String = main._lamp.id
	say(("在%s的灯跟前歇脚" if id in _lit else "点着了%s的灯") % Lamps.ALL[id]["say"])
	if not id in _lit:
		_lit.append(id)


func _input(e: InputEvent) -> void:
	if main.halted() or not e.is_pressed() or e.is_echo():
		return
	var what: String = ""
	if e is InputEventKey and not e.physical_keycode in PLAIN:
		what = Keys.say_key(e.physical_keycode)
	elif e is InputEventMouseButton:
		what = {MOUSE_BUTTON_LEFT: "鼠标左键", MOUSE_BUTTON_RIGHT: "鼠标右键"}.get(e.button_index, "")
	elif e is InputEventJoypadButton and e.button_index != JOY_BUTTON_START:
		what = "手柄 " + Keys.say_at(["b", e.button_index])
	if what != "" and not Array(Keys.actions()).any(func(a: String) -> bool: return InputMap.event_is_action(e, a)):
		_lost[what] = _lost.get(what, 0) + 1


## 他按了，系统没把“按下”那一下传过来，见 core/pad.gd 的 heard()。
func robbed(e: InputEventKey) -> void:
	var what: String = "".join([["Ctrl 加", e.ctrl_pressed], ["Shift 加", e.shift_pressed]].filter(func(a: Array) -> bool: return a[1]).map(func(a: Array) -> String: return a[0])) + Keys.say_key(e.physical_keycode)
	_taken[what] = _taken.get(what, 0) + 1


## 关掉了，不管怎么关的。
func _exit_tree() -> void:
	_leave()
	say("关掉了")


# ---------------- 写出来 ----------------

## 记一笔，当场写盘：半路崩了，前头的也在。at = 从第几格算起，不写就是这会儿。
func say(what: String, at: int = -1) -> void:
	told.append([_n if at < 0 else at, told.size(), what])
	if not on:
		return
	var f: FileAccess = FileAccess.open(home.path_join(txt), FileAccess.WRITE)
	if f != null:
		f.store_buffer(PackedByteArray([0xEF, 0xBB, 0xBF]))          # 记事本靠这三个字节认出是 UTF-8
		f.store_string(text())
		f.close()


func text() -> String:
	var o: PackedStringArray = ["《烛城》给别人试的流水，%s 版" % ProjectSettings.get_setting("application/config/version"),
		"%d 月 %d 日 %02d:%02d 开始，一共%s，%s" % [_when["month"], _when["day"], _when["hour"], _when["minute"], _lasting(_n), "走到头了" if over else "没走到头"],
		"只在这台电脑上，不联网。" + ("玩完了，把“%s”这个文件夹整个发回去就行。" % KEEP if stays else "不要了，把这个文件夹整个删掉就行。"), "", "一眼看完"]
	var broke: int = 0
	for w: String in _died:
		broke += _died[w]
	o.append("　碎了 %d 回%s%s" % [broke, "：" + _list(_died, "%s %d 回") if broke > 0 else "", "（从头算起 %d 回）" % main.deaths if main.deaths > broke else ""])
	o.append("　每个地方待了多久：" + "，".join(_spent.keys().map(func(k: String) -> String: return "%s %s" % [k, _clock(_spent[k])])))
	_stops.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	if not _stops.is_empty():
		o.append("　站住最久的：" + "，".join(_stops.slice(0, 5).map(func(a: Array) -> String: return "%s %s" % [a[1], _clock(a[0])])))
	if main.save.get("knows") != null:
		var shown: Dictionary = main.hud.teach._told
		var still: Array = shown.keys().filter(func(id: String) -> bool: return not id in _knows)
		o.append("　提示：会了 %d 样%s" % [_knows.size(), "；写过了还没会的：" + "，".join(still.map(func(id: String) -> String: return "%s%d 回" % [_hint(id), shown[id]])) if not still.is_empty() else ""])
	var n: Dictionary[String, int] = {}
	for k: String in main.picks.count:
		for w: String in ["出招", "砍中"]:
			if k.begins_with(w):
				n[w] = n.get(w, 0) + main.picks.count[k]
	o.append("　动手：出了 %d 刀，砍中 %d 下；架住 %d 回，擦着躲开 %d 回，挨了 %d 下" % [n.get("出招", 0), n.get("砍中", 0), _count.get("架住", 0), _count.get("擦着躲开", 0), _count.get("挨打", 0)])
	if not _lost.is_empty():
		o.append("　按了没用的键：" + _list(_lost, "%s %d 下"))
	if not _dud.is_empty():
		o.append("　按了没反应：" + _list(_dud, "%s %d 下"))
	if not _taken.is_empty():
		o.append("　按下那一下没传过来（多半是输入法拿去切中英文了），游戏自己补上了：" + _list(_taken, "%s %d 下"))
	var w: Vector2i = main.get_window().size
	o.append("　电脑：%s，窗口 %d×%d，一秒画不满 %d 张的有 %d 秒" % [RenderingServer.get_video_adapter_name(), w.x, w.y, SLOW, _slow])
	o.append_array(["", "从头到尾"])
	var all: Array[Array] = told.duplicate()
	all.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0] or (a[0] == b[0] and a[1] < b[1]))
	for l: Array in all:
		o.append("　%s　%s" % [_clock(l[0]), l[2]])
	return "\r\n".join(o) + "\r\n"


## 从多到少，最多写八样。
func _list(d: Dictionary, how: String) -> String:
	var all: Array = d.keys()
	all.sort_custom(func(a: String, b: String) -> bool: return d[a] > d[b])
	return "，".join(all.slice(0, 8).map(func(k: String) -> String: return how % [k, d[k]]))


func _name(f: Node3D) -> String:
	var id: String = (f.get_script() as Script).resource_path.get_base_dir().get_file()
	return WHO.get(id, id)


func _hint(id: String) -> String:
	var say_: Array = main.hud.teach.SAY.get(id, [id, [], ""])
	return "“%s”" % (say_[0] + say_[2])


func _clock(ticks: int) -> String:
	return "%d:%02d" % [ticks / 3600, ticks / 60 % 60]


func _lasting(ticks: int) -> String:
	var s: int = ticks / 60
	return " %d 分 %02d 秒" % [s / 60, s % 60] if s >= 60 else " %d 秒" % s
