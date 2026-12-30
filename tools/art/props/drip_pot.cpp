// 接漏的铁锅：架在三块石头上，满了，从口沿上磕掉的那一口往外淌。
#include "core.hpp"
static const box BOX{V(-0.32f, -0.05f, -0.30f), V(0.32f, 0.42f, 0.32f)};
static const float CELL = 0.0040f, LOW = 0.05f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const turned POT = spin({V(0.0f, 0.086f, 0), V(0.060f, 0.090f, 0), V(0.128f, 0.122f, 0), V(0.176f, 0.190f, 0), V(0.186f, 0.262f, 0), V(0.170f, 0.318f, 0), V(0.166f, 0.338f, 0), V(0.186f, 0.356f, 0)}, 0.0056f);
static const rock_ FOOT[] = {{V(-0.130f, 0.030f, 0.075f), V(0.088f, 0.078f, 0.076f), 0.4f, 0.05f, 81}, {V(0.135f, 0.026f, 0.060f), V(0.092f, 0.072f, 0.070f), 1.3f, -0.06f, 82}, {V(0.005f, 0.030f, -0.130f), V(0.100f, 0.076f, 0.080f), 2.4f, 0.0f, 83}};
static const v3 AT = V(0.004f, 0.0f, 0.0f), CHIP = V(0.150f, 0.352f, 0.112f); static const float LEVEL = 0.3280f;
static inline v3 pot(v3 p) { v3 q = p - AT; q = into(q - V(0, 0.2f, 0), 0.0f, 0.020f, -0.045f); q.y += 0.2f; return q; }
static float outer(v3 q) { float rho = std::sqrt(q.x * q.x + q.z * q.z); return turned_at(POT, rho, q.y); }
static void build(v3 p, hit& h) {
	v3 q = pot(p); float rho = std::sqrt(q.x * q.x + q.z * q.z), th = std::atan2(q.z, q.x), far = std::fmax(rho - 0.21f, std::fmax(0.07f - q.y, q.y - 0.38f));
	if (far > 0.05f) h.d = std::fmin(h.d, far); else {
		float d = turned_at(POT, rho + 0.0025f * gn(V(std::cos(th) * 2.0f, q.y * 6.0f, std::sin(th) * 2.0f), 801), q.y); v3 e = q - CHIP; d = smax(d, -(len(V(e.x, e.y * 1.25f, e.z)) - 0.040f * (1.0f + 0.5f * gn(q * 34.0f, 802))), 0.0012f); put(h, iron(d, V(th * 0.18f, q.y, rho), 1, 0.05f));
		for (float a : {2.55f, 5.35f}) { v3 l = roty(q, a); l = V(l.x - 0.196f, l.y - 0.292f, l.z); float o = std::sqrt(sqr(std::sqrt(sqr(l.y) + sqr(l.z)) - 0.030f) + sqr(l.x - 0.012f)) - 0.0080f; put(h, iron(o, l, 3 + (a > 3), 0.35f)); }                  // 两只耳朵
		put(h, water(p, rho - turned_r(POT, q.y) + 0.002f, LEVEL));
	}
	for (const rock_& k : FOOT) put(h, stone(p, k));                       // 搁在屋里地上，脚下不挤泥
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static const float SPILL = 0.6416f;                              // 磕掉的那口朝哪边（CHIP 的角度）
static float spill_(v3 p, float* side) {                          // 从磕掉的那口淌出来的一条，贴着锅肚子往下，越往下越宽
	v3 q = pot(p); float rho = std::sqrt(q.x * q.x + q.z * q.z), a = wrapped(std::atan2(q.z, q.x) - SPILL) * rho + 0.010f * gn(V(q.y * 9.0f, 1.5f, 0), 821), w = mix(0.012f, 0.034f, sat((0.345f - q.y) / 0.25f));
	if (side) *side = std::fabs(a) - w; return step01(w + 0.004f, w - 0.004f, std::fabs(a)) * step01(0.360f, 0.345f, q.y);
}
static float inside_(v3 q) { return step01(0.0f, -0.004f, std::sqrt(q.x * q.x + q.z * q.z) - turned_r(POT, q.y)); }
static float soak(v3 p) { return std::fmax(spill_(p, nullptr) * (1.0f - inside_(pot(p))), 0.9f * step01(0.10f, 0.02f, p.y) * step01(0.17f, 0.06f, len(V(p.x - 0.155f, 0, p.z - 0.110f)))); }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n; v3 l = pot(p); float rho = std::fmax(std::sqrt(l.x * l.x + l.z * l.z), 1e-4f);
	if (q.mat == IRON && q.id == 1) {
		float in = inside_(l), side, run = spill_(p, &side) * (1.0f - in), soot = step01(0.255f, 0.150f, l.y + 0.035f * gn(l * 9.0f, 822) + 0.012f * gn(l * 40.0f, 823)) * (1.0f - in);
		c.alb = mix(c.alb, V(0.0185f, 0.0180f, 0.0178f) * (1.0f + 0.5f * gn(l * 70.0f, 824)), 0.85f * soot); c.rough = mix(c.rough, 0.96f, soot);                                      // 外头底下一层烟灰，往上才是锈
		c.alb = mix(c.alb, V(0.030f, 0.029f, 0.028f), 0.6f * in); c.alb = mix(c.alb, V(0.170f, 0.112f, 0.074f), 0.75f * in * scale_(p.y, LEVEL, l.x / rho, l.z / rho, 5, 0.010f, 2));          // 里头是养黑了的，水面上一圈锈
		float rim = bell(side, 0.0035f) * step01(0.352f, 0.330f, l.y) * (1.0f - in); c.alb = mix(c.alb, V(0.215f, 0.178f, 0.136f), 0.65f * rim * step01(-0.4f, 0.1f, gn(l * 60.0f, 825)));             // 淌水那条的两边结了一线碱
		c.rough = mix(c.rough, 0.22f, 0.85f * run); c.damp = std::fmax(c.damp, run);
	}
	if (q.mat == STONE) { float k = step01(0.180f, 0.070f, std::sqrt(p.x * p.x + p.z * p.z)) * step01(0.0f, 0.05f, p.y + 0.02f * gn(p * 30.0f, 826)); c.alb = mix(c.alb, V(0.022f, 0.021f, 0.021f), sat(k * (0.9f + 0.4f * gn(p * 22.0f, 827)))); }      // 这三块石头原来是灶：朝里的一面熏黑了
}
#include "goods_end.hpp"
