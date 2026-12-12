extends Node
## Audio manager (autoload "Sound"): SFX pool, rain/wind ambience, explore + combat music layers.

const AUDIO_DIR = "res://assets/audio/"

var _cache: Dictionary = {}
var _pool: Array = []
var _pool_idx: int = 0
var _rain: AudioStreamPlayer
var _wind: AudioStreamPlayer
var _music_explore: AudioStreamPlayer
var _music_combat: AudioStreamPlayer
var _combat_level: float = 0.0
var _started: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for i in range(12):
		var p = AudioStreamPlayer.new()
		add_child(p)
		_pool.append(p)
	_rain = _make_loop_player("rain_loop", -15.0)
	_wind = _make_loop_player("wind_loop", -17.0)
	_music_explore = _make_loop_player("music_explore", -9.0)
	_music_combat = _make_loop_player("music_combat", -80.0)


func _make_loop_player(stream_name: String, vol: float) -> AudioStreamPlayer:
	var p = AudioStreamPlayer.new()
	p.volume_db = vol
	var s = _get_stream(stream_name)
	if s is AudioStreamWAV:
		if s.format == AudioStreamWAV.FORMAT_16_BITS:
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD
			s.loop_begin = 0
			s.loop_end = int(s.data.size() / 2)
	p.stream = s
	p.finished.connect(p.play)
	add_child(p)
	return p


func _get_stream(stream_name: String):
	if _cache.has(stream_name):
		return _cache[stream_name]
	var path: String = AUDIO_DIR + stream_name + ".wav"
	var s = null
	if ResourceLoader.exists(path):
		s = load(path)
	_cache[stream_name] = s
	return s


func play(stream_name: String, volume_db: float = 0.0, pitch: float = 1.0) -> void:
	var s = _get_stream(stream_name)
	if s == null:
		return
	var p: AudioStreamPlayer = _pool[_pool_idx]
	_pool_idx = (_pool_idx + 1) % _pool.size()
	p.stream = s
	p.volume_db = volume_db
	p.pitch_scale = pitch
	p.play()


func start_ambience() -> void:
	if _started:
		return
	_started = true
	for p in [_rain, _wind, _music_explore, _music_combat]:
		if p.stream != null:
			p.play()


func _process(delta: float) -> void:
	var target: float = 1.0 if Game.aggro_count > 0 else 0.0
	_combat_level = move_toward(_combat_level, target, delta * 0.6)
	if _music_combat != null:
		_music_combat.volume_db = -80.0 if _combat_level < 0.01 else linear_to_db(_combat_level) - 8.0
		_music_explore.volume_db = -9.0 - 12.0 * _combat_level
