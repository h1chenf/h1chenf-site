// 拴桌子船的歪杆子：插在水底的泥里，让船拽得往左歪；上头磨出一圈绳子印，绳圈松松套着，水涨水落它自己上下滑。y = 0 是水面。
#include "core.hpp"
static const box BOX{V(0.48f, -0.66f, -0.26f), V(1.50f, 1.86f, 0.40f)};
static const float CELL = 0.0056f, LOW = 0.10f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
static const limb POLE = grow({V(1.330f, -0.80f, 0.060f), V(1.300f, -0.45f, 0.064f), V(1.262f, 0.05f, 0.058f), V(1.214f, 0.62f, 0.046f), V(1.140f, 1.22f, 0.040f), V(1.092f, 1.66f, 0.020f), V(1.085f, 1.800f, 0.010f)}, {0.040f, 0.039f, 0.037f, 0.035f, 0.031f, 0.028f, 0.024f}, 1, 0.95f, 7);
static const spine SP{&POLE};
static const strand RING = coil(SP, 1.330f, 3.3f, 0.0092f, 11, 2.6f, 0.022f, 1.1f, {V(-0.040f, -0.040f, 0.03f), V(-0.110f, -0.180f, 0.05f), V(-0.230f, -0.310f, 0.07f), V(-0.400f, -0.375f, 0.08f), V(-0.560f, -0.330f, 0.08f)}, 0.0f, 0.030f);
static void build(v3 p, hit& h) {
	{ hit t = branch(p, POLE, 0.8f); t.deep = 0.8f; float s = t.t + t.L; t.d = smax(t.d, s - POLE.k.s.back() + 0.012f + 0.012f * gn(p * 40.0f, 797), 0.004f); t.d += 0.0045f * bell(s - 1.330f, 0.060f); put(h, t); }
	put(h, rope(p, RING));
}
extern "C" void prepare() { cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
