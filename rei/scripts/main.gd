extends Node
## Entry point: builds the level and the HUD.

const LevelScene = preload("res://scenes/level_dead_city.tscn")
const HudScene = preload("res://scenes/hud.tscn")


func _ready() -> void:
	add_child(LevelScene.instantiate())
	add_child(HudScene.instantiate())
