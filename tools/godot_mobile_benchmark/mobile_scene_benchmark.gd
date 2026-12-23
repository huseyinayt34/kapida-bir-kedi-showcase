extends SceneTree
## Standalone Godot 4.x Forward Mobile Draw Call & Frame-Time Benchmark Runner.
##
## Run via:
##   godot --path . --rendering-method mobile --rendering-thread-model single \
##     -s mobile_scene_benchmark.gd -- --scene=res://your_scene.tscn --max-dc=200

const DEFAULT_TIMEOUT_SEC := 90.0


func _initialize() -> void:
	_run.call_deferred()


func _parse_user_args() -> Dictionary:
	var cfg := {
		"scene": "",
		"warmup_sec": 1.0,
		"sample_sec": 2.6,
		"width": 1152,
		"height": 648,
		"scale_w": 960,
		"scale_h": 540,
		"hud_node": "",
		"screenshot": "",
		"json_out": "",
		"max_dc": -1.0,
		"max_p95_ms": -1.0,
		"timeout_sec": DEFAULT_TIMEOUT_SEC,
	}
	for raw_arg in OS.get_cmdline_user_args():
		if not raw_arg.begins_with("--") or not raw_arg.contains("="):
			continue
		var parts := raw_arg.substr(2).split("=", false, 1)
		var key := parts[0].replace("-", "_")
		var val := parts[1]
		match key:
			"scene", "hud_node", "screenshot", "json_out":
				cfg[key] = val
			"warmup_sec", "sample_sec", "max_dc", "max_p95_ms", "timeout_sec":
				cfg[key] = float(val)
			"width", "height", "scale_w", "scale_h":
				cfg[key] = int(val)
	return cfg


func _run() -> void:
	var cfg := _parse_user_args()
	var scene_path: String = cfg["scene"]
	if scene_path.is_empty():
		printerr("FAIL: Missing required argument --scene=res://path/to/scene.tscn")
		quit(1)
		return

	create_timer(float(cfg["timeout_sec"])).timeout.connect(func() -> void:
		printerr("BENCH_TIMEOUT after %.1fs" % float(cfg["timeout_sec"]))
		quit(1)
	)

	root.content_scale_size = Vector2i(int(cfg["scale_w"]), int(cfg["scale_h"]))
	root.size = Vector2i(int(cfg["width"]), int(cfg["height"]))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)

	var packed := load(scene_path) as PackedScene
	if packed == null:
		printerr("FAIL: Could not load PackedScene: %s" % scene_path)
		quit(1)
		return

	var instance := packed.instantiate()
	root.add_child(instance)

	print(
		"BENCH_ENV renderer=%s msaa_3d=%d deband=%s viewport=%dx%d scale=%dx%d"
		% [
			RenderingServer.get_current_rendering_method(),
			root.msaa_3d,
			str(root.use_debanding),
			root.size.x,
			root.size.y,
			root.content_scale_size.x,
			root.content_scale_size.y,
		]
	)

	# Warmup phase (allows initial shaders, physics, and camera settling)
	var warmup_usec := int(float(cfg["warmup_sec"]) * 1_000_000.0)
	var t_warm := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t_warm < warmup_usec:
		await RenderingServer.frame_post_draw

	# Sampling phase
	var sample_usec := int(float(cfg["sample_sec"]) * 1_000_000.0)
	var frame_times_ms := PackedFloat64Array()
	var total_dc := 0
	var max_dc := 0
	var max_frame_ms := 0.0
	var start_usec := Time.get_ticks_usec()
	var prev_usec := start_usec

	while Time.get_ticks_usec() - start_usec < sample_usec:
		await RenderingServer.frame_post_draw
		var now_usec := Time.get_ticks_usec()
		var dt_ms := float(now_usec - prev_usec) * 0.001
		prev_usec = now_usec
		frame_times_ms.append(dt_ms)
		if dt_ms > max_frame_ms:
			max_frame_ms = dt_ms
		var dc := RenderingServer.get_rendering_info(
			RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME
		)
		total_dc += dc
		max_dc = maxi(max_dc, dc)

	var n := frame_times_ms.size()
	var avg_ms := float(prev_usec - start_usec) * 0.001 / maxf(float(n), 1.0)
	var fps := 1000.0 / maxf(avg_ms, 0.001)
	var avg_dc := float(total_dc) / maxf(float(n), 1.0)

	frame_times_ms.sort()
	var p95_idx := clampi(int(float(n) * 0.95), 0, maxi(n - 1, 0))
	var p95_ms := frame_times_ms[p95_idx] if n > 0 else 0.0

	# Optional screenshot capture
	var screenshot_path: String = cfg["screenshot"]
	var save_ok := true
	if not screenshot_path.is_empty():
		var img := root.get_texture().get_image()
		save_ok = img.save_png(screenshot_path) == OK

	# Optional HUD-free Draw Call measurement
	var no_hud_dc := -1
	var hud_node_path: String = cfg["hud_node"]
	if not hud_node_path.is_empty():
		var hud := instance.get_node_or_null(hud_node_path)
		if hud is CanvasItem:
			(hud as CanvasItem).hide()
			for _i in 4:
				await RenderingServer.frame_post_draw
			no_hud_dc = RenderingServer.get_rendering_info(
				RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME
			)
			(hud as CanvasItem).show()

	var budget_ok := true
	if float(cfg["max_dc"]) > 0.0 and avg_dc > float(cfg["max_dc"]):
		budget_ok = false
	if float(cfg["max_p95_ms"]) > 0.0 and p95_ms > float(cfg["max_p95_ms"]):
		budget_ok = false

	var report := {
		"scene": scene_path,
		"renderer": RenderingServer.get_current_rendering_method(),
		"frames": n,
		"avg_ms": snappedf(avg_ms, 0.01),
		"p95_ms": snappedf(p95_ms, 0.01),
		"max_ms": snappedf(max_frame_ms, 0.01),
		"fps": snappedf(fps, 0.1),
		"avg_dc": snappedf(avg_dc, 0.01),
		"max_dc": max_dc,
		"no_hud_dc": no_hud_dc,
		"budget_pass": budget_ok,
	}

	var json_out: String = cfg["json_out"]
	if not json_out.is_empty():
		var f := FileAccess.open(json_out, FileAccess.WRITE)
		if f != null:
			f.store_string(JSON.stringify(report, "\t"))
			f.close()

	print(
		"BENCH_METRICS scene=%s frames=%d avg_ms=%.2f p95_ms=%.2f max_ms=%.2f fps=%.1f avg_dc=%.2f max_dc=%d no_hud_dc=%d"
		% [scene_path, n, avg_ms, p95_ms, max_frame_ms, fps, avg_dc, max_dc, no_hud_dc]
	)
	print(
		"BENCH_BUDGET max_dc=%.1f max_p95_ms=%.2f pass=%s"
		% [float(cfg["max_dc"]), float(cfg["max_p95_ms"]), str(budget_ok)]
	)

	instance.queue_free()
	for _i in 20:
		await physics_frame
	var freed := not is_instance_valid(instance)
	var ok := save_ok and budget_ok and freed
	print("CLEAN_EXIT ok=%s freed=%s" % [str(ok), str(freed)])
	quit(0 if ok else 1)
