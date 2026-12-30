// 吊着的铁笼灯的罩子：三片牛角搭成一圈，跟着笼子鼓肚子。右前方挨过一下，掉了一块，几道裂从那儿往外走，其中一道补了四针。
#include "core.hpp"
static const box BOX{V(-0.120f, 0.915f, -0.120f), V(0.120f, 1.175f, 0.120f)};
static const float CELL = 0.0020f, LOW = 0.02f;
#define OWNED
#include "goods.hpp"
#include "horn.hpp"
static const float PAN = 0.940f, EAVE = 1.176f, RP = 0.092f;             // 跟 lamp_cage.cpp 对着
static float HOLD(float y) { float u = sat((y - PAN) / (EAVE - PAN)); return RP - 0.0052f + 0.0085f * std::pow(std::fmax(std::sin(3.14159f * std::pow(u, 0.80f)), 0.0f), 1.2f); }
const leaf_ LEAF[] = {{-0.10f, 1.98f, 0.925f, 1.152f, 1}, {1.79f, 4.02f, 0.923f, 1.150f, 2}, {3.84f, 6.36f, 0.926f, 1.153f, 3}};
const int LEAVES = 3; const gap_ GAP = {1.30f, 1.045f, 0.0165f, 0, 0.0f};
static void build(v3 p, hit& h) { for (int i = 0; i < LEAVES; i++) put(h, leaf(p, i)); }
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {}
#include "goods_end.hpp"
