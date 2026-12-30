// 挂着的鞋 g：一根空带子，鞋掉了
#include "core.hpp"
#define WHICH 6
static const box BOX{V(-0.72f, 1.40f, -0.08f), V(-0.50f, 1.94f, 0.12f)};
static const float CELL = 0.0030f, LOW = -9.0f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"
#include "shoes.hpp"
#include "shoe_tree.hpp"
static const v3 PIN = AT[WHICH].at, HANG = PIN - V(0, AT[WHICH].drop, 0);
static const shoe S = {HANG, 0.10f, 0.20f, V(0.33f, 0.66f, 0), 0.150f, 0.68f, 0.18f, 0.72f, 0.0f, 0.0f, 64, false, 0.34f};
static const std::vector<strand> LACE = {lay({PIN + V(0, 0.014f, 0), PIN + V(0.006f, -0.12f, 0.004f), PIN + V(-0.010f, -0.24f, 0.0f), PIN + V(0.014f, -0.36f, 0.006f)}, 0.0056f, 11, 0.8f, 0.6f)};
static void build(v3 p, hit& h) { for (const strand& k : LACE) put(h, rope(p, k)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return shoe_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { shoe_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
