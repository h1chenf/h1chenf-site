// 连杆：一根带钩的细树枝，上头挂在曲柄上，下头绑着踏板。原点挪到曲柄那头。
#include "core.hpp"
static const box BOX{V(-0.10f, 0.02f, 0.46f), V(0.22f, 0.96f, 0.70f)};
static const float CELL = 0.0036f, LOW = 0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "wheel_grind.hpp"
static const float UP = tread_angle(); static const v3 DIR = V(std::cos(UP), std::sin(UP), 0), HOOK = HINGE + DIR * HOOKX + V(0, 0, 0.0f);
static const limb RODS = grow({pin() + V(0.030f, 0.050f, 0.0f), pin() + V(-0.004f, 0.022f, 0.0f), mix(pin(), HOOK, 0.22f) + V(-0.010f, 0, 0.004f), mix(pin(), HOOK, 0.60f) + V(0.012f, 0, -0.003f), HOOK + V(0.0f, -0.010f, 0.0f)}, {0.0110f, 0.0130f, 0.0135f, 0.0140f, 0.0150f}, 5, 1.0f, 6);
static const strand TIED = lay({HOOK + V(-0.030f, 0.026f, -0.022f), HOOK + V(-0.034f, -0.020f, 0.0f), HOOK + V(-0.020f, -0.028f, 0.030f), HOOK + V(0.022f, 0.022f, 0.034f), HOOK + V(0.034f, 0.024f, 0.0f), HOOK + V(0.024f, -0.026f, -0.026f), HOOK + V(-0.024f, -0.030f, -0.024f)}, 0.0060f, 41, 1.15f, 0.0f, true);
static void build(v3 p, hit& h) {
	hit t = branch(p, RODS, 0.6f); t.deep = 0.4f; put(h, t); put(h, rope(p, TIED));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
