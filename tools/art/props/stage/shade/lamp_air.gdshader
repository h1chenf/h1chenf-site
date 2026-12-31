shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;
// 灯跟前让火照亮的那一团潮气：火苗那儿最亮，往外一点点淡到没有；toward 那边照得远，另一边让缸、让盆挡住了。是一团，不是一道光柱。
// 一片正对镜头的面，立在火苗后头一点，挨着地、挨着石头的地方自己淡掉。跟房间里的雾没关系，哪间房都一个样。

uniform float on : hint_range(0.0, 1.0) = 0.0;
uniform vec3 warm : source_color = vec3(1.0, 0.64, 0.30);
uniform float power = 0.30;                          // 当中多亮
uniform float core = 0.17;                           // 挨着火苗最亮的那一团多大（米）；再往外是淡淡一大片，有它五倍大
uniform vec2 size = vec2(8.0, 5.0);                  // 这片面多大（米），火苗在正中
uniform vec2 toward = vec2(-1.0, 0.0);               // 光往哪边去
uniform float back = 0.10;                           // 背着的那边剩几成
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float soft_noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 e = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y * 2.0);
	vec2 p = e * size * 0.5;
	float r = length(p);
	float side = mix(back, 1.0, smoothstep(-0.30, 0.60, dot(p / max(r, 0.0001), normalize(toward))));
	side = mix(1.0, side, smoothstep(0.04, 0.50, r));
	float clump = 0.84 + 0.32 * (0.65 * soft_noise(p * 0.9 + vec2(TIME * 0.05, 0.0)) + 0.35 * soft_noise(p * 2.3 - vec2(TIME * 0.09, 3.0)));      // 雾是一团团的，慢慢挪
	float g = (0.80 / (1.0 + pow(r / core, 1.7)) + 0.40 / (1.0 + pow(r / (core * 5.0), 2.0))) * (1.0 - smoothstep(0.25, 1.0, length(e))) * side * mix(1.0, clump, smoothstep(0.1, 0.8, r));
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	g *= smoothstep(0.0, 1.0, VERTEX.z - q.z / q.w);                                  // 后头紧挨着东西的地方淡掉，不留一道硬边
	float dither = (hash(FRAGCOORD.xy + fract(TIME) * 61.0) - 0.5) / 255.0;
	ALBEDO = max(warm * g * power * on + dither * step(0.001, g * on), vec3(0.0));
}
