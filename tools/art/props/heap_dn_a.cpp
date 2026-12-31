// 箱子山，下坡刚往下走的那四米：当样子的一截。三级盖子往右下去，路边两口整箱子一口皮箱，底下压弯的层，伸出来的两级台上滚着三口从上头掉下来的。
// 影子：左高右低一道斜坡，边沿上几口方箱子一高一低，一只绳提手；底下是往右斜的一道道层。
#include "core.hpp"
#include "heap_pre.hpp"
#include "heap_dn_a.hpp"
static const box BOX{V(-2.60f, -0.02f, -1.80f), V(2.60f, 5.05f, 6.60f)};
static const float CELL = 0.0115f;
#define FLOOR_Y -9.0f
#include "heap.hpp"

static void more() {
	const frame f{V(0, 0, 0), EX, EY, EZ};
	for (const tread& t : TREAD) if (t.b > -2.0f && t.a < 2.0f) rest(f, std::fmax(t.a, -2.05f), std::fmin(t.b, 2.05f), 0.0f, t.y - 0.30f, -1.45f, 1.05f);      // 路底下压实了的
}
