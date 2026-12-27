shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
// 贴着地飘的雾：一大片一大片慢慢挪。立在人和屋之间，屋的下半截化进去，人是压在上头的黑影。
uniform vec3 tint = vec3(0.6);
uniform float dense = 0.3;
uniform float pace = 0.05;
uniform float big = 6.0;
uniform float foot = 0.0;            // 地有多高
uniform float tall = 2.6;            // 到多高散完
uniform float base = 0.10;           // 贴地那一截淡进来占几成
uniform float sides = 0.0;           // 两头比中间再浓几成
varying vec2 at;
varying vec2 uv_;
float h2(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.55); }
float cloud(vec2 p) { vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(h2(i), h2(i + vec2(1.0, 0.0)), f.x), mix(h2(i + vec2(0.0, 1.0)), h2(i + vec2(1.0, 1.0)), f.x), f.y); }
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xy; uv_ = UV; }
void fragment() {
	vec2 p = vec2(at.x / big - TIME * pace, at.y / (big * 0.36));
	float n = cloud(p) * 0.55 + cloud(p * 2.1 + vec2(7.0 + TIME * pace * 0.7, 0.0)) * 0.30 + cloud(p * 4.3 + vec2(3.0 - TIME * pace * 0.4, 0.0)) * 0.15;
	float up = (at.y - foot) / tall;
	float edge = smoothstep(0.0, 0.10, uv_.x) * smoothstep(1.0, 0.90, uv_.x);
	float a = smoothstep(1.05, 0.10, up + 0.55 * (0.5 - n)) * smoothstep(-0.02, base, up);
	ALBEDO = tint;
	ALPHA = clamp(a * edge * dense * (0.45 + 1.1 * n) * (1.0 + sides * smoothstep(0.16, 0.34, abs(uv_.x - 0.5))), 0.0, 0.97);
}
