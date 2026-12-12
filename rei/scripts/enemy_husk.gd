extends CharacterBody2D
## Husk: slow hunched humanoid. Telegraphed overhead slam; staggers on heavy hits or a parry.

const SpriteUtil = preload("res://scripts/sprite_util.gd")
const HuskData = preload("res://scripts/data/husk_data.gd")
const PickupScript = preload("res://scripts/pickup.gd")

enum State { IDLE, CHASE, WINDUP, STRIKE, RECOVER, STAGGER, HURT, DEAD }

const SPEED: float = 38.0
const AGGRO_RANGE: float = 150.0
const LOSE_RANGE: float = 280.0
const ATTACK_RANGE: float = 27.0
const WINDUP_TIME: float = 0.66
const STRIKE_TIME: float = 0.30
const RECOVER_TIME: float = 0.55
const DAMAGE: float = 22.0
const STUN_MULT: float = 1.8
const POISE_BREAK: float = 30.0
const LOOT: int = 60

var max_hp: float = 70.0
var hp: float = 70.0
var dead: bool = false
var hit_radius: float = 9.0
var state: int = State.IDLE
var state_time: float = 0.0
var facing: Vector2 = Vector2.DOWN
var aggro: bool = false
var attack_cd: float = 0.0
var stagger_len: float = 0.9
var flash_time: float = 0.0
var bar_time: float = 0.0
var idle_sound_cd: float = 3.0
var sprite: AnimatedSprite2D


func _ready() -> void:
	add_to_group("enemies")
	collision_layer = 4
	collision_mask = 2 | 4 | 1
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	var cs = CollisionShape2D.new()
	var shape = CircleShape2D.new()
	shape.radius = 6.0
	cs.shape = shape
	cs.position = Vector2(0, -5)
	add_child(cs)
	sprite = AnimatedSprite2D.new()
	sprite.sprite_frames = SpriteUtil.build_frames(HuskData)
	sprite.offset = Vector2(0, -(HuskData.FEET_Y - HuskData.CELL * 0.5))
	add_child(sprite)
	hp = max_hp
	_play_loop("idle")


func _suffix() -> String:
	if facing.y > 0.5:
		return "down"
	if facing.y < -0.5:
		return "up"
	return "side"


func _play_loop(base: String) -> void:
	var key: String = base + "_" + _suffix()
	sprite.flip_h = facing.x < -0.5
	if sprite.animation != key or not sprite.is_playing():
		sprite.play(key)


func _show_frame(base: String, frame: int) -> void:
	var key: String = base + "_" + _suffix()
	sprite.flip_h = facing.x < -0.5
	if sprite.animation != key:
		sprite.animation = key
	sprite.stop()
	sprite.frame = frame


func _face_to(v: Vector2) -> void:
	if v.length() < 0.01:
		return
	if absf(v.x) > absf(v.y) * 1.1:
		facing = Vector2(signf(v.x), 0.0)
	else:
		facing = Vector2(0.0, signf(v.y))


func _set_state(s: int) -> void:
	state = s
	state_time = 0.0


func _set_aggro(v: bool) -> void:
	if v and not aggro:
		aggro = true
		Game.aggro_count += 1
	elif not v and aggro:
		aggro = false
		Game.aggro_count = maxi(0, Game.aggro_count - 1)


func _player_alive() -> bool:
	var p = Game.player
	return p != null and is_instance_valid(p) and p.hp > 0.0


func _process(delta: float) -> void:
	if flash_time > 0.0:
		flash_time -= delta
		sprite.modulate = Color(2.2, 2.2, 2.2, sprite.modulate.a)
	else:
		sprite.modulate = Color(1, 1, 1, sprite.modulate.a)
	if bar_time > 0.0:
		bar_time -= delta
		queue_redraw()


func _draw() -> void:
	if dead or bar_time <= 0.0:
		return
	var w: float = 22.0
	draw_rect(Rect2(-w * 0.5 - 1.0, -51.0, w + 2.0, 4.0), Color(0, 0, 0, 0.85))
	draw_rect(Rect2(-w * 0.5, -50.0, w * clampf(hp / max_hp, 0.0, 1.0), 2.0), Color(0.85, 0.2, 0.3))


func _physics_process(delta: float) -> void:
	state_time += delta
	if attack_cd > 0.0:
		attack_cd -= delta
	match state:
		State.IDLE:
			_state_idle(delta)
		State.CHASE:
			_state_chase(delta)
		State.WINDUP:
			_state_windup()
		State.STRIKE:
			_state_strike()
		State.RECOVER:
			_state_recover()
		State.STAGGER:
			_state_stagger(delta)
		State.HURT:
			_state_hurt(delta)
		State.DEAD:
			velocity = Vector2.ZERO


func _to_player() -> Vector2:
	return Game.player.global_position - global_position


func _state_idle(delta: float) -> void:
	velocity = Vector2.ZERO
	_play_loop("idle")
	idle_sound_cd -= delta
	if idle_sound_cd <= 0.0:
		idle_sound_cd = randf_range(5.0, 11.0)
		Sound.play("husk_idle", -14.0, randf_range(0.85, 1.05))
	if _player_alive() and _to_player().length() < AGGRO_RANGE:
		_set_aggro(true)
		Sound.play("husk_idle", -6.0, 0.8)
		_set_state(State.CHASE)


func _state_chase(_delta: float) -> void:
	if not _player_alive():
		_set_aggro(false)
		_set_state(State.IDLE)
		return
	var to: Vector2 = _to_player()
	var d: float = to.length()
	if d > LOSE_RANGE:
		_set_aggro(false)
		_set_state(State.IDLE)
		return
	_face_to(to)
	if d <= ATTACK_RANGE and attack_cd <= 0.0:
		_start_windup()
		return
	if d <= ATTACK_RANGE + 6.0:
		velocity = Vector2.ZERO
		_play_loop("idle")
	else:
		velocity = to.normalized() * SPEED
		_play_loop("walk")
	move_and_slide()


func _start_windup() -> void:
	_set_state(State.WINDUP)
	velocity = Vector2.ZERO
	Sound.play("husk_attack", -3.0, randf_range(0.9, 1.05))


func _state_windup() -> void:
	velocity = Vector2.ZERO
	if state_time < 0.3 and _player_alive():
		_face_to(_to_player())
	_show_frame("attack", 0 if state_time < 0.3 else 1)
	if state_time >= WINDUP_TIME:
		_start_strike()


func _start_strike() -> void:
	_set_state(State.STRIKE)
	if Game.fx != null:
		Game.fx.dust(global_position + facing * 14.0, 6)
	Game.camera_shake.emit(1.2, 0.1)
	if _player_alive():
		var to: Vector2 = _to_player()
		var d: float = to.length()
		var in_front: bool = to.normalized().dot(facing) > 0.15
		if d <= ATTACK_RANGE + 8.0 and in_front:
			Game.player.take_damage(DAMAGE, global_position, 110.0, self)


func _state_strike() -> void:
	_show_frame("attack", 2 if state_time < 0.12 else 3)
	if state_time >= STRIKE_TIME:
		_set_state(State.RECOVER)


func _state_recover() -> void:
	_show_frame("attack", 4)
	if state_time >= RECOVER_TIME:
		attack_cd = randf_range(0.5, 1.1)
		_set_state(State.CHASE)


func _state_stagger(delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 400.0 * delta)
	move_and_slide()
	_show_frame("hurt", 1)
	if state_time >= stagger_len:
		attack_cd = 0.3
		_set_state(State.CHASE)


func _state_hurt(delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, 500.0 * delta)
	move_and_slide()
	_show_frame("hurt", 0 if state_time < 0.08 else 1)
	if state_time >= 0.25:
		_set_state(State.CHASE)


# ------------------------------------------------------------------ public API
func stagger(duration: float) -> void:
	if dead:
		return
	stagger_len = duration
	_set_state(State.STAGGER)
	velocity = Vector2.ZERO
	if not aggro:
		_set_aggro(true)
	if Game.fx != null:
		Game.fx.ring(global_position + Vector2(0, -44), Color(1, 0.9, 0.4, 0.9), 10.0, 0.4, 1.0, 2.0)


func take_damage(amount: float, from_pos: Vector2, knock: float, stagger_power: float) -> void:
	if dead:
		return
	var dmg: float = amount * (STUN_MULT if state == State.STAGGER else 1.0)
	hp -= dmg
	flash_time = 0.08
	bar_time = 3.5
	Sound.play("husk_hurt", -5.0, randf_range(0.9, 1.1))
	if Game.fx != null:
		Game.fx.damage_text(global_position + Vector2(0, -52), str(int(round(dmg))), Color(1.0, 0.95, 0.7))
	if not aggro:
		_set_aggro(true)
		if state == State.IDLE:
			_set_state(State.CHASE)
	if hp <= 0.0:
		_die()
		return
	var dir: Vector2 = (global_position - from_pos).normalized()
	if stagger_power >= POISE_BREAK:
		stagger(1.1)
		velocity = dir * knock
	elif state == State.WINDUP or state == State.STRIKE:
		velocity = dir * knock * 0.2
	elif state == State.STAGGER:
		velocity = dir * knock * 0.4
	else:
		_set_state(State.HURT)
		velocity = dir * knock


func _die() -> void:
	dead = true
	remove_from_group("enemies")
	_set_aggro(false)
	state = State.DEAD
	collision_layer = 0
	collision_mask = 0
	velocity = Vector2.ZERO
	var key: String = "death_" + _suffix()
	sprite.flip_h = facing.x < -0.5
	sprite.play(key)
	Sound.play("husk_death", -2.0, randf_range(0.9, 1.05))
	Game.camera_shake.emit(1.5, 0.15)
	call_deferred("_drop_loot")
	await get_tree().create_timer(9.0).timeout
	if is_inside_tree():
		var tw: Tween = create_tween()
		tw.tween_property(sprite, "modulate:a", 0.0, 1.5)
		await tw.finished
		queue_free()


func _drop_loot() -> void:
	var p = PickupScript.new()
	p.amount = LOOT
	p.position = position
	get_parent().add_child(p)
