// 路灯的罩子：四片牛角，上窄下宽。掉的那一块在左边，补过两回。
#include "core.hpp"
static const box BOX{V(-0.130f, 0.915f, -0.130f), V(0.130f, 1.160f, 0.130f)};
static const float CELL = 0.0020f, LOW = 0.02f;
#define OWNED
#include "goods.hpp"
#include "horn.hpp"
static const float PAN = 0.944f, EAVE = 1.150f, RL = 0.1040f, RT = 0.0700f;      // 跟 lamp_bask.cpp 对着，底下比铁条往里收四毫米，坐在碗里
static float HOLD(float y) { float u = sat((y - PAN) / (EAVE - PAN)); return mix(RL, RT, 0.45f * u + 0.55f * u * u) - 0.0050f; }
const leaf_ LEAF[] = {{1.02f, 2.78f, 0.930f, 1.139f, 1}, {2.62f, 4.20f, 0.928f, 1.137f, 2}, {4.02f, 5.72f, 0.930f, 1.140f, 3}, {5.55f, 7.48f, 0.927f, 1.138f, 4}};
const int LEAVES = 4; const gap_ GAP = {1.96f, 1.030f, 0.0150f, 3, 1.15f};
static void build(v3 p, hit& h) { for (int i = 0; i < LEAVES; i++) put(h, leaf(p, i)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {}
#include "goods_end.hpp"
