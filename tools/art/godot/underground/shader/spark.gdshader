// 吊钩上一点星光：当中一颗亮点，四道细细的光。总朝着镜头；四个角都在同一点上，UV 是往哪边撑开。
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, ambient_light_disabled, fog_disabled;
uniform vec3 body = vec3(1.0, 0.97, 1.0);
uniform vec3 halo = vec3(0.62, 0.50, 0.66); // 散开的那一圈
uniform float size = 0.2; // 半边多宽，米
uniform float range = 3.0;
uniform float water = -1000.0;
varying vec2 at;

void vertex() {
	at = UV;
	vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz + (normalize(INV_VIEW_MATRIX[0].xyz) * UV.x + normalize(INV_VIEW_MATRIX[1].xyz) * UV.y) * size;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(world, 1.0)).xyz;
}

void fragment() {
	float r = length(at);
	vec2 q = abs(at);
	float rays = exp(-q.x * 26.0 - q.y * 4.2) + 0.75 * exp(-q.y * 26.0 - q.x * 5.0);
	vec3 c = body * (1.4 * exp(-r * r * 90.0) + 0.55 * rays) + halo * 0.30 * exp(-r * 5.0);
	ALBEDO = c * smoothstep(1.0, 0.6, max(q.x, q.y)); // 直接加在显示值上
}
