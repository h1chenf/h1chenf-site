// 吊板上头接着往上走的一截绳，四米。头尾都是直的，一截摞一截能一直接到画面外头去；底下那头插进吊板的绳头里五厘米。
#define FLOOR_Y -9.0f
#include "core.hpp"
static const box BOX{V(-0.050f, -0.040f, -0.050f), V(0.050f, 4.060f, 0.050f)};
static const float CELL = 0.0040f, LOW = -0.001f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static const strand LINE = lay({V(0, -0.020f, 0), V(0, 0.30f, 0), V(0.0045f, 0.85f, 0.0030f), V(-0.0035f, 1.45f, 0.0040f), V(0.0040f, 2.05f, -0.0035f), V(-0.0045f, 2.70f, -0.0020f), V(0.0030f, 3.25f, 0.0030f), V(0, 3.75f, 0), V(0, 4.040f, 0)}, 0.0142f, 61, 1.15f);
static void build(v3 p, hit& h) { put(h, rope(p, LINE)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
