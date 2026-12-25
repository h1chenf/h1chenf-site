shader_type spatial;
render_mode unshaded, shadows_disabled;
#include "res://look/fog.gdshaderinc"

uniform float top = 0.0;             // 这块地的顶面有多高
varying vec3 at;
varying vec3 facing;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = MODEL_NORMAL_MATRIX * NORMAL;
}

void fragment() {
	// 顶面：前面亮，往后退进雾里。侧面：顶边一条湿光，往下很快压暗
	vec3 c = GROUND;
	if (facing.y > 0.5) {
		c = mix(GROUND, GROUND_EDGE, 0.52);
	} else {
		float d = top - at.y;
		c = mix(GROUND_EDGE, GROUND * 1.35, smoothstep(0.025, 0.06, d));
		c = mix(c, GROUND * 0.8, smoothstep(0.1, 2.6, d));
	}
	ALBEDO = into_mist(c, at.z, SCREEN_UV);
}
