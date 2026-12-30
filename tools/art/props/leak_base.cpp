// 接漏的缸底：一只缸碎得只剩脚跟，断口高高低低。
#include "core.hpp"
static const box BOX{V(-0.26f, -0.05f, -0.26f), V(0.27f, 0.34f, 0.27f)};
static const float CELL = 0.0040f, LOW = 0.045f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const turned FOOT = spin({V(0.0f, 0.020f, 0), V(0.090f, 0.018f, 0), V(0.128f, 0.030f, 0), V(0.156f, 0.090f, 0), V(0.186f, 0.170f, 0), V(0.204f, 0.250f, 0), V(0.212f, 0.320f, 0)}, 0.0105f); static const float LEVEL = 0.112f;
static float rim(float th) { return 0.180f + 0.075f * bell(wrapped(th - 2.75f), 0.42f) + 0.040f * bell(wrapped(th - 0.35f), 0.30f) - 0.055f * bell(wrapped(th - 1.45f), 0.40f) + 0.022f * gn(V(std::cos(th) * 3.0f, 0.5f, std::sin(th) * 3.0f), 811) + 0.012f * gn(V(std::cos(th) * 9.0f, 1.5f, std::sin(th) * 9.0f), 812); }
static void build(v3 p, hit& h) {
	v3 q = into(p, 0.0f, 0.02f, 0.03f); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x); hit k; k.mat = CLAY; k.id = 1; k.t = th * 0.18f; k.a = q.y; k.b = rho - 0.18f; k.L = 0.3f; k.d = smax(turned_at(FOOT, rho, q.y), q.y - rim(th), 0.0030f) * 0.85f; put(h, k);
	put(h, water(p, std::fmax(rho - turned_r(FOOT, q.y) + 0.004f, q.y - rim(th)), LEVEL));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static v3 seat_(v3 p) { return into(p, 0.0f, 0.02f, 0.03f); }
static float in_foot(v3 q) { return step01(0.001f, -0.005f, std::sqrt(q.x * q.x + q.z * q.z) - turned_r(FOOT, q.y)); }
static float soak(v3 p) { v3 q = seat_(p); return in_foot(q) * step01(LEVEL + 0.020f, LEVEL + 0.002f, p.y + 0.010f * gn(p * 30.0f, 871)); }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n; if (q.mat != CLAY) return; v3 l = seat_(p); float rho = std::fmax(std::sqrt(l.x * l.x + l.z * l.z), 1e-4f), th = std::atan2(l.z, l.x), co = l.x / rho, si = l.z / rho, in = in_foot(l), torn = step01(0.0075f, 0.0025f, rim(th) - l.y);
	// 外头挂的厚釉，往下流，流到半道凝住了，一滴一滴鼓着
	float down = std::pow(std::fmax(gn(V(co * 6.5f, 0.5f, si * 6.5f), 872), 0.0f), 0.7f), line = 0.074f - 0.050f * down + 0.004f * gn(V(co * 20.0f, 1.5f, si * 20.0f), 873), g = step01(line - 0.0025f, line + 0.0015f, l.y) * (1.0f - in) * (1.0f - torn);
	c.alb = mix(c.alb, V(0.078f, 0.072f, 0.062f) * (1.0f + 0.35f * gn(V(co * 9.0f, l.y * 8.0f, si * 9.0f), 874)), 0.92f * g); c.alb = mix(c.alb, V(0.030f, 0.028f, 0.025f), 0.8f * g * bell(l.y - line - 0.004f, 0.005f)); c.rough = mix(c.rough, 0.20f + 0.10f * step01(0.0f, 0.4f, gn(l * 34.0f, 875)), g); c.damp = mix(c.damp, 0.35f, g);
	// 里头：一圈圈水碱
	c.alb = c.alb * mix(1.0f, 0.82f, in * (1.0f - torn)); c.alb = mix(c.alb, V(0.45f, 0.435f, 0.40f), 0.55f * in * (1.0f - torn) * scale_(p.y, LEVEL, co, si, 23, 0.016f, 4));
	// 断口：生的陶胎，夹着砂，当中一线没烧透，发黑
	v3 raw = V(0.250f, 0.228f, 0.196f) * (1.0f + 0.35f * gn(l * 150.0f, 876) + 0.25f * gn(l * 42.0f, 877)); raw = raw * mix(1.0f, 0.42f, bell(rho - turned_r(FOOT, l.y), 0.0042f)); c.alb = mix(c.alb, raw, 0.88f * torn); c.rough = mix(c.rough, 0.93f, torn);
}
#include "goods_end.hpp"
