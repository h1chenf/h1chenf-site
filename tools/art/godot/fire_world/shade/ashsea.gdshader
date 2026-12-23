// 灰白的海：近处一道道发白的细丝，远处抹平；越贴着看越亮（反着天边）。亮度按用户那张图从下往上量出来的几行配。
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tile = 24.0;
uniform vec3 deep_col = vec3(0.012);      // 直着往下看
uniform vec3 sheen = vec3(0.11);          // 贴着看
uniform float flat_at = 0.16;             // 从多斜开始亮起来
uniform float vein = 1.6;                 // 灰丝比底子亮几倍
uniform float glow = 0.0;                 // 天边那团光映在水面上多亮
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 u = vec2(wp.x, -wp.z);
	vec3 e = CAMERA_POSITION_WORLD - wp;
	float d = length(e.xz);
	float slope = max(e.y, 0.0) / d;
	vec2 sway = vec2(sin(TIME * 0.11 + u.y * 0.21), cos(TIME * 0.09 + u.x * 0.17)) * 0.0012;
	vec4 a = texture(tex, u / tile + sway + vec2(0.0, TIME * 0.0004));
	vec4 b = texture(tex, u.yx / (tile * 1.57) - sway + vec2(TIME * 0.0004, 0.37));
	vec4 w = texture(tex, u / (tile * 5.3));
	float streak = texture(tex, u / vec2(tile * 2.6, tile * 7.0)).b;
	float hair = max(a.r, b.r * 0.8) * (0.35 + 0.9 * smoothstep(0.25, 0.75, w.g));
	float cloud = a.g * 0.35 + b.g * 0.25 + w.g * 0.40;
	float g = exp(-slope / flat_at);
	vec3 c = deep_col + mix(sheen, haze_at(SCREEN_UV) * 1.05, 0.55 * g) * g;
	c *= 0.40 + 1.2 * smoothstep(0.20, 0.80, mix(cloud, streak, 0.75 * g));
	c += (deep_col * 2.0 + sheen * (0.10 + g)) * vein * hair * exp(-d / 110.0);
	c += haze_at(SCREEN_UV) * glow * pow(1.0 - min(slope, 1.0), 18.0);
	ALBEDO = show(airy(max(c, 0.0), SCREEN_UV, d, 0.0), FRAGCOORD.xy);
}
