// 往下走的石阶底下的崖身之二：半边山滑下去了。左边一截没动，右边露着一道斜的滑面；滑下去的那一大块往后仰着，自己裂成三截，越往下裂得越开，脚鼓出来。
#include "core.hpp"
#define RISE -0.5f
#define FLOOR_Y -14.60f
static const box BOX = {{-4.62f, -14.60f, -1.80f}, {4.62f, -0.05f, 3.60f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "rise.hpp"
static const v3 LAY = norm(V(0.26f, 1.0f, 0.10f));
static const int SEED = 59;
#define TURN_ -12
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-3.58f, -2.0f, 1.62f)), RIGHT = thru(V(0.95f, 0.04f, 0.31f), V(3.60f, -5.0f, 1.90f));
static const plane KEPT[] = { thru(V(-0.08f, 0.07f, 0.99f), V(-3.0f, -2.0f, 1.42f)), thru(V(0.88f, 0.44f, 0.16f), V(-1.72f, -1.6f, 1.3f)) };        // 没动的一截：正面、滑面
static const plane SEAT[] = { thru(V(0.22f, 1.0f, 0.22f), V(0.6f, -10.35f, 2.2f)), thru(V(-0.05f, 0.08f, 0.99f), V(0.0f, -11.8f, 2.86f)) };       // 滑下去那块坐在上头的石台
static float wander(v3 z) { return 0.34f * gn(V(z.y * 0.55f, z.z * 0.30f, 3.0f), 265) + 0.26f * (notches(z.y + 30.0f, 1.25f, 267) - 0.5f); }       // 滑面拐来拐去，不是尺子划的
static float form(v3 z) {
	const float k = 0.04f, bend = wander(z);
	float a = smax(out(z, KEPT[0]), out(z, KEPT[1]) + bend, k);
	// 滑下去的一大块：转过十二度的一个框
	const float c = std::cos(0.20f), s = std::sin(0.20f); const v3 o = V(1.2f, -4.6f, 0.6f), q = z - o; const v3 r = V(q.x * c + q.y * s, -q.x * s + q.y * c, q.z);
	const float belly = 1.05f + 0.50f * step01(1.0f, -3.6f, r.y) - 0.35f * step01(-3.2f, -5.0f, r.y) + 0.10f * gn(V(r.x * 0.4f, r.y * 0.35f, 0), 253) + 0.14f * (notches(r.x + 20.0f, 2.3f, 255) - 0.5f);
	float b = smax(r.z - belly, out(z, thru(V(-0.9136f, -0.4066f, 0.0f), V(-1.23f, -1.9f, 1.3f))) - bend + 0.10f * (notches(z.y + 9.0f, 1.7f, 251) - 0.5f), k);
	b = carve(b, smax(slit(z, V(1.05f, -4.0f, 1.5f), V(0.97f, 0.16f, 0.06f), 0.014f, 0.30f, 257), -5.7f - z.y, 0.02f), 0.02f);                      // 细的一道，断在半腰
	b = carve(b, slit(z, V(2.70f, -3.8f, 1.5f), V(0.95f, -0.20f, 0.08f), 0.060f * (z.y + 6.4f), 0.24f, 259), 0.02f);                              // 顶上张着口、越往下越合拢的一道
	b = carve(b, smax(slit(z, V(1.9f, -6.5f, 1.5f), V(-0.24f, 1.0f, 0.1f), 0.022f, 0.24f, 261), std::fmax(0.95f - z.x, z.x - 3.10f), 0.02f), 0.02f);      // 断在右头跟前，别通到边上：跟边上的缺口凑到一块像只眼睛
	const float seat = smax(out(z, SEAT[0]) + 0.16f * (notches(z.x + 21.0f, 2.1f, 263) - 0.5f), out(z, SEAT[1]) + 0.18f * (notches(z.x + 11.0f, 2.6f, 269) - 0.5f), k);
	float d = std::fmin(std::fmin(a, b), std::fmin(z.z - 0.10f, seat));
	return smax(d, ends(z, LEFT, RIGHT, 105), 0.03f);
}
static float broken(v3 p) {
	float g = std::fmin(std::fabs(ends(p, LEFT, RIGHT, 105)) + 0.15f, std::fabs(out(p, KEPT[1])) + 0.10f + 0.5f * sat(-2.5f - p.y));
	g = std::fmin(g, std::fabs(p.y - deck(p)) + 0.25f);
	const float quiet = step01(0.45f, 0.95f, std::sqrt((p.x - 4.05f) * (p.x - 4.05f) + (p.y + 6.05f) * (p.y + 6.05f)));
	return quiet * sat(step01(0.60f, 0.08f, g) + 0.30f * step01(0.20f, 0.42f, gn(p * V(0.5f, 0.7f, 0.5f) + V(4, 0, 9), 95)));
}
static const lumpq SMALL[] = { knock({{-1.30f, -1.98f, 1.28f}, {0.24f, 0.20f, 0.30f}, 0.5f, 0.1f, 0.3f, 77}), knock({{-0.98f, -2.92f, 1.36f}, {0.34f, 0.44f, 0.34f}, 0.9f, 0.2f, 0.4f, 79}), knock({{-0.42f, -3.92f, 1.40f}, {0.20f, 0.26f, 0.24f}, 0.3f, 0.1f, 0.2f, 83}), knock({{-1.9f, -9.72f, 2.42f}, {0.52f, 0.34f, 0.40f}, 0.2f, 0.1f, 0.3f, 89}), knock({{2.55f, -10.62f, 2.52f}, {0.36f, 0.24f, 0.32f}, -0.6f, 0.2f, 0.2f, 97}) };       // 卡在滑面和滑下去那块当中的
static float rubble(v3 p, v3 w) { float d = 9; for (const lumpq& q : SMALL) d = std::fmin(d, lump_d(w, q) + 0.02f * chips(p, 0.30f, 43)); return smax(d, (p.y - deck(p) - 0.02f) / 1.118f, 0.04f); }
#define MORE rubble
#include "rise_mid.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -4.9f, V(66.0f, 4.2f, 0), V(66.0f, 5.1f, 0), V(66.0f, 3.3f, 0), 9.0f, -90.0f, 1.15f, 0.70f, 0.24f); return c; }      // 横过来贴的一大片素面，左边一道深沟正好在没滑下去的那一截上
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, -50.0f, 0, 0, 0.8f, 0.3f); return c; }
#define FRESH(p) (step01(0.20f, 0.03f, std::fabs(out(p, KEPT[1]))) * step01(-0.8f, 0.1f, gn(p * 0.9f, 91)))
#include "rise_end.hpp"
