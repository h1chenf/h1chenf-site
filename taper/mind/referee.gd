extends RefCounted
## 裁判：公平的底线。哪个 BOSS 都过这一道，脑子再聪明也不许越过去。
##
## 规矩（制作人 12-25 定的）：每一刀到的时候，主角至少还有一条看得清的活路。
##   both  这一刀碰到人之前，架刀和影穿都已经能再用了。教人的那一幕、平常的刀用这一条。
##   one   能破这一刀的办法里，至少有一个已经能用了（金芒：架或者闪；红光、投技：只能闪）。
##         她“换题”的时候用这一条：他刚把影穿用掉，这一刀可以不等影穿缓过来，但必须是架得住的。
##   看得清：冲着他的习惯去的招，从抬手到碰到人不少于 see 格（mind.gd 的旋钮）。
## 脑子挑招前先问这里来不来得及（来不及的招不挑），身子出招时照 mind.wait_for() / mind.tell_for() 把起手拉长。
## 这里只管算，和把每一刀记下来备查。
##
## 记账（tally），自检和假人都看它：
##   sent        出了几刀
##   unfair      出手那一刻就算得出，到的时候他一条路都没有。该是 0；不是 0，要么脑子、身子写错了，
##               要么这个 BOSS 的身子没写 tell()、又有拉不长的快招
##   short       答应了要让人看清的招，抬手到碰到人比 see 短
##   hit         砍中他几刀
##   hit_unfair  其中出手时就没留路的
##   hit_spent   其中出手时路是留了的，挨刀那一刻他手里一条都没有：他自己后来把它用掉了
##               （比如影穿里乱按架刀，一出来空架一下）。剩下的就是路在手里、没按或者按早按晚了

const KEEP: int = 40

var eyes: RefCounted
var tally: Dictionary = {"sent": 0, "unfair": 0, "short": 0, "hit": 0, "hit_unfair": 0, "hit_spent": 0}
var log: Array = []                          # 最近 KEEP 刀，新的在后
var _open: Dictionary = {}                   # 已经出手、还没了结的那一刀


func _init(e: RefCounted) -> void:
	eyes = e


## 这种刀，主角有哪几条路。
static func outs(kind: String) -> PackedStringArray:
	return PackedStringArray(["parry", "dodge"]) if kind == "gold" else PackedStringArray(["dodge"])


## 这条路再过几格才能用；被封着的算用不了。
func _in(o: String) -> float:
	if eyes.shut(o):
		return 1.0e9
	return eyes.parry_in() if o == "parry" else eyes.dodge_in()


## 这种刀，最早再过几格才许碰到人。
func ready(kind: String, mode: String) -> float:
	if eyes.hero() == null:
		return 0.0
	var both: float = maxf(maxf(eyes.parry_in(), eyes.dodge_in()), eyes.safe_for())
	if mode != "one":
		return both
	var best: float = 1.0e9
	for o: String in outs(kind):
		best = minf(best, _in(o))
	return both if best >= 1.0e9 else maxf(best, eyes.safe_for())


## 出手了：tell 格以后碰到人。why = 冲着他哪个习惯去的（空 = 平常的一刀），see = 答应让他看清的格数。
func sent(m: String, kind: String, why: String, tell: float, see: float) -> void:
	if kind == "none" or not eyes.ok():
		_open = {}
		return
	tally["sent"] += 1
	var way: String = ""
	if eyes.safe_for() >= tell:
		way = "safe"
	else:
		for o: String in outs(kind):
			if _in(o) <= tell + 0.5:
				way = o
				break
	_open = {"m": m, "kind": kind, "why": why, "tell": tell, "way": way, "end": ""}
	if way == "":
		tally["unfair"] += 1
	if see > 0.0 and tell < see - 0.5:
		tally["short"] += 1
	log.append(_open)
	while log.size() > KEEP:
		log.pop_front()


## 她的刀砍中他了：这一刀算谁的。
func hit() -> void:
	tally["hit"] += 1
	if _open.is_empty() or _open["end"] != "":
		return
	var q: Dictionary = _open
	if q["way"] == "":
		tally["hit_unfair"] += 1
		q["end"] = "unfair"
		return
	q["end"] = "slow"
	for o: String in outs(str(q["kind"])):
		if _in(o) <= 0.0:
			return
	tally["hit_spent"] += 1
	q["end"] = "spent"


## 给日志用的一行。
func line() -> String:
	return "出了 %d 刀，出手时没留路的 %d，预兆不够长的 %d；砍中他 %d 刀，其中没留路的 %d、他自己把路用掉的 %d" % [
		tally["sent"], tally["unfair"], tally["short"], tally["hit"], tally["hit_unfair"], tally["hit_spent"]]
