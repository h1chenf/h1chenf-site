extends RefCounted
## 图缓存：游戏里所有 PNG 都从这里拿。
##   · 解图在后台线程：prefetch()。一进某个房间，隔壁房间的图就开始慢慢解（main.gd），走到门口时早就好了。
##   · 上显存只在黑场、雨雾里：pump()。全上完了才换房间，走着、打着的时候不碰大图，画面不会猛地一顿。
##   · 同一张图只解一次、只上一次显存。换完房间调 settle()：这间和隔壁要用的一定留着，别的房间的也先留着，
##     总量过了 LIMIT_MB 才从最久没用的放起。所以死了重来、按 R 重来、走回上一个房间都不用再等图。
##   · table()：动作表这些 JSON 也只解析一次，文件改过才重读。
## 图都在有 .gdignore 的目录里，不走编辑器导入，命令行和编辑器里都是直接读 PNG。

const LIMIT_MB: float = 3000.0         # 图一共最多占这么多：显存里的 + 解好还没上的
const DIRS: PackedStringArray = ["oil/", "acts/", "loco/", "hero/"]      # 名字带路径的；别的都在 art/ 下

static var fresh: Array = []           # 刚上显存、还没画过的图：main 在黑场里各画一个点，显卡就不会等到打起来才去搬
static var late: PackedStringArray = PackedStringArray()      # 要用了还没备好、只好让画面等着现解的图。正常玩应该是空的（自检看）：有就是 rooms.gd 的 art_of 漏写了

static var _tex: Dictionary = {}       # 图名 → 上了显存的图（缺的记 null，只报一次）
static var _img: Dictionary = {}       # 图名 → 后台解好、还没上显存的
static var _task: Dictionary = {}      # 图名 → [任务号, [解好的图放这里]]
static var _queue: Dictionary = {}     # 排着队还没开始解的
static var _mb: Dictionary = {}        # 图名 → 占多少 MB
static var _used: Dictionary = {}      # 图名 → 第几次换房间时还用得着
static var _turn: int = 0
static var _json: Dictionary = {}      # 路径 → [文件什么时候存的, 解析好的表]


static func path_of(name: String) -> String:
	for d: String in DIRS:
		if name.begins_with(d):
			return "res://" + name + ".png"
	return "res://art/" + name + ".png"


## 油画房间的画层和笔触贴图要缩小着看（游戏镜头时画层 3094px 宽缩到 1920），带 mipmap 才不闪；像素图一律不要。
static func _wants_mips(n: String) -> bool:
	return n.begins_with("oil/art/painted/") or n.begins_with("oil/art/brush")


## 读一张图，变成能直接上显存的样子。在后台线程里跑，不碰上面那些表。读不到返回 null。
static func _decode(n: String) -> Image:
	var img: Image = Image.load_from_file(path_of(n))
	if img == null or img.is_empty():
		return null
	if img.get_format() == Image.FORMAT_LA8 and n.begins_with("oil/art/"):
		# 濡墨鹤和洇影的图集是灰度+透明：透明那一路编了覆盖率和离轮廓多远（oil/shaders/crane_figure.gdshader）。
		# 两字节一像素原样当 RG 图用（R = 亮度，G = 编码）：灰度+透明在不同显卡后端上通道排法不一定一样，RG 是一样的。
		img = Image.create_from_data(img.get_width(), img.get_height(), false, Image.FORMAT_RG8, img.get_data())
	elif img.get_format() == Image.FORMAT_RGB8:
		img.convert(Image.FORMAT_RGBA8)       # 显卡里反正是四字节一像素；在这里补好，上显存那一下就不用现转
	if _wants_mips(n):
		img.generate_mipmaps()
	return img


## 后台先解这些图（有了的、正在解的跳过）。hurry = 黑场里等着用，所有线程一起解；平时只占一小部分线程，不和游戏抢。
static func prefetch(names: PackedStringArray, hurry: bool = false) -> void:
	for n: String in names:
		if not (_tex.has(n) or _img.has(n) or _task.has(n) or _queue.has(n)):
			_queue[n] = true
	feed(hurry)


## 每帧调一次：解完的收掉，排队的接着解。
static func feed(hurry: bool = false) -> void:
	for n: String in _task.keys():
		if WorkerThreadPool.is_task_completed(_task[n][0]):
			_reap(n)
	var cores: int = OS.get_processor_count()
	var most: int = maxi(cores - 1, 1) if hurry else clampi(cores / 4, 1, 3)
	for n: String in _queue.keys():
		if _task.size() >= most:
			break
		_queue.erase(n)
		var box: Array = [null]
		_task[n] = [WorkerThreadPool.add_task(func() -> void: box[0] = _decode(n), hurry, "解图 " + n), box]


## 后台还有图没解完。
static func busy() -> bool:
	return not (_queue.is_empty() and _task.is_empty())


## 收一个任务（没解完就等它解完）。
static func _reap(n: String) -> void:
	WorkerThreadPool.wait_for_task_completion(_task[n][0])
	_keep_image(n, _task[n][1][0])
	_task.erase(n)


static func _keep_image(n: String, img: Image) -> void:
	_img[n] = img
	_mb[n] = float(img.get_data_size()) / 1048576.0 if img != null else 0.0


## 把这些图送上显存，这一帧最多花 ms 毫秒（至少送一张）。全在显存里了返回 true：这时换房间，一张图都不用等。
static func pump(names: PackedStringArray, ms: float) -> bool:
	prefetch(names, true)
	var t0: int = Time.get_ticks_usec()
	var all: bool = true
	for n: String in names:
		if _tex.has(n):
			continue
		if not _img.has(n):
			all = false                         # 还没解好
			continue
		if Time.get_ticks_usec() - t0 > int(ms * 1000.0):
			return false
		tex(n)
	return all


static func tex(n: String) -> Texture2D:
	if _tex.has(n):
		return _tex[n]
	if not _img.has(n):
		late.append(n)
		if _task.has(n):
			_reap(n)
		else:
			_queue.erase(n)
			_keep_image(n, _decode(n))
	var img: Image = _img[n]
	_img.erase(n)
	if img == null:
		push_error("缺图 %s，请检查工程是否完整解压" % path_of(n))
		_tex[n] = null
		return null
	_tex[n] = ImageTexture.create_from_image(img)
	fresh.append(_tex[n])
	return _tex[n]


## 换完房间收拾一次。keep = 现在这间和隔壁几间要用的。放掉的图如果还被节点用着，等节点释放时显存才真的还回去。
static func settle(keep: PackedStringArray, limit_mb: float = LIMIT_MB) -> void:
	_turn += 1
	for n: String in keep:
		_used[n] = _turn
	var total: float = 0.0
	var old: Array = []
	for n: String in _mb:
		total += float(_mb[n])
		if int(_used.get(n, 0)) < _turn:
			old.append(n)
	old.sort_custom(func(a: String, b: String) -> bool: return int(_used.get(a, 0)) < int(_used.get(b, 0)))
	for n: String in old:
		if total <= limit_mb:
			break
		total -= float(_mb[n])
		_mb.erase(n)
		_img.erase(n)
		_tex.erase(n)


## 退出前把还在后台解的图等完（不然关游戏时线程还在读文件，可能卡住退不出去）。
static func flush() -> void:
	_queue.clear()
	fresh.clear()
	for n: String in _task.keys():
		_reap(n)


static func loaded() -> PackedStringArray:
	return PackedStringArray(_tex.keys())


## 分页存的主角油画图（仓库 tools/art/blender/anim/oil_pages.py）一共有哪几张：一页两张。table = 帧表里写着 pages 的那一段。
static func paged(sheet: String, table: Dictionary) -> PackedStringArray:
	var out: PackedStringArray = PackedStringArray()
	for i: int in range((table.get("pages", []) as Array).size()):
		out.append("%s_%d" % [sheet, i])
		out.append("%s_%d_n" % [sheet, i])
	return out


## 读一张 JSON 表。同一个文件只解析一次，存过新的才重读。拿到的是大家共用的一份：只读，别往里写。没有或者坏了返回空表。
static func table(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var at: int = FileAccess.get_modified_time(path)
	if not _json.has(path) or int(_json[path][0]) != at:
		var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		_json[path] = [at, v if v is Dictionary else {}]
	return _json[path][1]
