// 挂在崖外那只箱子，绳子上头卡住的那一截：拉绳用的短横棍还拴在绳头上，箱子滑出去的时候它跟着飞到崖边，横着别在两块石头后头，把绳子拽住了。
// 原点就是崖沿上绳子往下垂的那一点，跟箱子（trunk_hung）的原点对着，两件摆在同一个地方。石头在左边，右边是空的；左右翻过来就挂在左崖头。
// 横棍是顺着镜头方向躺着的：侧面看只有一堆矮石头和一根绳。斜着伸出来过两版，涂黑了都像一门炮。
#define FLOOR_Y -9.0f
#include "core.hpp"
static const box BOX{V(-0.86f, -0.24f, -0.52f), V(0.12f, 0.40f, 0.54f)};
static const float CELL = 0.0046f, LOW = 0.06f;
#include "goods.hpp"
#include "rods.hpp"
#include "wisp.hpp"
#include "posts.hpp"

// 横棍：两头让手攥细、攥亮了，当中系绳那儿勒出一圈腰
static const v3 A = V(-0.470f, 0.088f, 0.400f), B = V(-0.360f, 0.142f, -0.380f);
static v3 on(float t, float y = 0.0f) { return mix(A, B, t) + V(0, y, 0); }
static const limb BAR = grow({on(0.0f), on(0.10f, 0.003f), on(0.26f, 0.006f), on(0.42f, 0.007f), on(0.50f, 0.006f), on(0.58f, 0.007f), on(0.75f, 0.005f), on(0.90f, 0.001f), on(1.0f)}, {0.0225f, 0.0242f, 0.0272f, 0.0280f, 0.0240f, 0.0280f, 0.0268f, 0.0238f, 0.0210f}, 5, 0.95f, 5);
static const spine SB{&BAR};
static const float LONG = BAR.k.s.back();
static const rock_ ROCKS[] = {{V(-0.245f, 0.062f, 0.235f), V(0.190f, 0.125f, 0.135f), 0.35f, -0.06f, 51}, {V(-0.200f, 0.092f, -0.240f), V(0.165f, 0.165f, 0.140f), -0.25f, 0.10f, 52}, {V(-0.600f, 0.012f, -0.140f), V(0.115f, 0.062f, 0.105f), 0.9f, 0.05f, 54}};
static const rock_ LIP = {V(-0.120f, -0.050f, 0.000f), V(0.165f, 0.082f, 0.215f), 0.10f, -0.05f, 53};          // 崖沿上那块石头，绳子压在它上头，磨出一道槽
static const strand TURNS = coil(SB, 0.50f * LONG, 3.2f, 0.0125f, 71, 1.2f, 0.0265f, 1.15f, {V(-0.036f, -0.012f, 0.020f), V(-0.085f, -0.066f, 0.050f), V(-0.150f, -0.088f, 0.090f), V(-0.240f, -0.092f, 0.080f), V(-0.300f, -0.088f, 0.020f)}, 1.1f);
static const strand HAUL = lay({on(0.50f, 0.034f) + V(-0.012f, 0, 0.0f), on(0.50f, 0.020f) + V(0.050f, 0, 0.0f), V(-0.250f, 0.098f, 0.004f), V(-0.130f, 0.062f, 0.002f), V(-0.045f, 0.046f, 0.002f), V(-0.006f, 0.022f, 0.0f), V(0.000f, -0.040f, 0.0f), V(0.0f, -0.150f, 0.0f)}, 0.0165f, 69, 1.2f, 0.2f);
static hit lip(v3 p) { hit h = stone(p, LIP); if (h.d < 0.05f) h.d = smax(h.d, -(rope(p, HAUL).d - 0.004f), 0.006f); return h; }
static void build(v3 p, hit& h) {
	hit b = branch(p, BAR, 0.4f); b.id = 5; put(h, b); for (const rock_& k : ROCKS) { hit s = stone(p, k); if (s.d < 0.04f) s.d = smax(s.d, -(b.d - 0.001f), 0.004f); put(h, s); } put(h, lip(p)); put(h, rope(p, TURNS)); put(h, rope(p, HAUL));
	float o = 9; for (const rock_& k : ROCKS) o = std::fmin(o, std::sqrt(sqr((p.x - k.c.x) / k.r.x) + sqr((p.z - k.c.z) / k.r.z)) * std::fmin(k.r.x, k.r.z) - std::fmin(k.r.x, k.r.z));
	if (o < 0.10f && p.x < -0.04f) { hit m = silt(p, std::fmax(o, -0.03f), 0.012f, 0.060f, 95); m.d = smax(m.d, -0.035f - p.y, 0.010f); put(h, m); }          // 泥只薄薄一层，底下是空的，露在崖沿外头也不穿帮
}
extern "C" void prepare() { cast(1.6f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.5f * step01(0.10f, 0.0f, p.y); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	(void)n; if (q.mat != WOOD) return;
	float t = dot(p - A, B - A) / dot(B - A, B - A), hand = std::fmax(step01(0.30f, 0.12f, t), step01(0.70f, 0.88f, t)), waist = bell(t - 0.5f, 0.10f);           // 两头是手天天攥着的地方，又黑又亮；当中绳子勒的，磨出白茬
	c.alb = c.alb * mix(1.0f, 0.48f, hand); c.rough = mix(c.rough, 0.52f, 0.8f * hand); c.alb = mix(c.alb, V(0.30f, 0.27f, 0.22f), 0.35f * waist);
}
#include "goods_end.hpp"
