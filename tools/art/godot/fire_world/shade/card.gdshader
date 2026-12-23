// 从用户图上取下来的一块画面，按远近立着；a 是盖住几成。水面以下的部分是倒影，顺着视线压平到水面上，跟着水纹晃。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled, blend_mix;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D wave_tex : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform float sea = -1000.0;        // 水面多高；没有倒影的不用管
varying vec3 wp;
varying float down;                 // 在水面底下多深（倒影离脚多远）
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 e = CAMERA_POSITION_WORLD;
	down = sea - w.y;
	if (down > 0.0) {
		w = e + (w - e) * ((e.y - sea - 0.012) / (e.y - w.y));
	}
	wp = w;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(w, 1.0);
}
void fragment() {
	vec2 u = UV;
	if (down > 0.0) {
		float r = texture(wave_tex, wp.xz * vec2(0.05, 0.11) + vec2(TIME * 0.012, 0.0)).b - texture(wave_tex, wp.xz * vec2(0.05, 0.11) + vec2(0.31, TIME * 0.008)).b;
		u.x += r * 0.012 * smoothstep(0.0, 3.0, down);
	}
	vec4 t = texture(tex, u, -0.5);
	ALBEDO = to_screen(t.rgb * pow(dim, 1.0 / 2.2) + speck(FRAGCOORD.xy) / 255.0);
	ALPHA = t.a;
}
