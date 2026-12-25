extends Node
## 临时的打击声，从旧试玩版搬来，几个变体轮着放。正式音效以后重做。

const DIR: String = "res://core/sfx/"
const KINDS: Dictionary[String, int] = {"swing": 3, "cut": 3, "heavy": 2, "parry": 2, "hurt": 2}

var on: bool = true
var _snd: Dictionary[String, Array] = {}
var _turn: Dictionary[String, int] = {}
var _players: Array[AudioStreamPlayer] = []
var _i: int = 0


func _ready() -> void:
	for k: String in KINDS:
		var list: Array = []
		for i: int in KINDS[k]:
			list.append(load("%s%s_%d.wav" % [DIR, k, i + 1]))
		_snd[k] = list
	for i: int in 8:
		var p: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(p)
		_players.append(p)


func play(k: String, db: float = 0.0) -> void:
	if not on:
		return
	_turn[k] = (_turn.get(k, 0) + 1) % _snd[k].size()
	_i = (_i + 1) % _players.size()
	var p: AudioStreamPlayer = _players[_i]
	p.stream = _snd[k][_turn[k]]
	p.volume_db = db - 5.0
	p.pitch_scale = randf_range(0.94, 1.06)
	p.play()
