// 主角：黑，但不是平涂的死黑。灯照到的那一侧，布的边上亮起一道暖的；离灯远了，身上发冷、发淡。
// 灯都是场地里真有的灯（man.gd 每帧挑最亮的八盏），没有跟着他走的光，也没有描边：灯在哪边，哪边才亮。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "blade.gdshaderinc"
uniform int kind = 0; // 0 布 1 皮、铜 2 头发 3 皮肤 4 黑线 5 刀身 6 刀刃
uniform vec4 lamp[8]; // 在哪、多亮
uniform vec4 see[8]; // 腿、腰、头各露出几成；第四个：1 是冷光
uniform vec3 amb[6]; // 四面来的光：右 左 上 下 后 前（Godot 的 +x -x +y -y +z -z）
uniform vec3 feet;
uniform float near = 0.0;
uniform vec3 lamp_col = vec3(1.06, 0.88, 0.62);
uniform vec3 cold_col = vec3(0.84, 0.95, 1.12);
uniform vec3 solid_ = vec3(0.0042, 0.0040, 0.0040); // 灯边：身子实
uniform vec3 pale_ = vec3(0.0048, 0.0058, 0.0074); // 离灯远：偏冷、偏淡
uniform float rim = 14.0; // 边上那一道多亮
uniform float cold_rim = 1.6; // 头顶、天边的冷光在边上亮多少
uniform float cloth = 0.016; // 布吃进去以后还剩几成
uniform float blade_soak = 0.30; // 走进光刀里：布面吃进去几成、边上那一道多亮。人还是黑的，只在朝光那边亮一条
uniform float blade_rim = 0.11;
uniform float back = 1.6; // 旁边发亮的壳在边上映过来多少
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec4 rest;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	rest = CUSTOM0;
}

vec3 around(vec3 n) {
	vec3 q = n * n;
	return q.x * (n.x > 0.0 ? amb[0] : amb[1]) + q.y * (n.y > 0.0 ? amb[2] : amb[3]) + q.z * (n.z > 0.0 ? amb[4] : amb[5]);
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	if (eye.y < water && world.y < water) {
		discard;
	}
	vec3 v = normalize(eye - world);
	vec3 n = normalize(facing) * (FRONT_FACING ? 1.0 : -1.0);
	float nv = clamp(dot(n, v), 0.0, 1.0);
	float open = mix(0.35, 1.0, rest.w); // 衣褶里、胳肢窝暗一点
	float h = clamp((world.y - feet.y) / 1.7, 0.0, 1.0);
	vec3 part = h < 0.5 ? vec3(1.0 - h * 2.0, h * 2.0, 0.0) : vec3(0.0, 2.0 - h * 2.0, h * 2.0 - 1.0);

	// 每样东西反光的脾气：布毛茸茸的，边上亮一圈；皮和铜有一小片；刀是一条线
	float fuzz = 1.0, gloss = 0.0, sharp = 8.0;
	float width = 2.6;
	if (kind == 1) { fuzz = 0.55; gloss = 0.35; sharp = 26.0; }
	if (kind == 2) { fuzz = 0.9; gloss = 0.16; sharp = 14.0; }
	if (kind == 3) { fuzz = 0.75; gloss = 0.05; sharp = 10.0; }
	if (kind == 4) { fuzz = 0.5; gloss = 0.22; sharp = 40.0; }
	if (kind == 5) { fuzz = 0.10; gloss = 2.2; sharp = 90.0; }
	if (kind == 6) { fuzz = 0.10; gloss = 6.0; sharp = 60.0; }

	vec3 c = mix(pale_, solid_, near) * mix(0.75, 1.0, open);
	vec3 around_ = around(n);
	c += around_ * cloth * open;
	float edge = pow(1.0 - nv, width);
	float in_ = 0.5 * nv / max(fwidth(nv), 0.0001) * 1080.0 / VIEWPORT_SIZE.y; // 离轮廓几个像素（按 1080p 算）。圆的地方才算得准，一整片斜着的布离得远，不会整片亮起来
	float hair_ = 1.35 * (1.0 - smoothstep(0.5, 2.1, in_)) * clamp(fwidth(nv) * 12.0, 0.18, 1.0) + 0.08 * edge; // 灯照出来的那一道：一两个像素宽，往里就收掉
	vec3 even_ = (amb[0] + amb[1] + amb[2] + amb[3] + amb[4] + amb[5]) / 6.0; // 四面一样的那一份不算：只有比四周亮的那一边，边上才亮，不会成一圈描边
	c += max(around_ - even_ * 1.15, vec3(0.0)) * edge * back * fuzz * open;
	for (int i = 0; i < 8; i++) {
		if (lamp[i].w <= 0.0) {
			break;
		}
		vec3 l = lamp[i].xyz - world;
		float d2 = dot(l, l);
		l /= sqrt(d2);
		float e = lamp[i].w * dot(see[i].xyz, part) / (d2 + 0.12);
		e /= 1.0 + e * 5.0; // 挨得太近不至于照成一片白
		float nl = dot(n, l);
		vec3 col = mix(lamp_col, cold_col, see[i].w);
		float soak = pow(clamp((nl + 0.3) / 1.3, 0.0, 1.0), 1.5); // 布面上化开的一层
		float line = hair_ * smoothstep(-0.15, 0.55, nl); // 朝灯那一侧的边
		float spot = gloss * pow(max(dot(n, normalize(l + v)), 0.0), sharp);
		c += col * e * open * (cloth * soak * (see[i].w > 0.5 ? 1.0 : 1.6) + (see[i].w > 0.5 ? cold_rim : rim) * fuzz * line + spot * 2.0);
	}
	for (int i = 0; i < 2; i++) { // 走进光刀里：照到的那一半有一层冷的，边上一道亮，界线是利的
		vec3 to = i == 0 ? blade_a_to : blade_b_to, col = i == 0 ? blade_a_col : blade_b_col;
		if (col.g <= 0.0) {
			continue;
		}
		float s = i == 0 ? in_a(world, 0.0) : in_b(world, 0.0);
		float nl = dot(n, to);
		c += col * s * open * (cloth * blade_soak * pow(clamp((nl + 0.2) / 1.2, 0.0, 1.0), 1.5) + blade_rim * fuzz * hair_ * smoothstep(0.05, 0.60, nl) + 0.10 * gloss * pow(max(dot(n, normalize(to + v)), 0.0), sharp));
	}
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
