// 磨光的白石板：一块块斜着铺，每块的纹各走各的；花窗的影子、倒影、天光都落在上面。
// 四面来的光和别的东西挡掉的太阳在 lightmap 里（从上往下看的一张图）。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "day.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable; // RG 纹（粗、细），B 深浅，A 磨得多亮
uniform sampler2D lightmap : filter_linear, repeat_disable, hint_default_white; // RGB 光（开方存），A 晒不晒得到
uniform vec4 chart = vec4(0.0, 0.0, 1.0, 1.0); // lightmap 盖住哪一块：左、远边（Godot 的 z）、宽、长
uniform vec3 body = vec3(0.74, 0.73, 0.76);
uniform vec3 vein_col = vec3(0.50, 0.50, 0.57);
uniform vec2 plate = vec2(3.4, 2.3); // 一块多大
uniform vec2 lay = vec2(0.80, 0.60); // 铺的方向
uniform float joint = 0.010;
uniform float range = 3.0;
uniform float shine = 1.0; // 倒影多亮
uniform float sunny_gain = 1.0; // 花影里的亮斑再亮几倍
uniform bool use_mirror = false;
uniform sampler2D mirror : filter_linear_mipmap, repeat_disable, hint_default_black;
uniform mat4 mirror_view;
uniform float mirror_on = 1.0;
uniform float water = -1000.0;
varying vec3 world;

void vertex() {
	world = VERTEX;
}

float rnd(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 v = eye - world;
	float far = length(v);
	v /= far;
	vec2 g = vec2(dot(world.xz, lay), dot(world.xz, vec2(-lay.y, lay.x)));
	float row = floor(g.y / plate.y);
	g.x += rnd(vec2(row, 3.0)) * plate.x;
	vec2 id = vec2(floor(g.x / plate.x), row);
	vec2 in_ = g - id * plate;
	float e = min(min(in_.x, plate.x - in_.x), min(in_.y, plate.y - in_.y)); // 离缝多远
	float w = length(fwidth(world.xz)) * 0.7;
	float r1 = rnd(id), r2 = rnd(id + 17.0), turn = 6.2831853 * r2;
	vec2 q = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * g / 5.2 + vec2(r1, r2) * 7.0;
	vec4 t = textureGrad(tex, q, dFdx(world.xz).xy / 5.2, dFdy(world.xz).xy / 5.2);
	float seam = (1.0 - smoothstep(joint - w, joint + w, e)) * min(joint / w, 1.0);
	vec3 base = mix(body * (0.90 + 0.10 * r1) * (0.72 + 0.56 * t.b), vein_col, clamp(t.r * 0.75 + t.g * 0.40, 0.0, 1.0));
	base = mix(base, vec3(0.20, 0.20, 0.24), seam * 0.75);
	vec4 lm = texture(lightmap, (world.xz - chart.xy) / chart.zw);
	vec3 light = lm.rgb * lm.rgb * range;
	float hot = lm.a * sun_dir.y * sunny(world);
	vec3 c = base * (light + sun_col * hot * sunny_gain);

	float f = 0.045 + 0.95 * pow(1.0 - max(v.y, 0.0), 5.0);
	f = f * 0.80 * (1.0 - 0.7 * seam);
	vec3 tilt = vec3((t.a - 0.5) * 0.012 + (r1 - 0.5) * 0.006, 1.0, (r2 - 0.5) * 0.008);
	vec3 r = reflect(-v, normalize(tilt));
	vec3 seen = reflected(vec3(r.x, abs(r.y), r.z), 2.0);
	if (use_mirror && mirror_on > 0.0) {
		vec4 h = mirror_view * vec4(world, 1.0);
		vec2 uv = h.xy / h.w * 0.5 + 0.5;
		uv.y = 1.0 - uv.y;
		uv += tilt.xz * vec2(1.0, 2.0);
		vec3 sum = vec3(0.0);
		float all = 0.0;
		for (int i = 0; i < 9; i++) { // 顺着竖向拖开：离倒影里的东西越远拖得越长
			float o = float(i) - 4.0;
			float k = exp(-o * o * 0.10);
			vec2 z = clamp(uv + vec2(0.0, o * 0.0075), vec2(0.002), vec2(0.998));
			sum += to_linear(textureLod(mirror, z, 2.0).rgb) * k;
			all += k;
		}
		seen = mix(seen, sum / all, mirror_on);
	}
	c += seen * f * shine * (0.55 + 0.45 * t.a);
	ALBEDO = finish(ease(airy(c, world, eye) * dim), OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
