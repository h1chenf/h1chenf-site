// 碎石堆：左边那道乱石墙横着断了，看得见墙里头：左排还站着，右排整片朝右倒下来，淌成一摊；大块滚得最远。
// 压在墙顶上的那根长条石头朝下栽进石堆里，尾巴还翘在半空、朝着断墙，朝天的那一面正好迎着光。
#include "core.hpp"
static const box BOX = {{-1.62f, -0.14f, -1.25f}, {2.24f, 1.78f, 1.25f}};
#ifndef CELL
#define CELL 0.0055f
#endif
#include "erode.hpp"
#include "rubble.hpp"

static const float WX = -0.92f, H = 0.43f;                                                            // 断墙站在哪儿（墙顺着前后走）、半截厚
static float topline(float u) { return 1.10f - 0.50f * std::fmax(u + 0.10f, 0.0f) - 0.35f * std::fmax(-0.55f - u, 0.0f) + 0.07f * gn(V(u * 2.3f, 0.3f, 0.2f), 11); }      // u 是墙自己的长：往镜头这头矮下来
static void lay() {
	// 先照平常砌：墙顺着 x 走，朝 z 正的那排是右排；砌完整个转过来
	auto keep = [](float u, float y, float h) { return y + 0.2f * h < 1.85f && u > -1.05f && u < 0.66f; };
	auto front = [&](float, float y) { return H - 0.06f * y; };
	auto back = [&](float, float y) { return -H + 0.06f * y; };
	std::vector<cellstone> F = dry(-1.05f, 0.66f, 0.0f, 1.85f, keep, front, 1.0f, 0.190f, 3307), B = dry(-1.05f, 0.66f, 0.0f, 1.85f, keep, back, -1.0f, 0.205f, 3412);
	hearting(-0.9f, 0.5f, 0.30f, 1.5f, 0, 0.16f, 60, 3700, 0.085f);
	shove(0, V(0, 0, 0), -90.0f, 0, 0, V(WX, 0, 0));                                                     // 右排朝右
	for (ash& s : STONES) {
		if (s.at.y < -0.05f) continue;
		const float u = -s.at.z, x = s.at.x - WX, up = topline(u);
		const bool stand = x < -0.05f ? s.at.y < up : s.at.y < 0.56f * up - 0.30f * std::fmax(u + 0.3f, 0.0f);      // 左排站到一人腰高，右排只剩底下两三块
		if (stand && s.at.y < up - 0.16f) continue;
		freed(s);
		if (!stand) s.kick = V((0.15f + 0.62f * s.at.y) * (0.7f + 0.6f * rnd1(s.seed, 51)), 0.0f, 0.35f * (rnd1(s.seed, 52) - 0.45f));
	}
	// 墙顶上的长条石：头朝右下栽进去，露出来一米多；压在它下头的石板滑到右边；最大的一块滚到最外头，半埋着
	beam(V(0.92f, 0.14f, 0.24f), V(-0.10f, 1.58f, 0.02f), 0.128f, 0.105f, 3811, 27.0f).grime = 0.30f;                      // 朝天的那一面是这件的脸，留干净
	flag(V(0.98f, 0.33f, 0.34f), 0.40f, 0.31f, 0.095f, 3805, -20.0f, 10.0f, -24.0f);
	crag(V(0.34f, 0.12f, -0.02f), V(0.30f, 0.20f, 0.28f), {{V(0.2f, 1, 0.1f), 0.17f}, {V(-0.1f, -1, 0), 0.16f}, {V(1, 0.2f, 0.2f), 0.27f}, {V(-1, 0.1f, 0.3f), 0.28f}, {V(0, 0.1f, 1), 0.24f}, {V(0.1f, 0, -1), 0.24f}}, 3801, 24.0f);
	crag(V(1.50f, 0.15f, 0.12f), V(0.36f, 0.27f, 0.29f), {{V(0.30f, 0.94f, 0.1f), 0.23f}, {V(-0.55f, 0.80f, 0.1f), 0.27f}, {V(-0.1f, -1, 0), 0.24f}, {V(1, 0.15f, 0.2f), 0.33f}, {V(-1, 0.1f, 0.3f), 0.32f}, {V(0.1f, 0.1f, 1), 0.27f}, {V(0.1f, 0, -1), 0.27f}}, 3802, -24.0f, 4.0f, -11.0f).grime = 0.45f;
	freed(flag(V(-0.20f, 1.50f, -0.42f), 0.36f, 0.27f, 0.085f, 3806, -25.0f, 6.0f, -28.0f)).kick = V(0.5f, 0, -0.1f);
	for (int i = 0; i < 34; i++) {
		float r = 0.040f + 0.060f * sqr(rnd1(i, 71));
		falling(V(-0.30f + 1.7f * rnd1(i, 72), 1.90f + 0.09f * i, -0.70f + 1.40f * rnd1(i, 73)), V(r * 1.35f, r * 0.85f, r), 3900 + i, 360 * rnd1(i, 74), 60 * rnd1(i, 75), 0);
	}
	guard(V(WX - 0.12f, -0.2f, -0.62f), V(WX + 0.10f, 0.66f, 0.70f));
	guard(V(-0.72f, -0.46f, -0.66f), V(0.60f, 0.12f, 0.66f), -15.0f);                                     // 底下的土坡
#ifndef UNSETTLED
	#include "settled/ruin_heap.inc"
	for (ash& s : STONES) if (s.loose == 11) swing(s, s.at, 0.0f, -10.0f, 36.0f, V(-0.03f, -0.055f, 0.0f));      // 滚到最前头立住的那块方石头，推倒它：直直立着像块碑
	for (ash& s : STONES) {                                                                             // 断墙最上头：拿掉一块，剩下那块往右错开半块、歪过去，不然两块正正叠着像人垒的石塔
		if (s.loose == 56) s.at.y = -9.0f;
		if (s.loose == 45) swing(s, s.at, -8.0f, 2.0f, -13.0f, V(0.17f, -0.045f, 0.10f));
	}
#endif
	// 断墙脚下靠着几块：底下那块比上头的缩进去一拃，光着看像整面墙悬在黑影子上
	lump(V(-1.04f, 0.050f, 1.085f), V(0.215f, 0.088f, 0.120f), 3877, 9.0f, 12.0f, -13.0f).mud = 0;
	lump(V(-1.33f, 0.030f, 1.060f), V(0.115f, 0.075f, 0.095f), 3872, 60.0f, 0.0f, 14.0f).mud = 0;
	lump(V(-0.73f, 0.040f, 1.040f), V(0.125f, 0.085f, 0.100f), 3873, -34.0f, 10.0f, 7.0f).mud = 0;
}
static float soil(v3 p) {
	if (p.y > 1.0f) return 9.0f;
	static const float M[][5] = {
		{-0.95f, 0.02f, 0.60f, 1.00f, 0.130f}, {-0.40f, 0.02f, 0.70f, 0.84f, 0.330f}, { 0.30f, 0.06f, 0.80f, 0.78f, 0.160f}, { 1.10f, 0.04f, 0.80f, 0.72f, 0.050f},
	};
	float d = mound(p, M), x = p.x - WX;
	if (std::fabs(x) < 0.6f) {                                                                         // 断墙里头的土芯
		float w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67), up = topline(-p.z) - 0.24f - 0.9f * std::fmax(p.z - 0.55f, 0.0f) * 2.0f - 1.6f * std::fmax(-0.95f - p.z, 0.0f);
		d = smin(d, smax((std::fabs(x) - 0.215f + 0.07f * p.y + w) * 0.95f, (p.y - up + 1.5f * std::fmax(x + 0.06f, 0.0f) + 2.0f * w) * 0.60f, 0.05f), 0.08f);
	}
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RETONE {3811, 0.56f}, {3802, 0.85f}
#include "masonry_skin.hpp"
