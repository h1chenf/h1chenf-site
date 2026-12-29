extends RefCounted
## 拿假人打濡墨鹤（假人怎么打见 bot.gd）。先是不还手的四种，前半场、后半场各打一段，血当场补回去，只数挨了几刀：
## 照趋势查，不照死数查，换随机种子也该过（命令行加 --seed=7；加 --trace 印每一段的数）。旧试玩版的 oil/crane_bot.gd 量出来的趋势一样。
## 再是会还手的，从进门照面打到鹤化成墨，几场下来跪折、上檐、扎住、斩颈都得出来过。手熟的说不定趁头一次跪折就一口气斩颈，
## 看不到它上檐，所以还要手生的。架住、连踢不在这里查：砍得准的假人整场都用不着，t_crane.gd 里单查过了。

const Bot: GDScript = preload("res://test/bot.gd")
const KINDS: PackedStringArray = ["through", "parry", "jump", "mix"]
const SECS: int = 40
const FIGHTS: PackedStringArray = ["fight", "poke", "poke"]       ## 手熟的一场、手生的两场

var t: Node
var m: Node3D
var h: CharacterBody3D
var c: Node3D
var _seed: int = 1
var _drawn: Dictionary[String, bool] = {}        # 开打之前就画过的材质
var _late: Dictionary[String, bool] = {}         # 打到一半才冒出来的


func run(test: Node) -> void:
	t = test
	m = t.main
	h = m.hero
	_seed = int(m.args.get("seed", "1"))
	m.enter_room("crane")
	var took: Dictionary[String, Array] = {}
	var did: Dictionary[String, int] = {}
	var unfair: int = 0
	var jump_read: int = 0
	for kind: String in KINDS:
		took[kind] = await _bout(kind, did)
		unfair += int(c.mind.ref.tally["unfair"])
		if kind == "jump":
			jump_read = int(c.mind.reads.get("jump", 0))
	t.ok(unfair == 0, "出手时没留活路的刀，一刀都没有", unfair)
	t.ok(["dianmo", "tuobi", "hebu", "turn", "walk"].all(func(k: String) -> bool: return did.get(k, 0) > 0), "地上的三招、回身、走近都用上了", did)
	t.ok(took["mix"][0] + took["mix"][1] <= 2, "看招换办法的，不吃亏", took["mix"])
	t.ok(took["parry"][0] + took["parry"][1] >= 6, "什么来了都架的，吃亏", took["parry"])
	t.ok(took["jump"][0] + took["jump"][1] >= 6, "什么来了都跳的，吃亏", took["jump"])
	t.ok(jump_read > 0, "半血以后它认得出他老在跳", jump_read)

	var all: Dictionary[String, int] = {}
	for i: int in FIGHTS.size():
		var r: Dictionary = await _fight(FIGHTS[i], _seed * 10 + i)
		t.ok(r["won"] and r["secs"] > 12.0 and r["secs"] < 120.0, "第 %d 场：从照面打到它化成墨" % (i + 1), r)
		for k: String in r["stats"]:
			all[k] = all.get(k, 0) + int(r["stats"][k])
	t.ok(all["kneel"] >= FIGHTS.size() and all["xuanzhen"] > 0 and all["stuck"] > 0 and all["executed"] == FIGHTS.size(),
		"跪折、上檐、扎住、斩颈，几场下来都有", all)
	t.ok(_late.is_empty(), "打到一半才用上的材质，开头都先画过（look/warm.gd），不会卡一下", _late.keys())
	m.enter_room("grey")
	await t.put(0.0)


## 同一只鹤，前半场、后半场各打 SECS 秒，后半场它还记得前半场。返回两段各挨了几刀；did 里记它做过什么。
func _bout(kind: String, did: Dictionary[String, int]) -> Array[int]:
	m.home()
	c = m.foes()[0]
	c._rng.seed = _seed * 100 + KINDS.find(kind)
	seed(_seed)
	h.reset(Vector2(c.position.x - 2.6, 0.0))
	var b: Bot = Bot.new(h, c, kind)
	var hits: Array[int] = [0, 0]
	var last: String = ""
	for half: int in 2:
		for i: int in SECS * 60:
			if half == 1:                        # 拨到后半场，但不让它上檐，只看地上怎么打
				c.phase = 2
				c._xz_ready = false
				c._xz_cd = 9999.0
			b.think()
			await t.ticks(1)
			if h.hp < h.Nums.HP:
				hits[half] += h.Nums.HP - h.hp
				h.hp = h.Nums.HP
				c._his_hp = h.hp
			if c.state != last:
				did[c.state] = did.get(c.state, 0) + 1
			last = c.state
	b.done()
	if m.args.has("trace"):
		print("  %s 挨 %s 刀；冲着习惯 %s；%s" % [kind, hits, c.mind.reads, c.mind.ref.line()])
	return hits


## 会还手的假人，从门口走进来打一整场。
func _fight(kind: String, n: int) -> Dictionary:
	m.home()
	c = m.foes()[0]
	c._rng.seed = n
	for k: String in _paints():
		_drawn[k] = true
	var b: Bot = Bot.new(h, c, kind)
	var i: int = 0
	while i < 120 * 60 and m.won < 0 and not h.dead:
		b.think()
		await t.ticks(1)
		i += 1
		if i % 4 == 0:
			for k: String in _paints():
				if not _drawn.has(k):
					_late[k] = true
	b.done()
	var out: Dictionary = {"won": m.won >= 0, "secs": snappedf(i / 60.0, 0.1), "hurt": m.tally["hurt"], "stats": c.stats.duplicate()}
	if m.args.has("trace"):
		print("  %s，种子 %d " % [kind, n], out)
	return out


## 场上这会儿画着哪几种材质。藏着的、还没东西可画的不算。
func _paints() -> PackedStringArray:
	var out: PackedStringArray = []
	for n: GeometryInstance3D in m.find_children("*", "GeometryInstance3D", true, false):
		if not n.is_visible_in_tree() or n is MeshInstance3D and (n.mesh == null or n.mesh.get_surface_count() == 0):
			continue
		var p: Material = n.material_override
		if p is ShaderMaterial:
			out.append((p as ShaderMaterial).shader.resource_path)
		elif p is BaseMaterial3D:
			out.append("%d %d %d" % [p.shading_mode, p.transparency, p.cull_mode])
	return out
