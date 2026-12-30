// 接漏的石臼：舂东西舂了几十年，窝子深得快透底了。磕掉一个角。
#include "core.hpp"
static const box BOX{V(-0.24f, -0.05f, -0.24f), V(0.24f, 0.32f, 0.24f)};
static const float CELL = 0.0038f, LOW = 0.10f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const float LEVEL = 0.202f;
static float cup(v3 q) { return len(V(q.x - 0.004f, std::fmin(q.y - 0.215f, 0.0f) * 0.80f, q.z)) - 0.108f - 0.030f * step01(0.17f, 0.25f, q.y); }
static void build(v3 p, hit& h) {
	v3 q = into(p, 0.5f, 0.03f, -0.05f); float t = sat(q.y / 0.245f), w = mix(0.118f, 0.152f, std::pow(t, 0.7f)) - 0.012f * bell(t - 0.34f, 0.16f), sq = std::pow(std::pow(std::fabs(q.x), 3.4f) + std::pow(std::fabs(q.z), 3.4f), 1.0f / 3.4f); hit k; k.mat = STONE; k.id = 1; k.t = q.x; k.a = q.y; k.b = q.z; k.tone = 0.95f;
	k.d = smax(smax(sq - w, q.y - 0.245f - 0.004f * gn(V(q.x * 12.0f, 0.5f, q.z * 12.0f), 821), 0.012f), -cup(q), 0.008f); v3 e = q - V(0.150f, 0.262f, 0.110f); k.d = smax(k.d, -(len(e) - 0.088f * (1.0f + 0.4f * gn(q * 20.0f, 822))), 0.006f); k.d = (k.d + 0.0035f * gn(q * 16.0f, 823)) * 0.85f; put(h, k);
	put(h, water(p, cup(q) + 0.002f, LEVEL)); if (p.y < 0.10f) put(h, silt(p, sq - 0.122f, 0.024f, 0.08f, 91));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
