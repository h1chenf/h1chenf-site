// 晒坪当中那根：一根带杈的细长木头，杈口托着绳子，两边的布都往这儿坠。插得不深，脚下拿石头挤紧。原点是它的脚。
#include "core.hpp"
static const box BOX{V(-0.44f, -0.10f, -0.36f), V(0.52f, 4.16f, 0.40f)};
static const float CELL = 0.0066f, LOW = 0.16f;
#include "goods.hpp"
#include "rods.hpp"
#include "wisp.hpp"
#include "posts.hpp"

static const limb POLE = grow({V(-0.030f, -0.34f, 0.01f), V(0.0f, 0.02f, 0.0f), V(0.050f, 0.62f, -0.018f), V(0.058f, 1.25f, 0.012f), V(0.022f, 1.85f, 0.026f), V(0.060f, 2.45f, 0.004f), V(0.132f, 3.02f, -0.012f), V(0.196f, 3.46f, 0.004f)}, {0.066f, 0.062f, 0.057f, 0.054f, 0.050f, 0.048f, 0.046f, 0.050f}, 5, 0.94f, 10);
static const limb TL = grow({V(0.190f, 3.42f, 0.002f), V(0.150f, 3.585f, 0.006f), V(0.092f, 3.730f, 0.016f), V(0.072f, 3.890f, 0.030f), V(0.030f, 4.080f, 0.036f)}, {0.044f, 0.032f, 0.027f, 0.022f, 0.016f}, 6, 0.90f, 7);
static const limb TR = grow({V(0.196f, 3.42f, 0.002f), V(0.250f, 3.560f, -0.004f), V(0.318f, 3.670f, -0.012f), V(0.356f, 3.800f, -0.010f), V(0.372f, 3.930f, 0.002f)}, {0.043f, 0.031f, 0.026f, 0.023f, 0.021f}, 7, 0.90f, 7);
static const spine SP{&POLE};
static hit pole(v3 p) {
	hit h = branch(p, POLE, 1.5f); hewn(h, SP, 0.50f, 2.44f, 0.80f, 2); hewn(h, SP, 2.70f, 3.36f, 0.82f, 3); if (p.y > 3.2f) for (const limb* t : {&TL, &TR}) { hit b = branch(p, *t, 0.7f); if (t == &TR) b.d = smax(b.d, (p.y - 3.880f + 0.9f * (p.x - 0.365f) + 0.012f * gn(p * V(90, 20, 90), 861)) * 0.6f, 0.0015f); else b.d = smax(b.d, (p.y - 4.02f - 0.3f * (p.x - 0.045f)) * 0.9f, 0.002f); float d = smin(h.d, b.d, 0.020f); if (b.d < h.d) h = b; h.d = d; }
	if (h.d > 0.06f) return h;
	h.deep = 1.0f; h.W = 0.052f; h.worn = std::fmax(0.6f * bell(p.y - 1.30f, 0.24f) * step01(-0.03f, 0.04f, p.z), 0.8f * bell(len(V(p.x - 0.205f, p.y - 3.545f, 0)), 0.045f));      // 杈口里让绳子磨得发亮
	return h;
}
static const rock_ PILE[] = {{V(0.150f, 0.060f, 0.060f), V(0.110f, 0.115f, 0.110f), 0.7f, 0.22f, 31}, {V(-0.130f, 0.050f, 0.080f), V(0.120f, 0.090f, 0.095f), -0.4f, -0.16f, 32}, {V(0.030f, 0.034f, 0.185f), V(0.100f, 0.070f, 0.075f), 1.5f, 0.06f, 33}, {V(-0.060f, 0.055f, -0.150f), V(0.125f, 0.100f, 0.085f), 0.1f, -0.10f, 34}, {V(0.330f, 0.014f, 0.140f), V(0.070f, 0.046f, 0.060f), 2.3f, 0.08f, 35}};
static const float R = 0.0125f;
// 绳子从左边来，在杈口里绕一圈半，再从右边走：两边的布是两根绳子接着的
static const strand OVER = lay({V(0.112f, 3.603f, 0.004f), V(0.150f, 3.588f, 0.024f), V(0.190f, 3.565f, 0.046f), V(0.226f, 3.545f, 0.040f), V(0.262f, 3.530f, 0.018f), V(0.300f, 3.512f, 0.010f)}, R, 71, 0.92f, 0.0f, false, 6);
static const strand C1 = coil(SP, 3.480f, 2.6f, R, 72, 1.2f, 0.0265f, 0.90f, {V(0.004f, -0.034f, 0.018f), V(0.012f, -0.100f, 0.024f), V(0.004f, -0.190f, 0.020f)}, 1.0f);
static const strand X1 = lay({V(0.120f, 3.470f, 0.030f), V(0.150f, 3.520f, 0.052f), V(0.205f, 3.566f, 0.054f), V(0.262f, 3.600f, 0.036f), V(0.290f, 3.612f, 0.004f), V(0.270f, 3.590f, -0.034f), V(0.205f, 3.540f, -0.052f), V(0.142f, 3.490f, -0.040f)}, R * 0.94f, 73, 0.86f, 0.0f, false, 6);
static const strand OLD = coil(SP, 2.560f, 1.7f, 0.0085f, 74, 0.6f, 0.0190f, 0.62f, {V(0.012f, -0.022f, 0.014f), V(0.012f, -0.060f, 0.020f), V(0.020f, -0.120f, 0.018f)}, 1.3f, 0.005f);
static const std::vector<const strand*> CORDS = {&OVER, &C1, &X1, &OLD};
static void build(v3 p, hit& h) { put(h, pole(p)); if (p.y > 2.2f && !NO_THIN) for (const strand* k : CORDS) put(h, rope(p, *k)); if (p.y < 0.42f) footing(p, h, PILE, 0.018f, 0.045f, 95); }
static bool sew() { for (const strand* k : CORDS) THIN.push_back(thread(*k, 0.0018f, 7)); return true; }
static const bool SEWN_ = sew();
extern "C" void prepare() { cast_thin(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { if (q.mat == WOOD && q.id < 20) { float w = step01(0.10f, 0.45f, gn(V(p.x * 40.0f, p.y * 2.2f, p.z * 40.0f), 864)) * step01(2.3f, 3.4f, p.y); c.alb = c.alb * mix(1.0f, 0.60f, w); } }
#include "goods_end.hpp"
