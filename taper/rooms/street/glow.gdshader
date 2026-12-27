shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_add;
#include "res://rooms/street/sway.gdshaderinc"
// 灯笼周围那一小圈光：中间亮、外头很快没了，慢慢地一明一暗。不跟着谁走，只挂在灯上。
// 三圈叠起来，照真的光那样加，再换成屏幕上该加多少（屏幕上的数不是照光的多少走的）。
uniform vec3 warm = vec3(1.0, 0.70, 0.40);
uniform vec3 halo = vec3(0.42, 0.17, 0.055);           // 最里、中间、最外三圈各多亮
uniform vec3 reach = vec3(0.24, 0.78, 2.24);           // 三圈各多大（米）
uniform float behind = 0.045;                          // 背后大概多亮
uniform float beat = 0.06;
uniform float strong = 1.0;
uniform vec2 shade = vec2(0.166, 0.185);               // 灯笼自己多大：光盖在它外头，灯笼面上只留三成，不然照成一团白。0 = 不用让
uniform vec4 hang = vec4(0.0);                         // 灯笼挂在哪（跟着它一起晃）；第四个是 0 就不晃
uniform float ahead = 0.3;                             // 这片光摆在灯笼前头多远：斜着看过去灯笼在它后头的哪儿，要照着挪
varying vec2 at;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 look = w - CAMERA_POSITION_WORLD;
	vec3 mid = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec2 moved = hang.w > 0.5 ? (sway(vec3(mid.xy, hang.z), hang, TIME) - mid).xy : vec2(0.0);
	at = VERTEX.xy + look.xy * (ahead / max(-look.z, 1.0)) - moved;
}

vec3 shown(vec3 l) {
	return 1.055 * pow(max(l, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055;
}

void fragment() {
	float r = length(at);
	vec3 g = halo * exp(-(vec3(r * r) / (reach * reach)));
	float k = (g.x + g.y + g.z) * strong * (1.0 - beat + beat * (0.6 * sin(TIME * 3.1) + 0.4 * sin(TIME * 7.3 + 1.0)));
	if (shade.x > 0.0) {                               // 灯笼当中鼓、两头收
		vec2 q = abs(at) / shade;
		float half_wide = 1.0 - 0.34 * q.y * q.y;
		k *= 1.0 - 0.7 * smoothstep(1.02, 0.90, q.x / max(half_wide, 0.1)) * smoothstep(1.06, 0.96, q.y);
	}
	ALBEDO = (shown(vec3(behind) + warm * k) - shown(vec3(behind))) * smoothstep(3.2, 2.2, r);
}
