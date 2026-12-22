// 湿地面：盖在石台顶面上的一层水膜。石头湿了先整体暗一档，再用横向的长笔触映出后面的东西
// （亮雾映成亮笔、墙和柱子映成暗的），越靠里掠射角越小映得越多。映的内容是当前画面本身（屏幕取样），不是画死的。
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D brush_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec2 size_m = vec2(13.0, 4.3);
uniform float glaze = 0.55;            // 整体罩暗多少
uniform vec3 glaze_color = vec3(0.050, 0.052, 0.056);
uniform float shine = 0.80;            // 亮笔里反光占多少
uniform float backdrop_z = -6.0;       // 被映的东西大致在哪个纵深（世界 z）
uniform float streak_lo = 0.50;
uniform float streak_hi = 0.74;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 m = UV * size_m;
	float st = texture(brush_tex, vec2(m.x / 5.0, m.y / 1.6)).r;
	float st2 = texture(noise_tex, vec2(m.x / 9.0 + 0.3, m.y / 2.4)).r;
	float fres = mix(1.0, 0.30, smoothstep(0.0, 0.85, UV.y));
	float s = smoothstep(streak_lo, streak_hi, st * 0.65 + st2 * 0.55) * fres;

	vec3 v = normalize(wpos - CAMERA_POSITION_WORLD);
	vec3 r = vec3(v.x, -v.y, v.z);
	vec3 q = wpos + r * ((backdrop_z - wpos.z) / min(r.z, -1e-3));
	vec4 clip = PROJECTION_MATRIX * VIEW_MATRIX * vec4(q, 1.0);
	vec2 suv = clip.xy / clip.w * 0.5 + 0.5;
	suv.y += (st - 0.5) * 0.02;
	suv.x += (st2 - 0.5) * 0.004;
	vec3 refl = texture(screen_tex, clamp(suv, vec2(0.002), vec2(0.998))).rgb;

	float edge = smoothstep(0.0, 0.03, UV.x) * smoothstep(1.0, 0.97, UV.x) * smoothstep(0.0, 0.06, UV.y) * smoothstep(1.0, 0.9, UV.y);
	ALBEDO = mix(glaze_color, refl * 0.92, s);
	ALPHA = mix(glaze, shine, s) * edge;
}
