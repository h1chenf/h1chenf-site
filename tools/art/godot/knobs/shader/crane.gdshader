// 濡墨鹤：每格的点和朝向存在图里，照格子摆，两格当中接起来。洇影是墨，本来就黑；三种受光看它像不像 3D 人物。
// 和主角一样走透明那一趟，身上不描线。
shader_type spatial;
render_mode unshaded, blend_mix, cull_back, shadows_disabled, depth_draw_always, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D pose : filter_nearest, repeat_disable;
uniform int wide = 2048;
uniform int rows = 4;
uniform vec2 frame = vec2(0.0); // 前一格、后一格
uniform float between = 0.0;
uniform int body = 0; // 0 照常受光，1 三档明暗，2 剪影加边光
uniform vec3 lamp_dir = vec3(0.4, 0.8, 0.4); // 最近那盏灯在哪边
uniform vec3 lamp_col = vec3(0.0);
uniform vec3 sky = vec3(0.30, 0.34, 0.39); // 头顶的冷光
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying float kind;

vec3 fetch(int f, int half_, int id) {
	return texelFetch(pose, ivec2(id % wide, (f * 2 + half_) * rows + id / wide), 0).xyz;
}

void vertex() {
	int id = VERTEX_ID;
	VERTEX = mix(fetch(int(frame.x), 0, id), fetch(int(frame.y), 0, id), between);
	NORMAL = normalize(mix(fetch(int(frame.x), 1, id), fetch(int(frame.y), 1, id), between) + 1e-5);
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	kind = UV.x;
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < water && world.y < water) {
		discard;
	}
	vec3 n = normalize(facing), v = normalize(CAMERA_POSITION_WORLD - world);
	int k = int(kind + 0.5);
	vec3 base = k == 2 ? vec3(0.16, 0.16, 0.15) : k == 3 ? vec3(0.20, 0.21, 0.22) : vec3(0.017, 0.019, 0.023);
	float gloss = k >= 2 ? 40.0 : 22.0;
	float top = 0.5 + 0.5 * n.y, side = max(dot(n, lamp_dir), 0.0);
	float spec = pow(max(dot(n, normalize(v + vec3(-0.3, 0.9, -0.2))), 0.0), gloss) * 0.10;
	float spec2 = pow(max(dot(n, normalize(v + lamp_dir)), 0.0), gloss) * 0.14;
	vec3 c = base * (sky * (0.25 + 1.5 * top * top) + lamp_col * side) + sky * spec + lamp_col * spec2;
	float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0) * smoothstep(-0.1, 0.7, n.y + 0.35 * dot(n, lamp_dir));
	if (body == 1) {
		float g = (0.25 + 1.5 * top * top) * 0.45 + dot(lamp_col, vec3(0.33)) * side * 1.2;
		float s = fwidth(g) * 0.7;
		float lift = 0.22 + 0.55 * smoothstep(0.38 - s, 0.38 + s, g) + 1.5 * smoothstep(0.78 - s, 0.78 + s, g);
		c = base * lift * mix(vec3(0.95, 1.0, 1.08), normalize(lamp_col + 0.02) * 1.7, clamp(dot(lamp_col, vec3(0.5)), 0.0, 0.6));
	} else if (body == 2) {
		c = vec3(0.0046, 0.0048, 0.0058);
		c += (sky * 0.16 + lamp_col * 0.30) * smoothstep(0.22, 0.42, rim);
	}
	c = mix(c, airy(c, world, CAMERA_POSITION_WORLD), 0.3); // 贴着路的薄雾是垫在人身后的，盖到它身上就看不清了
	ALBEDO = finish(c * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = 1.0;
}
