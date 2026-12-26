// 檐口滴下来的水：一道道竖着的细线，断断续续往下掉。UV：横着哪一边、掉了多长；UV2：一共多长、各自的拍子。
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "blade.gdshaderinc"
uniform float thin = 0.0055;
uniform vec3 mist = vec3(0.07, 0.085, 0.10);
uniform float blade_gain = 0.8;
uniform float lamp_gain = 90.0;
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = -1000.0;
varying vec3 world;
varying vec2 down;
varying float weak;

void vertex() {
	vec3 p = VERTEX - vec3(0.0, UV.y * UV2.x, 0.0);
	vec3 eye = CAMERA_POSITION_WORLD;
	float far = length(p - eye);
	float w = max(thin, far * 0.00055);
	weak = thin / w;
	p += normalize(cross(vec3(0.0, 1.0, 0.0), p - eye)) * w * (UV.x * 2.0 - 1.0);
	world = p;
	down = vec2(UV.x, UV.y * UV2.x);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}

void fragment() {
	if (CAMERA_POSITION_WORLD.y < water) {
		discard;
	}
	float t = clock < 0.0 ? TIME : clock;
	float beat = 0.55 + 0.35 * fract(UV2.y * 7.3);
	float s = down.y;
	float u = fract(t * beat + UV2.y - sqrt(s * 0.204) * beat); // 掉了 s 米要 sqrt(2s/g) 秒
	float drop_ = smoothstep(0.050 * beat, 0.0, u) * smoothstep(0.0, 0.010, u);
	float line = smoothstep(0.45, 0.0, s) * 0.35; // 刚离开檐口的一小截是连着的
	vec3 c = mist + blade_gain * (blade_a_col * in_a(world, 0.0) + blade_b_col * in_b(world, 0.0));
	for (int i = 0; i < 16; i++) {
		if (haze[i].w == 0.0) {
			break;
		}
		if (haze[i].w > 0.0) {
			vec3 l = haze[i].xyz - world;
			c += haze_col * haze[i].w * lamp_gain * exp(-dot(l, l) * 0.35) * haze_on;
		}
	}
	ALBEDO = to_srgb(c * weak * (drop_ + line)) * (1.0 - abs(down.x * 2.0 - 1.0)) * dim;
	ALPHA = 1.0;
}
