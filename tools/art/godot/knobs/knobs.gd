class_name Knobs
extends RefCounted
## 四个钮，每个钮几档；底子里的高精像素再分三种密度。改档名、加档只动这里。

const NAMES := {
	base = ["打光 3D", "高精像素"],
	dense = ["主角 60 像素高", "主角 90 像素高", "主角 120 像素高"],
	line = ["没有", "只在灯边和刀口", "铺满"],
	color = ["几乎无色", "一个地方一个主色"],
	body = ["照常受光", "压成三档明暗", "剪影加边光"],
}
const TITLE := {base = "底子", dense = "密度", line = "线", color = "颜色", body = "人物"}
const ORDER := ["base", "dense", "line", "color", "body"]
## 没守住画面规范的，屏幕上明着写。数是 gates.py 和 main.gd --clear 量的
const FAIL := {line = {2: "铺满没守住规范：桥右头那片蜡根，给眼睛歇的地方只剩两成（规范要一半）"}}
const LOW := [360, 540, 720]            ## 三种密度的画面各多少像素高：人占画面六分之一上下

## 现成的几组，当起点
const START := [
	{name = "现在的打光 3D", set = [0, 1, 0, 0, 0]},
	{name = "打光 3D，灯边有线", set = [0, 1, 1, 1, 1]},
	{name = "高精像素", set = [1, 1, 0, 1, 1]},
	{name = "高精像素，灯边有线", set = [1, 2, 1, 1, 2]},
]

var base := 0
var dense := 1
var line := 0
var color := 0
var body := 0


func take(v: Array) -> void:
	for i in ORDER.size():
		set(ORDER[i], clampi(int(v[i]), 0, NAMES[ORDER[i]].size() - 1))


func give() -> Array:
	return ORDER.map(func(k: String) -> int: return get(k))


func turn(k: String) -> void:
	set(k, (int(get(k)) + 1) % NAMES[k].size())


func low() -> int:
	return LOW[dense] if base == 1 else 0


## 写成一行话，也是存进文本文件的样子
func say() -> String:
	var o := PackedStringArray()
	for k: String in ORDER:
		if k != "dense" or base == 1:
			o.append("%s：%s" % [TITLE[k], NAMES[k][get(k)]])
	return "，".join(o)
