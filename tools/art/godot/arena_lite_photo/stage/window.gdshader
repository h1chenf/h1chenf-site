// 比白还亮的窗。画面里最亮只存得到 1，先画窗、再往上盖雾片，窗就灰了；真的那么亮，隔着雾也还是白的。
// 所以等雾片都画完再画它：写了 ALPHA，引擎就把它排进后画的那一批，arena.gd 再把次序调到最后。
// 底下雾厚，多盖住一点：离地 show.x 米高的地方留 show.y 成，到 show.z 米高留 show.w 成。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "color.gdshaderinc"
uniform vec3 col = vec3(1.0); // 线性
uniform vec4 show = vec4(0.0, 1.0, 1.0, 1.0);
uniform vec3 fog = vec3(0.0354, 0.0400, 0.0495);
uniform float fog_start = 18.0;
uniform float fog_half = 30.0;
uniform float dim = 1.0; // 灯灭时往下压

varying float up;

void vertex() {
	up = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
}

void fragment() {
	ALBEDO = min(color_out(mix(col, fog, haze(length(VERTEX), fog_start, fog_half)) * dim, OUTPUT_IS_SRGB), vec3(1.0));
	ALPHA = mix(show.y, show.w, smoothstep(show.x, show.z, up));
}
