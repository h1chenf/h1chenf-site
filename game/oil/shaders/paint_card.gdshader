// 画层：一张画好的图（Qwen 照 3D 结构画的，再按遮罩切出来的一层）贴在一块对着镜头的板上。
// 不受光、不加笔触：画上是什么就显示什么。近层带透明边；远景板不透明。
//
// Compatibility 渲染器会把 unshaded 的颜色先用一条近似公式转成线性、最后再用精确公式转回来，
// 两条公式在暗端对不上（8/255 出来只剩 2/255，暗部会糊成一片黑）。这里先反着算一遍，出来就和原图一样。
shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform bool use_alpha = false;
uniform float fade = 1.0;                 // 12-17 远景板换去过残影的那张时淡入用（默认 1 = 原样）

vec3 undo_toe(vec3 c) {
	vec3 y = mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));   // 精确的 sRGB → 线性
	vec3 x = c + 0.03;
	for (int i = 0; i < 4; i++) {                 // 牛顿法解 引擎那条近似公式(x) = y
		vec3 f = x * (x * (x * 0.305306011 + 0.682171111) + 0.012522878) - y;
		vec3 d = x * (x * 0.915918033 + 1.364342222) + 0.012522878;
		x -= f / d;
	}
	return x;
}

void fragment() {
	vec4 c = texture(tex, UV);
	ALBEDO = undo_toe(c.rgb);
	if (use_alpha) {
		ALPHA = c.a * fade;
	}
}
