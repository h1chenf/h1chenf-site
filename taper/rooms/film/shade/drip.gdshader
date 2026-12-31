shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;
uniform vec3 lamp;                   // 灯在哪儿：近灯的水珠闪一点暖
uniform float light = 0.50;
varying float gone;                  // 水花开了几成；水珠 = -1
varying float show;
varying vec3 at;
void vertex() {
	float t = fract(TIME / UV2.y + UV2.x) * UV2.y;      // 离上一滴掉下来几秒
	float drop = NORMAL.z;                              // 要掉几米
	float hit = sqrt(drop / 4.9);
	if (COLOR.r < 0.5) {
		float fall = 4.9 * t * t;
		float tall = clamp(9.8 * t / 42.0, 0.020, 0.21);     // 落得越快拖得越长
		show = 1.0 - step(drop, fall);
		gone = -1.0;
		VERTEX.x += (UV.x - 0.5) * 0.021;
		VERTEX.y += -fall + UV.y * tall;
	} else {
		gone = (t - hit) / 0.20;
		show = step(0.0, gone) * step(gone, 1.0);
		VERTEX.x += (UV.x - 0.5) * 0.30;
		VERTEX.y += UV.y * 0.17 - 0.012;
	}
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
}
void fragment() {
	if (show < 0.5) {
		discard;
	}
	float a;
	if (gone < 0.0) {
		float w = abs(UV.x * 2.0 - 1.0);
		a = 0.85 * (1.0 - w * w) * smoothstep(0.0, 0.12, UV.y) * (1.0 - 0.75 * UV.y);
	} else {                                             // 五粒水点往外上方蹦，再落下来
		vec2 p = vec2((UV.x - 0.5) * 0.30, UV.y * 0.17 - 0.012);
		a = 0.0;
		for (int i = 0; i < 5; i++) {
			float f = (float(i) - 2.0) * 0.5 + (fract(COLOR.g * 37.0 * float(i + 1)) - 0.5) * 0.5;
			float jump = (1.0 - 0.55 * abs(f)) * (0.45 + 0.75 * fract(COLOR.g * 91.0 * float(i + 2)));      // 蹦多高
			vec2 c = vec2(f * 0.135 * gone, 0.155 * jump * 4.0 * gone * (1.0 - gone));
			vec2 q = (p - c) / (vec2(0.0085, 0.0100) * (0.7 + 0.6 * fract(COLOR.g * 53.0 * float(i + 3))));
			a += exp(-dot(q, q));
		}
		a = min(a, 1.0) * (1.0 - gone * gone) * 0.55;
	}
	float d = distance(at, lamp);
	ALBEDO = vec3(light) + vec3(1.0, 0.62, 0.28) * 0.9 / (1.0 + d * d);
	ALPHA = a;
}
