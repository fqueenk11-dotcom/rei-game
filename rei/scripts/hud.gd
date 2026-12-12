extends CanvasLayer
## HUD: health, stamina, currency, toast messages, touch controls, settings and death screen.

const TouchControls = preload("res://scripts/touch_controls.gd")
const TEX_FRAME = preload("res://assets/sprites/ui_bar_frame.png")
const TEX_HP = preload("res://assets/sprites/ui_fill_hp.png")
const TEX_ST = preload("res://assets/sprites/ui_fill_stam.png")
const TEX_SHARD = preload("res://assets/sprites/shard.png")

var bars: Control
var coin_icon: TextureRect
var coin_label: Label
var toast_label: Label
var gear: Button
var panel: PanelContainer
var touch: Control
var death_box: Control
var death_title: Label
var death_hint: Label
var hp_ghost: float = 1.0
var toast_time: float = 0.0
var death_time: float = -1.0
var restarting: bool = false


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	var th = Theme.new()
	th.default_font_size = 10

	bars = Control.new()
	bars.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bars.size = Vector2(130, 30)
	bars.draw.connect(_draw_bars)
	add_child(bars)

	coin_icon = TextureRect.new()
	coin_icon.texture = TEX_SHARD
	coin_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(coin_icon)
	coin_label = _make_label(10)
	coin_label.text = "0"
	add_child(coin_label)

	toast_label = _make_label(11)
	toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast_label.modulate.a = 0.0
	add_child(toast_label)

	touch = TouchControls.new()
	add_child(touch)

	gear = Button.new()
	gear.text = "II"
	gear.theme = th
	gear.focus_mode = Control.FOCUS_NONE
	gear.modulate = Color(1, 1, 1, 0.55)
	gear.pressed.connect(_open_settings)
	add_child(gear)

	_build_settings(th)
	_build_death()

	get_viewport().size_changed.connect(_layout)
	Game.toast.connect(_on_toast)
	Game.currency_changed.connect(_on_currency)
	Game.player_died.connect(_on_player_died)
	coin_label.text = str(Game.currency)
	_layout()
	_on_toast("МЁРТВЫЙ ГОРОД")


func _make_label(font_size: int) -> Label:
	var l = Label.new()
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 1))
	l.add_theme_constant_override("outline_size", 3)
	return l


func _layout() -> void:
	var vs: Vector2 = get_viewport().get_visible_rect().size
	bars.position = Vector2(14, 10)
	coin_icon.position = Vector2(14, 44)
	coin_label.position = Vector2(30, 43)
	gear.size = Vector2(28, 22)
	gear.position = Vector2(vs.x - 42, 10)
	toast_label.position = Vector2(0, 52)
	toast_label.size = Vector2(vs.x, 20)
	touch.size = vs
	touch.position = Vector2.ZERO
	touch.relayout()
	death_box.size = vs
	death_title.position = Vector2(0, vs.y * 0.34)
	death_title.size = Vector2(vs.x, 40)
	death_hint.position = Vector2(0, vs.y * 0.34 + 46)
	death_hint.size = Vector2(vs.x, 20)


func _build_settings(th: Theme) -> void:
	panel = PanelContainer.new()
	panel.theme = th
	panel.visible = false
	var vb = VBoxContainer.new()
	vb.add_theme_constant_override("separation", 5)
	panel.add_child(vb)
	var title = Label.new()
	title.text = "НАСТРОЙКИ"
	vb.add_child(title)
	_add_slider(vb, "Чувствительность джойстика", 0.6, 1.6, Game.joystick_sensitivity, _on_sens)
	_add_slider(vb, "Размер кнопок", 0.7, 1.4, Game.button_scale, _on_btn_scale)
	var close = Button.new()
	close.text = "Продолжить"
	close.focus_mode = Control.FOCUS_NONE
	close.pressed.connect(_close_settings)
	vb.add_child(close)
	var again = Button.new()
	again.text = "Начать заново"
	again.focus_mode = Control.FOCUS_NONE
	again.pressed.connect(Game.restart)
	vb.add_child(again)
	add_child(panel)


func _add_slider(parent: Control, text: String, min_v: float, max_v: float, value: float, cb: Callable) -> void:
	var l = Label.new()
	l.text = text
	parent.add_child(l)
	var s = HSlider.new()
	s.min_value = min_v
	s.max_value = max_v
	s.step = 0.05
	s.value = value
	s.custom_minimum_size = Vector2(220, 16)
	s.value_changed.connect(cb)
	parent.add_child(s)


func _on_sens(v: float) -> void:
	Game.joystick_sensitivity = v


func _on_btn_scale(v: float) -> void:
	Game.button_scale = v
	touch.relayout()


func _open_settings() -> void:
	if panel.visible or death_time >= 0.0:
		return
	touch.release_all()
	Sound.play("ui_open")
	get_tree().paused = true
	panel.visible = true
	var vs: Vector2 = get_viewport().get_visible_rect().size
	var sz: Vector2 = panel.get_combined_minimum_size()
	panel.size = sz
	panel.position = ((vs - sz) * 0.5).round()


func _close_settings() -> void:
	Game.save_settings()
	panel.visible = false
	get_tree().paused = false
	Sound.play("ui_click")


func _build_death() -> void:
	death_box = Control.new()
	death_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	death_box.visible = false
	var bg = ColorRect.new()
	bg.color = Color(0.25, 0.02, 0.06, 0.55)
	bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	death_box.add_child(bg)
	death_title = _make_label(30)
	death_title.text = "ТЫ ПОГИБЛА"
	death_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	death_title.add_theme_color_override("font_color", Color(0.95, 0.25, 0.35))
	death_box.add_child(death_title)
	death_hint = _make_label(10)
	death_hint.text = "Коснитесь экрана, чтобы возродиться"
	death_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	death_box.add_child(death_hint)
	add_child(death_box)


func _on_player_died() -> void:
	death_time = 0.0
	touch.release_all()


func _on_currency(v: int) -> void:
	coin_label.text = str(v)


func _on_toast(text: String) -> void:
	toast_label.text = text
	toast_time = 3.2
	toast_label.modulate.a = 1.0


func _draw_bars() -> void:
	var p = Game.player
	if p == null or not is_instance_valid(p):
		return
	var hp_ratio: float = clampf(p.hp / p.max_hp, 0.0, 1.0)
	var st_ratio: float = clampf(p.stamina / p.max_stamina, 0.0, 1.0)
	bars.draw_rect(Rect2(0, 0, 124, 14), Color(0.03, 0.03, 0.06, 0.85))
	if hp_ghost > hp_ratio:
		bars.draw_rect(Rect2(2, 2, 120.0 * hp_ghost, 10), Color(0.95, 0.85, 0.55, 0.9))
	if hp_ratio > 0.0:
		bars.draw_texture_rect(TEX_HP, Rect2(2, 2, maxf(1.0, 120.0 * hp_ratio), 10), false)
	bars.draw_texture(TEX_FRAME, Vector2.ZERO)
	bars.draw_rect(Rect2(0, 17, 100, 8), Color(0.03, 0.03, 0.06, 0.85))
	if st_ratio > 0.0:
		bars.draw_texture_rect(TEX_ST, Rect2(1, 18, maxf(1.0, 98.0 * st_ratio), 6), false)
	bars.draw_rect(Rect2(0, 17, 100, 8), Color(0.6, 0.68, 0.9, 0.9), false, 1.0)


func _process(delta: float) -> void:
	var p = Game.player
	if p != null and is_instance_valid(p):
		var r: float = clampf(p.hp / p.max_hp, 0.0, 1.0)
		hp_ghost = move_toward(hp_ghost, r, delta * 0.35) if hp_ghost > r else r
	bars.queue_redraw()
	if toast_time > 0.0:
		toast_time -= delta
		toast_label.modulate.a = clampf(toast_time / 0.6, 0.0, 1.0)
	if death_time >= 0.0:
		death_time += delta
		if death_time > 1.6:
			death_box.visible = true
			death_box.modulate.a = clampf((death_time - 1.6) / 0.8, 0.0, 1.0)


func _input(event: InputEvent) -> void:
	if death_time < 2.4 or restarting:
		return
	var go: bool = false
	if event is InputEventScreenTouch and event.pressed:
		go = true
	elif event is InputEventKey and event.pressed:
		go = true
	if go:
		restarting = true
		Game.restart()
