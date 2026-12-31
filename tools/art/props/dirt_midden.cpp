// 泥路贰叁：修路的时候一锹下去，挖穿了一户人家的灶。坎里露出来一层黑灰，巴掌厚，两头薄当中厚；灰底下三块烧裂了的灶石还照原样围着；灰里头夹着碎陶片、炭头。灶坑是空的，托不住，顶上那一片路面塌下去一掌，汪成一片浅浅的泥水，把两道车辙都盖住了，水从沿口的豁口上往外漫。路上的人走来走去，没人往里看。
// 谁做的：住在这儿的人，不知道是多早以前。怎么坏的：路把它切了一半，雨把灰一点一点往外带，陶片露出来，掉在坎脚。
// 影子：路面走到当中没了车辙，平平一片水，水边的沿口塌下去一块；路沿底下的土里嵌着一道黑带子，中间三块石头，一块高的还立着，一块倒平了，一块歪在里头，围着一个浅窝；坎脚下几片弯的碎片。
#define TAME
#define RAGGED
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.9f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.84f}};
static const int VAR = 97;
// 灰层：中间沉下去一个窝，是灶坑；上面那条边差不多平，底下那条边弯
static inline float ash_top(float x) { return -0.235f + 0.018f * gn(V(x * 1.4f, 0.5f, 0.5f), 9701) - 0.020f * bell(x - 2.10f, 0.50f); }
static inline float ash_low(float x) { return ash_top(x) - 0.135f * step01(0.50f, 1.40f, x) * step01(3.50f, 2.70f, x) - 0.125f * bell(x - 2.06f, 0.34f) - 0.012f * gn(V(x * 5.0f, 0.5f, 0.5f), 9702); }
static inline float ash(float x, float y) { return step01(0.012f, -0.010f, y - ash_top(x)) * step01(-0.010f, 0.012f, y - ash_low(x)); }
#define MUD_BITE(p, y) (0.040f * step01(0.60f, 1.00f, (p).x) * step01(3.40f, 3.00f, (p).x) * step01(-0.18f, -0.24f, y) + 0.055f * ash((p).x, y) + 0.115f * bell(std::hypot(((p).x - 2.06f) / 0.27f, ((y) + 0.385f) / 0.105f), 0.80f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.30f, -0.024f, -0.02f, 0.130f}, {0.74f, 0.022f, 0.01f, 0.090f}, {1.16f, -0.012f, 0.00f, 0.110f}, {1.56f, 0.040f, 0.03f, 0.080f}, {1.80f, 0.105f, 0.05f, 0.070f}, {2.34f, 0.050f, 0.04f, 0.075f}, {2.58f, -0.020f, -0.01f, 0.125f}, {2.94f, 0.018f, 0.01f, 0.090f}, {3.36f, -0.022f, -0.02f, 0.140f}, {3.74f, 0.000f, 0.00f, 0.125f}}
#define MUD_RUT(x) (1.0f - step01(0.80f, 1.22f, x) * step01(3.28f, 2.88f, x))          // 车辙一头扎进水里，出来才又看得见
#define MUD_POOL {2.04f, -0.060f, 1.16f, 0.80f}
#define MUD_MORE(x, z, y) ((y) - 0.036f * step01(0.98f, 0.60f, pool_at(x, z)))
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.660f, -0.415f, 0.900f), V(0.088f, 0.146f, 0.115f),  0.220f, 0.030f,  0.200f, 9711, 0.72f, 3, 0, 0.56f, 0, 0, 0.012f, 0.30f},          // 三块灶石：左边一块高的，还立着，往外斜
	{V(2.560f, -0.520f, 0.950f), V(0.150f, 0.066f, 0.105f), -0.340f, 0.060f, -0.130f, 9712, 0.74f, 1, 0, 0.62f, 0, 0, 0.012f, 0},              // 右边一块倒平了，滑出窝外
	{V(2.190f, -0.455f, 0.790f), V(0.078f, 0.112f, 0.080f),  0.100f, 0.040f,  0.330f, 9713, 0.76f, 2, 0, 0.42f, 0, 0, 0.012f, 0.24f},          // 里头一块，烧黑了，歪着
	{V(2.660f, -0.330f, 0.960f), V(0.054f, 0.038f, 0.050f),  0.500f, 0.050f,  0.150f, 9714, 0.86f, 1, 0, 0.70f, 0, 0, 0, 0},                   // 灰里夹着的石子
	{V(1.180f, -0.310f, 0.950f), V(0.060f, 0.036f, 0.048f), -0.400f, 0.050f, -0.100f, 9715, 0.86f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(1.880f, -0.680f, 1.420f), V(0.086f, 0.046f, 0.064f),  0.300f, 0.140f,  0.100f, 9716, 0.80f, 2, 0, 0.72f, 0, 0, 0, 0},
	{V(2.560f, -0.700f, 1.460f), V(0.052f, 0.032f, 0.042f), -0.700f, 0.080f, -0.080f, 9717, 0.86f, 1, 0, 0.70f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
static float cut(v3) { return 9.0f; }
static float fallen_mud(v3 p);
// 碎陶片：都是从圆罐子上碎下来的，弯的，厚不到一公分，边是断的；没有一片大过巴掌
struct sherd { v3 at; float R, hw, hh, yaw, pitch, roll; int seed; };          // 罐子多粗、这片半宽半高
static const sherd SHERD[] = {
	{V(1.420f, -0.300f, 1.020f), 0.150f, 0.062f, 0.046f,  0.30f, 0.90f,  0.20f, 9721}, {V(2.790f, -0.360f, 1.010f), 0.180f, 0.054f, 0.060f, -0.50f, 0.40f, -0.60f, 9722}, {V(2.250f, -0.300f, 1.030f), 0.130f, 0.046f, 0.040f,  0.20f, 1.20f,  0.40f, 9723},
	{V(0.960f, -0.290f, 1.020f), 0.160f, 0.040f, 0.036f, -0.20f, 0.70f, -0.30f, 9724}, {V(3.080f, -0.310f, 1.020f), 0.140f, 0.044f, 0.034f,  0.60f, 1.00f,  0.10f, 9725}, {V(1.930f, -0.350f, 0.985f), 0.120f, 0.040f, 0.032f, -0.40f, 0.60f,  0.70f, 9726},
	{V(2.160f, -0.695f, 1.380f), 0.190f, 0.088f, 0.070f,  0.30f, 1.30f, -0.16f, 9731}, {V(1.560f, -0.700f, 1.480f), 0.150f, 0.060f, 0.052f, -0.80f, 1.20f,  0.22f, 9732}, {V(2.860f, -0.715f, 1.540f), 0.160f, 0.056f, 0.042f,  1.10f, 1.40f, -0.10f, 9733}, {V(1.240f, -0.705f, 1.360f), 0.130f, 0.042f, 0.036f,  0.50f, 1.10f,  0.30f, 9734},
};
static float sherds(v3 p, int* which) {
	*which = -1; float d = 0.12f;
	for (int i = 0; i < 10; i++) {
		const sherd& s = SHERD[i]; const v3 g = p - s.at; const float far = len(g) - 1.5f * std::fmax(s.hw, s.hh); if (far > d) continue;
		const v3 q = into(g, s.yaw, s.pitch, s.roll), o = V(s.seed * 0.37f, 0, 0); const float r = std::hypot(q.x, q.z + s.R), a = std::atan2(q.x, q.z + s.R) * s.R;          // 顺着罐壁量
		const float wall = std::fabs(r - s.R - 0.004f * (q.y / s.hh)) - 0.0052f, e1 = std::fabs(a) - s.hw, e2 = q.y - s.hh * (0.7f + 0.5f * a / s.hw), e3 = -q.y - s.hh * (0.9f - 0.35f * a / s.hw);
		const float side = std::fmax(std::fmax(e1, e2), e3) + 0.010f * chips(V(a, q.y, 0.3f) + o, 0.045f, 9741) + 0.004f * gn(V(a, q.y, 0.5f) * 40.0f + o, 9742);
		const float t = smax(wall, side, 0.0025f); if (t < d) { d = t; *which = i; }
	}
	return d;
}
static float extra(v3 p, int* k) {
	int w; float d = sherds(p, &w); *k = 33; if (p.y < -0.32f && p.z > 0.8f && (p.x < 0.9f || p.x > 3.0f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } } return d;
}
#define BOTTOM(p) (-0.28f - 0.165f * ((p).z + 1.1f))
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int);
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int);
#define LAST_COAT(p, n, c) soot(p, n, c)
static void soot(v3 p, v3 n, Paint& c);
#include "mudroad.hpp"
static float extra_skin(v3 p, float d, int) { return d + 0.0007f * gn(p * V(60.0f, 190.0f, 60.0f), 9743) + 0.0009f * step01(0.35f, 0.6f, gn(p * 120.0f, 9744)); }          // 拉坯留下的一圈一圈
static Paint extra_paint(v3 p, v3 n, float flow, float cave, float edge, int) {
	int w; sherds(p, &w); const float tone = w < 0 ? 0.6f : 0.45f + 0.75f * rnd1(w, 9745), core = step01(0.3f, 0.9f, edge);
	const float dirt = step01(-0.15f, 0.30f, gn(p * 14.0f, 9746)) * 0.55f, t = 0.150f * tone * (1.0f + 0.25f * gn(p * 26.0f, 9747) + 0.45f * core) * mix(1.0f, 0.45f, cave);
	Paint c{V(1.0f, 0.95f, 0.88f) * t, 0.72f, 0.40f}; c.alb = mix(c.alb, V(0.070f, 0.064f, 0.054f), dirt); c.rough = mix(c.rough, 0.92f, dirt); return c;
}
// 灰是黑的、松的，里头一粒一粒白点子（烧过的骨头渣和石灰）；紧挨着灰底下的土烧硬了，浅一些；灶石朝里的那面熏黑了
static void soot(v3 p, v3 n, Paint& c) {
	if (p.z < 0.60f || p.y > -0.12f || p.y < -0.66f) return; const float k = step01(0.40f, 0.80f, p.x) * step01(3.62f, 3.24f, p.x);
	const float a = ash(p.x + 0.015f * gn(p * 11.0f, 9751), p.y + 0.008f * gn(p * 23.0f, 9752)) * k;
	if (AT.kind == 2) {
		const float burnt = step01(0.050f, 0.0f, std::fabs(p.y - ash_low(p.x) + 0.030f)) * bell(p.x - 2.06f, 0.60f) * k, fleck = a * step01(0.16f, 0.08f, worley(p * 46.0f, 9753).f1) * (rnd(worley(p * 46.0f, 9753).id) < 0.20f ? 1.0f : 0.0f);
		c.alb = mix(c.alb, V(0.011f, 0.011f, 0.012f) * (1.0f + 0.5f * gn(p * 31.0f, 9754)), 0.92f * a); c.rough = mix(c.rough, 0.96f, a); c.damp *= mix(1.0f, 0.30f, a);
		c.alb = mix(c.alb, V(0.150f, 0.128f, 0.100f), 0.60f * burnt * (1.0f - a)); c.alb = mix(c.alb, V(0.230f, 0.225f, 0.210f), fleck);
	} else if (AT.kind == 3 && AT.id < 3) { const float in = step01(0.22f, 0.06f, std::hypot((p.x - 2.06f) * 0.62f, p.y + 0.40f)); c.alb = c.alb * mix(1.0f, 0.22f, in); c.rough = mix(c.rough, 0.90f, in); }
}
