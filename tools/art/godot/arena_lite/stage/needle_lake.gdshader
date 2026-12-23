// 地底针尖黑湖的水面：几乎全黑，只剩倒影；水上浮着一层雾，冻在蜡皮里的涟漪和裂缝自己发白。
// 倒影是水底下另一个镜头现画的（needle_lake.gd），这里按水的起伏把它抖开。和 Blender 的 paint.lake 对应。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
#include "needle_air.gdshaderinc"
uniform sampler2D mirror : filter_linear, repeat_disable; // 水底下那个镜头看到的
uniform mat4 mirror_view; // 那个镜头的投影 × 视角
uniform vec3 mirror_eye; // 那个镜头在哪
uniform sampler2D line : filter_linear_mipmap_anisotropic, repeat_disable; // 涟漪
uniform sampler2D crack : filter_linear_mipmap_anisotropic, repeat_disable; // 近处的裂缝
uniform sampler2D slope : filter_linear_mipmap, repeat_disable; // 水面往哪边歪
uniform sampler2D veil : filter_linear_mipmap, repeat_disable; // 水面的雾：红是多厚，绿是深浅的一半
uniform float dim = 1.0;
const vec3 FIELD = vec3(-34.0, -6.1, 68.0); // 涟漪、起伏、雾这三张图盖住哪一块：左、近边、边长（Blender 坐标）
const vec4 FRONT = vec4(-18.0, -6.3, 36.0, 17.0); // 裂缝那张
const vec3 LINE = vec3(0.80, 0.92, 1.00);
const vec3 VEIL_NEAR = vec3(0.05679, 0.07493, 0.10490);
const vec3 VEIL_FAR = vec3(0.03485, 0.04817, 0.07072);
const float STEEP = 0.12; // slope 图里 ±1 是多陡
const float GLASS = 1.95; // 折射率，和 paint.lake 的 IOR 一样
const int TAPS = 6;
varying vec3 world;

vec2 field(vec2 p) { // 出了图就照镜子接着铺
	vec2 u = (vec2(p.x, -p.y) - FIELD.xy) / FIELD.z;
	u = abs(mod(u + 1.0, 2.0) - 1.0);
	return vec2(u.x, 1.0 - u.y);
}

float inside(vec2 u) {
	vec2 s = step(vec2(0.0), u) * step(u, vec2(1.0));
	return s.x * s.y;
}

float fresnel(float c) {
	float g = sqrt(GLASS * GLASS - 1.0 + c * c);
	float a = (g - c) / (g + c);
	float b = (c * (g + c) - 1.0) / (c * (g - c) + 1.0);
	return 0.5 * a * a * (1.0 + b * b);
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 d = normalize(world - eye);
	float y = -world.z;

	// 倒影：一个像素在远处盖住好几道波，顺着视线分几份取
	float near_shore = smoothstep(12.0, 14.0, abs(world.x)) * (1.0 - smoothstep(9.0, 13.0, y)); // 礁石跟前，倒影贴着实物，抖得少
	float reach = mix(60.0, max(13.0 - y, 1.0), near_shore);
	float soft = reach / (reach + distance(world, eye));
	vec2 along = dFdy(world.xz);
	float lod = log2(max(length(dFdx(world.xz)) * float(textureSize(slope, 0).x) / FIELD.z, 1.0));
	float jitter = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec3 seen = vec3(0.0);
	for (int i = 0; i < TAPS; i++) {
		vec2 at = world.xz + along * ((float(i) + jitter) / float(TAPS) - 0.5);
		vec2 s = (textureLod(slope, field(at), lod).rg * 2.0 - 1.0) * STEEP * soft;
		vec3 n = normalize(vec3(-s.x, 1.0, s.y)); // 图里的“往里”是 -z
		vec3 r = reflect(d, n);
		r.y = max(r.y, 0.002);
		vec4 q = mirror_view * vec4(mirror_eye + r, 1.0);
		vec2 uv = clamp(q.xy / q.w * 0.5 + 0.5, vec2(0.002), vec2(0.998));
		seen += tex_in(texture(mirror, vec2(uv.x, 1.0 - uv.y)).rgb, OUTPUT_IS_SRGB) * fresnel(clamp(-dot(d, n), 0.0, 1.0));
	}
	vec3 c = seen / float(TAPS);

	// 水上的雾。人身后要亮一点，黑影子才看得见；人脚底下往前没有
	vec2 u = field(world.xz);
	vec2 v = texture(veil, u).rg;
	c = mix(c, mix(VEIL_NEAR, VEIL_FAR, smoothstep(15.0, 71.0, y)) * v.g * 2.0, v.r);

	// 涟漪、裂缝、针尖的光加在雾上头，从雾里透出来
	vec2 f = (vec2(world.x, y) - FRONT.xy) / FRONT.zw;
	float bright = texture(line, u).r * mix(1.35, 0.30, smoothstep(0.0, 16.0, distance(vec2(world.x, y), vec2(0.10, 19.6)))) * inside((vec2(world.x, y) - FIELD.xy) / FIELD.z);
	bright += texture(crack, vec2(f.x, 1.0 - f.y)).r * inside(f) * 0.13;
	c += LINE * bright;
	if (world.z > TIP) { // 视线穿过水面接着往下，打在光晕那张片的哪儿，就有多亮；和水面以上接得上
		vec2 q = eye.xy + d.xy / d.z * (TIP - eye.z);
		c += HALO * breath * clamp(tip_glow(q.x - 0.1, q.y), 0.0, 1.0);
	}
	ALBEDO = grain(color_out(through_air(c, world, eye) * dim, OUTPUT_IS_SRGB), FRAGCOORD.xy);
}
