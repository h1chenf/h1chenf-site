shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 灯投在墙上、地上的影子。点上存的是有多浓（开过方），边上自己化开。
// 她的影子以后会随着他一次次碎掉变淡，改 strong 就行；猫的一直不变（docs/08）。

uniform vec3 ink : source_color = vec3(0.098, 0.083, 0.069);
uniform float strong = 1.0;
uniform vec2 fade = vec2(-9.0, -8.0);        // 从多高往下化掉
uniform float low = 1.0;                     // 化到最淡剩几成
varying float k;
varying float y;

void vertex() {
	k = COLOR.r * COLOR.r;
	y = VERTEX.y;
}

void fragment() {
	ALBEDO = ink;
	ALPHA = k * strong * mix(low, 1.0, smoothstep(fade.x, fade.y, y));
}
