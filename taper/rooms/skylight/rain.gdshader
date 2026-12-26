shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 雨：稀稀的几丝，斜着落。离塔近的被那点火照暖，远的是冷的；中间一段一段有的地方密有的地方没有，不铺满屏。
uniform float size = 1.0;            // 越大一丝越长越宽
uniform float strong = 0.15;
uniform float sparse = 0.72;         // 多少空着
uniform float lean = 0.10;
uniform vec3 cold = vec3(0.62, 0.80, 0.78);
uniform vec3 warm = vec3(0.98, 0.80, 0.55);

varying vec2 at;

float hash(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float soft(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xy; }

void fragment() {
	vec2 p = vec2(at.x + at.y * lean, at.y);
	float col = floor(p.x / (0.11 * size));
	float h = hash(vec2(col, 3.0));
	float tall = size * (2.6 + 2.0 * h);
	float y = p.y + TIME * size * (13.0 + 5.0 * h) + h * 40.0;
	float row = floor(y / tall);
	float k = hash(vec2(col, row));
	float fy = fract(y / tall);
	float fx = abs(fract(p.x / (0.11 * size)) - 0.5) * 2.0;
	float line = smoothstep(0.24, 0.0, fx) * smoothstep(0.0, 0.10, fy) * smoothstep(0.42, 0.12, fy) * step(sparse, k);
	float veil = smoothstep(0.30, 0.75, soft(vec2(at.x * 0.16 - TIME * 0.22, at.y * 0.07)));
	ALBEDO = mix(cold, warm, smoothstep(34.0, 66.0, at.x));
	ALPHA = line * strong * (0.25 + 0.75 * veil);
}
