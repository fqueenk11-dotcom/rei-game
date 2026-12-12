extends Node
## Global game state, input mapping, settings and time helpers (autoload "Game").

signal currency_changed(value)
signal camera_shake(strength, duration)
signal toast(text)
signal player_died

const SETTINGS_PATH = "user://settings.cfg"

var currency: int = 0
var joystick_sensitivity: float = 1.0
var button_scale: float = 1.0
var fx = null
var player = null
var aggro_count: int = 0
var _slow_token: int = 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()
	load_settings()


func _setup_input() -> void:
	_bind("move_left", [KEY_A, KEY_LEFT])
	_bind("move_right", [KEY_D, KEY_RIGHT])
	_bind("move_up", [KEY_W, KEY_UP])
	_bind("move_down", [KEY_S, KEY_DOWN])
	_bind("light", [KEY_J, KEY_Z])
	_bind("heavy", [KEY_K, KEY_X])
	_bind("dodge", [KEY_SPACE, KEY_L])
	_bind("parry", [KEY_U, KEY_C])
	_bind("interact", [KEY_E, KEY_F])


func _bind(action: String, keys: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action, 0.2)
	for k in keys:
		var ev = InputEventKey.new()
		ev.physical_keycode = k
		InputMap.action_add_event(action, ev)


func load_settings() -> void:
	var cf = ConfigFile.new()
	if cf.load(SETTINGS_PATH) == OK:
		joystick_sensitivity = float(cf.get_value("controls", "joystick_sensitivity", 1.0))
		button_scale = float(cf.get_value("controls", "button_scale", 1.0))


func save_settings() -> void:
	var cf = ConfigFile.new()
	cf.set_value("controls", "joystick_sensitivity", joystick_sensitivity)
	cf.set_value("controls", "button_scale", button_scale)
	cf.save(SETTINGS_PATH)


func add_currency(amount: int) -> void:
	currency += amount
	currency_changed.emit(currency)


func reset_run() -> void:
	Engine.time_scale = 1.0
	aggro_count = 0
	fx = null
	player = null
	_slow_token += 1


func restart() -> void:
	Engine.time_scale = 1.0
	get_tree().paused = false
	get_tree().reload_current_scene()


## Short slow-motion / hit-stop. Uses real time so it always ends.
func slow_motion(factor: float, duration: float) -> void:
	_slow_token += 1
	var token: int = _slow_token
	Engine.time_scale = factor
	await get_tree().create_timer(duration, true, false, true).timeout
	if token == _slow_token:
		Engine.time_scale = 1.0
