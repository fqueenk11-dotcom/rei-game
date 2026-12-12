extends Area2D
## Currency shard pickup.

const SHARD = preload("res://assets/sprites/shard.png")
const GLOW = preload("res://assets/sprites/glow.png")

var amount: int = 50
var label: String = ""
var _t: float = 0.0
var _sprite: Sprite2D
var _glow: Sprite2D


func _ready() -> void:
	collision_layer = 0
	collision_mask = 1
	var cs = CollisionShape2D.new()
	var shape = CircleShape2D.new()
	shape.radius = 14.0
	cs.shape = shape
	add_child(cs)
	_glow = Sprite2D.new()
	_glow.texture = GLOW
	_glow.scale = Vector2(0.28, 0.28)
	_glow.position = Vector2(0, -10)
	_glow.modulate = Color(0.3, 0.9, 1.0, 0.55)
	var mat = CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_glow.material = mat
	add_child(_glow)
	_sprite = Sprite2D.new()
	_sprite.texture = SHARD
	_sprite.position = Vector2(0, -10)
	add_child(_sprite)
	body_entered.connect(_on_body_entered)


func _process(delta: float) -> void:
	_t += delta
	_sprite.position.y = round(-10.0 + sin(_t * 3.0) * 2.0)


func _on_body_entered(body: Node) -> void:
	if body.is_in_group("player"):
		Game.add_currency(amount)
		Sound.play("pickup", -4.0)
		if label == "":
			Game.toast.emit("+%d" % amount)
		else:
			Game.toast.emit(label)
		queue_free()
