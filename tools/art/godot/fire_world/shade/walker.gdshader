// 主角的背影：身子是一团黑，肩、袖子、下摆的棱上擦一点天边的灰光，看得出两条腿一前一后。
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, fog_disabled;
#include "air.gdshaderinc"
uniform sampler2D pose : filter_nearest, repeat_disable;
uniform vec3 row = vec3(0.0);        // 取哪两行、往后一行走了几成
uniform vec3 edge_col = vec3(0.030, 0.028, 0.030);
varying vec3 vp;
void vertex() {
	VERTEX = mix(texelFetch(pose, ivec2(VERTEX_ID, int(row.x)), 0).xyz, texelFetch(pose, ivec2(VERTEX_ID, int(row.y)), 0).xyz, row.z);
	vp = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec3 n = normalize(cross(dFdx(vp), dFdy(vp)));
	float side = 1.0 - abs(dot(n, normalize(vp)));
	ALBEDO = show(vec3(0.0022, 0.0022, 0.0027) + edge_col * pow(side, 3.0) * smoothstep(-0.2, 0.9, n.y * sign(dot(n, -vp)) + 0.35), FRAGCOORD.xy);
}
