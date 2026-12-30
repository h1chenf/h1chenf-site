// 掉下来的那只：带子断了，立着陷在泥里，靴筒里存着雨水
#include "core.hpp"
#define WHICH 0
static const box BOX{V(-0.76f, -0.06f, -0.12f), V(-0.22f, 0.36f, 0.32f)};
static const float CELL = 0.0032f, LOW = -9.0f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "shoes.hpp"
#include "shoe_tree.hpp"
static const v3 PIN = AT[WHICH].at, HANG = PIN - V(0, AT[WHICH].drop, 0);
static const shoe S = {V(-0.555f, 0.030f, 0.090f), 0.42f, -0.16f, V(0.15f, 0.10f, 0), 0.290f, 0.80f, 0.16f, 0.64f, 0.0f, 0.25f, 60, false, 0.40f};
static const v3 E0 = of_shoe(V(0.36f, 0.62f, 0.10f), S);
static const std::vector<strand> LACE = {lay({E0, E0 + V(0.030f, -0.040f, 0.030f), E0 + V(0.050f, -0.130f, 0.050f), V(-0.395f, 0.014f, 0.190f), V(-0.325f, 0.010f, 0.220f)}, 0.0050f, 11, 0.8f, 0.6f)};
static void build(v3 p, hit& h) { shoe_on(p, S, h); for (const strand& k : LACE) put(h, rope(p, k)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return shoe_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { shoe_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
