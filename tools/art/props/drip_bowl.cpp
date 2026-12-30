// 接漏的碗：离他最近的那只，磕了两个口子，底下垫着一片瓦。
#include "core.hpp"
static const box BOX{V(-0.17f, -0.04f, -0.15f), V(0.17f, 0.16f, 0.16f)};
static const float CELL = 0.0026f, LOW = 0.06f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const turned BOWL = spin({V(0.0f, 0.040f, 0), V(0.034f, 0.041f, 0), V(0.062f, 0.055f, 0), V(0.084f, 0.084f, 0), V(0.095f, 0.116f, 0)}, 0.0036f); static const float LEVEL = 0.0960f;
static void build(v3 p, hit& h) {
	v3 q = into(p, 0.0f, 0.03f, -0.05f); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x); hit k; k.mat = CLAY; k.id = 1; k.t = th * 0.08f; k.a = q.y; k.b = rho; k.L = 0.1f; float r = 0.116f - 0.020f * bell(wrapped(th - 0.7f), 0.20f) - 0.013f * bell(wrapped(th - 2.6f), 0.14f) + 0.003f * gn(V(std::cos(th) * 6.0f, 0.5f, std::sin(th) * 6.0f), 831);
	k.d = smax(turned_at(BOWL, rho, q.y), q.y - r, 0.0016f) * 0.9f; put(h, k); k.d = smax(std::fabs(rho - 0.045f) - 0.0040f, std::fabs(q.y - 0.034f) - 0.012f, 0.002f); put(h, k); put(h, water(p, std::fmax(rho - turned_r(BOWL, q.y) + 0.0015f, q.y - r), LEVEL));
	{ v3 l = into(p - V(0.006f, 0.0f, 0.0f), 0.35f, 0.0f, 0.03f); float R = 0.118f, rr = std::sqrt(sqr(l.y + R - 0.024f) + sqr(l.z)); hit s; s.mat = CLAY; s.id = 5; s.tone = 0.8f; s.t = l.x; s.a = l.z; s.b = rr; s.L = 0.2f; s.d = smax(std::fabs(rr - R) - 0.0058f, std::fmax(std::fabs(l.x) - 0.128f - 0.010f * gn(V(l.z * 30.0f, 0.5f, l.x > 0), 832), std::fabs(l.z) - 0.078f), 0.003f) * 0.9f; put(h, s); }
	if (p.y < 0.06f) put(h, silt(p, std::fmax(std::fabs(p.x) - 0.12f, std::fabs(p.z) - 0.075f), 0.012f, 0.05f, 91));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
