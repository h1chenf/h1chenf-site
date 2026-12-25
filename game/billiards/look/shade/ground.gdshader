shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled;
#include "res://billiards/look/shade/light.gdshaderinc"
// 灰地：近处看得出一片片灰，远了没进暗里。桌子的影子按桌子大小直接算
uniform vec3 night = vec3(0.105, 0.108, 0.116);
varying vec3 wp;

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 q = wp.xz;
	float a = clouds(q * vec2(1.1, 1.7) + clouds(q * 2.6) * 0.8);
	float fine = clouds(q * 27.0);
	float streak = clouds(vec2(q.x * 5.0 + q.y * 2.0, q.y * 17.0 - q.x * 6.0));
	float dust = clamp(smoothstep(0.34, 0.74, a) * 0.8 + (streak - 0.5) * 0.7 + (fine - 0.5) * 0.7, 0.0, 1.0);
	vec3 c = mix(lin(vec3(0.150, 0.150, 0.160)), lin(vec3(0.36, 0.355, 0.35)), dust);
	// 桌子挡在灯和地之间：影子比桌子大一圈，边是软的
	float grow = (lamp.y - FLOOR_Y) / lamp.y;
	vec2 box = (HALF + 0.165) * grow;
	vec2 d = abs(q) - box;
	float out_by = length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
	float lit = smoothstep(-0.16, 0.22, out_by) * reach(vec3(q.x, FLOOR_Y, q.y));
	vec2 foot = abs(q) - (HALF + 0.12);
	float near = smoothstep(-0.5, 0.9, length(max(foot, 0.0)) + min(max(foot.x, foot.y), 0.0));
	vec3 o = c * (WARM * lit * 2.3 + COOL * (0.4 + 1.6 * near));
	// 灰底下还没灭透的火星子，只有零星几处
	vec2 cell = floor(q * 2.2);
	float pick = dice(cell + 31.0);
	vec2 at = (cell + 0.25 + 0.5 * vec2(dice(cell + 3.0), dice(cell + 9.0))) / 2.2;
	float away = length(q - at);
	float ember = step(0.90, pick);
	float crack = smoothstep(0.66, 0.80, wave(q * 74.0 + 3.0)) * smoothstep(0.070, 0.015, away);        // 一小撮碎亮点
	o += (vec3(1.0, 0.52, 0.19) * crack * 1.5 + vec3(1.0, 0.36, 0.10) * exp(-away * away / 0.0065) * 0.10) * ember * smoothstep(-0.2, 0.5, out_by);
	float far = length(wp - CAMERA_POSITION_WORLD);
	o = mix(o, lin(night), 1.0 - exp(-max(far - 1.6, 0.0) / 3.2));
	ALBEDO = show(o, FRAGCOORD.xy);
}
