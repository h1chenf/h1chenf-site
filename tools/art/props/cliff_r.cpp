// 压在头顶上的石层（从上头吊着的那段栈道 zc_gallery_hang 拴在这上头）：崖从人头顶上探出来，一层比一层伸得远，把上半张画压黑；人在底下那条亮的雾里走。
// 最底下一层最短，栈道那两根短梁就从它的前脸戳出来；往上每层都长一截、往外多探一尺，两头像倒过来的台阶，斜着退出画去。右后头一条宽石腿从雾里撑上来，不然整块像飘着的。
// 层往右下斜六度；底沿断得长短不齐，掉过一大块，留着一道斜茬。
// 原点在栈道正中、桥板的面上。最低的石头离桥板三米三，人跳起来碰不着；前脸最靠前到 z 0.2，都在三米半以上。顶做到 11.6 米，看景的镜头也看不到顶。
#include "core.hpp"
#define FLOOR_Y -6.6f
static const box BOX = {{-7.90f, -6.60f, -5.00f}, {11.60f, 11.60f, 0.75f}};      // 腿一直做到路面往下六米六：看景的镜头底边在五米上下，短了会露出一道平的断口
#define SIDE_U 0.42f
#include "cliff.hpp"
#include "scan.hpp"

#define DIP_ 0.105f
#define BACKFALL_ -0.03f
#define GRID_ 0.042f, 0.0170f, 1.8f, 300, 0.0011f, 0.110f, 1.6f
#define TOP_RAIN 0.06f                                        // 石腿右边那道斜面朝天又朝光，雨沟、朝天那张的起伏给足了，一缕一缕像淌水、像毛
#define LULL(p) V(ENDS_, mix(1.0f, 0.12f, step01(5.4f, 4.6f, (p).y) * step01(4.6f, 5.4f, (p).x)), 1)
#include "ledge.hpp"
static const bed T[] = {
	// 左断口，右断口，底、顶在第几层，前脸，两头歪，两头斜，圆，翘，右上角磕掉
	{-2.30f, 0.42f, 3.70f, 4.92f, -1.30f, 0.62f, -0.20f, 0.30f, 0.10f, 0.055f, 0.010f, 0},             // 最底下一层，断成两块：左边这块短些，左梁从这儿出来
	{0.30f, 3.10f, 3.50f, 4.96f, -1.27f, -0.20f, -0.30f, 0.10f, -0.35f, 0.055f, -0.006f, 0},            // 右边这块往下多垂一拃，右梁从这儿出来
	{-2.72f, 4.90f, 4.86f, 5.20f, -1.02f, 0.75f, -0.60f, 0.35f, -0.40f, 0.035f, 0, 0},                  // 薄的一道
	{-3.36f, 1.92f, 5.12f, 6.98f, -0.70f, 0.38f, -0.16f, 0.30f, 0.05f, 0.080f, 0.008f, 0},              // 厚的，偏右一道竖缝
	{1.98f, 6.40f, 5.08f, 7.02f, -0.80f, -0.16f, -0.44f, 0.05f, -0.30f, 0.080f, -0.004f, 0},
	{1.50f, 2.40f, 5.16f, 6.90f, -1.10f, 0.0f, 0.0f, 0.0f, 0.0f, 0.030f, 0, 0},                         // 竖缝后头垫实
	{-6.20f, 6.75f, 6.92f, 7.26f, -0.36f, 1.20f, -0.50f, 0.50f, -0.30f, 0.040f, -0.010f, 0},            // 薄的一道，左头一下子探出去老远
	{-7.30f, 6.90f, 7.20f, 10.10f, -0.05f, 0.34f, -0.16f, 0.30f, -0.20f, 0.100f, 0.004f, 0},            // 最厚的一层，往上都是它，素的
	{-7.10f, 7.35f, 10.00f, 13.0f, 0.12f, 0.20f, -0.25f, 0.30f, -0.30f, 0.090f, 0, 0},
	{-1.62f, -0.76f, 3.44f, 3.78f, -1.52f, 0.7f, -0.6f, 0.3f, -0.3f, 0.030f, 0.05f, 0},                 // 底沿还挂着的两片
	{1.96f, 2.80f, 3.20f, 3.58f, -1.44f, 0.5f, -0.9f, 0.3f, -0.4f, 0.030f, -0.04f, 0},
};
static const bite GONE[] = { {{4.30f, 4.70f, -0.9f}, {0.50f, 0.22f, 0.60f}, -0.60f, 0.35f} };
static const int SEED = 97;
#define SOLID
#define BREAK_AT V(0.0f, 5.6f, -2.4f), V(7.6f, 3.0f, 3.0f)
// 右后头那条石腿：就是崖身自己，从石层肚子底下往下越来越宽，右边一级一级摊出去。上下一样宽就不成：连着上头探出去的那截，涂黑是一把手枪
static float leg(v3 p) {
	const float s = p.y + 0.105f * p.x + 20.0f, a = notches(s, 2.6f, 901) - 0.45f, b = notches(s + 0.6f, 2.1f, 903) - 0.45f, h = 6.0f - p.y;
	const float zf = -2.70f + 0.035f * h - 0.24f * (notches(s + 0.3f, 1.7f, 905) - 0.4f) + 0.10f * (p.x - 5.0f), xl = 3.30f - 0.10f * h + 0.024f * sqr(std::fmin(h - 4.0f, 3.0f)) + 0.50f * a, xr = 6.30f + 0.06f * h + 0.052f * sqr(std::fmin(std::fmax(h - 0.8f, 0.0f), 8.0f)) - 0.80f * b;
	const float l = std::fmax((xl - p.x) * 0.86f + (p.z - zf) * 0.51f, xl - 0.45f - p.x), r = std::fmax((p.x - xr) * 0.84f + (p.z - zf) * 0.36f + 0.0f, (p.x - xr - 0.35f) * 0.92f);
	const float split = std::fabs(p.x - 5.05f + 0.16f * (p.y - 2.0f) + 0.10f * gn(V(p.y * 0.8f, 3, 0), 907)) - 0.05f - 0.02f * std::fmin(h, 9.0f);        // 当中一道竖沟，斜的，往下越来越宽
	return carve(smax(smax(smax(p.z - zf, l, 0.05f), r, 0.05f), p.y - 7.5f, 0.05f), std::fmax(split, -3.35f - p.z), 0.06f);
}
#define MORE leg
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", 5.0f, V(20.4f, 5.0f, 0), V(8.0f, 5.0f, 0), V(22.0f, 5.0f, 0), 7.5f, 6.0f, 1.50f, 0.65f, 0.20f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.24f, 1.0f, 15.0f, 0.9f, 0.7f, 0.8f, 0.3f); return c; }
#include "ledge_end.hpp"
