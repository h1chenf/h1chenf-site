// 路沿底下水边上，贰拾叁：路脚一整块大石头，比人还长，裂成了三瓣。缝两边的茬口还对得上，合起来就是原来那一块；左边一瓣靠着路根没动，当中一瓣往下坐了一掌、往左歪，右边一瓣滑开一步，半截沉在水里。
// 谁做的：天生的，修路的人搬不动，路就从它后头过。怎么坏的：缝里年年灌水、年年上冻，撑开的。
// 影子：贴着水面一块又长又平的大石头，两道黑缝把它分成三截，一截比一截低、一截比一截歪；没有圆的地方。
#define VERGE_TOP 0.02f
#define VERGE_LEN 4.8f
#define VERGE_BOX {{-0.05f, -0.74f, 0.88f}, {VERGE_LEN + 0.05f, VERGE_TOP, 3.25f}}
static const int VAR = 150;
#include "core.hpp"
#include "block.hpp"
#include "brink.hpp"
#include "brink_bits.hpp"
#include "crag.hpp"
// 没裂的时候那一整块，正中在原点
static const crag MOTHER = {V(0, 0, 0), 1.72f, V(0.05f, 0.99f, 0.07f), 0.120f, 0.030f, 61, {{0.03f, 0.99f, 0.05f, 0.205f}, {0.08f, 0.14f, 0.99f, 0.560f}, {-0.10f, 0.10f, -1.00f, 0.580f}, {0.93f, 0.20f, 0.30f, 1.300f}, {-0.96f, 0.16f, 0.16f, 1.270f}, {-0.62f, 0.14f, 0.77f, 1.000f}, {0.55f, 0.22f, 0.80f, 1.010f}, {0.04f, 0.76f, 0.65f, 0.470f}, {0.00f, -1.00f, 0.00f, 0.420f}}, 9, 0.048f, 0.014f};
static inline float rough_(v3 q, int s) { return 0.060f * gn(V(q.x * 1.8f, q.y * 1.4f, q.z * 1.8f), s) + 0.020f * gn(q * 6.5f, s + 1) + 0.026f * chips(q, 0.130f, s + 2); }
static inline float crack1(v3 q) { return (q.x + 0.18f + 0.46f * q.z - 0.12f * q.y) * 0.90f + rough_(q, 15080); }          // 左边那道缝：斜着穿过去
static inline float crack2(v3 q) { return (q.x - 0.68f - 0.24f * q.z + 0.16f * q.y) * 0.95f + rough_(q, 15090); }
// 三瓣各自挪到哪、歪多少（绕着自己的正中转）
struct part { v3 mid, at; float yaw, pitch, roll; };
static const part PART[] = {
	{V(-0.72f, 0, 0.05f), V(1.345f, -0.345f, 1.475f),  0.250f,  0.030f, -0.050f},
	{V( 0.24f, 0, 0.00f), V(2.420f, -0.420f, 1.790f),  0.200f,  0.090f,  0.085f},
	{V( 0.98f, 0, 0.05f), V(3.360f, -0.460f, 2.060f),  0.420f,  0.060f, -0.150f},
};
static inline v3 home(v3 p, int k) { return into(p - PART[k].at, PART[k].yaw, PART[k].pitch, PART[k].roll) + PART[k].mid; }
static float halves(v3 p, int* which = nullptr) {
	float best = 9.0f;
	for (int k = 0; k < 3; k++) {
		const v3 q = home(p, k); float d = crag_d(q, MOTHER); if (d < 0.12f) { if (k == 0) d = smax(d, crack1(q), 0.010f); if (k == 1) d = smax(smax(d, -crack1(q), 0.010f), crack2(q), 0.010f); if (k == 2) d = smax(d, -crack2(q), 0.010f); }
		if (d < best) { best = d; if (which) *which = k; }
	}
	return best;
}
static float LAND(float x, float z, float y) {
	const float u = x + 0.12f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 15101), v = z + 0.09f * gn(V(x * 2.0f, 4.5f, z * 2.0f), 15102), a = std::hypot((u - 1.30f) / 1.50f, (v - 1.00f) / 0.50f);
	return std::fmax(std::fmax(y, mix(-0.262f, -0.64f, step01(0.35f, 1.20f, a))), apron(x, z, std::hypot((x - 2.3f) / 2.3f, (z - 0.92f) / 1.75f), 15110) - 0.045f) + 0.016f * gn(V(x * 2.6f, 0.5f, z * 2.6f), 15103) + 0.007f * gn(V(x * 8.0f, 0.5f, z * 8.0f), 15104);
}
static const float STONE_LIT = 0.60f;
#define STONE_DIM 0.42f
#define STONE_LEAN 0.10f
#define HUSH_ROCK 1
static float BRIGHT(float x, float z) { return step01(0.50f, 0.18f, std::fabs((z - 1.70f) - 0.36f * (x - 2.4f))); }
static float SPARED(float, float) { return 0.5f; }
static mixes TILT(float x, float z) { mixes m{0, 0, 0}; const float y = set_on(x, z) - SEA; m.sod = -0.20f; m.grit = 0.22f * step01(0.12f, 0.02f, y); m.litter = 0.18f * bell(y - 0.035f, 0.020f) - 0.10f; return m; }
static void STONES(std::vector<block>& q) {
	q.push_back({V(2.900f, -0.405f, 2.360f), V(0.130f, 0.090f, 0.085f),  0.50f, 0.16f, -0.20f, 15120, 0.72f, 3, 0, 0.88f, 0, 0, 0.012f, 0.0f});          // 从右边那道缝里崩出来的两块
	q.push_back({V(3.030f, -0.455f, 1.560f), V(0.110f, 0.100f, 0.080f), -0.40f, 0.10f,  0.16f, 15121, 0.76f, 2, 0, 0.80f, 0, 0, 0.010f, 0.0f});
	q.push_back({V(0.420f, -0.330f, 1.240f), V(0.170f, 0.105f, 0.110f),  0.25f, 0.10f,  0.08f, 15122, 0.74f, 3, 0, 0.82f, 0, 0, 0.012f, 0.0f});          // 垫在左头底下的
	crumbs(q, 34, 15130, 0.3f, 4.4f, 1.02f, 2.0f, 0.014f, 0.038f, [](float x, float z) { return set_on(x, z) > -0.46f ? 1.0f : 0.0f; });
}
static int which_(v3 p) { int w = 0; halves(p, &w); return w; }
static float extra(v3 p, int* k) { *k = 4; return halves(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
static inline float bed_(v3 p) { const v3 q = home(p, which_(p)); return dot(q, norm(MOTHER.bed)) + 0.012f * gn(q * 1.7f, 15140); }
#define ROCK_BED(p) bed_(p)
#define ROCK_LIP(p) (-0.14f - (p).y)
#define ROUGH_PITS 0.40f
#include "verge_skin.hpp"
