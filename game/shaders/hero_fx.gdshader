// 刀光：hero/hero_fx.png 里烘好的月牙，R 通道三档亮度。只在出刀那一拍和下一拍有内容。
// 全是硬像素：三档颜色直接换，不做渐变和半透明。
shader_type canvas_item;
render_mode unshaded;

uniform vec4 edge : source_color = vec4(0.88, 0.87, 0.82, 1.0);   // 最亮一档 = 色板 vfx_blade_edge
uniform vec4 mid : source_color = vec4(0.60, 0.62, 0.63, 1.0);
uniform vec4 tail : source_color = vec4(0.36, 0.39, 0.42, 1.0);

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a <= 0.5) {
		COLOR = vec4(0.0);
	} else {
		COLOR = c.r > 0.83 ? edge : (c.r > 0.5 ? mid : tail);
	}
}
