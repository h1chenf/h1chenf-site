extends RefCounted
## 吊桥、栈道上他走哪条线。照自家资产库的件一件一行，几个点，离那件的原点左右、高低多少米；房间的 line 走到这儿，把这几点接进去：
##     line = PackedVector2Array([Vector2(-20, 0)]) + Walks.over("zc_sling12", Vector2(6, 0)) + PackedVector2Array([Vector2(30, 0)])
## 别抄资产库 清单/ 里那份 line。那是从模型上量的，半米一个弯，铺成碰撞他会绊住，会从桥当中漏下去。
## 这儿的拐弯少，跟真的板面差几公分：会晃的（zc_sling_…、zc_gallery_hang）sway.gd 把他的样子贴到板上，看不出来；别的没人补，差 2 到 4 公分，up2、dn2 是一级一级的，差半级。
## 没写的是平的，走原点那么高：zc_gallery_strut、chain、gap、head、rest、hang、tail。
## 数是 tools/taper/film/walks.py 配的，模型改了、添了件再跑一遍，别手改。
## 两段坡（up、dn）别头尾直接连着，当中垫一段平的栈道：连着的话两条线叠在一起，先缓后陡的还会漏下去。

const LINES: Dictionary[String, Array] = {
	"zc_sling8": [Vector2(-4.08, 0.00), Vector2(-1.77, -0.32), Vector2(1.76, -0.32), Vector2(3.97, 0.00)],
	"zc_sling12": [Vector2(-6.20, 0.00), Vector2(-2.25, -0.58), Vector2(2.25, -0.58), Vector2(6.16, 0.00)],
	"zc_sling16": [Vector2(-8.02, 0.00), Vector2(-3.09, -0.85), Vector2(2.92, -0.85), Vector2(8.23, 0.00)],
	"zc_sling_float": [Vector2(-2.67, 0.00), Vector2(-1.00, -0.39), Vector2(0.06, -0.39), Vector2(3.90, 0.00)],
	"zc_gallery_up1": [Vector2(-2.06, 0.00), Vector2(2.21, 1.00)],
	"zc_gallery_up2": [Vector2(-2.24, 0.00), Vector2(1.98, 2.00)],
	"zc_gallery_dn1": [Vector2(-2.30, 0.00), Vector2(1.79, -1.00)],
	"zc_gallery_dn2": [Vector2(-2.36, 0.00), Vector2(2.12, -2.00)],
	"zc_gallery_rib": [Vector2(-2.31, 0.00), Vector2(-0.79, -0.08), Vector2(1.73, 0.11), Vector2(2.73, 0.00)],
	"zc_gallery_crush": [Vector2(-1.96, 0.00), Vector2(0.19, 0.66), Vector2(2.06, 0.00)],
}


## name_ 这一件的原点摆在 at，他走的线在房间里是哪几点。
static func over(name_: String, at: Vector2) -> PackedVector2Array:
	var out: PackedVector2Array = []
	for p: Vector2 in LINES[name_]:
		out.append(at + p)
	return out
