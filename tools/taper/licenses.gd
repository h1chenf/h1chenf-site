extends SceneTree
## 把 Godot 自己和它用到的第三方库的许可证写成一个文本，跟着压缩包一起发。
func _initialize() -> void:
	var o: PackedStringArray = PackedStringArray(["Godot Engine", "", Engine.get_license_text(), "", "Third-party components used by Godot Engine", ""])
	for c: Dictionary in Engine.get_copyright_info():
		o.append("- " + str(c.name))
		for p: Dictionary in c.parts:
			for w: String in p.copyright:
				o.append("    (c) " + w)
			o.append("    License: " + str(p.license))
	o.append("")
	var all: Dictionary = Engine.get_license_info()
	for k: String in all:
		o.append_array(["", "==== " + k + " ====", "", all[k]])
	var f: FileAccess = FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	f.store_string("\r\n".join("\n".join(o).split("\n")))
	f.close()
	quit()
