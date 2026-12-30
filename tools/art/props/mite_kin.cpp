// 石笋·斜石头上的两根：一块洞顶上掉下来的岩石斜躺在地上，左头翘着右头埋进去；后来滴水又在它背上结了一层薄壳，长出两根石笋，一根过膝，一根才起头。
// 石头是歪的，石笋是笔直的：看得出是先塌、后长。壳子顺着斜面往右流，从前沿挂下来几兜。原点在石头底下正中。
#include "core.hpp"
static const box BOX = {{-0.98f, -0.24f, -0.60f}, {0.98f, 1.16f, 0.64f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_mite.hpp"
#define OWN_TURN
#include "cave_scan.hpp"

// 掉下来的那块：岩层跟着它一起歪
static const v3 AT = V(0.0f, 0.16f, 0.0f);
static const float YAW = -0.16f, PITCH = 0.10f, ROLL = -0.30f;
static inline v3 lie(v3 p) { return into(p - AT, YAW, PITCH, ROLL); }
static float bed(v3 p) { return lie(p).y + 0.02f * gn(p * 1.4f, 71); }
static float block(v3 p, float* rim = nullptr) {
	const v3 q = lie(p) + V(gn(p * 2.0f, 1), 0.4f * gn(p * 2.0f, 2), gn(p * 2.0f, 3)) * 0.020f;
	static const plane P[] = {side(0, 1, 0, 0.170f), side(0, -1, 0, 0.20f), side(-0.96f, 0.10f, 0.26f, 0.67f), side(0.90f, -0.08f, 0.42f, 0.66f), side(0.12f, 0.06f, 1.0f, 0.36f), side(-0.62f, 0.05f, 0.78f, 0.58f), side(0.05f, 0, -1, 0.38f), side(-0.5f, 0.80f, -0.1f, 0.47f), side(0.55f, 0.55f, 0.62f, 0.60f)};
	float push[9] = {}, e;
	const float lay = strata(q.y, q, 0.105f, 21, 0.45f);                       // 断面上一层一层
	for (int i = 2; i < 7; i++) push[i] = 0.034f * lay + 0.030f * facets(q + V(i * 1.3f, 0, 0), 0.24f, 22);
	push[0] = 0.020f * facets(q * V(1, 0.3f, 1), 0.33f, 23) + 0.016f * gn(q * V(3, 1, 3), 24);
	return hewn(q, P, push, 0.012f, rim ? rim : &e);
}
static inline float top_y(float x, float z) {                                    // 石头背上多高（沿 y 走下去碰到的）
	float y = 0.75f; for (int i = 0; i < 24; i++) { float d = block(V(x, y, z)); if (d < 0.0015f) break; y -= d * 0.95f; } return y;
}
static const node K[] = {                                                          // 高的一根：脚粗头尖，一节一节往左错
	{0.500f, 0.180f, -0.250f, 0.00f, 1.04f, 0.10f},
	{0.560f, 0.150f, -0.262f, 0.01f, 0.98f, 0.36f},
	{0.770f, 0.098f, -0.290f, 0.00f, 1.22f, 0.26f},
	{0.815f, 0.086f, -0.312f, 0.01f, 0.98f, 0.46f},
	{1.055f, 0.020f, -0.335f, 0.00f, 2.70f, 0.00f},
};
static const node B[] = {                                                          // 贴着它长的一根，矮一截，也尖
	{0.460f, 0.115f, -0.060f, 0.05f, 1.06f, 0.16f},
	{0.620f, 0.070f, -0.045f, 0.05f, 1.28f, 0.34f},
	{0.750f, 0.022f, -0.038f, 0.05f, 2.30f, 0.00f},
};
static const node C[] = {{0.225f, 0.090f, 0.300f, 0.04f, 1.08f, 0.24f}, {0.310f, 0.040f, 0.312f, 0.04f, 1.55f, 0.00f}};      // 才起头的
static const mite M[] = {{K, 5, 0.26f, 0.20f, -0.245f, 0.00f, 0.09f, 10, 31, 0.0f}, {B, 3, 0.24f, 0.125f, -0.065f, 0.05f, 0.05f, 8, 33, 0.0f}, {C, 2, 0.13f, 0.10f, 0.300f, 0.04f, 0.05f, 7, 37, 0.0f}};
static float shell_(v3 p) {                                                      // 结在石头背上的薄壳：围着石笋脚，顺坡往右淌，沿儿一兜一兜的，走到前沿往下挂
	float b = block(p);
	if (b > 0.09f || b < -0.05f) return 9.0f;
	const float a1 = std::atan2(p.z - 0.03f, p.x + 0.235f), r1 = std::hypot((p.x + 0.235f) * (p.x > -0.235f ? 0.62f : 1.25f), (p.z - 0.03f)), a2 = std::atan2(p.z - 0.04f, p.x - 0.30f), r2 = std::hypot((p.x - 0.30f) * (p.x > 0.30f ? 0.70f : 1.1f), p.z - 0.04f);
	auto lobes = [](float a, float s) { return 0.050f * gn(V(std::cos(a) * 1.9f, s, std::sin(a) * 1.9f), 41) + 0.030f * std::fabs(gn(V(std::cos(a) * 5.0f, s, std::sin(a) * 5.0f), 42)); };
	const float in = std::fmin(r1 - 0.26f - lobes(a1, 0.3f), r2 - 0.19f - lobes(a2, 4.3f)), thick = 0.020f + 0.012f * gn(p * 5.0f, 43);
	return smax(b - thick, in * 0.8f, 0.012f);
}
static float grown(v3 p, on_mite* at = nullptr) {
	float d = 9.0f;
	for (const mite& m : M) { on_mite o{0, 0, 9, 1, 0, 0, 0}; const float e = mite_d(p, m, at ? &o : nullptr); if (at && e < d && o.i) { *at = o; at->i += m.seed * 20; } d = smin(d, e, 0.020f); }
	return d;
}
static const fallen F[] = {{{0.70f, 0.030f, 0.30f}, {0.090f, 0.055f, 0.070f}, 0.6f, 0.15f, 0.22f, 4, 0.008f}, {{-0.62f, 0.035f, 0.24f}, {0.085f, 0.060f, 0.065f}, -0.4f, 0.10f, -0.20f, 7, 0.007f}, {{-0.48f, 0.02f, 0.37f}, {0.050f, 0.035f, 0.045f}, 1.1f, 0.1f, 0.3f, 9, 0.006f}};
static float rubble(v3 p) {
	if (p.y > 0.22f) return p.y - 0.12f;
	float d = 9.0f;
	for (const fallen& k : F) d = std::fmin(d, fallen_d(p, k));
	return std::fmin(d, scree(p, 0.028f, 47, [](float x, float z) { return 0.6f * step01(0.36f, 0.42f, z) * step01(0.56f, 0.46f, z) * step01(0.85f, 0.6f, std::fabs(x)); }, [](float x, float z) { return 0.0f; }));
}
static float shape(v3 p) { return smin(smin(block(p), shell_(p), 0.006f), grown(p), 0.024f); }
static v3 turned(v3 p, v3& n) {
	if (rubble(p) < 0.01f) return follow(F, p, n);
	if (block(p) < 0.012f) { n = into(n, YAW, PITCH, ROLL); return lie(p); }
	return p;
}
static const coat& MAIN() { static const coat c("rock_2", 0.40f, 1.05f, 0.0f, 0.5f, 0.6f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.12f, 0.60f, 0.0f, 0.2f, 0.8f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return mix(0.40f, 1.0f, step01(0.012f, 0.03f, std::fmin(grown(p), shell_(p)))); }
extern "C" void prepare() {
	const float c = QUICK ? 0.0075f : 0.0050f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.4f);
	redistance(G, 4);
	if (!DRY) knock(G, 70, 0.012f, 0.045f, 5, [](v3 p, v3 n) { return step01(0.02f, 0.05f, std::fmin(grown(p), shell_(p))); });
	keep_big(G, 0.02f, 300);
	field whole = G;
	fill(G, BOX.lo, BOX.hi, c, [&](v3 p) { return std::fmin(whole.at(p), rubble(p)); }, 1.8f);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.40f, 0.3f)), 0.33f, 0.04f, 0.8f, 141}};
static const seam SEAM[] = {{0.04f, 0.020f, 0.022f, 171}};
static const float LOW = 0.05f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.30f + 0.5f * step01(0.04f, 0.01f, std::fmin(grown(p), shell_(p))) + 0.4f * gn(p * V(4.0f, 0.9f, 4.0f), 222)); }
static float polish(v3 p) { return 0.40f * step01(0.03f, 0.01f, std::fmin(grown(p), shell_(p))); }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.6f;
static const float PITS = 0.1f;
#define FOOT(p) std::fmax(p.y - 0.01f, 0.0f)
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
#include "cave_grown.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
