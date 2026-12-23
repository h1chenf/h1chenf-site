// 照得出倒影的石头：地面（twin_floor）和当中的矮台（twin_dais）共用。底色、影子是烘好的，倒影是地底下另一个镜头现画的（twin_hall.gd）。
// 地面和 Blender 的 paint.marble 一样两层：面上一层像冰的清漆，倒影清楚；底下的石头磨得没那么光，倒影竖着拖长。矮台只有一层，颜色存在点上。
#include "color.gdshaderinc"
#include "twin_light.gdshaderinc"
#ifdef DAIS
const float HIGH = 0.15; // 台面离地多高
const float REACH = 36.0; // 台面上映出来的东西大约多远：拿这个补台面高出来的那一点
uniform vec3 cool = vec3(1.0);
uniform vec3 warm = vec3(1.0);
#else
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D night : filter_linear_mipmap, repeat_disable; // 天光收掉以后是几倍，存的是开过方的
uniform float top = 4.0; // 图里的 1 是几倍
#endif
uniform float room = 1.0; // 存的时候除以了多少：天窗正底下的地比白还亮
uniform sampler2D mirror : filter_linear, repeat_disable; // 地底下那个镜头看到的
uniform float mirrored = 0.0; // 0 = 没画倒影
uniform mat4 mirror_view; // 那个镜头的投影 × 视角
uniform vec3 mirror_eye; // 那个镜头在哪
uniform vec3 fog = vec3(0.4303, 0.4448, 0.4869); // 线性
uniform float fog_start = 24.0;
uniform float fog_half = 95.0;
uniform float dim = 1.0; // 灯灭时往下压
uniform vec4 stand[3]; // 站在地上的人：x、z、影子多大（米）、多深（0 = 没人）
const float COAT_IOR = 1.6;
const float STONE_IOR = 1.5;
const int TAPS = 9;
varying vec3 world;
varying float flat_up; // 朝上的面才有倒影

float fresnel(float c, float ior) {
	float g = sqrt(ior * ior - 1.0 + c * c);
	float a = (g - c) / (g + c);
	float b = (c * (g + c) - 1.0) / (c * (g - c) + 1.0);
	return 0.5 * a * a * (1.0 + b * b);
}

float rnd(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float wave(vec2 p) { // 平滑的噪声，0 到 1
	vec2 i = floor(p);
	vec2 f = p - i;
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(rnd(i), rnd(i + vec2(1, 0)), f.x), mix(rnd(i + vec2(0, 1)), rnd(i + vec2(1, 1)), f.x), f.y);
}

vec3 seen(vec3 d, bool srgb) { // 顺着 d 往上看，看到什么
	d.y = max(d.y, 0.0015);
	vec4 q = mirror_view * vec4(mirror_eye + d, 1.0);
	vec2 uv = clamp(q.xy / q.w * 0.5 + 0.5, vec2(0.001, 0.01), vec2(0.999, 0.99));
	vec3 c = tex_in(texture(mirror, vec2(uv.x, 1.0 - uv.y)).rgb, srgb);
	return c * (1.0 + 0.45 * smoothstep(0.7, 1.0, c.g)); // 图里最白只存到 1，亮蜡、矮台其实不止，倒影里补回来
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	flat_up = normalize(MODEL_NORMAL_MATRIX * NORMAL).y;
}

void fragment() {
	float g = gone(world, CAMERA_POSITION_WORLD);
	vec3 air = mix(fog, night_fog, g);
#ifdef DAIS
	vec3 c = to_linear(COLOR.rgb * room) * mix(vec3(1.0), UV.x * cool + UV.y * warm, g);
#else
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB) * room;
	if (dusk > 0.0) {
		vec3 k = texture(night, UV).rgb;
		c *= mix(vec3(1.0), k * k * top, g);
	}
#endif
	c = mix(c, air, haze(length(VERTEX), fog_start, fog_half));
	for (int i = 0; i < 3; i++) { // 脚下的影子：光从殿心高处来，脚边一小块最深，再往外、往镜头这边拖出去淡掉
		vec2 way = normalize(vec2(clamp(stand[i].x * 0.24, -1.4, 1.4), 1.0));
		vec2 q = world.xz - stand[i].xy;
		float far = clamp(dot(q, way) / (1.1 * stand[i].z + 1e-4), 0.0, 1.0);
		q = (q - way * far * 1.1 * stand[i].z) * vec2(0.75, 1.0) / (mix(0.40, 0.46, far) * stand[i].z + 1e-4);
		c *= 1.0 - min(stand[i].w * mix(1.9, 0.7, far), 0.95) * exp(-dot(q, q));
	}
	vec3 d = normalize(world - CAMERA_POSITION_WORLD);
	float up = clamp(-d.y, 0.0, 1.0);
	vec3 r = vec3(d.x, up, d.z);
#ifdef DAIS
	float coat = 0.0;
	float stone = flat_up > 0.7 ? mix(0.62, 0.38, smoothstep(0.034, 0.05, up)) : 0.04; // 台面没地面磨得光，贴着看也映不满；照 Blender 里量的
	r.y += 2.0 * HIGH / REACH;
#else
	float coat = mix(0.55, 0.16, smoothstep(5.0, 24.0, -world.z)) * fresnel(up, COAT_IOR);
	float stone = fresnel(up, STONE_IOR);
#endif
	if (mirrored > 0.5 && flat_up > 0.7) {
		float rough = 0.07 + 0.16 * smoothstep(0.35, 0.65, wave(world.xz * vec2(0.7, 1.0)) * 0.6 + wave(world.xz * vec2(1.9, 2.7)) * 0.4);
		float tall = 0.018 + rough * rough * 1.3; // 倒影竖着拖多长
		vec3 blur = vec3(0.0);
		float sum = 0.0;
		for (int i = 0; i < TAPS; i++) {
			float t = (float(i) + 0.5) / float(TAPS) * 2.0 - 1.0;
			float w = exp(-t * t * 2.2);
			blur += seen(vec3(r.x + t * tall * 0.10 * float((i % 2) * 2 - 1), r.y + t * tall * 1.6, r.z), OUTPUT_IS_SRGB) * w;
			sum += w;
		}
		vec3 clear = vec3(0.0);
#ifndef DAIS
		for (int i = 0; i < 4; i++) { // 左右各让开一点点，不然头顶那些细线的倒影像条形码
			clear += seen(r + vec3((float(i % 2) * 2.0 - 1.0) * 0.0016, float(i) * 0.004 - 0.006, 0.0), OUTPUT_IS_SRGB) * 0.25;
		}
#endif
		c = coat * clear + (1.0 - coat) * (stone * blur / sum + (1.0 - stone) * c);
	} else { // 不画倒影时拿雾的颜色垫着，亮度不变
		c = mix(c, air, coat + (1.0 - coat) * stone);
	}
	ALBEDO = color_out(c * dim, OUTPUT_IS_SRGB);
}
