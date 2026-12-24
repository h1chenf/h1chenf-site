// 侧面看的地面。贴图里只有漫反射，磨光石头上的倒影在这里现算：镜头跟着人走，倒影烘不死。
// 靠里那排柱子、栏杆事先摊平成 映.png（light_bake.py），顺着反光的方向找打在那面墙的哪一处、多高，去那张图上取色；打不着的是天。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, ambient_light_disabled;
#include "color.gdshaderinc"
#include "fog.gdshaderinc"
uniform sampler2D tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D strip : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D sky : source_color, filter_linear_mipmap, repeat_enable;
uniform float rough = 0.03; // 倒影每远一米上下抹开多少米
const float WALL = -3.1; // 那面墙的 z
const vec2 SPAN = vec2(-6.0, 84.0); // 映.png 左右两头的 x
const float TALL = 11.25; // 映.png 多高（米）
const float GLOW = 0.135; // 贴图里自发光占几成：这一份不会因为贴着看就让给倒影
const vec3 GREY = vec3(0.2126, 0.7152, 0.0722);

varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// 反光有多强：贴着看像镜子，低头看只剩一成。折射率 2.1，和做细版的石头一样
float shine(float c) {
	float g = sqrt(2.1 * 2.1 - 1.0 + c * c);
	float a = (g - c) / (g + c);
	float b = (c * (g + c) - 1.0) / (c * (g - c) + 1.0);
	return 0.5 * a * a * (1.0 + b * b);
}

// 照在石头上的天光：比看见的天灰，左后上方来得多（做细版 paint.py 的 world）
vec3 sky_in(vec3 d, bool srgb) {
	vec2 uv = vec2(0.5 - atan(-d.z, d.x) / TAU, 0.5 - asin(clamp(d.y, -1.0, 1.0)) / PI);
	vec3 c = tex_in(textureLod(sky, uv, 3.0).rgb, srgb);
	c = mix(c, vec3(dot(c, GREY)), 0.62);
	return c * mix(0.648, 1.814, smoothstep(-0.65, 0.55, dot(d, vec3(0.300, 0.520, -0.800))));
}

vec3 mirror_in(vec3 d, bool srgb) {
	vec3 back = sky_in(d, srgb);
	if (d.z > -0.001) {
		return back;
	}
	float far = max((WALL - at.z) / d.z, 0.0);
	float x = (at.x + d.x * far - SPAN.x) / (SPAN.y - SPAN.x), blur = 0.01 + rough * far;
	if (x < 0.0 || x > 1.0) {
		return back;
	}
	float lod = log2(1.0 + 0.4 * blur * float(textureSize(strip, 0).y) / TALL);
	vec3 sum = vec3(0.0);
	float n = 0.0;
	for (int j = -7; j <= 7; j++) { // 只竖着抹：贴着地面看，石头上的倒影是一道道竖的
		float w = exp(-0.045 * float(j * j));
		float h = abs(far * d.y + 0.43 * blur * float(j)) / TALL;
		vec4 q = textureLod(strip, vec2(x, 1.0 - min(h, 0.995)), lod);
		sum += w * mix(back, tex_in(q.rgb, srgb), q.a);
		n += w;
	}
	return sum / n;
}

void fragment() {
	vec3 c = tex_in(texture(tex, UV).rgb, OUTPUT_IS_SRGB);
	vec3 d = normalize(at - CAMERA_POSITION_WORLD);
	d.y = max(abs(d.y), 0.001);
	float f = shine(d.y);
	c = c * mix((1.0 - f) / 0.874, 1.0, GLOW) + mirror_in(d, OUTPUT_IS_SRGB) * f; // 漫反射是正上方看着烘的，那时已经让出去 0.126
	float l = dot(c, GREY);
	c *= l > 0.656 ? (0.656 + 0.0924 * (1.0 - exp((0.656 - l) / 0.0924))) / l : 1.0; // 收在 8.8 以下，和别的贴图一样（paint.shoulder）
	ALBEDO = color_out(mix(c, fog, haze(length(VERTEX))), OUTPUT_IS_SRGB);
}
