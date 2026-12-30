// 滴水的小罐：短、胖，罐口歪着接雨；底上锥了眼，塞一绺麻，一滴一滴落在石轮上。一根绳短了接过一截，罐子就歪了。吊在 wheel_frame.cpp 那根树杈上，风里轻轻晃，单出一件。
#include "core.hpp"
static const box BOX{V(-0.24f, 1.262f, -0.19f), V(0.10f, 1.72f, 0.10f)};
static const float CELL = 0.0026f, LOW = 0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
#include "wheel_grind.hpp"
static const turned POT = spin({V(0.0f, 0.004f, 0), V(0.040f, 0.004f, 0), V(0.056f, 0.012f, 0), V(0.083f, 0.040f, 0), V(0.093f, 0.072f, 0), V(0.082f, 0.106f, 0), V(0.056f, 0.130f, 0), V(0.050f, 0.148f, 0), V(0.053f, 0.170f, 0), V(0.064f, 0.184f, 0)}, 0.0050f);
static const seat AT = {V(-0.040f, 1.342f, -0.040f), 0.0f, 0.14f, 0.36f};                      // 罐底正中在哪儿、怎么歪
static const float NECKY = 0.146f; static const v3 CHIP = V(0.010f, 0.184f, 0.064f);
static v3 ring(float a, float y = NECKY, float r = 0.0615f) { return out_(V(r * std::cos(a), y, r * std::sin(a)), AT); }
static std::vector<strand> cords() {
	std::vector<strand> k; std::vector<v3> q; for (int i = 0; i <= 28; i++) q.push_back(ring(i * 0.5236f + 0.5f, NECKY - 0.004f + 0.0085f * (i / 12.0f) - 0.004f, 0.0608f + 0.0010f * std::sin(i * 1.7f))); q.push_back(ring(2.2f, 0.132f, 0.070f)); q.push_back(ring(2.1f, 0.104f, 0.0935f)); q.push_back(ring(2.05f, 0.062f, 0.1030f)); k.push_back(lay(q, 0.0056f, 31, 1.10f, 0.8f, false, 4));      // 脖子上两圈，绳头耷拉在肚子上
	v3 a = ring(-0.35f), b = ring(2.75f), top = HANG; k.push_back(lay({a + V(-0.004f, -0.010f, 0.010f), a + V(0.006f, 0.004f, 0.004f), mix(a, top, 0.55f) + V(0.006f, 0, 0.004f), top + V(0.010f, -0.022f, 0.004f), top + V(0.004f, 0.004f, 0.004f)}, 0.0056f, 32, 1.12f)); k.push_back(lay({b + V(0.006f, -0.010f, 0.010f), b + V(-0.004f, 0.006f, 0.004f), mix(b, top, 0.50f) + V(-0.004f, 0, 0.006f), top + V(-0.012f, -0.022f, 0.004f), top + V(-0.004f, 0.004f, 0.004f)}, 0.0056f, 33, 1.12f));
	k.push_back(trefoil(mix(b, top, 0.46f) + V(-0.004f, 0, 0.007f), V(0, 0.1f, 1), norm(top - b), 0.0125f, 0.0052f, 34, 1.12f, 0.6f, 0.5f)); v3 n = mix(b, top, 0.46f) + V(-0.004f, 0, 0.010f); k.push_back(lay({n, n + V(-0.014f, -0.006f, 0.008f), n + V(-0.022f, -0.030f, 0.012f), n + V(-0.021f, -0.052f, 0.012f)}, 0.0050f, 35, 1.12f, 1.0f));      // 短的那根断过，接了一截
	v3 c = V(-0.066f, 1.652f, -0.063f), u = norm(V(-0.082f, 0.090f, 0.036f)), x = norm(cross(u, V(0, 0, 1))), z = cross(x, u); if (z.z < 0) z = -z; std::vector<v3> w; for (int i = 0; i <= 30; i++) { float t = i * 0.5236f + 1.2f; w.push_back(c + x * (0.0222f * std::cos(t)) + z * (0.0222f * std::sin(t)) + u * (0.0098f * (i / 12.0f) - 0.010f)); } k.push_back(lay(w, 0.0056f, 36, 1.12f, 0.6f, false, 4));      // 套在树杈上的两圈半
	return k;
}
static const std::vector<strand> CORD = cords();
static const strand TUFT[] = {lay({out_(V(-0.014f, 0.012f, 0.004f), AT), SPOUT + V(0.004f, 0.026f, 0.000f), SPOUT + V(0.001f, 0.012f, 0.001f), SPOUT}, 0.0050f, 41, 0.9f, 0.5f), lay({out_(V(-0.018f, 0.012f, -0.003f), AT), SPOUT + V(-0.002f, 0.028f, -0.004f), SPOUT + V(-0.006f, 0.014f, -0.002f)}, 0.0042f, 42, 0.9f, 0.9f)};
static void build(v3 p, hit& h) {
	v3 q = in_(p, AT); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x), far = std::fmax(rho - 0.11f, std::fmax(-0.01f - q.y, q.y - 0.19f));
	if (far > 0.05f) h.d = std::fmin(h.d, far); else {
		float d = turned_at(POT, rho + 0.0022f * gn(V(std::cos(th) * 2.2f, q.y * 9.0f, std::sin(th) * 2.2f), 801), q.y); v3 e = q - CHIP; d = smax(d, -(len(V(e.x, e.y * 0.9f, e.z)) - 0.017f * (1.0f + 0.6f * gn(q * 60.0f, 802))), 0.0010f);
		hit k; k.mat = CLAY; k.id = 1; k.d = d; k.t = th * 0.08f; k.a = q.y; k.b = rho; put(h, k); float in = rho - turned_r(POT, q.y) + 0.002f; hit w; w.mat = WATER; w.id = 9; w.t = p.x; w.a = p.y; w.b = p.z; w.d = std::fmax(p.y - out_(V(-0.056f, 0.178f, 0), AT).y - 0.004f, std::fmax(in, q.y - 0.176f)); put(h, w);
	}
	for (const strand& k : CORD) put(h, rope(p, k));
	for (const strand& k : TUFT) put(h, rope(p, k));
}
extern "C" void prepare() { WHOLE = false; fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 1.6f); keep_big(G, 0.002f, 200); }
// ==== 往下只管细处和颜色 ====
static float outside_(v3 p) { v3 q = in_(p, AT); return step01(-0.004f, 0.002f, std::sqrt(q.x * q.x + q.z * q.z) - turned_r(POT, q.y)); }
static float soak(v3 p) { v3 q = in_(p, AT); float low = step01(1.440f, 1.360f, p.y + 0.030f * gn(q * V(26, 8, 26), 811)); return outside_(p) * (0.30f + 0.70f * low); }                      // 天天雨里，水从底上渗出来，下半截一直是黑的
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n; if (q.mat != CLAY) { if (q.mat == ROPE) c.damp *= 0.6f; return; }
	v3 l = in_(p, AT); float th = std::atan2(l.z, l.x), run = gn(V(std::cos(th) * 7.0f, l.y * 5.0f, std::sin(th) * 7.0f), 812) + 0.5f * gn(V(std::cos(th) * 19.0f, l.y * 9.0f, std::sin(th) * 19.0f), 813);
	float glaze = step01(0.062f, 0.071f, l.y + 0.010f * run) * outside_(p); c.alb = mix(c.alb * 0.75f, V(0.060f, 0.056f, 0.050f) * (1.0f + 0.35f * gn(l * 60.0f, 814)), 0.75f * glaze); c.rough = mix(c.rough, 0.42f, 0.7f * glaze);                       // 上半截挂过一层黑釉，流到肚子上就停了，淌成一道道
	float lip = bell(l.y - 0.186f, 0.006f); c.alb = mix(c.alb, V(0.20f, 0.18f, 0.15f), 0.55f * lip * step01(-0.2f, 0.3f, gn(l * 40.0f, 815)));                                                                         // 口沿磕秃了
	float lime = step01(0.030f, 0.006f, l.y + 0.010f * run) * 0.45f; c.alb = mix(c.alb, V(0.30f, 0.29f, 0.26f), lime * step01(-0.1f, 0.35f, gn(l * 45.0f, 816)));                                                       // 底上结的水碱
}
#include "goods_end.hpp"
