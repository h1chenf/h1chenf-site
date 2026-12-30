// 挂鞋的枯枝子（树本身）：寨门外头，砍了枝的小枯树，拿石头塞住脚立着。送走一个，留下一只鞋。
#include "core.hpp"
static const box BOX{V(-0.76f, -0.08f, -0.34f), V(1.00f, 2.76f, 0.36f)};
static const float CELL = 0.0056f, LOW = 0.18f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "shoes.hpp"
#include "shoe_tree.hpp"
static const rock_ FEET[] = {
	{V(0.245f, 0.000f, 0.080f), V(0.130f, 0.080f, 0.110f), 0.5f, 0.10f, 81}, {V(-0.020f, 0.004f, 0.130f), V(0.120f, 0.072f, 0.085f), -0.4f, -0.08f, 82}, {V(-0.060f, 0.014f, -0.070f), V(0.120f, 0.090f, 0.100f), 1.2f, 0.12f, 83}, {V(0.150f, 0.010f, -0.150f), V(0.130f, 0.070f, 0.080f), 0.2f, 0.0f, 84}};
static void build(v3 p, hit& h) {
	hit t = snapped(p, TRUNK, 1.0f, 0.05f, 0.05f); t.deep = 1.0f; t.W = 0.055f; put(h, t);
	t = snapped(p, ARM, 0.8f, 0.02f, 0.02f); t.deep = 0.8f; put(h, t);
	for (const limb& m : TWIG) { t = snapped(p, m, 0.5f, 0.02f, 0.020f); t.deep = 0.6f; put(h, t); }
	footing(p, h, FEET, 0.040f, 0.20f, 90);
	put(h, silt(p, len(V(p.x + 0.500f, 0, p.z - 0.090f)) - 0.070f, 0.060f, 0.17f, 91));
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
