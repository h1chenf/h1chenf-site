// 灰海。底色直接用图（base_tex，跟着画面不动），上头是白丝，存的是比底色亮几倍。
// 站在起点看，丝就是用户图上那些（his_tex，从起点的镜头投到海面上）；走近了、放大到发糊之前，换成循环的（tex，图上的像素拼的）。
// 图上的丝不管远近都差不多粗，所以循环的那张每远一倍换大一号：横着大一倍，往里大四倍。
shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D his_tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D base_tex : filter_linear, repeat_disable;
uniform vec3 eye = vec3(900.0, 370.0, 13.0);          // 起点的镜头：焦距、天边在第几行、在海面上的前后位置
uniform float from = 13.5;          // 离镜头几米时跟图上一样大
uniform vec2 tile = vec2(15.36, 19.27);          // 那一号的 tex 一张铺几米（横、往里）
uniform vec2 deep = vec2(0.30, 1.55);           // 丝的深浅放大几倍：天边、脚跟前（照图上量的）
uniform float top = 368.0;          // his_tex、base_tex 是图上从第几行起的 400 行
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float vein(vec2 u, vec2 dx, vec2 dy, float k) {
	vec2 s = 1.0 / (tile * exp2(k * vec2(1.0, 2.0)));
	return textureGrad(tex, u * s + vec2(TIME * 0.0010, -TIME * 0.0006) + vec2(0.37, 0.23) * k, dx * s, dy * s).r;
}
float depth_at(float row) { return mix(deep.x, deep.y, smoothstep(eye.y + 2.0, 740.0, row)); }
void fragment() {
	float left = step(wp.x, 0.0), row = on_sky(SCREEN_UV).y * 768.0, d = max(CAMERA_POSITION_WORLD.z - wp.z, 3.0);
	vec2 u = vec2(abs(wp.x) + left * 9.3, wp.z + left * 14.1);          // 路左路右翻过来，再错开一截，免得两边一模一样
	vec2 a = vec2(wp.x, wp.z), dx = dFdx(a), dy = dFdy(a);
	float s = log2(d / from), k = floor(s);
	float r = mix(vein(u, dx, dy, k), vein(u, dx, dy, k + 1.0), smoothstep(0.35, 0.65, s - k)) * 3.0;
	r = 1.0 + (r - 1.0) * depth_at(row);
	float e = max(eye.z - wp.z, 3.0);          // 离起点的镜头多远
	vec2 q = vec2(672.0 + eye.x * wp.x / e, eye.y + eye.x * (CAMERA_POSITION_WORLD.y - wp.y) / e);
	vec4 h = texture(his_tex, vec2(q.x / 1344.0, (q.y - top) / 400.0));
	float w = h.a * smoothstep(0.0, 14.0, min(q.x, 1344.0 - q.x)) * smoothstep(768.0, 760.0, q.y) * (1.0 - smoothstep(1.2, 1.9, e / d));
	r = mix(r, 1.0 + (h.r * 3.0 - 1.0) * depth_at(row) / depth_at(q.y), w);
	ALBEDO = to_screen(texture(base_tex, vec2(on_sky(SCREEN_UV).x, (row - top) / 400.0)).rgb * max(r, 0.25) * pow(dim, 1.0 / 2.2) + speck(FRAGCOORD.xy) / 255.0);
}
