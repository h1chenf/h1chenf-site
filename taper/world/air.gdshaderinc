// 外头的雾。屋里那几间用 look/fog.gdshaderinc 就够；外头要看得见几百米开外，得另算：
// 整体一层薄的，低处压着一片雾海，人身后再垫一点，人才不糊进黑屋子里。
// 坐标都是地图上的（world.gd 里写着怎么量），不随房间变。
#include "res://look/fog.gdshaderinc"

uniform float line_z = 0.0;                  // 人走的这条线在地图上的前后
uniform sampler2D thin : filter_linear, repeat_disable;          // 人身后那层薄雾：横着是地图的左右，红的是多浓
uniform vec2 thin_span = vec2(-40.0, 200.0);

const float SEA_TOP = 8.5;                   // 雾海往上每高这么多米，薄到三成七
const float WATER = -28.0;                   // 水面有多高

float dots(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7)),
		dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7)), dot(i + vec2(1.0, 1.0), vec2(127.1, 311.7)))) * 43758.5453);
	return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}

float cloud(vec2 p) {
	return 0.533 * dots(p) + 0.267 * dots(p * 2.03 + 17.1) + 0.133 * dots(p * 4.12 + 51.8) + 0.067 * dots(p * 8.36 + 122.0);
}

// 往这个方向看出去，尽头的雾是什么颜色：贴着地平线最亮，往上压暗，云一条条横着
vec3 air(vec3 dir) {
	float up = exp(-pow(max(dir.y + 0.012, 0.0) * 8.6, 1.25)) * exp(-max(-dir.y - 0.02, 0.0) * 1.5);
	float big = cloud(vec2(dir.x * 2.4 + 4.0, dir.y * 7.0 + 2.0));
	float strips = cloud(vec2(dir.x * 6.0, dir.y * 30.0));
	return mix(MIST * 0.42, MIST * 1.28, up * (0.80 + 0.42 * big)) * (0.84 + 0.32 * strips);
}

// 从眼睛到 p，中间隔着多少雾
float veil(vec3 p, vec3 eye) {
	float behind = max(line_z - 1.2 - p.z, 0.0);
	float a = exp(-max(eye.y - WATER, 0.0) / SEA_TOP);
	float b = exp(-max(p.y - WATER, 0.0) / SEA_TOP);
	float drop = abs(eye.y - p.y);
	float low = drop < 0.05 ? a : SEA_TOP * abs(a - b) / drop;
	float patchy = 0.72 + 0.56 * dots(p.xz * 0.021 + vec2(p.y * 0.035, -p.y * 0.05));
	float here = mix(eye.x, p.x, (eye.z - line_z + 4.0) / max(eye.z - p.z, 1.0));
	float veiled = texture(thin, vec2((here - thin_span.x) / (thin_span.y - thin_span.x), 0.5)).r;
	float close = 0.45 * min(behind, 5.0) + 0.30 * clamp(behind - 5.0, 0.0, 20.0);        // 临街的屋子还黑着，后头那排、坡就化开了
	return 1.0 - exp(-behind * 0.0027 - close * veiled - behind * 0.05 * low * patchy - max(behind - 390.0, 0.0) * 0.004);
}

vec3 grained(vec3 c, vec2 screen_uv) {
	return c + (fract(52.9829189 * fract(dot(floor(screen_uv * vec2(1920.0, 1080.0)), vec2(0.06711056, 0.00583715)))) - 0.5) / 200.0;
}
