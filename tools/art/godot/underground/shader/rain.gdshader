// 雨丝：一盒子随便撒的点跟着镜头走，往下掉，出了盒子再从头上进来。雨自己不亮，落进光里才看得见。屋檐底下没有雨（cover 那张图记着每处头顶多高有东西挡着）。
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "blade.gdshaderinc"
uniform vec3 box = vec3(30.0, 13.0, 20.0); // 宽、高、多深
uniform vec3 fall = vec3(-1.1, -12.5, 0.0);
uniform float trail = 0.052; // 一道拖几秒长
uniform float thin = 0.0035;
uniform vec3 mist = vec3(0.10, 0.12, 0.14); // 没有灯的地方，天光让它亮多少
uniform float blade_gain = 0.55;
uniform float lamp_gain = 60.0;
uniform sampler2D cover : filter_nearest, repeat_disable, hint_default_black;
uniform vec4 cover_at = vec4(-14.0, 8.0, 70.0, 36.0); // 左边 x、最靠镜头的 z、多宽、多深
uniform float cover_top = 16.0;
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 shine;

void vertex() {
	float t = clock < 0.0 ? TIME : clock;
	vec3 s = vec3(VERTEX.x, VERTEX.y, -VERTEX.z);
	float quick = 0.80 + 0.40 * fract(s.x * 91.7 + s.z * 13.1);
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 o = eye + vec3(-0.5 * box.x, -4.6, -1.2 - box.z);
	vec3 p = o + mod(s * box + fall * quick * t - o, box);
	vec3 d = normalize(fall);
	float far = length(p - eye);
	float w = max(thin, far * 0.00055);
	vec3 side = normalize(cross(d, p - eye));
	vec3 q = p - fall * quick * trail * UV.y + side * w * (UV.x * 2.0 - 1.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(q, 1.0);
	vec2 u = vec2((p.x - cover_at.x) / cover_at.z, (cover_at.y - p.z) / cover_at.w);
	float roof = textureLod(cover, clamp(u, vec2(0.001), vec2(0.999)), 0.0).r * cover_top;
	vec3 c = mist;
	c += blade_gain * (blade_a_col * in_a(p, 0.0) + blade_b_col * in_b(p, 0.0));
	for (int i = 0; i < 16; i++) {
		if (haze[i].w == 0.0) {
			break;
		}
		if (haze[i].w > 0.0) {
			vec3 l = haze[i].xyz - p;
			c += haze_col * haze[i].w * lamp_gain * exp(-dot(l, l) * 0.25) * haze_on;
		}
	}
	float ok = p.y > roof - 0.05 && p.y > water ? 1.0 : 0.0;
	shine = c * (thin / w) * ok * exp(-max(far - 9.0, 0.0) * 0.045) * smoothstep(1.5, 4.0, far) * dim;
}

void fragment() {
	float x = abs(UV.x * 2.0 - 1.0);
	ALBEDO = to_srgb(shine) * (1.0 - x) * smoothstep(0.0, 0.12, UV.y) * smoothstep(1.0, 0.35, UV.y);
	ALPHA = 1.0;
}
