extends Control
## Multi-touch controls: floating joystick on the left, action buttons on the right.
## Sends Input actions, so keyboard and touch share the same player code.

const TEX_BASE = preload("res://assets/sprites/ui_joy_base.png")
const TEX_KNOB = preload("res://assets/sprites/ui_joy_knob.png")
const TEX_LIGHT = preload("res://assets/sprites/ui_btn_light.png")
const TEX_HEAVY = preload("res://assets/sprites/ui_btn_heavy.png")
const TEX_DODGE = preload("res://assets/sprites/ui_btn_dodge.png")
const TEX_PARRY = preload("res://assets/sprites/ui_btn_parry.png")
const TEX_USE = preload("res://assets/sprites/ui_btn_use.png")

const JOY_RADIUS: float = 34.0
const MOVE_ACTIONS = ["move_left", "move_right", "move_up", "move_down"]

var joy_finger: int = -1
var joy_origin: Vector2 = Vector2(80, 200)
var joy_pos: Vector2 = Vector2(80, 200)
var joy_default: Vector2 = Vector2(80, 200)
var last_strength: Array = [0.0, 0.0, 0.0, 0.0]
var finger_button: Dictionary = {}
var buttons: Array = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	process_mode = Node.PROCESS_MODE_PAUSABLE
	buttons = [
		{"action": "light", "tex": TEX_LIGHT, "pressed": false, "center": Vector2.ZERO, "radius": 22.0},
		{"action": "heavy", "tex": TEX_HEAVY, "pressed": false, "center": Vector2.ZERO, "radius": 24.0},
		{"action": "dodge", "tex": TEX_DODGE, "pressed": false, "center": Vector2.ZERO, "radius": 20.0},
		{"action": "parry", "tex": TEX_PARRY, "pressed": false, "center": Vector2.ZERO, "radius": 20.0},
		{"action": "interact", "tex": TEX_USE, "pressed": false, "center": Vector2.ZERO, "radius": 17.0},
	]
	relayout()


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED:
		relayout()
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		release_all()


func relayout() -> void:
	var vs: Vector2 = size
	if vs.x < 10.0:
		vs = get_viewport_rect().size
	var s: float = Game.button_scale
	var m: float = 14.0
	joy_default = Vector2(m + 62.0, vs.y - m - 58.0)
	if joy_finger == -1:
		joy_origin = joy_default
		joy_pos = joy_default
	var base_r: Array = [22.0, 24.0, 20.0, 20.0, 17.0]
	var pos: Array = [
		Vector2(vs.x - m - 48.0 * s, vs.y - m - 44.0 * s),
		Vector2(vs.x - m - 44.0 * s, vs.y - m - 102.0 * s),
		Vector2(vs.x - m - 106.0 * s, vs.y - m - 26.0 * s),
		Vector2(vs.x - m - 108.0 * s, vs.y - m - 84.0 * s),
		Vector2(vs.x - m - 156.0 * s, vs.y - m - 60.0 * s),
	]
	for i in range(buttons.size()):
		buttons[i]["center"] = pos[i]
		buttons[i]["radius"] = base_r[i] * s
	queue_redraw()


func _send(action: String, pressed: bool, strength: float = 1.0) -> void:
	var ev = InputEventAction.new()
	ev.action = action
	ev.pressed = pressed
	ev.strength = strength
	Input.parse_input_event(ev)


func release_all() -> void:
	for i in range(4):
		if last_strength[i] > 0.0:
			_send(MOVE_ACTIONS[i], false)
			last_strength[i] = 0.0
	for b in buttons:
		if b["pressed"]:
			_send(b["action"], false)
			b["pressed"] = false
	joy_finger = -1
	finger_button.clear()
	joy_origin = joy_default
	joy_pos = joy_default
	queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			_touch_down(event.index, event.position)
		else:
			_touch_up(event.index)
	elif event is InputEventScreenDrag:
		_touch_drag(event.index, event.position)


func _touch_down(index: int, pos: Vector2) -> void:
	for b in buttons:
		if pos.distance_to(b["center"]) <= b["radius"] * 1.3:
			b["pressed"] = true
			finger_button[index] = b
			_send(b["action"], true)
			queue_redraw()
			return
	if joy_finger == -1 and pos.x < size.x * 0.5 and pos.y > 36.0:
		joy_finger = index
		var vs: Vector2 = size
		joy_origin = Vector2(clampf(pos.x, 50.0, vs.x * 0.5), clampf(pos.y, 60.0, vs.y - 50.0))
		joy_pos = pos
		_update_joy()


func _touch_up(index: int) -> void:
	if finger_button.has(index):
		var b: Dictionary = finger_button[index]
		b["pressed"] = false
		_send(b["action"], false)
		finger_button.erase(index)
		queue_redraw()
	if index == joy_finger:
		joy_finger = -1
		joy_origin = joy_default
		joy_pos = joy_default
		for i in range(4):
			if last_strength[i] > 0.0:
				_send(MOVE_ACTIONS[i], false)
				last_strength[i] = 0.0
		queue_redraw()


func _touch_drag(index: int, pos: Vector2) -> void:
	if index == joy_finger:
		joy_pos = pos
		_update_joy()


func _update_joy() -> void:
	var radius: float = JOY_RADIUS / maxf(0.3, Game.joystick_sensitivity)
	var v: Vector2 = (joy_pos - joy_origin) / radius
	if v.length() > 1.0:
		v = v.normalized()
		joy_pos = joy_origin + v * JOY_RADIUS / maxf(0.3, Game.joystick_sensitivity)
	if v.length() < 0.12:
		v = Vector2.ZERO
	var s: Array = [maxf(0.0, -v.x), maxf(0.0, v.x), maxf(0.0, -v.y), maxf(0.0, v.y)]
	for i in range(4):
		if absf(s[i] - last_strength[i]) > 0.02:
			if s[i] > 0.0:
				_send(MOVE_ACTIONS[i], true, s[i])
			else:
				_send(MOVE_ACTIONS[i], false)
			last_strength[i] = s[i]
	queue_redraw()


func _draw() -> void:
	var a: float = 0.6
	draw_texture(TEX_BASE, (joy_origin - Vector2(40, 40)).round(), Color(1, 1, 1, a if joy_finger != -1 else 0.35))
	var knob_vis: Vector2 = joy_pos
	var vis_r: float = JOY_RADIUS
	var off: Vector2 = knob_vis - joy_origin
	if off.length() > vis_r:
		off = off.normalized() * vis_r
	draw_texture(TEX_KNOB, (joy_origin + off - Vector2(16, 16)).round(), Color(1, 1, 1, 0.85 if joy_finger != -1 else 0.4))
	for b in buttons:
		var r: float = b["radius"]
		var rect: Rect2 = Rect2((b["center"] as Vector2) - Vector2(r, r), Vector2(r * 2.0, r * 2.0))
		var col: Color = Color(1, 1, 1, 0.85 if b["pressed"] else 0.5)
		if b["pressed"]:
			rect = rect.grow(-2.0)
		draw_texture_rect(b["tex"], rect, false, col)
