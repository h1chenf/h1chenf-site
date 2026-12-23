// 球桌间的黑和灰地共用：灯在画面上偏了多少，镜头拉远时天边那层雾有多浓。两边照同一个数算，天边才接得上。
#include "air.gdshaderinc"
uniform vec3 mist_col = vec3(0.0250, 0.0245, 0.0240);
vec2 lamp_mist(mat4 proj, mat4 view, vec3 eye) {        // x：灯偏离画面正中多少（占画面宽几成），y：雾有几成
	vec4 lamp = proj * view * vec4(0.0, 1.6, 0.0, 1.0);
	return vec2(lamp.x / lamp.w * 0.5, smoothstep(7.0, 19.0, eye.z));
}
vec3 far_mist(float x, float up, float eye_x) { return mist_col * (0.72 + 0.56 * wave(vec2(x * 5.0 + eye_x * 0.02 + TIME * 0.012, up * 1.7))); }
