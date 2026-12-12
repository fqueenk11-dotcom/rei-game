extends RefCounted
## Builds SpriteFrames from a generated sprite sheet + its data script.


static func build_frames(data: Script) -> SpriteFrames:
	var c: Dictionary = data.get_script_constant_map()
	var cell: int = c["CELL"]
	var tex: Texture2D = load(c["SHEET"])
	var order: Array = c["ORDER"]
	var dirs: Array = c["DIRS"]
	var anims: Dictionary = c["ANIMS"]
	var sf = SpriteFrames.new()
	if sf.has_animation("default"):
		sf.remove_animation("default")
	for ai in range(order.size()):
		var aname: String = order[ai]
		var info: Dictionary = anims[aname]
		for di in range(dirs.size()):
			var key: String = "%s_%s" % [aname, dirs[di]]
			sf.add_animation(key)
			sf.set_animation_speed(key, float(info["fps"]))
			sf.set_animation_loop(key, bool(info["loop"]))
			for f in range(int(info["frames"])):
				var at = AtlasTexture.new()
				at.atlas = tex
				at.region = Rect2(f * cell, (ai * dirs.size() + di) * cell, cell, cell)
				sf.add_frame(key, at)
	return sf
