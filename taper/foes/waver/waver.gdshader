shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://look/fog.gdshaderinc"

// 黑剪影，跟 look/silhouette.gdshader 一个颜色；多一样：gone 从 0 到 1，一块一块散掉
uniform vec3 tint = vec3(0.045, 0.048, 0.060);
uniform float gone = 0.0;
uniform vec2 hold = vec2(0.0);      // 散的花纹跟着谁走：半空里飞着散，花纹得长在它身上
varying vec3 at;

float lump(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(0.0, 1.0, fract(p));
	vec4 h = fract(sin(vec4(i.x + i.y * 57.0, i.x + 1.0 + i.y * 57.0, i.x + i.y * 57.0 + 57.0, i.x + i.y * 57.0 + 58.0)) * 43758.5453);
	return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 on = at.xy - hold;
	if (gone > 0.0 && lump(on * vec2(13.0, 8.0)) * 0.65 + lump(on * vec2(37.0, 25.0)) * 0.35 < gone * 1.05) {
		discard;
	}
	ALBEDO = into_mist(tint, at.z, SCREEN_UV);
}
