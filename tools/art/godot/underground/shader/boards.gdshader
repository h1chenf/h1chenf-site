// 磨光的台面：石头的花是用户那张图上的，照他那个镜头投到台面上；图上画好的倒影单放一张，当成台面底下倒挂着的东西，镜头挪的时候照倒影走。人的倒影现算。
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D skin : filter_linear_mipmap, repeat_disable;
uniform vec4 box; // 台面占用户图上哪一块：左、上、宽、高，都是图的几成
uniform sampler2D streak : filter_linear_mipmap, repeat_disable, hint_default_white; // 倒影有几倍亮（取了对数，÷2 +0.5）
uniform vec4 streak_box;
uniform vec4 hung = vec4(28.0, 20.4, 0.27, 0.31); // 倒影里的东西离图上那个镜头几米：中间是后厅，两边是幕布；从哪儿换（离画面正中多偏，÷ 距离）
uniform vec3 from;
uniform vec3 shot = vec3(0.8571, 1.75, 0.7409);
uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_transparent; // 只有人
uniform mat4 mirror_view;
uniform float shine = 0.55; // 人的倒影多黑
uniform vec2 rough = vec2(0.0016, 0.0060); // 往两边、往上下糊多开（弧度）
uniform float clock = -1.0;
uniform float range = 1.0;
uniform float water = 0.0;
varying vec3 world;
const int TAPS = 7;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 q = world - from;
	vec2 at = vec2(0.5 + shot.x * q.x / -q.z, shot.z - shot.x * shot.y * q.y / -q.z);
	vec4 c = texture(skin, (at - box.xy) / box.zw, -0.7);
	float side = (world.x - eye.x) / -q.z;
	float deep = mix(hung.x, hung.y, smoothstep(hung.z, hung.w, abs(side + (eye.x - from.x) / hung.y)));
	at.x = 0.5 + shot.x * (side + (eye.x - from.x) / deep);
	vec3 lit = to_linear(c.rgb) * exp((texture(streak, (at - streak_box.xy) / streak_box.zw).rgb - 0.5) * 2.0);

	vec3 low = vec3(eye.x, 2.0 * water - eye.y, eye.z);
	vec3 d = world - low;
	float jitter = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	float dark = 0.0;
	float sum = 0.0;
	for (int i = 0; i < TAPS; i++) {
		float e = (float(i) + jitter) / float(TAPS) * 2.0 - 1.0; // -1 到 1
		float w = exp(-e * e * 2.0);
		vec4 m = mirror_view * vec4(low + d + length(d) * vec3((fract(float(i) * 0.618034 + 0.3) * 2.0 - 1.0) * rough.x, e * rough.y, 0.0), 1.0);
		vec2 uv = clamp(m.xy / m.w * 0.5 + 0.5, vec2(0.002), vec2(0.998));
		dark += texture(mirror, vec2(uv.x, 1.0 - uv.y)).a * w;
		sum += w;
	}
	lit *= 1.0 - shine * dark / sum;
	ALBEDO = finish(airy(lit, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
	ALPHA = c.a;
}
