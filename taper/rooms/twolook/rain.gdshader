shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
#include "res://rooms/twolook/light.gdshaderinc"
// 雨：稀稀的几丝，直直地落。一道光里只有灯跟前的看得清；黑白片里压在亮雾上才看得见。
uniform float size = 1.0;            // 越大一丝越长越宽
uniform float strong = 0.15;
uniform float sparse = 0.72;         // 多少空着
uniform float lean = 0.02;
uniform vec3 cold = vec3(0.7);
uniform float near_lamp = 0.0;       // 灯跟前再亮几倍

varying vec2 at;

float h2(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float soft(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y); }

void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xy; }

void fragment() {
	vec2 p = vec2(at.x + at.y * lean, at.y);
	float col = floor(p.x / (0.11 * size));
	float h = h2(vec2(col, 3.0));
	float tall = size * (2.6 + 2.0 * h);
	float y = p.y + TIME * size * (13.0 + 5.0 * h) + h * 40.0;
	float row = floor(y / tall);
	float k = h2(vec2(col, row));
	float fy = fract(y / tall);
	float fx = abs(fract(p.x / (0.11 * size)) - 0.5) * 2.0;
	float line_ = smoothstep(0.24, 0.0, fx) * smoothstep(0.0, 0.10, fy) * smoothstep(0.42, 0.12, fy) * step(sparse, k);
	float veil = smoothstep(0.30, 0.75, soft(vec2(at.x * 0.16 - TIME * 0.22, at.y * 0.07)));
	float glow = 0.0;
	for (int i = 0; i < lamps; i++) {
		glow += haze(at - lamp_at[i].xy) * lamp_at[i].w;
	}
	glow = clamp(glow * near_lamp, 0.0, 1.0);
	ALBEDO = mix(cold, lamp_col, clamp(glow * 3.0, 0.0, 1.0));
	ALPHA = clamp(line_ * (strong * (0.25 + 0.75 * veil) + glow), 0.0, 0.85);
}
