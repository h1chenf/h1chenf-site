shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 贴着地飘的雾：一大片一大片慢慢挪，没有颗粒。
uniform vec3 low = vec3(0.42, 0.55, 0.53);
uniform vec3 high = vec3(0.78, 0.74, 0.54);
uniform float dense = 0.6;
uniform float pace = 0.05;
uniform float big = 9.0;
varying vec2 at;
varying vec2 uv_;
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.55); }
float cloud(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xy; uv_ = UV; }
void fragment() {
	vec2 p = vec2(at.x / big - TIME * pace, at.y / (big * 0.34));
	float n = cloud(p) * 0.6 + cloud(p * 2.1 + 7.0 + TIME * pace * 0.6) * 0.4;
	float edge = smoothstep(0.0, 0.10, uv_.x) * smoothstep(1.0, 0.90, uv_.x);
	float a = smoothstep(0.0, 0.62, uv_.y - 0.30 * (1.0 - n)) * smoothstep(1.02, 0.86, uv_.y);
	ALBEDO = mix(high, low, uv_.y);
	ALPHA = a * edge * dense * (0.55 + 0.6 * n);
}
