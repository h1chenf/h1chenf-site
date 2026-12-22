extends RefCounted
## 每只杂兵挨打时放哪几张图（12-22 试玩版）。飞、倒地、爬起来还没有专门画，先借现成的受击、死亡图，飞出去靠整张转过去；
## 以后有了专门的动作，把这里的 [哪段, 第几帧] 换掉就行，别处不用动。
##   hit     受击那段里身子变形最大的是第几帧：砍中那一下直接跳到它，停顿里看到的就是它
##   air / down / rise   飞着、倒地、爬起来各放哪几帧，按那一段的时间平均分
##   spin    飞的时候往后翻几度；roll 爬起来时接着往同一边翻过去（木头），不写就是原路翻回来
##   pivot   绕离地多高的地方转（米）
##   time    飞多久落地（秒）；up 爬起来多久
##   lean    轻刀打歪几度
##   hover   浮在空中的：高低画死在图里（受击那几张在半空，躺着那几张在地上）。被打落的时候照抛物线算竿子该在多高，把图挪过去
##   near    浮在空中的快落地时放哪几帧：布尾要扎进地里了就往后换一张

const P: Dictionary = {
	"fushuan": {"hit": 1, "air": [["hit", 1]], "down": [["hit", 1], ["hit", 3], ["hit", 5]], "rise": [["hit", 5]],
		"spin": 180.0, "roll": true, "pivot": 0.27, "time": 0.46, "lean": 7.0},
	"jiansan": {"hit": 1, "air": [["hit", 1], ["hit", 2]], "down": [["hit", 2], ["hit", 3], ["hit", 4], ["hit", 5]], "rise": [["hit", 4], ["hit", 6]],
		"spin": 96.0, "pivot": 0.62, "time": 0.44, "lean": 9.0},
	"fulong": {"hit": 1, "air": [["hit", 1], ["hit", 2]], "down": [["hit", 2], ["hit", 3], ["hit", 4]], "rise": [["hit", 5], ["hit", 6]],
		"spin": 82.0, "pivot": 0.60, "time": 0.34, "up": 0.40, "lean": 3.0},
	"xuanwei": {"hit": 2, "air": [["hit", 2], ["hit", 3], ["hit", 4]], "near": [["knock", 3], ["knock", 4]],
		"down": [["knock", 5], ["knock", 6], ["knock", 7], ["knock", 8], ["knock", 9], ["knock", 10], ["knock", 11], ["knock", 12], ["knock", 13], ["knock", 14]],
		"rise": [["knock", 16], ["knock", 17], ["knock", 18], ["knock", 19], ["knock", 20], ["knock", 21], ["knock", 22], ["knock", 23]],
		"hover": true, "time": 0.42, "up": 0.60, "lean": 4.0},
	"qingdan": {"hit": 1, "lean": 1.6, "pivot": 0.0},
	"zhidu": {"hit": 1, "lean": 1.2, "pivot": 0.0},
}
const HIT_FRONT: int = 1            # 负笼正面挨打那段


static func of(id: String) -> Dictionary:
	return P.get(id, {"hit": 1})
