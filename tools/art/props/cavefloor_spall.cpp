// 洞里的干地·塌石板铺的：洞顶一层一层剥下来的石板，大的两米四，小的一只手掌，一块压着一块，地就是它们铺的。
// 当中人走的几块躺得平，踩得久了，边磨钝了，面发亮；前头的往下歪，一块搭着一块滑下去；后头还摞着没人碰过的，有一块斜搭在上头，翘着一头。
// 板和板当中是黑缝，塞着碎石。四米一截，左右接得上（两头是同一块板的左半边和右半边）。
#include "core.hpp"
static const box BOX = {{-2.14f, -1.00f, -1.36f}, {2.14f, 0.92f, 1.86f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.22f
#include "cave_scan.hpp"
static inline float ring_(float x, float f, float z, int s) { const float r = f * 0.6366f, a = 1.5707963f * x; return gn(V(std::cos(a) * r, z * f + s * 2.7f, std::sin(a) * r), s); }
static float bed(v3 p) { return p.y + 0.030f * p.x + 0.03f * gn(p * 0.7f, 71) + 0.010f * gn(p * 2.3f, 72); }
static inline float walk(float x) { return 0.0f; }
// ---------------- 一块一块的石板 ----------------
struct flag_ { float x, y, z, rx, rz, thick, yaw, pitch, roll; int seed; };           // 面的正中在哪、左右前后多大、多厚、怎么转怎么歪
static const flag_ S[] = {                                                          // 大小要差得开：当中一块两米四长的，它右边那块碎成五小块
	{-0.66f,  0.000f,  0.03f, 1.26f, 0.72f, 0.21f,  0.06f, -0.006f,  0.005f, 11}, { 2.00f, -0.004f,  0.02f, 0.50f, 0.70f, 0.15f, -0.12f, -0.006f, -0.010f, 14}, {-2.00f, -0.004f,  0.02f, 0.50f, 0.70f, 0.15f, -0.12f, -0.006f, -0.010f, 14},          // 人走的
	{ 0.86f, -0.006f,  0.36f, 0.38f, 0.32f, 0.14f,  0.30f,  0.014f, -0.016f, 12}, { 0.84f,  0.004f, -0.32f, 0.36f, 0.36f, 0.16f, -0.36f, -0.010f,  0.012f, 13}, { 1.32f, -0.012f,  0.08f, 0.26f, 0.24f, 0.12f,  0.90f,  0.020f,  0.024f, 15},
	{ 1.38f,  0.002f, -0.44f, 0.24f, 0.30f, 0.15f,  0.20f, -0.014f, -0.018f, 16}, { 1.34f, -0.016f,  0.54f, 0.22f, 0.19f, 0.11f, -0.50f,  0.034f,  0.010f, 17},
	{-1.30f, -0.085f,  0.98f, 0.54f, 0.42f, 0.17f, -0.30f,  0.150f,  0.050f, 21}, {-0.60f, -0.150f,  1.00f, 0.32f, 0.34f, 0.14f,  0.40f,  0.240f, -0.090f, 22},          // 前头往下歪的
	{ 0.30f, -0.090f,  1.02f, 0.80f, 0.46f, 0.19f, -0.12f,  0.140f,  0.060f, 23}, { 1.20f, -0.130f,  0.98f, 0.30f, 0.30f, 0.13f,  0.60f,  0.200f, -0.050f, 27}, { 1.60f, -0.200f,  1.04f, 0.24f, 0.32f, 0.17f, -0.20f,  0.240f,  0.070f, 28}, { 2.00f, -0.120f,  0.98f, 0.36f, 0.40f, 0.17f,  0.24f,  0.170f,  0.030f, 29}, {-2.00f, -0.120f,  0.98f, 0.36f, 0.40f, 0.17f,  0.24f,  0.170f,  0.030f, 29},
	{-1.42f, -0.395f,  1.42f, 0.34f, 0.30f, 0.15f,  0.50f,  0.360f,  0.100f, 36}, {-0.70f, -0.375f,  1.44f, 0.50f, 0.36f, 0.17f, -0.24f,  0.300f, -0.110f, 32}, { 0.38f, -0.430f,  1.46f, 0.72f, 0.34f, 0.18f,  0.12f,  0.360f,  0.070f, 33},
	{ 1.32f, -0.420f,  1.44f, 0.34f, 0.30f, 0.15f, -0.30f,  0.320f, -0.060f, 37}, { 2.02f, -0.420f,  1.40f, 0.44f, 0.32f, 0.15f, -0.20f,  0.320f,  0.050f, 34}, {-1.98f, -0.420f,  1.40f, 0.44f, 0.32f, 0.15f, -0.20f,  0.320f,  0.050f, 34},
	{-1.14f,  0.150f, -0.98f, 0.92f, 0.40f, 0.19f, -0.12f,  0.060f,  0.040f, 41}, { 0.12f,  0.110f, -1.02f, 0.44f, 0.36f, 0.14f,  0.30f,  0.080f, -0.060f, 42},          // 后头摞着的
	{ 0.98f,  0.180f, -0.98f, 0.60f, 0.38f, 0.19f, -0.36f,  0.050f,  0.070f, 43}, { 1.98f,  0.100f, -1.04f, 0.46f, 0.34f, 0.15f,  0.18f,  0.060f, -0.030f, 44}, {-2.02f,  0.100f, -1.04f, 0.46f, 0.34f, 0.15f,  0.18f,  0.060f, -0.030f, 44},
	{-0.92f,  0.345f, -1.10f, 0.46f, 0.30f, 0.16f,  0.50f,  0.100f, -0.090f, 45}, { 0.36f,  0.425f, -0.96f, 0.66f, 0.34f, 0.13f, -0.26f,  0.120f,  0.300f, 49},          // 斜搭着翘起一头的
	{ 1.44f,  0.370f, -1.12f, 0.36f, 0.28f, 0.17f,  0.30f,  0.060f,  0.110f, 47},
};
static inline v3 slab_in(v3 p, const flag_& s) { return into(p - V(s.x, s.y, s.z), s.yaw, s.pitch, s.roll); }
// 起皮：一层一两公分厚的壳掉了一片一片，边是直的茬，几片连着掉；不是弯弯的一条线
static float chipped(float x, float z) {
	const float wx = x + 0.035f * gn(V(x * 5.0f, 0.3f, z * 5.0f), 91), wz = z + 0.035f * gn(V(x * 5.0f, 4.3f, z * 5.0f), 92);
	const cell a = worley(V(wx * 2.6f, 0.5f, wz * 3.4f), 93, 0.95f), b = worley(V(wx * 7.0f, 0.5f, wz * 8.0f), 94, 0.95f);
	const float big = gn(V(x * 0.9f, 0.4f, z * 0.9f), 95);
	return (rnd(mixh(a.id + 3)) < 0.20f + 0.5f * big ? 0.011f + 0.010f * rnd(mixh(a.id + 4)) : 0.0f) + (rnd(mixh(b.id + 3)) < 0.10f + 0.4f * big ? 0.006f : 0.0f);
}
static float slab_d(v3 p, const flag_& s) {
	const v3 q = slab_in(p, s); const float big = std::fmax(s.rx, s.rz);
	const float far = std::fmax(std::sqrt(q.x * q.x + q.z * q.z) - 1.25f * big, std::fabs(q.y + 0.5f * s.thick) - 0.7f * s.thick);
	if (far > 0.12f) return far;
	float e = -9.0f, corner = -9.0f;                                                   // 六七条边，角度、远近各不一样
	const int n = big < 0.45f ? 4 + (int)(1.7f * rnd1(s.seed, 61)) : 5 + (int)(2.6f * rnd1(s.seed, 61));                 // 小块的边少，边多了圆得像磨盘
	for (int i = 0; i < n; i++) {
		const float a = 6.2831853f * (i + 0.62f * (rnd1(i, s.seed + 62) - 0.5f)) / n + 0.7f * rnd1(s.seed, 63), c = std::cos(a), k = std::sin(a), reach = std::sqrt(sqr(c * s.rx) + sqr(k * s.rz)) * mix(0.74f, 1.04f, rnd1(i, s.seed + 64));
		const float lean = 0.45f * (rnd1(i, s.seed + 65) - 0.35f), v = (q.x * c + q.z * k - reach - lean * q.y) / std::sqrt(1.0f + lean * lean);
		if (v > e) { corner = e; e = v; } else corner = std::fmax(corner, v);
	}
	e += 0.030f * facets(q * V(1, 0.6f, 1) + V(s.seed * 1.3f, 0, 0), 0.24f, 66) + 0.012f * facets(q + V(s.seed * 1.3f, 0, 0), 0.085f, 67) + 0.035f * step01(-0.10f, 0.0f, corner);                     // 角上都崩过
	const float top = 0.007f * gn(V(q.x * 2.2f + s.seed, 0.3f, q.z * 1.6f), 51) + 0.003f * gn(V(q.x * 7.0f + s.seed, 0.3f, q.z * 5.0f), 52)
		- chipped(q.x + 3.1f * s.seed, q.z);                                              // 面上起过皮
	const bool flat_ = s.seed < 20;
	return smax(smax((q.y - top) * 0.95f, e * 0.92f, flat_ ? 0.020f : 0.009f), (-q.y - s.thick - 0.02f * gn(V(q.x * 2.0f + s.seed, 0.8f, q.z * 2.0f), 55)) * 0.95f, 0.008f);
}
static inline float gravel_y(float x, float z) { const float u = z + 0.08f * ring_(x, 1.2f, 0.4f, 57); return -0.085f + 0.24f * std::fmax(-0.62f - u, 0.0f) - 0.58f * std::fmax(u - 0.62f, 0.0f) - 0.8f * sqr(std::fmax(u - 1.20f, 0.0f)) + 0.020f * ring_(x, 3.0f, 2.0f * z, 58) + 0.010f * ring_(x, 9.0f, 9.0f * z, 59); }
static float land(v3 p) {
	float d = (p.y - gravel_y(p.x, p.z)) * 0.80f;
	for (const flag_& s : S) d = std::fmin(d, slab_d(p, s));
	if (p.y < 0.40f) {
		auto where = [](float x, float z) { return std::fabs(x) > 1.92f ? 0.0f : 0.80f; };
		d = std::fmin(d, scree(p, 0.050f, 313, where, [](float x, float z) { return gravel_y(x, z) - 0.012f; }));
		d = std::fmin(d, scree(p, 0.022f, 317, where, [](float x, float z) { return gravel_y(x, z); }));
	}
	return smax(d, (p.z - 1.66f - 0.14f * ring_(p.x, 1.1f, 0.2f, 48) - 0.05f * facets(p * V(1, 0.8f, 1), 0.24f, 49) + 0.55f * std::fmax(-0.62f - p.y, 0.0f)) * 0.8f, 0.012f);
}
#define FALLS {{-0.50f, 0.21f, -0.70f}, {0.13f, 0.075f, 0.10f}, 0.4f, 0.16f, 0.20f, 41, 0.012f}, {{0.96f, 0.26f, -0.70f}, {0.10f, 0.06f, 0.08f}, -0.5f, 0.10f, -0.18f, 42, 0.010f}, {{-0.40f, -0.21f, 1.20f}, {0.11f, 0.06f, 0.08f}, 0.8f, 0.24f, 0.12f, 43, 0.010f}
#define EDGY(p) (0.30f + 0.70f * step01(0.45f, 0.65f, std::fabs(p.z)))
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.55f, 0.70f, 1.0f, 5.2f, 6.4f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_2", 0.18f, 0.85f, 9.0f, 1.4f, 2.3f, 0.8f, 0.5f); return c; }
static inline float worn_(v3 p) { return step01(0.55f, 0.22f, std::fabs(p.z + 0.06f * ring_(p.x, 0.8f, 0.4f, 45))) * step01(-0.035f, -0.015f, p.y); }
#define WORN(p) worn_(p)
#define OWN_BLOCK
// 每块石板的石纹跟着它自己转，挪到扫描的不同地方取
static bool own_turn(v3& p, v3& n) {
	float best = 0.025f; const flag_* k = nullptr;
	for (const flag_& s : S) { const float e = slab_d(p, s); if (e < best) { best = e; k = &s; } }
	if (!k) return false;
	p = slab_in(p, *k) + V(1.7f * k->seed, 0, 0.9f * k->seed); n = into(n, k->yaw, k->pitch, k->roll);
	return true;
}
static float grit(v3 p) { return mix(0.60f, 0.30f, worn_(p)); }
#include "cavefloor.hpp"
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, 0.10f, -0.42f)), -1.50f, 0.05f, 0.6f, 151}};
static const seam SEAM[] = {{-9.0f, 0.012f, 0.014f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.10f + 0.35f * gn(p * V(1.6f, 1.0f, 1.6f), 222) + 0.6f * step01(-0.02f, -0.07f, p.y)); }
static float polish(v3 p) { return 0.55f * worn_(p); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.15f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
