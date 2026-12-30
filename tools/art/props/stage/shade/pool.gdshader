shader_type spatial;
render_mode cull_back, shadows_disabled;
// 一盆水的水面：几乎是黑的，看见的是映下来的天；水滴砸下去，圈往外走，碰着盆边折回来。
// hit、was = 这一滴、上一滴：落在哪儿（x、z）、过去多久了、多重。wide = 水面多大（圆的写半径，方的写 0 就不折回来）。

uniform vec4 hit = vec4(0.0, 0.0, 99.0, 0.0);
uniform vec4 was = vec4(0.0, 0.0, 99.0, 0.0);
uniform float wide = 0.15;
uniform vec3 body : source_color = vec3(0.045, 0.045, 0.045);
uniform float speed = 0.30;              // 圈一秒走多少米

varying vec2 at;

float pack(float r, float run) {         // 一列水纹：头几道高，后头的小
	float k = (r - run) / 0.030;
	return exp(-k * k) * cos(k * 4.2);
}

vec2 ring(vec4 h) {
	if (h.w <= 0.0 || h.z > 4.0) {
		return vec2(0.0);
	}
	vec2 d = at - h.xy;
	float r = max(length(d), 0.0005);
	float run = h.z * speed;
	float s = pack(r, run) / sqrt(1.0 + r * 26.0);
	if (wide > 0.0) {
		s -= 0.55 * pack(2.0 * wide - r, run);                         // 碰着盆边折回来的
	}
	return d / r * s * h.w * exp(-h.z * 1.9);
}

void vertex() {
	at = VERTEX.xz;
}

void fragment() {
	vec2 tilt = (ring(hit) + ring(was)) * 0.20;
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(normalize(vec3(tilt.x, 1.0, tilt.y)), 0.0)).xyz);
	ALBEDO = body;
	ROUGHNESS = 0.03;
	SPECULAR = 0.40;
}
