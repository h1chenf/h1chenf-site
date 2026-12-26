// 蜡：光不停在面上。头顶的冷光渗进去化开，火从里头透出来，薄的地方亮，厚的地方暗、偏暖。
// 点上带的：COLOR 照到面上的光 + 敞不敞亮；CUSTOM0 光从哪边来 + 深浅；CUSTOM1 （空）、火透过来几成、（空）、棱和缝。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "wet.gdshaderinc"
uniform sampler2D along : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // 纹_珠：料子里头顺着拱走的丝
uniform float grain = 1.0; // 丝多明显；没有 UV 的小壳填 0
uniform float silk = 0.10; // 丝在面上鼓出来多少
uniform vec3 body = vec3(0.66, 0.665, 0.655);
uniform float soft = 0.42; // 光往背面渗过去多少
uniform vec3 fire = vec3(1.06, 0.98, 0.84); // 火刚透出来什么颜色
uniform vec3 deep = vec3(0.98, 0.76, 0.52); // 在蜡里走远了什么颜色
uniform float glow = 1.0;
uniform float film = 1.0;
uniform float hue = 0.035; // 珠母色：青一点、紫一点
uniform float gain = 1.0;
uniform float range = 6.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec4 lit;
varying vec4 from;
varying vec4 sort;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	lit = vec4(COLOR.rgb * COLOR.rgb * range, COLOR.a);
	from = unpack(CUSTOM0.x) * 2.0 - vec4(1.0, 1.0, 1.0, 0.0);
	sort = unpack(CUSTOM1.x);
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	if (eye.y < water && world.y < water) {
		discard;
	}
	vec3 shone = max(lit.rgb, vec3(0.0));
	shone.g = clamp(shone.g, min(shone.r, shone.b), max(shone.r, shone.b));
	vec3 n = normalize(facing);
	vec3 v = normalize(eye - world);
	vec4 g = vec4(0.5);
	vec3 m = n;
	if (grain > 0.0) {
		vec3 px = dFdx(world), py = dFdy(world);
		vec2 ux = dFdx(UV), uy = dFdy(UV);
		g = mix(vec4(0.5), texture(along, UV), grain);
		vec2 q = g.rg * 2.0 - 1.0;
		vec3 e1 = normalize(px * uy.y - py * ux.y + 1e-9), e2 = normalize(py * ux.x - px * uy.x + 1e-9);
		vec3 s = (e1 * q.x + e2 * q.y) * sign(ux.x * uy.y - uy.x * ux.y) * 2.0 * silk;
		m = normalize(n + s - n * dot(s, n));
	}
	float nv = clamp(dot(m, v), 0.0, 1.0);
	float k = min(length(from.xyz), 1.0);
	vec3 d = from.xyz / max(k, 0.001);
	float bent = (dot(m, d) * (1.0 - soft) + soft) / max(dot(n, d) * (1.0 - soft) + soft, 0.2);
	vec3 light = shone * gain * ((1.0 - k) + k * clamp(bent, 0.0, 1.8));
	float tone = from.a * (0.58 + 0.84 * g.b);
	float turn = 6.283 * (g.b * 1.3 + g.a * 0.9 + 0.8 * nv);
	vec3 skin = body * (1.0 + hue * vec3(cos(turn), cos(turn + 2.4), cos(turn + 4.4)));
	vec3 c = skin * tone * light;
	// 从里头透出来的火
	float t = sort.g * (0.80 + 0.40 * g.a) * mix(1.0, from.a, 0.7);
	c += glow * t * mix(deep, fire, smoothstep(0.02, 0.55, t));
	// 面上那层油润的光：很宽、很淡
	vec3 r = reflect(-v, m);
	float f = 0.040 + 0.45 * pow(1.0 - nv, 5.0);
	c += mirrored(r, 0.42) * f * film * lit.a * smoothstep(-0.4, 0.1, r.y);
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
