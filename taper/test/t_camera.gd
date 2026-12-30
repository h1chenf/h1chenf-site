extends RefCounted
## 镜头的三种远近：人在屏幕上真的占那么高；推拉的时候脚不上下漂、照不到房间外面；该推的时候推，该拉的时候拉，完了自己回来。

const Units: GDScript = preload("res://core/units.gd")

var t: Node
var cam: Camera3D
var h: CharacterBody3D


func run(test: Node) -> void:
	t = test
	cam = t.main.cam
	h = t.main.hero
	cam.on[cam.SPARSE] = false              # 隔不隔十秒，最后单独查
	await _sizes()
	await _edges()
	await _sight()
	await _close()
	await _switches()
	cam.on[cam.SPARSE] = true


## 人占屏幕多高、脚在屏幕哪儿（0 = 最上，1 = 最下）。
func _on_screen() -> Vector2:
	var tall: float = cam.get_viewport().get_visible_rect().size.y
	var foot: float = cam.unproject_position(h.position).y
	var head: float = cam.unproject_position(h.position + Vector3(0.0, Units.HERO_HEIGHT, 0.0)).y
	return Vector2(foot - head, foot) / tall


func _sizes() -> void:
	await t.put(0.0)
	for i: int in cam.SHOTS.size():
		cam.force = i
		cam.snap()
		t.near(_on_screen().x, Units.HERO_HEIGHT / cam.SHOTS[i]["view"], 0.004, "“%s”人占屏幕多高" % cam.SHOTS[i]["name"])
	cam.force = cam.PLAY
	cam.snap()
	t.ok(cam.shot == cam.PLAY and cam.SHOTS[cam.PLAY]["view"] == 10.5, "站着不动就是平时那种")
	var foot: float = _on_screen().y
	var drift: float = 0.0
	for i: int in [cam.CLOSE, cam.WIDE, cam.PLAY]:
		cam.force = i
		for k: int in 40:
			await t.ticks(1)
			drift = maxf(drift, absf(_on_screen().y - foot))
	t.ok(drift < 0.01, "推拉的时候脚停在屏幕上同一个高度", drift)


## 贴着两头的墙拉远，照不到房间外面。
func _edges() -> void:
	for x: float in [t.main.room.left + 1.5, t.main.room.right - 1.5]:
		await t.put(x)
		cam.snap()
		var out: float = 0.0
		for i: int in [cam.WIDE, cam.PLAY]:
			cam.force = i
			for k: int in 60:
				await t.ticks(1)
				out = maxf(out, t.main.room.left - cam.project_position(Vector2(0.0, 540.0), cam.position.z).x)
				out = maxf(out, cam.project_position(Vector2(cam.get_viewport().get_visible_rect().size.x, 540.0), cam.position.z).x - t.main.room.right)
		t.ok(out < 0.05, "站在 %.1f 米拉远，照不到房间外面" % x, out)


## 站上最高那级台子拉远，下来收回去；站在边上不会来回拉。
func _sight() -> void:
	await t.put(20.0, 3.6)
	await t.ticks(120)
	t.ok(cam.shot == cam.WIDE, "站上最高的台子，镜头是看景")
	t.near(cam.view, cam.SHOTS[cam.WIDE]["view"], 0.05, "拉到了头")
	h.position.x = t.main.room.sights[0].position.x - 0.5
	await t.ticks(1)
	t.ok(cam.shot == cam.WIDE, "刚迈出去半米，还不收")
	await t.put(0.0)
	await t.ticks(90)
	t.near(cam.view, cam.SHOTS[cam.PLAY]["view"], 0.05, "下来以后回到平时")


## 一闪砍中、回针架住，推近；砍空了不推；半路闪开就收。
func _close() -> void:
	var post: Node3D = t.get_tree().get_first_node_in_group("foe")
	for near: bool in [true, false]:
		await t.put(post.position.x - 1.2 if near else -10.0)
		cam.snap()
		await t.tap("yishan")
		var least: float = await _least_view(120)
		if near:
			t.ok(least < 8.2, "一闪砍中，镜头推近", least)
		else:
			t.ok(least > 10.49, "一闪砍空，镜头不动", least)
		t.near(cam.view, cam.SHOTS[cam.PLAY]["view"], 0.05, "一闪放完回到平时")

	await t.put(post.position.x - 0.95)
	post.poke(h.position.x)
	await t.ticks(24)
	await t.tap("huizhen")
	await t.ticks(30)
	t.ok(cam.shot == cam.CLOSE, "回针架住，镜头推近")
	await t.tap("dodge")
	t.ok(cam.shot == cam.PLAY, "半路闪开，马上往回收")
	await t.ticks(90)
	t.near(cam.view, cam.SHOTS[cam.PLAY]["view"], 0.05, "收回到平时")
	await t.put(0.0)


## 开关：关掉就不推；“推近别太密”开着，十秒里只推一次。
func _switches() -> void:
	var post: Node3D = t.get_tree().get_first_node_in_group("foe")
	t.ok(cam.on.size() <= 6, "给用户试的开关不超过六个", cam.on.size())
	cam.on["一闪砍中"] = false
	t.ok(await _yishan(post) > 10.49, "关掉“一闪砍中”，砍中了也不推")
	cam.on["一闪砍中"] = true
	cam.on[cam.SPARSE] = true
	await t.ticks(cam.APART)
	t.ok(await _yishan(post) < 8.2, "隔了十秒，照样推近")
	t.ok(await _yishan(post) > 10.49, "刚推过，马上再砍中一次就不推")
	await t.put(0.0)


func _yishan(post: Node3D) -> float:
	await t.put(post.position.x - 1.2)
	await t.tap("yishan")
	return await _least_view(120)


func _least_view(n: int) -> float:
	var least: float = INF
	for i: int in n:
		await t.ticks(1)
		least = minf(least, cam.view)
	return least
