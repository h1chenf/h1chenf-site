// 灰镜子一样的浅海：倒着映出天（天是一张贴在画面上的图，直接翻过来取），上头浮一层奶白的灰；近岸越浅越透明。
// 颜色照用户图五的水配过：远处全是倒影，近处是灰水。往右到打 BOSS 那一段，近处的水再深一档，白的黑的都衬得出来。
shader_type spatial;
render_mode unshaded, depth_draw_never, blend_mix, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;        // R 横絮、G 斜丝
uniform sampler2D sky_tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D deep_tex : filter_linear, repeat_disable;
uniform vec4 area = vec4(0.0, 0.0, 1.0, 1.0);        // 水深图盖住的地方：X 从、Y 从、宽、深（米）
uniform vec3 grey = vec3(0.330, 0.326, 0.318);
uniform vec3 deep_grey = vec3(0.112, 0.110, 0.108);
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 e = CAMERA_POSITION_WORLD - wp;
	float d = length(e.xz), slope = max(e.y, 0.0) / d, back = max(e.z, 1.0);
	// 花纹按画面上看着一样大来铺：横着跟 X 走，竖着跟画面的行走
	vec2 u = vec2(wp.x / back * 0.62 + TIME * 0.0016, e.y / back * 3.6);
	vec2 w = texture(tex, u).rg, w2 = texture(tex, u * vec2(2.3, 2.1) + vec2(0.31 - TIME * 0.0024, 0.17)).rg;
	float wisp = w.r * 0.62 + w2.r * 0.38 - 0.5;
	vec2 q = on_sky(SCREEN_UV);
	float down = max(q.y - hy, 0.0);
	vec2 m = vec2(q.x + wisp * 0.02 * smoothstep(0.0, 0.08, down), hy - 0.005 - down + wisp * 0.05 * smoothstep(0.0, 0.05, down));
	vec3 sky = lin(textureLod(sky_tex, vec2(clamp(m.x, 0.002, 0.998), max(m.y, 0.002)), 3.0).rgb);
	float g = exp(-slope / 0.13);
	float near = smoothstep(9.0, 19.0, wp.x) * smoothstep(80.0, 26.0, d);
	vec3 c = mix(grey, deep_grey, near) * (1.0 - g) * (1.0 + wisp * 1.0) + sky * (0.336 + 0.489 * g) * (1.0 + wisp * 0.7);
	c += vec3(0.105, 0.102, 0.097) * (w.g * 0.6 + w2.g * 0.4) * smoothstep(0.045, 0.14, slope) * (1.0 - 0.6 * near);
	vec2 at = (vec2(wp.x, -wp.z) - area.xy) / area.zw;
	float deep = (at.x < 0.0 || at.x > 1.0 || at.y < 0.0 || at.y > 1.0) ? 1.0 : texture(deep_tex, vec2(at.x, 1.0 - at.y)).r;
	deep += wisp * 0.12;
	c += vec3(0.20, 0.19, 0.175) * exp(-pow((deep - 0.26) / 0.10, 2.0)) * 0.30;        // 水边一线白
	c = mix(c, lin(textureLod(sky_tex, vec2(q.x, hy - 0.006), 2.0).rgb), exp(-down / 0.006) * 0.85);        // 天边那条线化开
	ALBEDO = show(airy(c, SCREEN_UV, d, 0.0), FRAGCOORD.xy);
	ALPHA = smoothstep(0.14, 0.72, deep) * 0.97;
}
