// 雾门：几层竖着的浓雾，右边是翻卷的边，脚下往外漫，里头透出一点灯光。open 从 0 到 1：雾从当中往两边散、变稀。
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, blend_mix, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap, repeat_enable;        // 红：浓淡，绿：亮暗
uniform float open = 0.0;
uniform float edge = 7.6;           // 雾的右边在 X 几米
uniform vec3 lamp = vec3(0.0, 1.9, 0.0);
varying vec3 wp;
varying float lie;                  // 1 = 躺在地上往外漫的那一层
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	lie = step(0.5, abs(NORMAL.y));
}
void fragment() {
	float k = lie > 0.5 ? 0.83 : wp.z * 0.37, way = fract(k * 3.1) < 0.5 ? 1.0 : -1.0;        // 每层错开，一层往左一层往右飘
	vec2 q = vec2(wp.x, lie > 0.5 ? wp.z * 0.30 : -wp.y);
	vec2 a = texture(tex, q / vec2(11.0, 8.5) + vec2(k + TIME * 0.0040 * way, k * 1.7 + TIME * 0.0055)).rg;
	vec2 b = texture(tex, q / vec2(4.6, 3.9) + vec2(k * 2.3 - TIME * 0.0075 * way, k + TIME * 0.0120)).rg;
	float n = a.r * 0.68 + b.r * 0.32, lit = a.g * 0.6 + b.g * 0.4;
	float right = edge - wp.x + 1.3 * exp(-max(wp.y, 0.0) / 0.35) - wp.y * 0.10;       // 离雾边还有多深，贴地的往外多漫一点
	float thick = smoothstep(-1.2, 2.6, right) * 1.25 - smoothstep(4.0, 9.0, wp.y) * 0.9 - open * 1.5;
	thick = mix(thick, (thick + 0.35) * 0.8 - max(wp.z - 2.0, 0.0) * 0.115, lie);
	float al = smoothstep(0.0, mix(0.55, 0.80, lie), n - 1.0 + thick) * (1.0 - smoothstep(0.75, 1.0, open));
	float fray = max(step(2.3, wp.z), smoothstep(3.0, 0.6, right) * 0.6);        // 脚下毛不毛：最前一层全毛，后头几层落到地，到雾边上也散开，不留一道平线
	al *= mix(smoothstep(-0.10, mix(0.02, 1.1, fray), wp.y + (n - 0.5) * 1.3 * fray), smoothstep(1.7, 1.9, wp.z), lie);
	float r = length(wp.xy - lamp.xy);
	vec3 c = vec3(0.0300, 0.0300, 0.0312) * mix(0.10, 2.1, smoothstep(0.12, 0.88, lit)) * mix(1.0, 0.40, smoothstep(1.0, 8.0, wp.y)) * mix(1.0, 0.70, lie * smoothstep(2.0, 7.0, wp.z));
	c += vec3(0.115, 0.066, 0.025) * (exp(-r * r / 3.4) + 0.10 * exp(-r / 3.0)) * mix(0.35, 1.6, lit);
	ALBEDO = show(c, FRAGCOORD.xy);
	ALPHA = al * mix(0.97, 0.80, smoothstep(0.0, 0.3, open));
}
