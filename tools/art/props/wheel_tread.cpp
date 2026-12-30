// 踏板：脚底下一块踩凹了的长板，一头压在石头缝里。原点挪到转轴上，跟着石轮一上一下（stage/wheel.gd）。
#include "core.hpp"
static const box BOX{V(-0.76f, -0.04f, 0.42f), V(0.92f, 0.96f, 0.74f)};
static const float CELL = 0.0048f, LOW = 0.10f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "wheel_grind.hpp"
static const float UP = tread_angle(); static const v3 DIR = V(std::cos(UP), std::sin(UP), 0);
static void build(v3 p, hit& h) {
	put(h, board(p, {HINGE + DIR * 0.665f, V(0.755f, 0.0130f, 0.058f), 0.0f, 0.0f, UP, 1, true, 0.006f, -0.006f, 0.0f}));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
