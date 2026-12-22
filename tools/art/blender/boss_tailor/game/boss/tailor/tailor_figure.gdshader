// 裁缝那张实时渲的 3D 图贴到画面上：颜色已经乘过透明度（边上不会有黑圈）。挨刀往雾色提一点；落败后从上往下化开。
shader_type canvas_item;
render_mode blend_premul_alpha;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 mist = vec3(0.50, 0.51, 0.53);
uniform vec3 ink = vec3(0.030, 0.031, 0.036);
uniform float flash = 0.0;
uniform float dissolve = 0.0;
uniform float top_y = 0.0;
uniform float bot_y = 1.0;
uniform float ground_y = 1e6;      // 扎进地里的那一截刃不画

varying float wy;

void vertex() {
	wy = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).y;
}

void fragment() {
	vec4 t = texture(TEXTURE, UV);
	vec3 c = mix(t.rgb, mist * t.a, 0.30 * flash);
	float a = t.a;
	float up = step(wy, ground_y);
	c *= up;
	a *= up;
	if (dissolve > 0.0) {
		c = mix(c, ink * a, clamp(dissolve * 2.0, 0.0, 0.9));
		float n = texture(noise_tex, UV * vec2(9.0, 4.0)).r;
		float h = clamp((wy - top_y) / max(bot_y - top_y, 1.0), 0.0, 1.0);
		float k = smoothstep(-0.04, 0.04, h - (dissolve * 1.25 - 0.1 + (n - 0.5) * 0.22));
		c *= k;
		a *= k;
	}
	COLOR = vec4(c, a);
}
