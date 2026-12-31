// 栈道后头的石层之四（八米宽）：整整一块。没有层，一整块鼓出来的大石头，一道大裂缝从左上斜着劈到右下，裂缝右边那半自己沉下去一拃；右下角崩掉一大块，断面朝右朝下，新茬。
// 栈道那几段里要有一段让眼睛歇一歇：除了那道缝、那个缺角，什么都没有。底边从左到右往上收。
// 数跟别的几段一样：前脸 z = -1.30 上下 15 厘米，走的面往下两米都是实的。
#include "core.hpp"
#define FLOOR_Y -3.7f
static const box BOX = {{-4.15f, -3.80f, -4.40f}, {4.15f, 0.62f, -0.92f}};
#define SIDE_U 0.40f
#include "cliff.hpp"
#include "scan.hpp"
#define DIP_ 0.050f
#define TOP_RAIN 0.30f
#define LULL(p) V(ENDS_, mix(1.0f, 0.35f, step01(-0.55f, -0.20f, (p).y)), 1)      // 上沿的起伏压到三成：鼓起来圆圆一个包，从桥板后头露出来像个人头
#include "ledge.hpp"
static const bed T[] = {
	{-3.20f, 3.30f, -2.05f, -0.20f, -1.80f, 0.10f, 0.10f, 0.2f, 0.2f, 0.050f, 0, 0},                 // 裂缝后头垫实
	{0.70f, 2.10f, -0.10f, 0.12f, -1.34f, -0.35f, 0.7f, 0.4f, 0.5f, 0.022f, 0.03f, 0.05f},            // 顶上剥起来的一片。左头往里收：往外翘是个尖，从桥板后头露出来像船头、像鱼鳍
	{-3.22f, -2.36f, 0.00f, 0.15f, -1.40f, -0.55f, 0.6f, 0.3f, 0.4f, 0.024f, 0.07f, 0.04f},
};
static const bite GONE[] = { {{0, 40.0f, 0}, {0.1f, 0.1f, 0.1f}, 0, 0} };
static const int SEED = 137;
#define SOLID
static inline float cleft(v3 p) { return (p.x + 0.55f + 1.05f * (p.y + 1.15f) + 0.10f * gn(V(p.y * 0.9f, 3.0f, p.z * 0.6f), 321) + 0.16f * (notches(p.y + 9.0f, 1.05f, 323) - 0.5f)) / 1.45f; }      // 大裂缝：左上到右下，四十来度，走着走着错一下。负的在左下
static float boulder(v3 p) {
	const float c = cleft(p); const v3 q = c > 0 ? p + V(0, 0.16f, 0.07f) : p;                                       // 右上那半沉下去一点，也往后缩一点
	const float mid = (q.y + 1.3f) / 1.5f, bow = sqr((q.x + 0.2f) / 3.9f);
	float f = q.z + 1.18f + 0.11f * mid * mid + 0.13f * bow + 0.05f * gn(V(q.x * 0.4f, q.y * 0.4f, 1.0f), 325);
	const float l = (-3.62f - q.x - 0.16f * (q.y + 1.2f) - 0.35f * (q.z + 1.3f)) / 1.08f, r = (q.x + 0.12f * (q.y + 1.2f) + 0.32f * (q.z + 1.3f) - 3.72f) / 1.06f;
	const float top = q.y - 0.02f + 0.045f * q.x - 0.26f * (q.z + 1.30f) + 0.05f * (notches(q.x + 20.0f, 1.9f, 327) - 0.5f), low = -3.10f + 0.12f * (q.x + 3.6f) + 0.10f * (notches(q.x + 0.4f * q.z + 30.0f, 1.3f, 329) - 0.5f) + 0.30f * std::fmax(-1.3f - q.z, 0.0f) - q.y;
	float d = smax(smax(smax(l, r, 0.06f), f, 0.10f), smax(top, low, 0.06f), 0.07f);
	return smax(d, 0.045f + 0.40f * std::fmax(-2.28f - p.y, 0.0f) - std::fabs(c), 0.015f);      // 缝到底下张开一点：一样窄到底，尖上会挂着一小截
}
#define MORE boulder
static float corner(v3 p) {                                   // 右下角斜着崩掉一大块：断面朝右朝下，上头错着一小级
	const float a = dot(p - V(3.02f, -2.02f, -1.3f), norm(V(0.66f, -0.75f, 0.10f)));
	return a + 0.13f * (notches(p.x - p.y + 0.5f * p.z + 30.0f, 0.95f, 331) - 0.5f);
}
#define LESS corner
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -1.2f, V(60.0f, 5.2f, 0), V(27.0f, 5.0f, 0), V(34.0f, 5.0f, 0), 6.0f, 8.0f, 1.05f, 0.70f, 0.15f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.20f, 1.0f, 20.0f, 0.7f, 0.2f, 0.8f, 0.3f); return c; }
#include "ledge_end.hpp"
