// 接漏的木盆：木板箍的，一片高出来当把手；另一片断了，歪着放才不漏。
#include "core.hpp"
static const box BOX{V(-0.32f, -0.05f, -0.30f), V(0.32f, 0.42f, 0.32f)};
static const float CELL = 0.0040f, LOW = 0.05f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const cask TUB = {{V(0.0f, 0.012f, 0.0f), 0.55f, 0.045f, 0.070f}, 0.196f, 0.240f, 0.004f, 0.178f, 0.0085f, 17, 10, true, {0.034f, 0.128f}, {{8, 0.135f}, {14, -0.062f}}}; static const float LEVEL = 0.118f;
static void build(v3 p, hit& h) {
	casked(p, h, TUB); v3 q = in_(p, TUB.at); float rho = std::sqrt(q.x * q.x + q.z * q.z); put(h, water(p, std::fmax(rho - cask_r(TUB, q.y) + 0.004f, 0.03f - q.y), LEVEL));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float in_tub(v3 l) { return step01(0.001f, -0.005f, std::sqrt(l.x * l.x + l.z * l.z) - cask_r(TUB, l.y)) * step01(0.0f, 0.03f, l.y); }
static float soak(v3 p) { v3 l = in_(p, TUB.at); float in = in_tub(l); return std::fmax(in * step01(LEVEL + 0.034f, LEVEL + 0.004f, p.y + 0.012f * gn(V(p.x * 30.0f, p.y * 4.0f, p.z * 30.0f), 861)), (1.0f - in) * 0.62f * step01(LEVEL + 0.02f, LEVEL - 0.05f, p.y + 0.030f * gn(V(p.x * 34.0f, p.y * 3.0f, p.z * 34.0f), 862))); }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n; if (q.mat != WOOD) return; v3 l = in_(p, TUB.at); float in = in_tub(l), rho = std::fmax(std::sqrt(l.x * l.x + l.z * l.z), 1e-4f), th = std::atan2(l.z, l.x);
	for (float y : TUB.hoop) { float dy = y - 0.010f - l.y; if (dy < 0 || dy > 0.075f) continue; float s = step01(0.075f, 0.0f, dy) * step01(0.02f, 0.45f, gn(V(std::cos(th) * 13.0f, dy * 5.0f + y * 40.0f, std::sin(th) * 13.0f), 863) + 0.35f * step01(0.014f, 0.0f, dy)) * (1.0f - in); c.alb = mix(c.alb, V(0.115f, 0.066f, 0.040f), 0.62f * s); }      // 铁箍底下淌的锈水
	c.alb = mix(c.alb, V(0.052f, 0.056f, 0.044f), 0.60f * in * bell(p.y - LEVEL - 0.002f, 0.007f)); c.alb = mix(c.alb, V(0.40f, 0.39f, 0.35f), 0.30f * in * scale_(p.y, LEVEL + 0.010f, l.x / rho, l.z / rho, 17, 0.018f, 3));       // 水边上一圈滑腻的
	if (q.id == 18) { float held = step01(0.19f, 0.25f, l.y); c.alb = c.alb * mix(1.0f, 0.82f, held); c.rough = mix(c.rough, 0.42f, 0.8f * held); }                          // 高出来的那片是把手，抓滑了
	if (q.id == 24) { float raw = step01(0.098f, 0.112f, l.y + 0.006f * gn(l * 60.0f, 864)); c.alb = mix(c.alb, V(0.40f, 0.335f, 0.245f) * (1.0f + 0.35f * gn(V(l.x * 160.0f, l.y * 14.0f, l.z * 160.0f), 865)), 0.45f * raw); }       // 断了的那片，茬口还是新木头的颜色
}
#include "goods_end.hpp"
