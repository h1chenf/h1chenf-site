// 黑水：一面黑镜子。岸上的东西在水底下照一遍（stage.gd 的倒影镜头），按水的起伏抖开；灯火在微微起伏的水上拖成长长的一道，是现算的。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D wave : filter_linear_mipmap_anisotropic, repeat_enable; // RG 细波往哪边歪，BA 宽波
uniform sampler2D puff : filter_linear_mipmap, repeat_enable; // 雾的花
uniform sampler2D shore : filter_linear_mipmap, repeat_disable, hint_default_black; // 离岸多远：0.5 是岸线；G 是沫多的地方
uniform sampler2D net : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // 连成网的白沫
uniform vec3 chart = vec3(0.0, 0.0, 1.0);
uniform float reach = 12.0;
uniform vec4 drops[6]; // 人踩出来的水圈：x、z、过了几秒、多强
uniform vec3 deep = vec3(0.0006, 0.0010, 0.0017); // 水自己
uniform vec3 tint = vec3(0.80, 0.93, 1.08); // 映出来的偏一点蓝
uniform vec3 foam = vec3(0.30, 0.315, 0.33);
uniform float net_on = 1.0;
uniform float rough = 0.030; // 波有多陡
uniform float slow = 0.02;
uniform float mirror_gain = 0.86;
uniform float lamp_gain = 1.0; // 灯在水上拖的那一道多亮
uniform vec3 lamp_col = vec3(1.0, 0.90, 0.72);
uniform bool use_mirror = true;
uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
uniform mat4 mirror_view;
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = 0.0;
varying vec3 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 v = world - eye;
	float far = length(v);
	v /= far;
	float t = (clock < 0.0 ? TIME : clock) * slow;
	vec4 a = texture(wave, world.xz / vec2(5.3, 3.1) + vec2(0.13, 0.31) * t) - 0.5; // 横着长一点：倒影碎成一道道横的
	vec4 b = texture(wave, world.xz / vec2(17.0, 8.7) + vec2(-0.21, 0.09) * t) - 0.5;
	vec2 s = a.rg + b.rg * 0.9 + (a.ba + b.ba) * 1.1;
	vec2 fine = a.rg * 1.2 + (texture(wave, world.xz / vec2(1.9, 0.83) + vec2(-0.6, 0.8) * t).rg - 0.5) * 1.3;
	vec3 n = normalize(vec3(s.x, 0.0, s.y) * rough * 2.0 * (0.55 + 0.45 * exp(-far / 60.0)) + vec3(0.0, 1.0, 0.0));
	float ring_ = 0.0;
	for (int i = 0; i < 6; i++) { // 脚踩出来的一圈圈
		if (drops[i].w > 0.0) {
			vec2 o = (world.xz - drops[i].xy);
			float l = length(o);
			float e = l - drops[i].z * 0.95;
			float k = drops[i].w * exp(-drops[i].z * 1.5) * exp(-e * e * 26.0) * smoothstep(0.0, 0.12, l);
			n = normalize(n + vec3(o.x, 0.0, o.y) / max(l, 0.02) * k * cos(e * 21.0) * 0.16);
			ring_ += k * smoothstep(0.2, 1.0, cos(e * 21.0));
		}
	}
	float f = 0.022 + 0.978 * pow(1.0 - max(dot(-v, n), 0.0), 5.0);
	vec3 seen = vec3(0.0);
	if (use_mirror) {
		vec4 q = mirror_view * vec4(world, 1.0);
		vec2 uv = q.xy / q.w * 0.5 + 0.5;
		vec2 o = n.xz * vec2(0.45, 1.5) * (0.35 + 0.65 * smoothstep(2.0, 25.0, far));
		for (int i = 0; i < 4; i++) { // 顺着竖向拖开一点
			vec2 w = clamp(uv + o * (0.55 + 0.3 * float(i)), vec2(0.003), vec2(0.997));
			seen += min(to_linear(texture(mirror, vec2(w.x, 1.0 - w.y)).rgb), vec3(0.75)) * 0.25; // 火苗那么亮的封个顶，它那一道下头另算
		}
	}
	vec3 c = deep + seen * tint * mirror_gain * mix(f, 1.0, 0.012);

	// 灯火：雾里那十六盏（stage.gd 的 glow 每帧挑的），水面上朝着对的方向歪的一小片一小片都映得出它
	vec3 up_ = normalize(vec3(fine.x, 0.0, fine.y) * rough * 5.0 + vec3(0.0, 1.0, 0.0));
	vec2 slope = up_.xz / up_.y;
	for (int i = 0; i < 16; i++) {
		if (haze[i].w == 0.0) {
			break;
		}
		if (haze[i].w < 0.0) {
			continue;
		}
		vec3 l = haze[i].xyz + vec3(0.0, 0.15, 0.0) - world;
		float d2 = dot(l, l);
		l /= sqrt(d2);
		vec3 h = normalize(l - v);
		vec2 miss = h.xz / max(h.y, 0.05) - slope;
		vec2 across = normalize(v.xz + 1e-5);
		float down_ = dot(miss, across), wide_ = dot(miss, vec2(-across.y, across.x)); // 顺着看过去的方向拖得长，横里收得窄
		float lobe = exp(-down_ * down_ / 0.0150 - wide_ * wide_ / 0.0030) / 0.0210;
		float power = 1.9 * pow(haze[i].w / 0.0030, 1.333); // 雾里存的是多浓，换回灯有多亮
		float fl = 0.02 + 0.98 * pow(1.0 - max(dot(l, h), 0.0), 5.0);
		c += lamp_col * lamp_gain * power * fl * lobe / (4.0 * max(-v.y, 0.06)) / (d2 + 0.4) * max(l.y, 0.02);
	}

	// 沫：贴着石头和壳一圈细边，近岸的水面上连成一张网
	vec2 u = vec2((world.x - chart.x) / chart.z, 1.0 + (world.z - chart.y) / chart.z);
	if (u.x > 0.0 && u.x < 1.0 && u.y > 0.0 && u.y < 1.0) {
		vec4 sh = texture(shore, u);
		float d = (0.5 - sh.r) * reach; // 离岸几米
		float w = texture(puff, world.xz / 7.0 + t * 0.4).r + 0.5 * texture(puff, world.zx / 2.3).r - 0.75;
		vec2 warp = 0.12 * (texture(puff, world.zx / 9.0 + t * 0.2).rg - 0.5);
		float m1 = texture(net, world.xz / 4.6 + warp).r, m2 = texture(net, world.zx / 1.9 + warp * 1.7 + 0.31).r;
		float web = m1 * m1 * (0.35 + 0.65 * m2) + 0.22 * m2 * m2 * smoothstep(0.05, 0.6, m1);
		float line = exp(-pow((d - (0.10 + w * 0.35)) / (0.12 + far * 0.0035), 2.0)) * smoothstep(-0.4, 0.4, w + 0.2);
		c += foam * line * (0.25 + 1.2 * m2);
		c += foam * net_on * web * smoothstep(0.02, 0.50, sh.g + w * 0.35) * smoothstep(60.0, 18.0, far) * 3.6;
	}
	c += foam * ring_ * 0.35;
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
