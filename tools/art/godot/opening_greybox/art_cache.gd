extends RefCounted
## 图缓存（12-16 分段用，见 rooms.gd）：
##   · 同一张图只解一次、只上一次显存；相邻房间共用的通长图（崖边路长图、路面、苔草、松枝）换房间时不重读。
##   · 主角走近出口时 prefetch() 在后台线程先把下一个房间的 PNG 解好，黑场里只剩上显存那一下。
##   · 换完房间 keep_only() 放掉新房间用不到的图：旧房间的节点一释放，这些图的显存就还回去。
## art/ 下有 .gdignore，不走编辑器导入，命令行和编辑器里都直接读 PNG（和原来 level.gd 的 load_tex 一样）。

static var _tex: Dictionary = {}       # 图名 → ImageTexture（现在这个房间在用的）
static var _img: Dictionary = {}       # 图名 → 后台线程解好、还没上显存的 Image
static var _task: Dictionary = {}      # 图名 → WorkerThreadPool 任务号
static var _lock: Mutex = Mutex.new()


static func path_of(name: String) -> String:
	return "res://art/" + name + ".png"


## 后台先解这些图（已经在显存里或正在解的跳过）。
static func prefetch(names: PackedStringArray) -> void:
	for n: String in names:
		if _tex.has(n) or _task.has(n) or _img.has(n):
			continue
		_task[n] = WorkerThreadPool.add_task(func() -> void: _decode(n), false, "解图 " + n)


static func _decode(n: String) -> void:
	var img: Image = Image.load_from_file(path_of(n))
	_lock.lock()
	_img[n] = img
	_lock.unlock()


## 这些图后台都解完了没有（解完的顺手收掉任务）。
static func is_ready(names: PackedStringArray) -> bool:
	var ok: bool = true
	for n: String in names:
		if not _task.has(n):
			continue
		if WorkerThreadPool.is_task_completed(_task[n]):
			WorkerThreadPool.wait_for_task_completion(_task[n])
			_task.erase(n)
		else:
			ok = false
	return ok


static func tex(n: String) -> Texture2D:
	if _tex.has(n):
		return _tex[n]
	if _task.has(n):
		WorkerThreadPool.wait_for_task_completion(_task[n])
		_task.erase(n)
	_lock.lock()
	var img: Image = _img.get(n)
	_img.erase(n)
	_lock.unlock()
	if img == null or img.is_empty():
		img = Image.load_from_file(path_of(n))
	if img == null or img.is_empty():
		push_error("缺图 art/%s.png，请检查工程是否完整解压" % n)
		return null
	var t: ImageTexture = ImageTexture.create_from_image(img)
	_tex[n] = t
	return t


## 只留这些图，其余的从缓存里放掉（还被节点用着的，等节点释放时显存才还）。
static func keep_only(names: PackedStringArray) -> void:
	for n: String in _tex.keys():
		if not names.has(n):
			_tex.erase(n)


## 退出前把还在后台解的图等完（不然关游戏时线程还在读文件，可能卡住退不出去）。
static func flush() -> void:
	for n: String in _task.keys():
		WorkerThreadPool.wait_for_task_completion(_task[n])
	_task.clear()
	_lock.lock()
	_img.clear()
	_lock.unlock()


static func loaded() -> PackedStringArray:
	return PackedStringArray(_tex.keys())
