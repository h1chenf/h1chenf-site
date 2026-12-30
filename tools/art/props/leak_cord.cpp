// 领水的线：头顶那一处漏，拿一根麻线牵到锅里去，水顺着线往下走，不出声。上头系在一截木橛子上，下头坠着一块石子。锅的正中在 x = 0，头顶那头在右上方。
#include "core.hpp"
static const box BOX{V(-0.05f, 0.18f, -0.14f), V(2.06f, 2.62f, 0.14f)};
static const float CELL = 0.0046f, LOW = -0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "vessel.hpp"
static const v3 TOPP = V(1.930f, 2.480f, 0.0f), BOT = V(0.020f, 0.352f, 0.0f);
static const strand CORD = lay({TOPP + V(0.0f, 0.030f, 0.024f), TOPP + V(-0.020f, -0.004f, 0.022f), mix(TOPP, BOT, 0.16f) + V(0.006f, -0.010f, 0.010f), mix(TOPP, BOT, 0.42f) + V(0.014f, -0.026f, 0.004f), mix(TOPP, BOT, 0.70f) + V(0.012f, -0.022f, 0.0f), mix(TOPP, BOT, 0.90f) + V(0.004f, -0.008f, 0.0f), BOT, BOT + V(-0.004f, -0.080f, 0.0f)}, 0.0064f, 11, 1.1f, 0.0f, false, 10);
static const limb PEG = grow({V(1.760f, 2.500f, 0.020f), V(1.900f, 2.512f, 0.010f), V(2.040f, 2.500f, -0.004f)}, {0.0200f, 0.0215f, 0.0190f}, 2, 0.95f, 6);
static const spine SP{&PEG}; static const strand WRAP = coil(SP, 0.165f, 5.3f, 0.0066f, 12, 1.0f, 0.0130f, 1.1f, {V(0.010f, -0.030f, 0.020f), V(0.016f, -0.110f, 0.024f)}, 0.9f);
static void build(v3 p, hit& h) { put(h, rope(p, CORD)); put(h, rope(p, WRAP)); { hit t = branch(p, PEG, 0.6f); float s = t.t + t.L; t.d = smax(t.d, std::fmax(s - PEG.k.s.back() + 0.010f, 0.010f - s), 0.003f); t.deep = 0.5f; put(h, t); } put(h, stone(p, {BOT + V(-0.004f, -0.105f, 0.0f), V(0.040f, 0.046f, 0.036f), 0.5f, 0.2f, 21})); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == ROPE && q.id == 11) { float under = step01(0.25f, -0.35f, n.y), low = step01(0.90f, 0.35f, p.y); c.alb = c.alb * 1.30f * mix(1.0f, 0.74f, std::fmax(0.7f * under, low)); c.rough = mix(c.rough, 0.40f, std::fmax(under, low)); c.damp = std::fmax(c.damp, std::fmax(0.85f * under, 0.9f * low)); }       // 浅色的麻线：水贴着它底下走，快到锅口那一截全湿了
	if (q.mat == ROPE && q.id != 11) c.alb = c.alb * 1.12f;
	if (q.mat == STONE) { c.alb = c.alb * 0.55f; c.rough = 0.30f; c.damp = 1.0f; }                                        // 坠着的石子泡在水里
}
#include "goods_end.hpp"
