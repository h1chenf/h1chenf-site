// 接漏的木盆：木板箍的，一片高出来当把手；另一片断了，歪着放才不漏。
#include "core.hpp"
static const box BOX{V(-0.32f, -0.05f, -0.30f), V(0.32f, 0.42f, 0.32f)};
static const float CELL = 0.0040f, LOW = 0.10f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const cask TUB = {{V(0.0f, 0.012f, 0.0f), 0.55f, 0.045f, 0.070f}, 0.196f, 0.240f, 0.004f, 0.178f, 0.0085f, 17, 10, true, {0.034f, 0.128f}, {{8, 0.135f}, {14, -0.062f}}}; static const float LEVEL = 0.118f;
static void build(v3 p, hit& h) {
	casked(p, h, TUB); v3 q = in_(p, TUB.at); float rho = std::sqrt(q.x * q.x + q.z * q.z); put(h, water(p, std::fmax(rho - cask_r(TUB, q.y) + 0.004f, 0.03f - q.y), LEVEL)); if (p.y < 0.10f) put(h, silt(p, rho - 0.200f, 0.020f, 0.08f, 91));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
