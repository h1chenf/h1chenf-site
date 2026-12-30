// 接漏的碗：离他最近的那只，磕了两个口子，底下垫着一片瓦。
#include "core.hpp"
static const box BOX{V(-0.17f, -0.04f, -0.15f), V(0.17f, 0.16f, 0.16f)};
static const float CELL = 0.0026f, LOW = 0.03f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const turned BOWL = spin({V(0.0f, 0.040f, 0), V(0.034f, 0.041f, 0), V(0.062f, 0.055f, 0), V(0.084f, 0.084f, 0), V(0.095f, 0.116f, 0)}, 0.0036f); static const float LEVEL = 0.0960f;
static void build(v3 p, hit& h) {
	v3 q = into(p, 0.0f, 0.03f, -0.05f); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x); hit k; k.mat = CLAY; k.id = 1; k.t = th * 0.08f; k.a = q.y; k.b = rho; k.L = 0.1f; float r = 0.116f - 0.020f * bell(wrapped(th - 0.7f), 0.20f) - 0.013f * bell(wrapped(th - 2.6f), 0.14f) + 0.003f * gn(V(std::cos(th) * 6.0f, 0.5f, std::sin(th) * 6.0f), 831);
	k.d = smax(turned_at(BOWL, rho, q.y), q.y - r, 0.0016f) * 0.9f; put(h, k); k.d = smax(std::fabs(rho - 0.045f) - 0.0040f, std::fabs(q.y - 0.034f) - 0.012f, 0.002f); put(h, k); put(h, water(p, std::fmax(rho - turned_r(BOWL, q.y) + 0.0015f, q.y - r), LEVEL));
	{ v3 l = into(p - V(0.006f, 0.0f, 0.0f), 0.35f, 0.0f, 0.03f); float R = 0.118f, rr = std::sqrt(sqr(l.y + R - 0.024f) + sqr(l.z)); hit s; s.mat = CLAY; s.id = 5; s.tone = 0.8f; s.t = l.x; s.a = l.z; s.b = rr; s.L = 0.2f; s.d = smax(std::fabs(rr - R) - 0.0058f, std::fmax(std::fabs(l.x) - 0.128f - 0.010f * gn(V(l.z * 30.0f, 0.5f, l.x > 0), 832), std::fabs(l.z) - 0.078f), 0.003f) * 0.9f; put(h, s); }
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n; if (q.mat != CLAY) return;
	if (q.id == 5) { c.alb = c.alb * 0.52f; c.rough = mix(c.rough, 0.80f, 0.5f); return; }                          // 垫着的那片瓦：青灰
	v3 l = into(p, 0.0f, 0.03f, -0.05f); float rho = std::fmax(std::sqrt(l.x * l.x + l.z * l.z), 1e-4f), th = std::atan2(l.z, l.x), in = step01(0.0005f, -0.0020f, rho - turned_r(BOWL, l.y));
	float g = step01(0.0445f, 0.0475f, l.y + 0.0022f * gn(V(std::cos(th) * 5.0f, 0.5f, std::sin(th) * 5.0f), 833)); cell w = worley(l * V(1.0f, 1.3f, 1.0f) * 120.0f, 834), big = worley(l * 46.0f, 835);               // 釉只到圈足上头；开了片，粗的细的两重
	v3 gl = V(0.385f, 0.380f, 0.350f) * (1.0f + 0.10f * gn(l * 24.0f, 836)) * mix(1.0f, 1.10f, in); gl = gl * (1.0f - 0.30f * step01(0.055f, 0.015f, w.f2 - w.f1) - 0.38f * step01(0.040f, 0.012f, big.f2 - big.f1)); c.alb = mix(c.alb, gl, 0.92f * g); c.rough = mix(c.rough, 0.24f, g); c.damp = mix(c.damp, 0.20f, g);
	for (float at : {0.70f, 2.60f}) { float chip = step01(0.24f, 0.17f, std::fabs(wrapped(th - at))) * step01(0.0085f, 0.0035f, 0.116f - 0.020f * bell(wrapped(th - 0.70f), 0.20f) - 0.013f * bell(wrapped(th - 2.6f), 0.14f) - l.y); c.alb = mix(c.alb, V(0.185f, 0.158f, 0.128f) * (1.0f + 0.3f * gn(l * 200.0f, 837)), 0.9f * chip); c.rough = mix(c.rough, 0.92f, chip); }      // 磕掉的两处露着胎
	float crack = std::fabs(wrapped(th - 0.74f - 0.10f * gn(V(l.y * 45.0f, 0.5f, 0), 838) - 0.6f * (0.096f - l.y))) * rho; c.alb = c.alb * mix(1.0f, 0.18f, step01(0.0011f, 0.0003f, crack) * step01(0.050f, 0.058f, l.y));                                       // 从大的那口往下裂了一道，还没透
}
#include "goods_end.hpp"
