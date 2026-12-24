// 磨光的地面：底色照贴图（光已经烘在里头），再加上旁边那面墙的倒影。
// 墙事先摊平成一长条（arena_lite_twin/mirror.py），这里顺着反光的方向在平面上找打到墙脚线的哪一处、多高，去那一条上取色。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D strip : source_color, filter_linear_mipmap, repeat_disable;
uniform vec2 line[16]; // 墙脚线，平面上的 (x, z)
uniform float along[16]; // 走到这个点占全长几成
uniform int count = 0;
uniform float tall = 20.0; // 那一条有多高（米）
uniform float gloss = 0.8; // 倒影多亮：1 = 镜子
uniform float rough = 0.05; // 每远一米抹开多少米
uniform float deep = 1.0; // 大于 1：底色暗处更暗，阳光照到的地方不变多少。磨光的石头漫反射少，不压一压，倒影就被底色盖住了
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495); // 线性
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0;

varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 mirror_in(vec3 way, bool srgb) {
	float best = 1e6, u = 0.0;
	for (int i = 0; i + 1 < count; i++) {
		vec2 b = line[i + 1] - line[i], w = line[i] - at.xz;
		float den = way.x * b.y - way.z * b.x;
		float t = (w.x * b.y - w.y * b.x) / den, k = (w.x * way.z - w.y * way.x) / den;
		if (t > 0.0 && t < best && k >= 0.0 && k <= 1.0) {
			best = t;
			u = mix(along[i], along[i + 1], k);
		}
	}
	if (best > 9e5) {
		return fog;
	}
	vec2 size = vec2(textureSize(strip, 0));
	float wide = best * rough * size.y / tall; // 抹开多少格
	float lod = log2(1.0 + wide * 0.5);
	vec4 s = vec4(0.0);
	for (int j = -2; j <= 2; j++) { // 竖着多抹一点：贴着地面看，石头上的倒影是一道道竖的
		float h = best * way.y * (1.0 + 0.10 * float(j)) / tall;
		vec4 q = textureLod(strip, vec2(u, 1.0 - clamp(h, 0.0, 1.0)), lod);
		s += vec4(tex_in(q.rgb, srgb), 1.0) * (h < 1.0 ? q.a : 0.0);
	}
	s /= 5.0;
	return s.rgb + fog * (1.0 - s.a);
}

void fragment() {
	vec3 c = pow(tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB), vec3(deep));
	vec3 d = normalize(at - CAMERA_POSITION_WORLD);
	float f = (0.06 + 0.94 * pow(1.0 - abs(d.y), 4.0)) * gloss; // 越贴着地面看越像镜子
	c = c * (1.0 - 0.5 * f) + mirror_in(vec3(d.x, abs(d.y), d.z), OUTPUT_IS_SRGB) * f; // 底色只让一半，太阳照出来的亮斑才不会被倒影冲掉
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB);
}
