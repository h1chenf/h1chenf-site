// 洞壁·长在壁里的半根石柱：水贴着石壁淌下来，几百年结成一根柱子，后半边埋在石头里，只露前头半根，从洞顶一直到地。
// 后来山错动了一下：一道斜缝从左上劈到右下，把石壁和柱子一起劈断，上头那半边往右下滑了一拃多，还往外探出来一点。
// 岩层对不上了，柱子也对不上了；断口是斜着崩开的，高一块低一块，朝前仰着。底下那截的右肩崩掉一片，躺在脚前。五米宽、五米半高。
#include "core.hpp"
static const box BOX = {{-2.80f, -0.34f, -1.40f}, {2.86f, 5.60f, 1.50f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_wall.hpp"
#include "cave_mite.hpp"
#include "cave_tier.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

#ifndef SEED_S
#define SEED_S 137                                                                 // 裂缝怎么分、大面怎么折：换个数就换一副
#endif
#ifndef SEED_P
#define SEED_P 197
#endif
static const float DIP = -0.105f;                                                  // 岩层左低右高六度，跟那道断口交着
static float bed0(v3 p) { return p.y + DIP * p.x - 0.04f * p.z + 0.16f * gn(p * V(0.42f, 0.30f, 0.4f), 71) + 0.022f * gn(p * 1.9f, 72); }
// 一整面石头不是平的：一大片一大片各朝各的，片和片之间一道折
static inline float planes(v3 p, float near_) { return 0.17f * facets(V(p.x, 0.9f * p.y, 0.25f * p.z), 1.65f, SEED_P) + (near_ > 0.0f ? 0.034f * near_ * facets(V(p.x, p.y, 0.25f * p.z), 0.52f, 192) : 0.0f); }
// ---------------- 那道斜着的断 ----------------
static const v3 CUT_N = norm(V(0.60f, 0.74f, 0.55f)), CUT_AT = V(0.24f, 2.30f, 0.34f), SLIP = V(0.380f, -0.340f, 0.043f) + CUT_N * 0.045f;         // 上半边顺着断面滑到这儿。断面朝前头仰着，底下那截的断口从前头看得见
static float cut(v3 q) {                                                           // 断口高一块低一块，不是一刀切的
	const v3 w = V(q.x, q.y, 0.6f * q.z);
	return dot(q - CUT_AT, CUT_N) + 0.085f * facets(w, 0.42f, 51) + 0.030f * facets(w, 0.15f, 52) + 0.10f * gn(w * 1.3f, 53);
}
// 细缝都往断口上归：离断口半米以内碎，一米往外是整块的光面。q 是没错动时候的位置
static inline float torn_(float x, float y) { return step01(1.15f, 0.35f, std::fabs(0.63f * (x - 0.24f) + 0.777f * (y - 2.30f) - 0.13f)); }
static inline bool upper(v3 p) { return cut(p - SLIP) > cut(p) * -1.0f; }                    // 离哪半边近
static inline v3 home(v3 p) { return upper(p) ? p - SLIP : p; }                              // 没错动的时候在哪
static float bed(v3 p) { return bed0(home(p)); }
static const span EDGE[] = {{-0.30f, -2.44f, 2.40f}, {0.45f, -2.36f, 2.34f}, {1.10f, -2.10f, 2.46f}, {1.90f, -2.24f, 2.20f}, {2.60f, -1.96f, 2.34f}, {3.30f, -2.08f, 2.12f}, {4.00f, -1.80f, 2.28f}, {4.70f, -1.94f, 2.04f}, {5.60f, -1.72f, 2.10f}};
static inline float top_y(float x) { const float u = x + 0.10f * gn(V(x * 2.0f, 0.4f, 0.9f), 75); return 5.02f + 0.06f * u + 0.26f * step01(-0.60f, -0.44f, u) - 0.36f * step01(1.24f, 1.40f, u); }
static const layer LAY[] = {{0.70f, false}, {1.92f, false}, {2.02f, true}, {3.66f, false}, {40.0f, false}};
static const float OUT[] = {0.16f, -0.02f, -0.18f, 0.08f, -0.06f};
static float rock(v3 q) {                                                          // 石壁，没错动的时候
	const v3 w = q + V(gn(q * 0.9f, 1), 0.3f * gn(q * 0.9f + V(31, 0, 0), 2), 0) * 0.07f;
	const float b = bed0(w);
	const shard s = shards(w.x, b, -3.4f, -0.8f, 3.4f, 6.4f, 5, SEED_S, 0.22f, -DIP, [](float x, float y, float a, float h) { return std::fmin(a, h) > 2.7f ? 0.04f : mix(0.98f, 0.30f, torn_(x, y)); });
	const float near_ = torn_(w.x, w.y), r = shard_out(s, w.x, b, 0.18f, 0.24f, 0.16f, (0.004f + 0.034f * near_) * mix(0.15f, 1.5f, step01(-0.30f, 0.35f, gn(V(w.x * 1.4f, b * 1.4f, 0.7f), 193))));          // 缝有宽有窄，走着走着就没了
	return pile(b, LAY, [&](int i) {
		const float wide = 1.7f + 1.3f * rnd1(i, 181), u = (w.x + (rnd1(i, 186) < 0.5f ? 0.55f : -0.65f) * (b - 2.5f) + 0.10f * gn(V(w.x * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
		const int k = (int)std::floor(u);
		return (q.z - OUT[i] - (LAY[i].soft ? 0.3f : 1.0f) * (0.22f * (rnd1(k, 184 + i * 7) - 0.5f) + 0.22f * (rnd1(k, 185 + i * 7) - 0.5f) * (u - k - 0.5f)) - 0.7f * r - planes(w, near_)) * 0.88f;
	});
}
// ---------------- 柱子：几根并成的，一层石幔套一层，外头的短、里头的长；轴心就在石壁的正面上 ----------------
static const tier T0[] = {{0.360f, -0.80f, 0.30f, 0.10f, 11}, {0.450f, 1.16f, 0.26f, 0.12f, 12}, {0.560f, 3.30f, 0.34f, 0.10f, 14}, {0.700f, 4.42f, 0.30f, 0.06f, 17}};          // 主的那根
static const tier T1[] = {{0.250f, -0.80f, -0.10f, 0.00f, 8}, {0.330f, 1.86f, -0.16f, -0.02f, 9}, {0.440f, 3.92f, -0.20f, 0.00f, 11}};                               // 左边贴着的一根，细
static const tier T2[] = {{0.150f, 1.92f, 0.86f, 0.04f, 6}, {0.235f, 3.62f, 0.82f, 0.02f, 8}};                                                                  // 右边那根没长到地
static const node K0[] = {{0.20f, 0.760f, 0.26f, 0.10f, 1.00f, 0.06f}, {0.46f, 0.600f, 0.30f, 0.10f, 0.98f, 0.14f}, {0.80f, 0.440f, 0.30f, 0.10f, 0.96f, 0.10f}};                    // 脚下水砸出来的墩子
static const mite FOOT_ = {K0, 3, -0.30f, 0.84f, 0.26f, 0.08f, 0.20f, 17, 77, 0.0f};
static float post(v3 q, on_mite* at = nullptr) {
	const float off = std::fmax(std::fabs(q.x - 0.25f) - 1.20f, q.z - 1.15f);                 // 离得远的、埋在石壁深处的不细算
	if (off > 0.25f || q.z < -0.55f) { if (at) *at = {0, 0, 9, 1, 0, 0, 0}; return std::fmax(off, 0.30f); }
	on_mite a{0, 0, 9, 1, 0, 0, 0}, b = a, c = a, e = a;
	const float d0 = tier_d(q, T0, 5.9f, 0.34f, 870, at ? &a : nullptr, 60, 0.8f), d1 = tier_d(q, T1, 5.9f, 0.40f, 880, at ? &b : nullptr, 70, 0.7f), d2 = tier_d(q, T2, 5.9f, 0.50f, 890, at ? &c : nullptr, 80, 0.6f);
	const float d3 = q.y < 1.1f ? mite_d(q, FOOT_, at ? &e : nullptr) : 9.0f;
	if (at) { const float m = std::fmin(std::fmin(d0, d1), std::fmin(d2, d3)); *at = m == d0 ? a : m == d1 ? b : m == d2 ? c : e; }
	return smin(smin(d0, d3, 0.05f), smin(d1, d2, 0.02f), 0.035f);
}
// 底下那截的右肩从断口往下崩掉一片，就是躺在脚前的那块
static float spall(v3 q) { const v3 c = q - V(0.62f, 1.96f, 0.40f); return std::fmax(dot(c, norm(V(-0.70f, -0.52f, -0.50f))) - 0.04f, -(c.y + 0.62f)) + 0.05f * facets(q, 0.26f, 57) + 0.016f * facets(q, 0.09f, 58); }
static float both(v3 q, bool low) {
	float d = rock(q);
	float e = post(q);
	if (low && q.y > 0.9f) e = smax(e, -spall(q), 0.010f);
	return smin(d, e, 0.045f);
}
static float broken(v3 p) {
	const float cl = cut(p), cu = cut(p - SLIP);
	float d = 9.0f;
	if (cl < 0.5f) d = smax(both(p, true), cl * 0.85f, 0.010f);
	if (cu > -0.5f) d = std::fmin(d, smax(both(p - SLIP, false), -cu * 0.85f, 0.010f));
	return d;
}
static const fallen B[] = {
	{{ 0.52f, 0.17f, 1.02f}, {0.36f, 0.145f, 0.20f},  0.34f,  0.16f,  0.10f, 41, 0.016f},          // 柱子上崩下来的那片，竖沟朝上躺着
	{{ 0.02f, 0.09f, 1.18f}, {0.17f, 0.085f, 0.13f}, -0.50f,  0.10f, -0.16f, 42, 0.014f},
	{{ 1.06f, 0.08f, 1.10f}, {0.13f, 0.080f, 0.11f},  0.90f,  0.14f,  0.14f, 43, 0.012f},
	{{-1.54f, 0.15f, 0.56f}, {0.30f, 0.16f, 0.22f},   0.30f, -0.12f, -0.12f, 44, 0.018f},
	{{ 1.96f, 0.11f, 0.52f}, {0.20f, 0.13f, 0.17f},  -0.50f, -0.10f,  0.18f, 45, 0.016f},
};
static float blocks_d(v3 p) { float d = 9.0f; for (const fallen& k : B) d = std::fmin(d, fallen_d(p, k)); return d; }
static inline float heap(float x, float z) { return 0.05f + 0.17f * step01(0.70f, 0.10f, z) * (0.6f + 0.6f * gn(V(x * 0.8f, 0.3f, 0.4f), 62)) - 0.42f * step01(0.95f, 1.40f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)) + 0.04f * gn(V(x * 1.7f, 0.2f, z * 1.7f), 63); }
static float shape(v3 p) {
	const float b = bed(p);
	float d = broken(p);
	const float in = from_side(p, EDGE, b, 0.110f, 61);
	d = trim(d, p, in, 0.62f + 0.4f * bell(p.x - 0.4f, 1.0f), 1.55f);
	d = smax(d, (p.y - top_y(p.x) + 0.14f * facets(p * V(1, 0.4f, 1), 0.7f, 72)) * 0.9f, 0.04f);
	d = std::fmax(d, -1.24f - p.z);
	d = std::fmin(d, blocks_d(p));
	const float ends = std::fmax(-2.40f - p.x, p.x - 2.44f + 0.12f * gn(V(p.z * 2.0f, 0.3f, 0.2f), 66));
	d = smin(d, std::fmax((p.y - heap(p.x, p.z) - 0.02f * gn(p * 5.1f, 64)) * 0.9f, ends), 0.05f);
	if (p.y < 0.6f) d = std::fmin(d, scree(p, 0.070f, 319, [](float x, float z) { return step01(-2.2f, -2.0f, x) * step01(2.4f, 2.1f, x) * step01(1.36f, 1.05f, z) * (0.20f + 0.6f * bell(x - 0.6f, 0.8f)); }, heap));
	if (p.y < 0.5f) d = std::fmin(d, scree(p, 0.034f, 323, [](float x, float z) { return 0.6f * step01(-2.2f, -2.0f, x) * step01(2.4f, 2.1f, x) * (0.30f + 0.70f * bell(x - 0.5f, 1.0f)) * step01(1.42f, 1.1f, z); }, heap));
	return d;
}
static v3 turned(v3 p, v3& n) { if (blocks_d(p) < 0.03f) return follow(B, p, n); return facing(home(p), n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, -5.0f, 8.6f, 2.7f); return c; }          // 跟洞口、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.30f, 1.15f, 6.0f, 3.8f, 1.3f, 1.0f, 0.55f); return c; }
static float grown(v3 p, on_mite* at = nullptr) { const v3 q = home(p); const float d = post(q, at); return p.y < 0.0f ? std::fmax(d, 0.05f) : d; }
static float grit(v3 p) { return mix(0.10f, 1.0f, step01(0.012f, 0.05f, grown(p))); }
extern "C" void prepare() {
	const float c = DRY ? 0.022f : QUICK ? 0.018f : 0.012f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	auto stone = [](v3 p) { return step01(0.03f, 0.08f, grown(p)) * step01(0.05f, 0.25f, p.y); };
	knock(G, QUICK ? 300 : 500, 0.026f, 0.12f, 5, [&](v3 p, v3 n) { return stone(p); });
	knock(G, QUICK ? 300 : 500, 0.016f, 0.075f, 7, [&](v3 p, v3 n) { return stone(p) * 0.6f; }, true);
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.0135f : 0.0085f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G, 0.002f, 1500);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float snapped(v3 p) { const v3 q = home(p); const float s = step01(0.030f, 0.010f, std::fabs(cut(q))), k = !upper(p) && q.y > 0.9f && q.y < 2.7f ? step01(0.022f, 0.006f, std::fabs(spall(q))) : 0.0f; return std::fmax(s, k); }
#define SNAPPED
static float fresh(v3 p) { return 0.5f * step01(0.030f, 0.010f, std::fabs(cut(home(p)))); }
static const crack CRACK[] = {{norm(V(0.90f, 0.20f, 0.3f)), -1.20f, 0.05f, 0.9f, 141}, {norm(V(0.60f, 0.76f, 0.24f)), 3.10f, 0.05f, 0.7f, 145}};
static const seam SEAM[] = {{0.70f, 0.022f, 0.020f, 171}, {1.97f, 0.020f, 0.018f, 173}};
static const float LOW = 0.20f;
static const inkline INK[] = {{1, -1.50f, 0.07f, 3.60f, 1.6f, 1}, {1, 1.50f, 0.06f, 4.05f, 2.2f, 2}, {1, 1.74f, 0.03f, 4.00f, 2.6f, 3}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) {
	const float hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(p.x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227), f = step01(0.05f, 0.01f, grown(p));
	return sat(mix(0.25f, 0.50f, f) + 0.45f * hang + 0.35f * sat(flow - 0.4f));
}
static float polish(v3 p) { return 0.45f * step01(0.05f, 0.01f, grown(p)); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.8f;
static const float PITS = 0.2f;
#define FOOT(p) std::fmax(p.y - 0.05f, 0.0f)
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#include "cave_grown.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
