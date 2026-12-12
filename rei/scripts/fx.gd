extends Node2D
## Lightweight pixel effects drawn in code: sparks, sound-wave rings, slash arcs, dust, damage numbers.

var _items: Array = []


func _process(delta: float) -> void:
	if _items.is_empty():
		return
	var i: int = _items.size() - 1
	while i >= 0:
		var it: Dictionary = _items[i]
		it["t"] += delta
		if it["t"] >= it["life"]:
			_items.remove_at(i)
		elif it["kind"] == "spark" or it["kind"] == "text" or it["kind"] == "dust":
			var v: Vector2 = it["vel"]
			v = v * (1.0 - minf(1.0, it["drag"] * delta)) + Vector2(0.0, it["grav"]) * delta
			it["vel"] = v
			it["pos"] = it["pos"] + v * delta
		i -= 1
	queue_redraw()


func _add(d: Dictionary) -> void:
	d["t"] = 0.0
	_items.append(d)
	if _items.size() > 400:
		_items.remove_at(0)


func sparks(pos: Vector2, dir: Vector2, count: int, col_a: Color = Color(1, 0.95, 0.7), col_b: Color = Color(0.4, 0.9, 1.0)) -> void:
	for i in range(count):
		var v: Vector2 = dir.rotated(randf_range(-1.2, 1.2)) * randf_range(50.0, 190.0)
		_add({"kind": "spark", "pos": pos, "vel": v, "life": randf_range(0.2, 0.5), "drag": 2.5, "grav": 260.0,
			"size": 1 + randi() % 2, "color": col_a if randf() < 0.5 else col_b})


func dust(pos: Vector2, count: int = 6) -> void:
	for i in range(count):
		_add({"kind": "dust", "pos": pos + Vector2(randf_range(-6, 6), randf_range(-2, 2)),
			"vel": Vector2(randf_range(-16, 16), randf_range(-14, -2)), "life": randf_range(0.3, 0.6),
			"drag": 2.0, "grav": 0.0, "size": 2, "color": Color(0.55, 0.6, 0.75, 0.6)})


func ring(pos: Vector2, color: Color, max_r: float, life: float, squash: float = 0.7, width: float = 1.0) -> void:
	_add({"kind": "ring", "pos": pos, "life": life, "r": max_r, "color": color, "squash": squash, "width": width})


## Crescent swing arc. sweep_dir = +1 or -1 chooses which way it sweeps.
func slash(pos: Vector2, angle: float, radius: float, spread_deg: float, color: Color, life: float, sweep_dir: float = 1.0) -> void:
	_add({"kind": "slash", "pos": pos, "life": life, "angle": angle, "r": radius, "spread": deg_to_rad(spread_deg),
		"color": color, "sweep": sweep_dir})


func damage_text(pos: Vector2, text: String, color: Color = Color(1, 1, 1)) -> void:
	_add({"kind": "text", "pos": pos, "vel": Vector2(randf_range(-6, 6), -34.0), "life": 0.8, "drag": 2.0,
		"grav": 0.0, "text": text, "color": color})


func _draw() -> void:
	for it in _items:
		var k: float = clampf(it["t"] / it["life"], 0.0, 1.0)
		var c: Color = it["color"]
		var kind: String = it["kind"]
		if kind == "spark" or kind == "dust":
			c.a *= (1.0 - k)
			var s: float = float(it["size"])
			var p: Vector2 = it["pos"]
			draw_rect(Rect2(p.round(), Vector2(s, s)), c)
		elif kind == "ring":
			var r: float = it["r"] * (1.0 - pow(1.0 - k, 3.0))
			c.a *= (1.0 - k)
			var pts: PackedVector2Array = PackedVector2Array()
			var p2: Vector2 = it["pos"]
			for a in range(0, 25):
				var ang: float = float(a) / 24.0 * TAU
				pts.append((p2 + Vector2(cos(ang) * r, sin(ang) * r * it["squash"])).round())
			draw_polyline(pts, c, it["width"])
		elif kind == "slash":
			var prog: float = minf(1.0, k * 2.2)
			var spread: float = it["spread"]
			var base: float = it["angle"]
			var sd: float = it["sweep"]
			var a0: float = base - spread * 0.5 * sd
			var a_end: float = a0 + spread * prog * sd
			var a_tail: float = a0 + spread * maxf(0.0, prog - 0.55) * sd
			var origin: Vector2 = it["pos"]
			var r2: float = it["r"]
			for ring_i in range(3):
				var rr: float = r2 - ring_i * 3.0
				var pts2: PackedVector2Array = PackedVector2Array()
				for s2 in range(0, 15):
					var ang2: float = lerpf(a_tail, a_end, float(s2) / 14.0)
					pts2.append((origin + Vector2(cos(ang2) * rr, sin(ang2) * rr * 0.8)).round())
				var cc: Color = c
				cc.a *= (1.0 - k) * (1.0 - ring_i * 0.28)
				if ring_i == 0:
					cc = cc.lerp(Color(1, 1, 1, cc.a), 0.6)
				draw_polyline(pts2, cc, 2.0 if ring_i == 0 else 1.0)
		elif kind == "text":
			c.a *= (1.0 - k * k)
			var tp: Vector2 = (it["pos"] as Vector2).round()
			var off: float = float(String(it["text"]).length()) * 2.5
			draw_string(ThemeDB.fallback_font, tp + Vector2(-off + 1, 1), it["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(0, 0, 0, c.a))
			draw_string(ThemeDB.fallback_font, tp + Vector2(-off, 0), it["text"], HORIZONTAL_ALIGNMENT_LEFT, -1, 10, c)
