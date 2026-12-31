// 栈道后头的石层之三（八米宽）：竖着裂的。别的几段全是一层一层横着，这一段是几条竖石头并排站着，都往左歪一点，宽的宽窄的窄，当中的缝黑得看不见底。
// 底下一条比一条短，从左到右一路收上去，整件的底边是一道往右上斜的大断口，不是一排牙：宽窄差三倍，两条窄的缩在宽的后头。
// 数跟别的几段一样：原点在走的面上，前脸 z = -1.30 上下 15 厘米，走的面往下两米都是实的，梁和斜撑哪儿都顶得住。
#include "core.hpp"
#define FLOOR_Y -3.7f
static const box BOX = {{-4.15f, -3.80f, -4.40f}, {4.15f, 0.62f, -0.92f}};
#define SIDE_U 0.40f
#include "cliff.hpp"
#include "scan.hpp"
#define DIP_ -0.060f
#define TOP_RAIN 0.30f
#define LULL(p) V(ENDS_, mix(1.0f, 0.35f, step01(-0.55f, -0.20f, (p).y)), 1)      // 上沿的起伏压到三成：鼓起来圆圆一个包，从桥板后头露出来像个人头
#include "ledge.hpp"
static const bed T[] = {
	// 左断口，右断口，底、顶在第几层，前脸，两头歪，两头斜，圆，翘，右上角磕掉
	{-3.30f, 3.40f, -1.96f, -0.16f, -1.74f, 0.20f, 0.10f, 0.2f, 0.2f, 0.050f, 0, 0},                 // 竖缝后头垫实，不然看得穿
	{-3.44f, -2.10f, -0.14f, 0.05f, -1.36f, 0.4f, 0.8f, 0.3f, 0.5f, 0.022f, 0.02f, 0.05f},            // 顶上压着两片薄的，各在一头，断开那条平线
	{2.72f, 3.52f, 0.06f, 0.30f, -1.34f, 0.5f, 0.2f, 0.4f, 0.2f, 0.030f, -0.05f, 0.08f},
};
static const bite GONE[] = { {{0, 40.0f, 0}, {0.1f, 0.1f, 0.1f}, 0, 0} };
static const int SEED = 131;
#define SOLID
// 一条竖石头：左右在哪儿断（y = -1.2 那儿）、顶、底、前脸、底边每往右一米高多少、顶边每往右一米低多少、右边的断面斜着进去多少
struct post { float x0, x1, top, bot, z, rise, fall, skew; };
static const post P_[] = {
	{-3.66f, -2.36f, -0.06f, -3.30f, -1.36f, -0.10f, 0.06f, 0.10f}, {-2.29f, -1.86f, -0.20f, -2.34f, -1.54f, 0.60f, 0.10f, 0.06f},
	{-1.77f, 1.42f, 0.02f, -2.70f, -1.21f, 0.24f, 0.07f, 0.08f}, {1.51f, 1.98f, -0.22f, -2.16f, -1.50f, -0.35f, 0.10f, 0.05f}, {2.07f, 3.72f, -0.04f, -2.04f, -1.35f, 0.10f, 0.04f, 0.30f},
};
static float posts(v3 p) {
	float d = 9; int i = 0;
	for (const post& b : P_) {
		i++; const float lean = 0.13f + 0.035f * (rnd1(i, 311) - 0.5f), s = p.y + 1.2f, x = p.x + lean * s + 0.030f * gn(V(i * 7.0f, p.y * 0.9f, p.z * 0.7f), 313), xc = 0.5f * (b.x0 + b.x1);
		const float l = b.x0 - x, r = (x + b.skew * (p.z - b.z) - b.x1) / std::sqrt(1 + b.skew * b.skew), top = p.y - b.top + b.fall * (p.x - xc) - 0.26f * (p.z + 1.30f), low = b.bot + b.rise * (x - xc) - 0.55f * std::fmax(b.z - p.z, 0.0f) * -0.5f + 0.10f * (notches(x + 0.3f * p.z + 30.0f, 0.8f, 315 + i) - 0.5f) - p.y;
		const float f = p.z - b.z - 0.050f * gn(V(p.x * 0.6f, p.y * 0.5f, i * 3.0f), 317) + 0.045f * sqr((x - xc) / (0.5f * (b.x1 - b.x0)));
		d = std::fmin(d, smax(smax(smax(l, r, 0.03f), f, 0.05f), smax(top, low / std::sqrt(1 + b.rise * b.rise), 0.03f), 0.04f));
	}
	return d;
}
#define MORE posts
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -1.2f, V(60.0f, 5.2f, 0), V(27.0f, 5.0f, 0), V(34.0f, 5.0f, 0), 6.0f, -6.0f, 0.95f, 0.55f, 0.13f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.20f, 1.0f, 95.0f, 0.3f, 1.1f, 0.8f, 0.3f); return c; }
#include "ledge_end.hpp"
