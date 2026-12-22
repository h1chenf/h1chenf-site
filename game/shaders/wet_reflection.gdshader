// 主角在湿石板上的倒影：同一张遮罩上下翻过来、压扁，三级硬台阶往下淡出（不做连续渐变）。
shader_type canvas_item;
render_mode unshaded;

uniform vec4 tint : source_color = vec4(0.05, 0.055, 0.07, 1.0);
uniform float foot_v = 0.9;      // 脚底在贴图里的 V 坐标

void fragment() {
	vec4 m = texture(TEXTURE, UV);
	bool s = m.a > 0.5 && m.g < 0.5;
	float d = clamp((foot_v - UV.y) / foot_v, 0.0, 1.0);
	float a = d < 0.3 ? 0.36 : (d < 0.6 ? 0.22 : 0.11);
	COLOR = s ? vec4(tint.rgb, a) : vec4(0.0);
}
