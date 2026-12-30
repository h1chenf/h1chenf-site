// 挂着的鞋 d：干活的靴子，帮口撕了，舌头翻出来
#include "core.hpp"
#define WHICH 3
static const box BOX{V(-0.52f, 1.06f, -0.16f), V(0.06f, 1.80f, 0.22f)};
static const float CELL = 0.0032f, LOW = -9.0f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "shoes.hpp"
#include "shoe_tree.hpp"
static const v3 PIN = AT[WHICH].at, HANG = PIN - V(0, AT[WHICH].drop, 0);
static const shoe S = {HANG, -0.12f, 0.34f, V(0.33f, 0.60f, 0), 0.300f, 0.62f, 0.30f, 0.66f, 0.10f, 0.0f, 60, false, 0.50f};
static const v3 R0 = PIN + V(0, 0.014f, 0.0f), E0 = of_shoe(V(0.36f, S.top * 0.78f, 0.10f), S), E1 = of_shoe(V(0.36f, S.top * 0.78f, -0.10f), S);
static const std::vector<strand> LACE = {lay({R0, mix(R0, E0, 0.55f) + V(0.004f, 0, 0.006f), E0}, 0.0046f, 11, 0.8f), lay({R0 + V(0.004f, 0, -0.01f), mix(R0, E1, 0.5f) + V(-0.004f, 0, -0.006f), E1}, 0.0046f, 12, 0.8f)};
static void build(v3 p, hit& h) { shoe_on(p, S, h); for (const strand& k : LACE) put(h, rope(p, k)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return shoe_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { shoe_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
