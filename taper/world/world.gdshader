shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
#include "res://world/air.gdshaderinc"
// 地、屋子、树、箱子：黑剪影，越远越化进雾里。每个面本来什么颜色，做网格的时候就定好了，存在点上（开过方，暗处才分得细）。

varying vec3 at;
varying vec3 eye;
varying vec3 paint;

void vertex() {
	at = VERTEX;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	paint = COLOR.rgb * COLOR.rgb;
}

void fragment() {
	ALBEDO = grained(mix(paint, air(normalize(at - eye)), veil(at, eye)), SCREEN_UV);
}
