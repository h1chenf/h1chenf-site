// 火苗：一片总朝着镜头的小方块，中间一朵白亮的火，外头一圈光晕。全场一次画完。
// 光晕往镜头这边挪了一点，免得被烛台、栏杆切出一道边。
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform vec3 core = vec3(1.0, 0.93, 0.80);
uniform vec3 halo = vec3(0.92, 0.84, 0.70);
uniform float wide = 1.3; // 光晕多大（米）
uniform float glow = 0.13; // 光晕多亮
uniform float body = 1.0; // 火苗本身多亮
uniform float tall = 0.27; // 火苗多高
uniform float plump = 1.0; // 火苗多胖
uniform float clock = -1.0; // 录像时自己给时间
uniform float cut_gate = 0.0; // 拱门剖开的时候，门里头的火苗也不画
varying vec3 world;
varying float seed;
varying float far;
varying float big;

void vertex() {
	seed = INSTANCE_CUSTOM.x * 40.0;
	big = max(INSTANCE_CUSTOM.y, 0.05) * (1.0 - INSTANCE_CUSTOM.z * cut_gate);
	vec3 at = MODEL_MATRIX[3].xyz + vec3(0.0, tall * 0.42 * big, 0.0);
	vec3 to = CAMERA_POSITION_WORLD - at;
	far = length(to);
	to /= far;
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), to));
	vec3 up = cross(to, side);
	world = at + (side * VERTEX.x + up * VERTEX.y) * wide * 2.0 * big + to * min(0.30, far * 0.2);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
}

void fragment() {
	float t = (clock < 0.0 ? TIME : clock) + seed;
	float b = 1.0 + 0.10 * sin(t * 7.3) * sin(t * 3.1 + 1.0) + 0.05 * sin(t * 13.7);
	vec2 q = (UV - 0.5) * vec2(2.0, -2.0) * wide; // 米，火苗的腰在 (0, 0)
	float y = q.y / tall + 0.42; // 0 是火苗脚，1 是尖
	float bend = 0.016 * sin(t * 5.1 + y * 3.0) * y * y;
	float w = 0.108 * plump * sqrt(clamp(y, 0.0, 1.0) + 0.012) * pow(max(1.0 - y, 0.0), 1.35); // 底圆、尖长，像一滴倒着的水
	float px = max(fwidth(q.x), 0.0005);
	float f = smoothstep(w + px, w - px * 0.5 - 0.004, abs(q.x - bend)) * step(0.0, y) * step(y, 1.0) * min(1.0, w / px + 0.25);
	float r = length(q) / wide;
	float h = max(1.0 - r, 0.0);
	float g = glow * h * h * (0.10 / (0.05 + r) - 0.06) + 0.5 * glow * exp(-r * r * 260.0);
	vec3 c = core * f * body + halo * max(g, 0.0) * b;
	float keep = exp2(-max(far - fog_far.x, 0.0) / fog_far.y);
	c *= mix(1.0, keep, fog_top) * dim;
	// 兼容模式按显示值相加：先当身后有一点亮，算加上去以后差多少，不然光晕会有一道圆边
	ALBEDO = OUTPUT_IS_SRGB ? to_srgb(c + 0.02) - to_srgb(vec3(0.02)) : c;
}
