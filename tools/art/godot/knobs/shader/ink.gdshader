// 描线：盖在镜头前的一片，只看远近（兼容模式拿不到朝向）。
// 远近的倒数在一块平面上是匀着变的，哪里突然拐弯，哪里就是棱或者轮廓；拐得越急线越实。只要凸出来的，凹缝不描。
// 先画线，再画人和雾：人身上没有线，雾盖得住线。
shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D depth : hint_depth_texture, filter_linear, repeat_disable;
uniform sampler2D under : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform float cell = 1.0; // 像素画法：几个小点合成一格，一格里的线一样浓
uniform float wide = 1.6; // 线多粗（像素）
uniform float full = 0.0; // 0 只在灯照到的地方，1 铺满
uniform float strong = 1.0;
uniform vec2 crease = vec2(0.55, 1.35); // 拐多急才开始有线、多急就描实
uniform vec2 away = vec2(16.0, 42.0); // 多远开始淡、多远没有
uniform vec3 cool = vec3(0.60, 0.67, 0.74); // 线的颜色（显示值）
uniform vec3 warm = vec3(0.95, 0.80, 0.56);
uniform vec4 lamps[24]; // 近处的灯：在哪、照多远；0 是没有

void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, 1.0, 1.0);
}

float far_at(vec2 uv, mat4 inv) {
	vec4 v = inv * vec4(uv * 2.0 - 1.0, texture(depth, uv).r * 2.0 - 1.0, 1.0);
	return -v.w / v.z; // 离镜头多远的倒数
}

void fragment() {
	vec2 px = 1.0 / VIEWPORT_SIZE;
	vec2 at = (floor(FRAGCOORD.xy / cell) + 0.5) * cell * px;
	vec2 step_ = px * (cell > 1.0 ? cell : wide);
	float scale = 1.0 / (step_.x * abs(INV_PROJECTION_MATRIX[0][0]) * 2.0);
	float sum = 0.0, zc = 0.0;
	for (int k = 0; k < 4; k++) { // 四个差半格的地方各看一次，线边才不碎
		vec2 q = at + (vec2(float(k & 1), float(k >> 1)) - 0.5) * 0.5 * step_;
		float c = far_at(q, INV_PROJECTION_MATRIX);
		float l = far_at(q - vec2(step_.x, 0.0), INV_PROJECTION_MATRIX), r = far_at(q + vec2(step_.x, 0.0), INV_PROJECTION_MATRIX);
		float u = far_at(q - vec2(0.0, step_.y), INV_PROJECTION_MATRIX), d = far_at(q + vec2(0.0, step_.y), INV_PROJECTION_MATRIX);
		float lean = 1.0 + 0.5 * (abs(min(c - l, r - c)) + abs(min(c - u, d - c))) * scale / max(c, 1e-4); // 斜着看过去的面，拐弯看着都急，要打折
		float bend = max(2.0 * c - l - r, 2.0 * c - u - d) * scale / max(c, 1e-4) / lean;
		sum += smoothstep(crease.x, crease.y, bend);
		zc = max(zc, c);
	}
	sum *= 0.25;
	float z = 1.0 / max(zc, 1e-4);
	float deep = z - skip.w; // 镜头退出去的那一截不算远
	vec4 v = INV_PROJECTION_MATRIX * vec4(at * 2.0 - 1.0, 0.0, 1.0);
	vec3 world = (INV_VIEW_MATRIX * vec4(v.xyz / -v.z * z, 1.0)).xyz;
	float near = 1.0 - smoothstep(away.x, away.y, deep);
	float glow = 0.0;
	for (int i = 0; i < 24; i++) {
		if (lamps[i].w <= 0.0) {
			break;
		}
		float t = clamp(1.0 - distance(world, lamps[i].xyz) / lamps[i].w, 0.0, 1.0);
		glow = max(glow, t);
	}
	glow = smoothstep(0.0, 0.75, glow);
	vec3 here = textureLod(under, at, 3.0).rgb;
	float lit = dot(here, vec3(0.2126, 0.7152, 0.0722));
	float soft = smoothstep(0.20, 0.50, lit) * (1.0 - smoothstep(10.0, 22.0, deep)); // 没登记的光照亮的地方也算灯边
	float where_ = mix(max(glow, soft * 0.8), max(0.55, glow), full);
	ALBEDO = mix(cool * mix(0.72, 1.0, smoothstep(0.05, 0.4, lit)), warm, glow * 0.85);
	ALPHA = clamp(sum * near * where_ * strong, 0.0, 1.0);
}
