shader_type spatial;
render_mode unshaded, shadows_disabled, cull_disabled, fog_disabled;
//#include common
//#include paper
// 火星一亮，人和鹤挡住的那片地照不到，照不到就没有颜色：把身子顺着光压到地面上，那儿露回黑白灰的那张画，再暗一点。
// 离火远的地方本来就没有颜色，影子到那儿也跟着没了。

uniform vec4 lamp;                   // 火在世界里哪儿、多亮
varying vec3 at;

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = max(lamp.y - max(p.y, 0.0), 0.10);
	at = lamp.xyz + (p - lamp.xyz) * (lamp.y / h);
	at.y = 0.004;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	float far = length(at.xz - lamp.xz);
	if (lamp.w < 0.05 || at.z < -9.4 || at.z > 1.45 || far > 2.6) {
		discard;
	}
	ALBEDO = painted(SCREEN_UV * map.xy + map.zw, 0.8 * smoothstep(2.6, 0.9, far));
}
