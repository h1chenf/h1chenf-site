extends RefCounted
## 新老主角换着看：按 B 换过去，再按换回来。每次打开都是老的，不存盘。
## 两个人是同一副骨架、同一套动作。跟着模型换的只有两样：背着的刀贴在哪儿，和手伸到背后够刀的那四段（刀贴的地方不一样，重算过）。
##
## 这是等用户挑的时候才有的。他点了头：动捕师的 换上新身子.py 把新的顶上去，这个文件、data/new/、tools/taper/new_hero.py、test/t_look.gd 和 B 键一起拿掉。

const DIR: String = "res://hero/data/new/"
const NAMES: PackedStringArray = ["老主角", "新主角"]
const OF_MODEL: PackedStringArray = ["model", "_sk", "_body", "_holder", "_d", "_carry", "_upright"]          ## figure 里跟着模型走的那几样

var now: int = 0                     ## 看得见的是哪个：0 老的、1 新的
var want: int = 0                    ## 他要看哪个。手上的事没完就先记着
var _figure: Node3D
var _moves: RefCounted
var _kept: Array[Dictionary] = []    # 老的、新的，各自的那几样
var _slides: Array[Dictionary] = [{}, {}]        # 那四段里，刀顺着自己往上蹿多少


func _init(figure: Node3D, moves: RefCounted) -> void:
	_figure = figure
	_moves = moves
	_keep()
	var own: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + "back.json"))
	var frames: PackedFloat32Array = FileAccess.get_file_as_bytes(DIR + "back.bin.gz").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP).to_float32_array()
	var all: PackedFloat32Array = figure._d.duplicate()
	var k: int = 0
	for c: Dictionary in own["clips"]:
		var clip: Dictionary = moves.get_move(c["id"])
		assert(int(clip["n"]) == int(c["n"]))
		_slides[0][c["id"]] = clip["slide"]
		_slides[1][c["id"]] = float(c["slide"])
		for i: int in int(c["n"]) * figure._step:
			all[int(clip["start"]) * figure._step + i] = frames[k]
			k += 1
	figure.wear(DIR + "hero.glb")
	for x: MeshInstance3D in figure._sk.find_children("*", "MeshInstance3D", true, false):
		x.set_meta("new", true)              # 残石古亭认这个记号：带记号的照贴图画，别的还是一身黑影
	figure.hang(own["carry"])
	figure._d = all
	_keep()
	_put(0)


func _keep() -> void:
	var it: Dictionary = {}
	for v: String in OF_MODEL:
		it[v] = _figure.get(v)
	_kept.append(it)


## 要看另一个。
func flip() -> void:
	want = 1 - want


## 每一格问一遍。busy = 手正伸到背后够刀，刀正在拔、正在收：两个人背着的刀差着十来度，这时候换，刀会在手里跳一下，等手上的事完了再换。
func step(busy: bool) -> void:
	if want != now and not busy:
		_put(want)


func _put(k: int) -> void:
	now = k
	for i: int in 2:
		_kept[i]["model"].visible = i == k
	for v: String in OF_MODEL:
		_figure.set(v, _kept[k][v])
	for id: String in _slides[k]:
		_moves.get_move(id)["slide"] = _slides[k][id]
	_figure.again()
