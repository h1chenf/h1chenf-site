extends AudioStreamPlayer
## 一直放着的：雨、风、水、灯火。一段就几十秒，老这么一圈一圈转，檐下那几滴每一圈都在老地方，三四圈就听出来了。
## 所以两根针放同一张唱片：放一阵，另一根从别处起，这一根收，合起来一直一样大，听不出接头。
## 总是从半中间放起，所以这几个 ogg 压的时候一页只有 20 毫秒；照默认的一秒一页，每起一回要先解开一秒，画面卡 3 到 7 毫秒。

var stay: Vector2 = Vector2(9.0, 21.0)          ## 一处放多久就换，秒
var over: float = 2.5                           ## 两根叠着换，多久换完，秒

var _twin: AudioStreamPlayer = AudioStreamPlayer.new()
var _now: AudioStreamPlayer = null              # 正放着的那一根，没在放就是空的
var _up: float = 1.0                            # 起来几成，另一根就收了几成
var _left: int = 0                              # 再过几格换地方


func _ready() -> void:
	_twin.stream = stream
	add_child(_twin)


## 每个物理帧叫一回，放到几成。收到没有就停住，再要的时候从随便哪儿接着放。live 是关的就只记数，不真放。
func keep(db: float, amount: float, live: bool) -> void:
	if amount <= 0.0:
		_now = null
		stop()
		_twin.stop()
		return
	var long: float = stream.get_length()
	_left -= 1
	if _now == null:
		_now = self
		_up = 1.0
		_go(randf() * long, live)
	elif _left <= 0:
		var far: float = over + 2.0               # 离正放着的这一处远一点，不然两根针挨着放，发空
		var at: float = _now.get_playback_position() + randf_range(far, long - far)
		_now = _twin if _now == self else self
		_up = 0.0
		_go(fposmod(at, long), live)
	_up = minf(_up + 1.0 / (over * Engine.physics_ticks_per_second), 1.0)
	var other: AudioStreamPlayer = _twin if _now == self else self
	_now.volume_db = db + linear_to_db(amount * sin(_up * PI / 2.0))
	if _up < 1.0:
		other.volume_db = db + linear_to_db(amount * cos(_up * PI / 2.0))
	else:
		other.stop()


func _go(at: float, live: bool) -> void:
	_left = roundi((over + randf_range(stay.x, stay.y)) * Engine.physics_ticks_per_second)
	if live:
		_twin.bus = bus
		_now.volume_db = -80.0
		_now.play(at)
