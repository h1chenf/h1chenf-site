// 石柱·错断的：上头垂下来的跟底下长上去的早就接成一根，后来地陷了一拃，从半腰斜着断开，底下那截往左挪、往下坐，两截对不上，断口右边张着一道缝，后头的光漏得过来。
// 上半截是一层套一层的石幔，外头的短里头的长，下沿一根根尖脊垂着；下半截一节一节，每节的沿儿伸出去半圈。断了以后上头又接着滴，下头挪开的肩上又起了一根小的。
// 从地面顶到五米高的洞顶。原点在脚底正中。
#include "core.hpp"
static const box BOX = {{-1.02f, -0.24f, -0.86f}, {1.02f, 5.14f, 0.90f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#include "cave_drip.hpp"
#include "cave_tier.hpp"
#define OWN_TURN
#include "cave_scan.hpp"

static const node K[] = {                                                          // 底下那截，没断的时候长到这么高
	{0.36f, 0.560f, -0.04f,  0.00f, 1.00f, 0.08f},
	{0.52f, 0.500f,  0.00f,  0.02f, 0.98f, 0.18f},
	{0.98f, 0.405f, -0.04f,  0.00f, 1.10f, 0.16f},
	{1.12f, 0.395f, -0.08f,  0.01f, 0.95f, 0.26f},
	{1.74f, 0.330f, -0.03f,  0.00f, 1.08f, 0.18f},
	{1.86f, 0.320f, -0.05f,  0.02f, 0.96f, 0.26f},
	{3.00f, 0.290f, -0.02f,  0.00f, 1.04f, 0.00f},
};
static const node N1[] = {{2.24f, 0.070f, -0.215f, 0.10f, 1.05f, 0.26f}, {2.37f, 0.022f, -0.210f, 0.10f, 2.40f, 0.00f}};      // 挪开以后，左肩上又滴出来的一根
static const mite LOW_ = {K, 7, 0.08f, 0.56f, -0.03f, 0.0f, 0.16f, 14, 51, 0.0f}, NEW_ = {N1, 2, 2.02f, 0.085f, -0.215f, 0.10f, 0.04f, 7, 57, 0.0f};
static const v3 CUT_N = norm(V(0.44f, 0.85f, 0.26f)), CUT_AT = V(-0.02f, 2.30f, 0.0f);
static float cut(v3 q) {                                                           // 断口是斜着瞟过去的：崩口前后拉长四倍，从镜头里看才是一块一块的，不是一条一条的
	const v3 w = V(q.x, q.y, 0.24f * q.z);
	return dot(q - CUT_AT, CUT_N) + 0.044f * facets(w, 0.21f, 51) + 0.018f * facets(w, 0.080f, 52) + 0.06f * gn(w * 2.2f, 53);
}
static inline v3 low_at(v3 p) { return into(p - V(-0.15f, -0.165f, 0.03f), 0.05f, -0.014f, -0.034f); }             // 底下那截现在在哪：左挪一拃多、坐下去一拃、歪了两度
static inline v3 high_at(v3 p) { return p - V(0.09f, 0.0f, 0.0f); }
static const tier T[] = {{0.300f, 1.60f, -0.02f, 0.00f, 11}, {0.395f, 2.98f, 0.03f, 0.02f, 13}, {0.500f, 3.58f, -0.05f, 0.00f, 15}, {0.620f, 4.28f, 0.04f, 0.02f, 18}};      // 上头的石幔
static float high_d(v3 q, on_mite* at = nullptr) { return tier_d(q, T, 5.05f, 0.30f, 850, at); }
static const drip D[] = {                                                          // 旁边另外垂着的几根；最后两根是断了以后从断口沿上新滴出来的
	{V(0.705f, 5.06f, 0.10f), 1.78f, 0.100f, 0.03f, 0.02f, 7, 0.0f, 61}, {V(0.560f, 5.06f, 0.34f), 0.82f, 0.060f, 0.0f, 0.02f, 6, 0.0f, 62}, {V(-0.690f, 5.06f, 0.16f), 1.12f, 0.078f, -0.02f, 0.01f, 6, 0.62f, 63},
	{V(-0.125f, 2.47f, 0.205f), 0.155f, 0.017f, 0.0f, 0.0f, 5, 0.0f, 64}, {V(-0.035f, 2.42f, 0.245f), 0.085f, 0.014f, 0.0f, 0.0f, 5, 0.0f, 65},
};
static float grown(v3 p, on_mite* at = nullptr) {
	const v3 l = low_at(p), h = high_at(p);
	on_mite o{0, 0, 9, 1, 0, 0, 0}, u = o;
	float a = 9.0f, b = 9.0f;
	if (p.y < 2.95f) {
		a = smax(mite_d(l, LOW_, at ? &o : nullptr), cut(l), 0.006f);
		on_mite k{0, 0, 9, 1, 0, 0, 0}; const float e = mite_d(l, NEW_, at ? &k : nullptr);
		if (at && e < a && k.i) { o = k; o.i += 20; }
		a = smin(a, e, 0.014f);
	}
	if (p.y > 1.60f) {
		b = smax(high_d(h, at ? &u : nullptr), -cut(h), 0.006f);
		for (const drip& k : D) {
			if (std::hypot(p.x - k.at.x, p.z - k.at.z) > 2.6f * k.r + 0.16f || p.y < k.at.y - k.len - 0.15f) continue;
			on_drip g{0, 0, 9, 1, 0, 0}; const float e = drip_d(p, k, at ? &g : nullptr);
			if (at && e < b && g.i) u = {80 + g.i, g.t, g.r, g.R, g.ang, 0, 0};
			b = smin(b, e, 0.014f);
		}
		b = std::fmax(b, p.y - 5.06f);
	}
	if (at) *at = a < b ? o : u;
	return std::fmin(a, b);
}
static float bed(v3 p) { return p.y + 0.05f * gn(p * 0.8f, 71); }
static float crust_y(float x, float z) {                                           // 脚下的结壳，三层
	x += 0.18f;
	const float a = std::atan2(z, x), r = std::sqrt(x * x + z * z * 1.2f), w = 0.13f * gn(V(std::cos(a) * 1.4f, 0.3f, std::sin(a) * 1.4f), 31) + 0.05f * gn(V(std::cos(a) * 4.0f, 0.3f, std::sin(a) * 4.0f), 32) + 0.03f * facets(V(x, 0, z), 0.18f, 33);
	return -0.035f + 0.030f * step01(0.84f + w, 0.81f + w, r) + 0.028f * step01(0.73f - w, 0.70f - w, r) + 0.026f * step01(0.63f + 0.5f * w, 0.60f + 0.5f * w, r) + 0.012f * gn(V(x * 3.0f, 0.2f, z * 3.0f), 34) - 0.20f * step01(0.84f, 0.98f, r);
}
static const fallen F[] = {{{0.66f, 0.06f, 0.34f}, {0.15f, 0.085f, 0.11f}, 0.6f, 0.15f, 0.22f, 4, 0.010f}, {{0.50f, 0.035f, 0.56f}, {0.085f, 0.055f, 0.065f}, -0.4f, 0.10f, -0.20f, 7, 0.008f}, {{-0.76f, 0.03f, 0.40f}, {0.075f, 0.05f, 0.06f}, 1.4f, 0.0f, 0.3f, 9, 0.008f}};
static float rubble(v3 p) {
	if (p.y > 0.30f) return p.y - 0.18f;
	float d = 9.0f;
	for (const fallen& k : F) d = std::fmin(d, fallen_d(p, k));
	return std::fmin(d, scree(p, 0.032f, 53, [](float x, float z) { const float r = std::sqrt(x * x + z * z); return 0.5f * step01(0.56f, 0.66f, r) * step01(0.86f, 0.76f, r); }, [](float x, float z) { return crust_y(x, z); }));
}
static float shape(v3 p) { return p.y < 0.6f ? smin(grown(p), (p.y - crust_y(p.x, p.z)) * 0.8f, 0.035f) : grown(p); }
static const coat& MAIN() { static const coat c("rock_2", 0.45f, 1.35f, 0.0f, 0.9f, 0.4f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.14f, 0.70f, 0.0f, 0.5f, 0.3f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return 0.42f; }
extern "C" void prepare() {
	const float c = QUICK ? 0.0135f : 0.0085f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.6f);
	redistance(G, 4);
	keep_big(G, 0.02f, 400);
	field whole = G;
	fill(G, BOX.lo, BOX.hi, c, [&](v3 p) { return std::fmin(whole.at(p), rubble(p)); }, 1.8f);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float snapped(v3 p) {
	const float a = std::fabs(cut(low_at(p))), b = std::fabs(cut(high_at(p)));
	return step01(0.018f, 0.005f, p.y > 1.7f && p.y < 2.95f ? std::fmin(a, b) : 9.0f) * step01(0.003f, 0.012f, mite_d(low_at(p), NEW_));
}
#define SNAPPED
static v3 turned(v3 p, v3& n) { if (snapped(p) > 0.3f) n = V(0, 0, 1); return p; }          // 断口的石纹一律从镜头这边贴：从上往下贴，斜着瞟过去全挤成条，像劈开的木头
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.62f, 0.75f, 0.2f)), 1.06f, 0.06f, 0.9f, 141}};
static const seam SEAM[] = {{9.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.06f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.35f + 0.5f * sat(flow) + 0.6f * gn(p * V(3.0f, 0.5f, 3.0f), 222)); }
static float polish(v3 p) { return 0.45f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.7f;
static const float PITS = 0.1f;
#define FOOT(p) std::fmax(p.y - 0.02f, 0.0f)
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#include "cave_grown.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
