// 接漏的缸底：一只缸碎得只剩脚跟，断口高高低低。
#include "core.hpp"
static const box BOX{V(-0.26f, -0.05f, -0.26f), V(0.27f, 0.34f, 0.27f)};
static const float CELL = 0.0040f, LOW = 0.10f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const turned FOOT = spin({V(0.0f, 0.020f, 0), V(0.090f, 0.018f, 0), V(0.128f, 0.030f, 0), V(0.156f, 0.090f, 0), V(0.186f, 0.170f, 0), V(0.204f, 0.250f, 0), V(0.212f, 0.320f, 0)}, 0.0105f); static const float LEVEL = 0.112f;
static float rim(float th) { return 0.180f + 0.075f * bell(wrapped(th - 2.75f), 0.42f) + 0.040f * bell(wrapped(th - 0.35f), 0.30f) - 0.055f * bell(wrapped(th - 1.45f), 0.40f) + 0.022f * gn(V(std::cos(th) * 3.0f, 0.5f, std::sin(th) * 3.0f), 811) + 0.012f * gn(V(std::cos(th) * 9.0f, 1.5f, std::sin(th) * 9.0f), 812); }
static void build(v3 p, hit& h) {
	v3 q = into(p, 0.0f, 0.02f, 0.03f); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x); hit k; k.mat = CLAY; k.id = 1; k.t = th * 0.18f; k.a = q.y; k.b = rho - 0.18f; k.L = 0.3f; k.d = smax(turned_at(FOOT, rho, q.y), q.y - rim(th), 0.0030f) * 0.85f; put(h, k);
	put(h, water(p, std::fmax(rho - turned_r(FOOT, q.y) + 0.004f, q.y - rim(th)), LEVEL)); if (p.y < 0.10f) put(h, silt(p, rho - 0.135f, 0.022f, 0.09f, 91));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
