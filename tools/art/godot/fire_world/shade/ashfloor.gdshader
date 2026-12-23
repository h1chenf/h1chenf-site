// 球桌间的灰地：他图上露出来的那片照镜头位置贴回地面，外头接一片照着它补出来的灰地，越远离灯越暗，最后融进黑里。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "ashroom.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D ash_tex : filter_linear_mipmap_anisotropic, repeat_enable;        // 十米见方，四方连续
uniform sampler2D tide_tex : filter_linear_mipmap, repeat_enable;                   // 大片的深浅
uniform vec4 ref = vec4(1500.0, 256.5, 1.368, 5.8);
uniform vec4 box = vec4(0.0, 0.0, 1344.0, 768.0);
uniform float deep = 0.55;          // 外头的灰地往里拉长几倍：镜头贴着地看，不拉长就压成一道道横丝
varying vec3 wp;
varying vec2 lm;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	lm = lamp_mist(PROJECTION_MATRIX, VIEW_MATRIX, CAMERA_POSITION_WORLD);
}
void fragment() {
	float d = max(ref.w - wp.z, 0.4);
	vec2 at = vec2(672.0 + ref.x * wp.x / d, ref.y + ref.x * ref.z / d);
	at.x = mix(at.x, (on_sky(SCREEN_UV).x - lm.x) * 1344.0, smoothstep(9.0, 15.0, d));        // 远处的雾跟着画面走，不然镜头挪开就斜了
	vec2 u = (at - box.xy) / box.zw;
	vec3 photo = lin(texture(tex, u, -0.5).rgb);
	float in_x = smoothstep(0.0, 0.26, u.x) * smoothstep(1.0, 0.74, u.x), in_y = smoothstep(1.0, 0.72, u.y);
	vec3 far = lin(textureLod(tex, vec2(clamp(u.x, 0.02, 0.98), clamp(u.y, 0.0, 0.98)), 5.0).rgb);
	vec2 g = vec2(wp.x, wp.z * deep);
	vec3 big = lin(texture(ash_tex, g / 27.0 + 0.37).rgb), small = lin(texture(ash_tex, g / 8.0, -0.4).rgb);        // 大片的灰斑，里头再套细碎的
	big = min(big.b * vec3(0.93, 0.94, 1.0), 0.045);        // 金点是灯底下才有的，大片的里头只留灰
	float grain = dot(small, vec3(0.3, 0.59, 0.11)) / 0.016;
	vec3 wide = big * mix(0.55, clamp(grain, 0.0, 3.2), 0.72) + small * 0.22;
	wide *= mix(0.45, 1.25, texture(tide_tex, g * 0.031).r);
	wide *= 1.0 - 0.35 * exp(-dot(wp.xz, wp.xz) / 40.0);        // 挨着他那片的暗一点，两边才接得上
	wide = mix(wide, far, smoothstep(3.0, 11.0, d - ref.w + abs(wp.x) * 0.15));
	vec3 c = mix(wide, photo, in_x * in_y);
	c += lm.y * smoothstep(1.5, 16.0, d - ref.w) * far_mist(on_sky(SCREEN_UV).x - lm.x, 0.0, CAMERA_POSITION_WORLD.x);
	ALBEDO = show(c, FRAGCOORD.xy);
}
