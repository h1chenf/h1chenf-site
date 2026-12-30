// 让土顶歪了的墙：挡土的矮墙，后头填着土。雨水灌进去，土胀了，把左边这一大截整个往前顶：墙肚子拱出来，墙头往镜头这边栽，墙脚陷进软泥里，一溜往右斜下去；
// 右头那一小截没动，还平平地站着，两截当中撕开一道口子，泥从口子里挤出来，在墙脚淌成一摊。
// 压顶的大石板跟着栽，看得见朝天的那一面，光正好扫着；一块已经翻下来，头朝下靠在墙脚。
// 左右两头都是断头，能接别的墙；背面是一面土坡，不到墙高，从前头看不见。
#include "core.hpp"
static const box BOX = {{-2.24f, -0.14f, -1.22f}, {2.24f, 1.62f, 1.46f}};
#ifndef CELL
#define CELL 0.0062f
#endif
#include "erode.hpp"
#include "rubble.hpp"

static const float YAW = -14.0f, TEAR = 0.98f;                                                         // 整个转多少度；撕开的口子在哪个 x
static const v3 AT = {0.0f, 0.0f, -0.05f};
static float topline(float x) { return x > TEAR ? 1.10f - 0.95f * std::fmax(x - 1.34f, 0.0f) + 0.05f * gn(V(x * 2.1f, 0.3f, 0.2f), 12) : 1.17f + 0.06f * gn(V(x * 1.9f, 0.3f, 0.2f), 11) - 0.80f * std::fmax(-1.12f - x, 0.0f); }
static float bow(float x) { return x > TEAR ? 0.0f : 0.24f * std::exp(-sqr((x - 0.05f) / 0.88f)); }      // 当中往前拱出去多少
static float tilt(float x) { return x > TEAR ? 1.0f : 6.0f + 15.0f * std::exp(-sqr((x - 0.15f) / 1.05f)); }      // 往前栽多少度
static const float SINK = 6.0f;                                                                        // 左边那一截整个往右斜多少度
static const v3 PIVOT = {-1.55f, 0.0f, 0.0f};
static float half(float y) { return 0.27f - 0.05f * sat(y / 1.2f); }
// 直着垒好的墙，照上头几样顶歪：先绕着墙脚往前倒，再往前拱，再一起往右斜
static void push(ash& s) {
	const float x = s.at.x;
	if (x > TEAR) return;
	swing(s, V(x, 0.02f, 0.10f), 0, tilt(x), 0, V(0, 0, bow(x)));
	swing(s, PIVOT, 0, 0, -SINK, V(0, 0, 0));
}
static void lay() {
	auto keep = [](float x, float y, float h) { return y + 0.28f * h < topline(x) && x > -1.98f && x < 1.92f && std::fabs(x - TEAR) > 0.09f; };
	auto front = [](float, float y) { return half(y); };
	auto back = [](float, float y) { return -half(y); };
	std::vector<cellstone> F = dry(-1.95f, 1.92f, 0.0f, 1.18f, keep, front, 1.0f, 0.200f, 8811);
	pins(F, keep, front, 1.0f, 0.11f, 880);
	dry(-1.95f, 1.92f, 0.45f, 1.18f, keep, back, -1.0f, 0.190f, 8907);
	for (ash& s : STONES) push(s);
	// 顶上一溜大石板压着，当中缺两块
	float x = -1.28f;
	for (int i = 0; i < 12 && x < 0.72f; i++) {
		const float w = 0.18f + 0.14f * rnd1(i, 8821), t = 0.060f + 0.040f * rnd1(i, 8822), c = x + w;
		if (std::fabs(c + 0.42f) > 0.24f) { ash& s = flag(V(c, topline(c) + 0.075f, 0.02f), w, 0.27f + 0.06f * rnd1(i, 8823), t, 8830 + i, 14.0f * (rnd1(i, 8824) - 0.5f), 4.0f * rnd1(i, 8825), 5.0f * (rnd1(i, 8826) - 0.5f)); push(s); }
		x += 2 * w + 0.03f;
	}
	flag(V(1.33f, 1.050f, 0.01f), 0.250f, 0.27f, 0.085f, 8851, 6.0f, 1.0f, -2.0f);                                 // 没动的那一截，压顶石还平着
	// 两头没咬住的、顶上松的放开；墙当中鼓得最厉害的地方掉了几块
	for (ash& s : STONES) {
		if (s.kind != 3 || s.at.y < 0.08f) continue;
		const float end = std::fmin(s.at.x + 1.98f, 1.92f - s.at.x), y = s.at.y;
		const bool burst = s.at.z > 0.10f && s.at.x < TEAR && std::hypot((s.at.x - 0.80f) / 0.20f, (y - 0.55f) / 0.24f) < 1.0f;
		if (end < 0.16f + 0.12f * rnd1(s.seed, 48) || burst) { freed(s); s.kick = burst ? V(0.20f * (rnd1(s.seed, 51) - 0.5f), 0, 0.9f + 0.5f * rnd1(s.seed, 52)) : V(s.at.x > 0 ? 0.3f : -0.3f, 0, 0.3f * rnd1(s.seed, 52)); }
	}
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.45f + 0.09f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.2f + 0.45f * rnd1(i, seed + 3)), r * (0.58f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(9, 0.35f, 1.40f, 0.66f, 1.02f, 0.135f, 8860);
	drop(6, -1.95f, -1.35f, 0.10f, 0.55f, 0.150f, 8880);
	// 栽下来的那块压顶石：头朝下靠在墙脚
	flag(V(-0.47f, 0.27f, 0.86f), 0.30f, 0.225f, 0.085f, 8941, 12.0f, -58.0f, 9.0f).mud = 0;
	guard(V(-1.70f, -0.2f, -0.9f), V(1.55f, 0.90f, 0.0f));
	for (ash& s : STONES) swing(s, V(0, 0, 0), YAW, 0, 0, AT);
#ifndef UNSETTLED
	#include "settled/ruin_slip.inc"
#endif
}
static float soil(v3 p) {
	const v3 q = roty(p - AT, YAW * 0.01745329f);                                                       // 转回墙自己的方向
	static const float M[][5] = {{-0.35f, 0.52f, 0.95f, 0.50f, 0.065f}, {-1.50f, 0.25f, 0.60f, 0.46f, 0.055f}, {1.12f, 0.50f, 0.52f, 0.50f, 0.150f}, {1.55f, 0.15f, 0.55f, 0.46f, 0.060f}};
	const float w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67);
	float d = mound(q, M);
	// 墙后头填的土：到墙背为止，跟着墙一起往前栽、往右斜；两头、背后斜下去
	const bool moved = q.x < TEAR + 0.05f;
	const float r = SINK * 0.01745329f, cr = std::cos(r), sr = std::sin(r), ex = q.x - PIVOT.x, X = moved ? PIVOT.x + cr * ex - sr * q.y : q.x, y = moved ? sr * ex + cr * q.y : q.y;
	const float z = q.z - bow(X) - (y - 0.02f) * std::tan(tilt(X) * 0.01745329f);
	const float top = topline(X) - 0.10f - 0.42f * std::exp(-sqr((q.x - TEAR + 0.03f) / 0.20f)) - 0.75f * std::fmax(-q.z - 0.42f, 0.0f) - 0.9f * std::fmax(-1.45f - q.x, 0.0f) - 1.1f * std::fmax(q.x - 1.35f, 0.0f);
	d = smin(d, smax((y - top + w) * 0.70f, (z - 0.02f + 0.5f * w) * 0.80f, 0.05f), 0.05f);
	// 口子里挤出来的泥
	d = smin(d, smax(std::hypot((q.x - TEAR + 0.02f) * 1.25f, (q.z - 0.16f) * 0.62f) - 0.125f + 0.05f * q.y + w, q.y - 0.66f + 0.9f * std::fmax(q.z - 0.10f, 0.0f) + w, 0.05f) * 0.75f, 0.08f);
	return std::fmax(d, -p.z - 1.17f);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define DULL {8833, 0.45f}
#include "masonry_skin.hpp"
