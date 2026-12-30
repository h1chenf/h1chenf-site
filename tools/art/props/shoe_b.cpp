// 挂着的鞋 b：长靴，拎着筒口的襻，靴筒瘪了
#include "core.hpp"
#define WHICH 1
static const box BOX{V(0.34f, 0.92f, -0.16f), V(0.90f, 2.00f, 0.24f)};
static const float CELL = 0.0036f, LOW = -9.0f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "shoes.hpp"
#include "shoe_tree.hpp"
static const v3 PIN = AT[WHICH].at, HANG = PIN - V(0, AT[WHICH].drop, 0);
static const shoe S = {HANG, -0.22f, 0.10f, V(0.012f, 1.46f, 0), 0.290f, 1.52f, -0.10f, 0.62f, 0.05f, 0.35f, 62, false, 0.0f};
static const v3 R0 = PIN + V(0, 0.014f, 0.0f), E0 = of_shoe(S.grip, S);
static const std::vector<strand> LACE = {lay({R0, mix(R0, E0, 0.5f) + V(0.005f, 0, 0.004f), E0 - V(0, 0.012f, 0)}, 0.0060f, 11, 0.8f)};
static void build(v3 p, hit& h) { shoe_on(p, S, h); for (const strand& k : LACE) put(h, rope(p, k)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return shoe_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { shoe_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
