// 主角在湿石板上的倒影：同一帧精灵上下翻过来、压扁，三级硬台阶往下淡出（不做连续渐变）。
shader_type canvas_item;
render_mode unshaded;

uniform vec4 tint : source_color = vec4(0.05, 0.055, 0.07, 1.0);
uniform float foot_v = 0.9;      // 脚底那一行在整张精灵表里的 V 坐标
uniform float body_v = 0.05;     // 一个身高（60px）在整张精灵表里占的 V

varying float alpha_in;

void vertex() {
	alpha_in = COLOR.a;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float d = (foot_v - UV.y) / body_v;
	if (c.a <= 0.5 || d < 0.0) {
		COLOR = vec4(0.0);
	} else {
		float a = d < 0.3 ? 0.36 : (d < 0.6 ? 0.22 : 0.11);
		COLOR = vec4(tint.rgb, a * alpha_in);
	}
}
