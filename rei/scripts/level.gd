extends Node2D
## Location 1: the Dead City. Builds ground, props, collisions, enemies, atmosphere in code.

const PlayerScene = preload("res://scenes/player.tscn")
const HuskScene = preload("res://scenes/enemy_husk.tscn")
const FxScript = preload("res://scripts/fx.gd")
const PickupScript = preload("res://scripts/pickup.gd")

const SPR = "res://assets/sprites/"
const WORLD_W = 1536
const WORLD_H = 960
const STREET_EDGE = 330.0
const GATE_POS = Vector2(1470, 600)

# [x of building centre, sprite]
const BUILDINGS = [[90, "bld_1.png"], [270, "bld_2.png"], [450, "bld_3.png"], [630, "bld_1.png"],
	[930, "bld_2.png"], [1110, "bld_3.png"], [1290, "bld_1.png"], [1450, "bld_4.png"]]

# [sprite, x, y(feet), collision w, collision h, flip]
const PROPS = [
	["car.png", 340, 566, 60, 12, false],
	["car.png", 1180, 500, 60, 12, true],
	["crate.png", 610, 440, 18, 10, false],
	["crate.png", 632, 446, 18, 10, false],
	["barrel.png", 596, 452, 14, 8, false],
	["barrel.png", 1000, 608, 14, 8, false],
	["crate.png", 1024, 612, 18, 10, false],
	["rubble_1.png", 230, 470, 0, 0, false],
	["rubble_2.png", 470, 600, 0, 0, true],
	["rubble_1.png", 760, 450, 0, 0, true],
	["rubble_2.png", 900, 540, 0, 0, false],
	["rubble_1.png", 1100, 430, 0, 0, false],
	["rubble_2.png", 1330, 610, 0, 0, false],
	["rubble_1.png", 150, 400, 0, 0, false],
	["fence.png", 200, 700, 56, 6, false],
	["fence.png", 256, 700, 56, 6, false],
	["fence.png", 700, 700, 56, 6, false],
	["fence.png", 1100, 700, 56, 6, false],
	["fence.png", 1156, 700, 56, 6, true],
	["tree_1.png", 90, 800, 12, 8, false],
	["tree_2.png", 330, 870, 12, 8, false],
	["tree_1.png", 620, 810, 12, 8, true],
	["tree_2.png", 900, 880, 12, 8, false],
	["tree_1.png", 1180, 800, 12, 8, false],
	["tree_2.png", 1400, 870, 12, 8, true],
	["grave_1.png", 500, 770, 14, 6, false],
	["grave_2.png", 540, 790, 14, 6, false],
	["grave_1.png", 780, 840, 14, 6, true],
	["grave_2.png", 1280, 760, 14, 6, false],
	["grave_1.png", 748, 150, 14, 6, false],
	["grave_2.png", 812, 160, 14, 6, true],
	["tree_2.png", 780, 70, 12, 8, false],
]

const LAMPS = [Vector2(220, 372), Vector2(560, 372), Vector2(1200, 372), Vector2(420, 648), Vector2(1000, 650)]
const ENEMY_POS = [Vector2(540, 520), Vector2(800, 590), Vector2(1010, 470), Vector2(1220, 580), Vector2(1330, 480)]

const FOG_SHADER = """
shader_type canvas_item;
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec2 drift = vec2(0.012, 0.004);
uniform float alpha = 0.2;
uniform vec3 fog_color = vec3(0.42, 0.46, 0.62);
void fragment() {
	vec2 uv = UV * vec2(2.4, 1.4) + TIME * drift;
	float n = texture(noise_tex, uv).a;
	float n2 = texture(noise_tex, UV * vec2(1.3, 0.9) - TIME * drift * 0.6 + vec2(0.37, 0.11)).a;
	float f = clamp(n * 0.6 + n2 * 0.6, 0.0, 1.0);
	COLOR = vec4(fog_color, f * alpha);
}
"""

const VIGNETTE_SHADER = """
shader_type canvas_item;
uniform float strength = 0.8;
void fragment() {
	vec2 uv = UV - vec2(0.5);
	float d = length(uv * vec2(1.1, 1.0));
	float v = smoothstep(0.32, 0.85, d);
	COLOR = vec4(0.02, 0.02, 0.05, v * strength);
}
"""

var world: Node2D
var glow_layer: Node2D
var glows: Array = []
var player
var _t: float = 0.0
var _glow_tex: Texture2D


func _ready() -> void:
	Game.reset_run()
	_glow_tex = load(SPR + "glow.png")
	_build_ground()
	world = Node2D.new()
	world.name = "World"
	world.y_sort_enabled = true
	add_child(world)
	glow_layer = Node2D.new()
	glow_layer.z_index = 40
	add_child(glow_layer)
	_build_fx()
	_build_walls()
	_build_buildings()
	_build_props()
	_build_lamps()
	_build_gate()
	_build_player()
	_build_enemies()
	_build_secret()
	_build_atmosphere()
	Sound.start_ambience()


func _tex(file_name: String) -> Texture2D:
	return load(SPR + file_name)


func _build_ground() -> void:
	var g = Sprite2D.new()
	g.texture = _tex("ground_dead_city.png")
	g.centered = false
	g.z_index = -100
	add_child(g)


func _build_fx() -> void:
	var f = FxScript.new()
	f.z_index = 60
	add_child(f)
	Game.fx = f


func _add_wall(rect: Rect2) -> void:
	var body = StaticBody2D.new()
	body.collision_layer = 2
	body.collision_mask = 0
	var cs = CollisionShape2D.new()
	var rs = RectangleShape2D.new()
	rs.size = rect.size
	cs.shape = rs
	cs.position = rect.position + rect.size * 0.5
	body.add_child(cs)
	add_child(body)


func _build_walls() -> void:
	_add_wall(Rect2(-64, -64, 64, WORLD_H + 128))
	_add_wall(Rect2(WORLD_W - 16, -64, 80, WORLD_H + 128))
	_add_wall(Rect2(-64, -64, WORLD_W + 128, 64))
	_add_wall(Rect2(-64, WORLD_H - 24, WORLD_W + 128, 88))
	_add_wall(Rect2(700, 0, 160, 66))


func _add_sprite_prop(file_name: String, pos: Vector2, flip: bool = false) -> Node2D:
	var n = Node2D.new()
	n.position = pos
	var sp = Sprite2D.new()
	var tex: Texture2D = _tex(file_name)
	sp.texture = tex
	sp.centered = false
	sp.offset = Vector2(-tex.get_width() / 2.0, -tex.get_height())
	sp.flip_h = flip
	n.add_child(sp)
	world.add_child(n)
	return n


func _add_collider(n: Node2D, size: Vector2) -> void:
	var body = StaticBody2D.new()
	body.collision_layer = 2
	body.collision_mask = 0
	var cs = CollisionShape2D.new()
	var rs = RectangleShape2D.new()
	rs.size = size
	cs.shape = rs
	cs.position = Vector2(0, -size.y * 0.5)
	body.add_child(cs)
	n.add_child(body)


func _build_buildings() -> void:
	for b in BUILDINGS:
		var tex: Texture2D = _tex(b[1])
		var w: float = float(tex.get_width())
		_add_sprite_prop(b[1], Vector2(b[0], STREET_EDGE))
		_add_wall(Rect2(float(b[0]) - w * 0.5, 0.0, w, STREET_EDGE + 2.0))


func _build_props() -> void:
	for p in PROPS:
		var n: Node2D = _add_sprite_prop(p[0], Vector2(p[1], p[2]), p[5])
		if p[3] > 0:
			_add_collider(n, Vector2(p[3], p[4]))


func _add_glow(pos: Vector2, color: Color, s: float, flicker: float) -> void:
	var sp = Sprite2D.new()
	sp.texture = _glow_tex
	sp.position = pos
	sp.scale = Vector2(s, s)
	sp.modulate = color
	var mat = CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	sp.material = mat
	glow_layer.add_child(sp)
	glows.append({"node": sp, "alpha": color.a, "flicker": flicker, "phase": randf() * 10.0})


func _build_lamps() -> void:
	for p in LAMPS:
		var n: Node2D = _add_sprite_prop("lamp.png", p)
		_add_collider(n, Vector2(6, 5))
		_add_glow(p + Vector2(8, -52), Color(1.0, 0.18, 0.3, 0.5), 0.9, 0.6)
		_add_glow(p + Vector2(0, -2), Color(0.8, 0.12, 0.25, 0.18), 0.7, 0.3)


func _build_gate() -> void:
	var n: Node2D = _add_sprite_prop("gate.png", GATE_POS)
	_add_collider(n, Vector2(100, 12))
	_add_glow(GATE_POS + Vector2(0, -52), Color(0.3, 0.45, 1.0, 0.5), 1.3, 0.25)


func _build_player() -> void:
	player = PlayerScene.instantiate()
	player.position = Vector2(110, 520)
	world.add_child(player)
	player.set_limits(Rect2(0, 0, WORLD_W, WORLD_H))
	player.interact_requested.connect(_on_interact)


func _build_enemies() -> void:
	for p in ENEMY_POS:
		var e = HuskScene.instantiate()
		e.position = p
		world.add_child(e)


func _build_secret() -> void:
	var pk = PickupScript.new()
	pk.amount = 250
	pk.label = "Осколок Тишины: +250"
	pk.position = Vector2(780, 112)
	world.add_child(pk)
	_add_glow(Vector2(780, 100), Color(0.3, 0.9, 1.0, 0.35), 1.0, 0.3)


func _on_interact() -> void:
	if player == null:
		return
	if player.global_position.distance_to(GATE_POS) < 90.0:
		Sound.play("ui_open")
		Game.toast.emit("Врата Собора пепла запечатаны. Продолжение — в следующем этапе.")
	else:
		Sound.play("ui_click")
		Game.toast.emit("Здесь нечего исследовать.")


func _build_atmosphere() -> void:
	var layer = CanvasLayer.new()
	layer.layer = 5
	add_child(layer)
	layer.add_child(_shader_rect(FOG_SHADER, {"noise_tex": _tex("fog.png")}))
	layer.add_child(_shader_rect(VIGNETTE_SHADER, {}))
	var rain = CPUParticles2D.new()
	rain.amount = 170
	rain.lifetime = 0.7
	rain.preprocess = 1.0
	rain.texture = _tex("rain.png")
	rain.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	rain.emission_rect_extents = Vector2(340, 4)
	rain.direction = Vector2(-0.12, 1.0)
	rain.spread = 2.0
	rain.gravity = Vector2.ZERO
	rain.initial_velocity_min = 330.0
	rain.initial_velocity_max = 400.0
	rain.local_coords = false
	rain.position = Vector2(0, -170)
	rain.z_index = 30
	rain.modulate = Color(1, 1, 1, 0.6)
	player.cam.add_child(rain)
	var ash = CPUParticles2D.new()
	ash.amount = 50
	ash.lifetime = 7.0
	ash.preprocess = 7.0
	ash.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	ash.emission_rect_extents = Vector2(320, 150)
	ash.direction = Vector2(0.3, 1.0)
	ash.spread = 40.0
	ash.gravity = Vector2(6, 4)
	ash.initial_velocity_min = 4.0
	ash.initial_velocity_max = 12.0
	ash.color = Color(0.75, 0.75, 0.9, 0.5)
	ash.local_coords = false
	ash.z_index = 30
	player.cam.add_child(ash)


func _shader_rect(code: String, params: Dictionary) -> ColorRect:
	var r = ColorRect.new()
	r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh = Shader.new()
	sh.code = code
	var mat = ShaderMaterial.new()
	mat.shader = sh
	for k in params:
		mat.set_shader_parameter(k, params[k])
	r.material = mat
	return r


func _process(delta: float) -> void:
	_t += delta
	for g in glows:
		var f: float = g["flicker"]
		var wob: float = 0.5 + 0.5 * sin(_t * 7.0 + g["phase"]) * sin(_t * 2.3 + g["phase"] * 1.7)
		var a: float = g["alpha"] * (1.0 - f * 0.5 + f * wob * 0.6)
		var sp: Sprite2D = g["node"]
		sp.modulate.a = a
