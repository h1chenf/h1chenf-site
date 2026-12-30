shader_type spatial;
render_mode cull_disabled;
// 倒下的敌人从上往下化成墨。和 look/melting.gdshader 一样的切法、一样的 uniform，只是表面换成试验房里照得到光的那种。

uniform float edge = 10.0;
uniform float rough : hint_range(0.05, 1.0) = 0.62;
uniform float sheen : hint_range(0.0, 1.0) = 0.42;
varying vec3 at;

const vec3 INK = vec3(0.045, 0.048, 0.060);

vec3 to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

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
	if (at.y > edge + (lump(at.xy * vec2(14.0, 5.0)) - 0.5) * 0.6) {
		discard;
	}
	// 照法线朝不朝镜头来翻，别看 FRONT_FACING，道理写在 body.gdshader
	if (dot(NORMAL, VIEW) < 0.0) {
		NORMAL = -NORMAL;
	}
	ALBEDO = to_linear(INK) * 0.35;
	ROUGHNESS = rough;
	SPECULAR = sheen;
}
