extends CharacterBody2D
## The heroine. Soulslike controls: light combo, charged heavy, dodge roll, parry, stamina.

const SpriteUtil = preload("res://scripts/sprite_util.gd")
const HeroData = preload("res://scripts/data/hero_data.gd")
const GLOW_TEX = preload("res://assets/sprites/glow.png")

signal interact_requested

enum State { FREE, LIGHT, CHARGE, HEAVY, DODGE, PARRY, HURT, DEAD }

const WALK_SPEED: float = 52.0
const RUN_SPEED: float = 86.0
const DODGE_SPEED: float = 175.0
const DODGE_TIME: float = 0.30
const IFRAME_TIME: float = 0.24
const STAMINA_REGEN: float = 34.0
const REGEN_DELAY: float = 0.7
const COST_LIGHT: float = 12.0
const COST_HEAVY: float = 26.0
const COST_DODGE: float = 18.0
const COST_PARRY: float = 14.0
const HEAVY_BASE: float = 34.0
const HEAVY_DUR: float = 0.5
const PARRY_DUR: float = 0.45
const PARRY_WINDOW: float = 0.2
const HURT_DUR: float = 0.32

const LIGHT_NAMES = ["light1", "light2", "light3"]
const LIGHT_DUR = [0.36, 0.36, 0.52]
const LIGHT_WIN_START = [0.10, 0.10, 0.12]
const LIGHT_WIN_END = [0.22, 0.22, 0.36]
const LIGHT_DMG = [14.0, 16.0, 22.0]
const LIGHT_RANGE = [34.0, 34.0, 32.0]
const LIGHT_ARC = [120.0, 120.0, 360.0]
const LIGHT_STAGGER = [8.0, 8.0, 20.0]

var max_hp: float = 100.0
var max_stamina: float = 100.0
var damage_mult: float = 1.0
var hp: float = 100.0
var stamina: float = 100.0

var state: int = State.FREE
var state_time: float = 0.0
var facing: Vector2 = Vector2.DOWN
var combo_index: int = 0
var combo_queued: bool = false
var hit_list: Array = []
var hit_done: bool = false
var charge_time: float = 0.0
var charge_flash: bool = false
var heavy_damage: float = 34.0
var invuln_time: float = 0.0
var regen_timer: float = 0.0
var parry_window: float = 0.0
var dodge_dir: Vector2 = Vector2.DOWN
var buffered: String = ""
var buffer_time: float = 0.0
var step_timer: float = 0.0
var shake_time: float = 0.0
var shake_dur: float = 0.1
var shake_strength: float = 0.0
var t_alive: float = 0.0

var sprite: AnimatedSprite2D
var aura: Sprite2D
var cam: Camera2D


func _ready() -> void:
	add_to_group("player")
	Game.player = self
	collision_layer = 1
	collision_mask = 2 | 4
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	var cs = CollisionShape2D.new()
	var shape = CircleShape2D.new()
	shape.radius = 5.0
	cs.shape = shape
	cs.position = Vector2(0, -5)
	add_child(cs)

	aura = Sprite2D.new()
	aura.texture = GLOW_TEX
	aura.scale = Vector2(0.6, 0.6)
	aura.position = Vector2(0, -20)
	aura.modulate = Color(0.35, 0.9, 1.0, 0.28)
	var mat = CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	aura.material = mat
	add_child(aura)

	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = SpriteUtil.build_frames(HeroData)
	sprite.offset = Vector2(0, -(HeroData.FEET_Y - HeroData.CELL * 0.5))
	add_child(sprite)

	cam = Camera2D.new()
	cam.position = Vector2(0, -20)
	cam.position_smoothing_enabled = true
	cam.position_smoothing_speed = 7.0
	add_child(cam)
	cam.make_current()
	Game.camera_shake.connect(_on_shake)
	_play("idle", true)


func set_limits(r: Rect2) -> void:
	cam.limit_left = int(r.position.x)
	cam.limit_top = int(r.position.y)
	cam.limit_right = int(r.position.x + r.size.x)
	cam.limit_bottom = int(r.position.y + r.size.y)


func _on_shake(strength: float, duration: float) -> void:
	shake_strength = strength
	shake_dur = maxf(0.01, duration)
	shake_time = duration


func _process(delta: float) -> void:
	t_alive += delta
	if shake_time > 0.0:
		shake_time -= delta
		var k: float = clampf(shake_time / shake_dur, 0.0, 1.0)
		cam.offset = (Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * shake_strength * k).round()
	elif cam.offset != Vector2.ZERO:
		cam.offset = Vector2.ZERO
	if invuln_time > 0.0 and state != State.DODGE and state != State.DEAD:
		sprite.visible = ((Time.get_ticks_msec() / 60) % 2) == 0
	else:
		sprite.visible = true
	var a: float = 0.24 + 0.05 * sin(t_alive * 3.0)
	if state == State.CHARGE:
		a = 0.35 + 0.35 * clampf(charge_time, 0.0, 1.0)
	aura.modulate.a = a
	if state == State.DEAD:
		aura.modulate.a = maxf(0.0, aura.modulate.a - 0.2)


func _physics_process(delta: float) -> void:
	state_time += delta
	_tick_timers(delta)
	_poll_buffer(delta)
	match state:
		State.FREE:
			_state_free(delta)
		State.LIGHT:
			_state_light(delta)
		State.CHARGE:
			_state_charge(delta)
		State.HEAVY:
			_state_heavy(delta)
		State.DODGE:
			_state_dodge(delta)
		State.PARRY:
			_state_parry(delta)
		State.HURT:
			_state_hurt(delta)
		State.DEAD:
			velocity = Vector2.ZERO


func _tick_timers(delta: float) -> void:
	if invuln_time > 0.0:
		invuln_time -= delta
	if parry_window > 0.0:
		parry_window -= delta
	if state == State.CHARGE or state == State.DEAD:
		return
	if regen_timer > 0.0:
		regen_timer -= delta
	elif stamina < max_stamina:
		stamina = minf(max_stamina, stamina + STAMINA_REGEN * delta)


func _poll_buffer(delta: float) -> void:
	if buffer_time > 0.0:
		buffer_time -= delta
		if buffer_time <= 0.0:
			buffered = ""
	for a in ["light", "heavy", "dodge", "parry"]:
		if Input.is_action_just_pressed(a):
			buffered = a
			buffer_time = 0.28


func _move_vec() -> Vector2:
	return Input.get_vector("move_left", "move_right", "move_up", "move_down")


func _set_state(s: int) -> void:
	state = s
	state_time = 0.0
	hit_done = false
	hit_list.clear()
	sprite.speed_scale = 1.0
	sprite.modulate = Color(1, 1, 1, 1)
	collision_mask = 2 | 4


func _spend(cost: float) -> void:
	stamina = maxf(0.0, stamina - cost)
	regen_timer = REGEN_DELAY


func _update_facing(v: Vector2, force: bool = false) -> void:
	if v.length() < 0.01:
		return
	var ax: float = absf(v.x)
	var ay: float = absf(v.y)
	if force:
		if ax >= ay:
			facing = Vector2(signf(v.x), 0.0)
		else:
			facing = Vector2(0.0, signf(v.y))
	elif ax > ay * 1.2:
		facing = Vector2(signf(v.x), 0.0)
	elif ay > ax * 1.2:
		facing = Vector2(0.0, signf(v.y))


func _play(base: String, restart: bool = false) -> void:
	var suffix: String = "side"
	if facing.y > 0.5:
		suffix = "down"
	elif facing.y < -0.5:
		suffix = "up"
	sprite.flip_h = facing.x < -0.5
	var key: String = base + "_" + suffix
	if restart or sprite.animation != key:
		sprite.play(key)


func _anim_speed(anim_name: String, dur: float) -> float:
	var info: Dictionary = HeroData.ANIMS[anim_name]
	return (float(info["frames"]) / float(info["fps"])) / dur


func _end_action() -> void:
	_set_state(State.FREE)


# ------------------------------------------------------------------ FREE
func _state_free(delta: float) -> void:
	var iv: Vector2 = _move_vec()
	var mag: float = iv.length()
	if mag > 0.15:
		_update_facing(iv)
		var t: float = clampf((mag - 0.55) / 0.35, 0.0, 1.0)
		velocity = iv.normalized() * lerpf(WALK_SPEED, RUN_SPEED, t)
		_play("walk")
		sprite.speed_scale = lerpf(0.8, 1.5, t)
		step_timer -= delta
		if step_timer <= 0.0:
			step_timer = lerpf(0.42, 0.26, t)
			Sound.play("step_%d" % (1 + randi() % 3), -17.0, randf_range(0.9, 1.1))
	else:
		velocity = velocity.move_toward(Vector2.ZERO, 600.0 * delta)
		_play("idle")
		sprite.speed_scale = 1.0
	move_and_slide()
	_check_free_actions(iv)


func _check_free_actions(iv: Vector2) -> void:
	if buffered == "dodge":
		_start_dodge(iv)
	elif buffered == "light":
		_start_light(0)
	elif buffered == "heavy":
		_start_charge()
	elif buffered == "parry":
		_start_parry()
	elif Input.is_action_just_pressed("interact"):
		interact_requested.emit()


# ------------------------------------------------------------------ DODGE
func _start_dodge(iv: Vector2) -> void:
	buffered = ""
	if stamina <= 0.5:
		return
	_spend(COST_DODGE)
	if iv.length() > 0.2:
		dodge_dir = iv.normalized()
		_update_facing(iv, true)
	else:
		dodge_dir = -facing
	_set_state(State.DODGE)
	invuln_time = IFRAME_TIME
	collision_mask = 2
	sprite.modulate = Color(1, 1, 1, 0.85)
	_play("dodge", true)
	sprite.speed_scale = (4.0 / 14.0) / DODGE_TIME
	Sound.play("dodge", -4.0, randf_range(0.95, 1.1))
	if Game.fx != null:
		Game.fx.dust(global_position, 6)


func _state_dodge(_delta: float) -> void:
	var t: float = clampf(state_time / DODGE_TIME, 0.0, 1.0)
	velocity = dodge_dir * DODGE_SPEED * (1.0 - t * 0.6)
	move_and_slide()
	if state_time >= DODGE_TIME:
		_end_action()


# ------------------------------------------------------------------ LIGHT
func _start_light(idx: int) -> void:
	buffered = ""
	if stamina <= 0.5:
		return
	var iv: Vector2 = _move_vec()
	if iv.length() > 0.3:
		_update_facing(iv, true)
	combo_index = idx
	combo_queued = false
	_spend(COST_LIGHT + idx * 2.0)
	_set_state(State.LIGHT)
	_play(LIGHT_NAMES[idx], true)
	sprite.speed_scale = _anim_speed(LIGHT_NAMES[idx], LIGHT_DUR[idx])
	velocity = Vector2.ZERO
	Sound.play("swing_light", -6.0, 0.95 + idx * 0.08)


func _state_light(_delta: float) -> void:
	var idx: int = combo_index
	var ws: float = LIGHT_WIN_START[idx]
	var we: float = LIGHT_WIN_END[idx]
	if idx < 2 and state_time < 0.18:
		velocity = facing * 45.0
	else:
		velocity = Vector2.ZERO
	move_and_slide()
	if state_time >= ws and state_time <= we:
		if not hit_done:
			hit_done = true
			_swing_fx(idx)
		_scan_hits(LIGHT_DMG[idx] * damage_mult, LIGHT_RANGE[idx], LIGHT_ARC[idx], LIGHT_STAGGER[idx], 70.0, false)
	if buffered == "light" and state_time > 0.08:
		combo_queued = true
		buffered = ""
	if buffered == "dodge" and state_time > we:
		_start_dodge(_move_vec())
		return
	if state_time >= LIGHT_DUR[idx]:
		if combo_queued and idx < 2:
			_start_light(idx + 1)
		else:
			_end_action()


func _swing_fx(idx: int) -> void:
	if Game.fx == null:
		return
	var center: Vector2 = global_position + Vector2(0, -16)
	var col: Color = Color(0.45, 0.92, 1.0, 0.95)
	if idx == 2:
		Game.fx.slash(center, facing.angle() - PI * 0.5, 30.0, 330.0, col, 0.24, 1.0)
		Game.fx.ring(global_position + Vector2(0, -4), Color(0.5, 0.9, 1, 0.8), 36.0, 0.3, 0.7)
	else:
		var sd: float = 1.0 if idx == 0 else -1.0
		Game.fx.slash(center + facing * 4.0, facing.angle(), 30.0, 130.0, col, 0.2, sd)


# ------------------------------------------------------------------ HEAVY
func _start_charge() -> void:
	buffered = ""
	if stamina <= 5.0:
		return
	var iv: Vector2 = _move_vec()
	if iv.length() > 0.3:
		_update_facing(iv, true)
	_set_state(State.CHARGE)
	charge_time = 0.0
	charge_flash = false
	_play("charge", true)
	Sound.play("whoosh_charge", -10.0, 0.8)


func _state_charge(delta: float) -> void:
	charge_time += delta
	var iv: Vector2 = _move_vec()
	if iv.length() > 0.3:
		_update_facing(iv)
	velocity = iv * 14.0
	move_and_slide()
	_play("charge")
	if charge_time >= 0.9 and not charge_flash:
		charge_flash = true
		Sound.play("parry", -10.0, 1.4)
		if Game.fx != null:
			Game.fx.ring(global_position + Vector2(0, -16), Color(0.6, 1, 1, 0.9), 22.0, 0.3, 0.8)
	var released: bool = not Input.is_action_pressed("heavy")
	if (released and charge_time >= 0.2) or charge_time >= 1.1:
		_release_heavy()


func _release_heavy() -> void:
	var power: float = clampf(charge_time, 0.0, 1.0)
	heavy_damage = HEAVY_BASE * (1.0 + power * 0.9) * damage_mult
	_spend(COST_HEAVY)
	_set_state(State.HEAVY)
	_play("heavy", true)
	sprite.speed_scale = _anim_speed("heavy", HEAVY_DUR)
	velocity = Vector2.ZERO
	Sound.play("swing_heavy", -2.0)


func _state_heavy(_delta: float) -> void:
	if state_time < 0.16:
		velocity = facing * 60.0
	else:
		velocity = Vector2.ZERO
	move_and_slide()
	if state_time >= 0.15 and state_time <= 0.30:
		if not hit_done:
			hit_done = true
			_heavy_fx()
		_scan_hits(heavy_damage, 40.0, 160.0, 45.0, 150.0, true)
	if state_time >= HEAVY_DUR:
		_end_action()


func _heavy_fx() -> void:
	Game.camera_shake.emit(2.5, 0.2)
	if Game.fx == null:
		return
	var tip: Vector2 = global_position + facing * 26.0
	Game.fx.slash(global_position + Vector2(0, -16), facing.angle(), 36.0, 170.0, Color(0.6, 1.0, 1.0, 1.0), 0.28, 1.0)
	Game.fx.ring(tip, Color(0.4, 0.9, 1.0, 0.95), 46.0, 0.4, 0.6, 2.0)
	Game.fx.ring(tip, Color(1, 1, 1, 0.7), 28.0, 0.3, 0.6)
	Game.fx.dust(tip, 10)


# ------------------------------------------------------------------ PARRY
func _start_parry() -> void:
	buffered = ""
	if stamina <= 0.5:
		return
	_spend(COST_PARRY)
	_set_state(State.PARRY)
	parry_window = PARRY_WINDOW
	_play("parry", true)
	sprite.speed_scale = _anim_speed("parry", PARRY_DUR)
	velocity = Vector2.ZERO
	Sound.play("swing_light", -12.0, 1.3)


func _state_parry(delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 500.0 * delta)
	move_and_slide()
	if state_time >= PARRY_DUR:
		_end_action()


func _on_parry_success(attacker) -> void:
	Sound.play("parry", 0.0, randf_range(0.95, 1.1))
	Game.camera_shake.emit(2.0, 0.15)
	Game.slow_motion(0.2, 0.12)
	stamina = minf(max_stamina, stamina + 18.0)
	state_time = maxf(state_time, PARRY_DUR - 0.12)
	if Game.fx != null:
		var p: Vector2 = global_position + facing * 14.0 + Vector2(0, -16)
		Game.fx.sparks(p, facing, 16, Color(1, 1, 1), Color(0.5, 0.95, 1))
		Game.fx.ring(p, Color(1, 1, 1, 0.95), 26.0, 0.3, 0.9, 2.0)
	if attacker != null and is_instance_valid(attacker) and attacker.has_method("stagger"):
		attacker.stagger(1.5)


# ------------------------------------------------------------------ HURT / DEATH
func take_damage(amount: float, from_pos: Vector2, knock: float = 80.0, attacker = null) -> bool:
	if state == State.DEAD or invuln_time > 0.0:
		return false
	var dir: Vector2 = (global_position - from_pos).normalized()
	if state == State.PARRY:
		if parry_window > 0.0:
			_on_parry_success(attacker)
			return false
		amount *= 0.3
		_spend(amount * 1.2)
		knock *= 0.4
		Sound.play("parry", -8.0, 0.7)
	hp -= amount
	if Game.fx != null:
		Game.fx.damage_text(global_position + Vector2(0, -46), str(int(round(amount))), Color(1.0, 0.4, 0.5))
		Game.fx.sparks(global_position + Vector2(0, -18), dir, 10, Color(1, 0.3, 0.4), Color(1, 0.7, 0.7))
	Sound.play("player_hurt", -2.0, randf_range(0.95, 1.05))
	Game.camera_shake.emit(3.0, 0.25)
	if hp <= 0.0:
		_die()
		return true
	_set_state(State.HURT)
	invuln_time = 0.5
	velocity = dir * knock
	_play("hurt", true)
	sprite.speed_scale = _anim_speed("hurt", HURT_DUR)
	return true


func _state_hurt(delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 500.0 * delta)
	move_and_slide()
	if state_time >= HURT_DUR:
		_end_action()


func _die() -> void:
	hp = 0.0
	_set_state(State.DEAD)
	velocity = Vector2.ZERO
	collision_mask = 2
	_play("death", true)
	Sound.play("player_death", 0.0)
	Game.slow_motion(0.35, 0.5)
	Game.camera_shake.emit(3.5, 0.4)
	Game.player_died.emit()


func heal(amount: float) -> void:
	hp = minf(max_hp, hp + amount)


# ------------------------------------------------------------------ hit scan
func _scan_hits(dmg: float, reach: float, arc: float, stagger_power: float, knock: float, heavy: bool) -> void:
	for e in get_tree().get_nodes_in_group("enemies"):
		if e.dead or hit_list.has(e):
			continue
		var to: Vector2 = e.global_position - global_position
		var d: float = to.length()
		if d > reach + e.hit_radius:
			continue
		if arc < 359.0 and d > 4.0:
			var ang: float = absf(rad_to_deg(facing.angle_to(to)))
			if ang > arc * 0.5:
				continue
		hit_list.append(e)
		e.take_damage(dmg, global_position, knock, stagger_power)
		_on_hit_landed(e, heavy)


func _on_hit_landed(e, heavy: bool) -> void:
	var pos: Vector2 = e.global_position + Vector2(0, -18)
	var dir: Vector2 = (e.global_position - global_position).normalized()
	if heavy:
		Sound.play("hit_heavy", 0.0, randf_range(0.9, 1.0))
		Sound.play("guitar_hit_heavy", -3.0)
		Game.camera_shake.emit(4.0, 0.25)
		Game.slow_motion(0.12, 0.11)
		if Game.fx != null:
			Game.fx.sparks(pos, dir, 26)
			Game.fx.ring(pos, Color(0.5, 0.95, 1.0, 0.95), 30.0, 0.35, 0.9, 2.0)
	else:
		Sound.play("hit_flesh", -2.0, randf_range(0.9, 1.1))
		Sound.play("guitar_hit", -9.0, randf_range(0.9, 1.25))
		Game.camera_shake.emit(1.4, 0.1)
		Game.slow_motion(0.3, 0.045)
		if Game.fx != null:
			Game.fx.sparks(pos, dir, 10)
			Game.fx.ring(pos, Color(0.45, 0.9, 1.0, 0.9), 14.0, 0.22, 0.9)
