// 踏板：脚底下一块踩凹了的长板，一头压在石头缝里。原点挪到转轴上，跟着石轮一上一下（stage/wheel.gd）。
#include "core.hpp"
static const box BOX{V(-0.76f, -0.04f, 0.42f), V(0.92f, 0.96f, 0.74f)};
static const float CELL = 0.0048f, LOW = 0.09f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "wheel_grind.hpp"
static const float UP = tread_angle(); static const v3 DIR = V(std::cos(UP), std::sin(UP), 0);
static void build(v3 p, hit& h) {
	hit k = board(p, {HINGE + DIR * 0.665f, V(0.755f, 0.0130f, 0.058f), 0.0f, 0.0f, UP, 1, true, 0.006f, -0.006f, 0.0f}); float sole = bell(k.t - 0.560f, 0.115f) * step01(0.062f, 0.030f, std::fabs(k.a)); k.worn = 0.95f * sole; k.d += 0.0042f * sole * step01(-0.002f, 0.006f, k.b); k.deep = 0.7f; put(h, k);
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { splash(p, n, c, 0.26f, 0.7f); float heel = bell(q.t - 0.40f, 0.10f) * step01(0.0f, 0.5f, n.y) * step01(-0.1f, 0.3f, gn(p * 26.0f, 801)); c.alb = mix(c.alb, mud_tone(p, 0.2f, 0.0f) * 1.2f, 0.55f * heel); }
#include "goods_end.hpp"
