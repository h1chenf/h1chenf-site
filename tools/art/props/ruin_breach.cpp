// 乱石矮墙的塌口：田边、院子外头那种齐胸高的墙，石头不方不齐，一块挤着一块，顶上压着大石板。
// 右头本来就靠着一块挪不动的大石头垒的。当中让水泡松了脚，塌出一个豁口，石头朝前淌成一片舌头：地上的就是墙上少的那些。
// 塌口左边那块盖顶的石板悬着半截。前后两面都能看，两头能跟别的墙叠着接。
#include "core.hpp"
static const box BOX = {{-2.52f, -0.14f, -1.10f}, {2.56f, 1.62f, 1.75f}};
#ifndef CELL
#define CELL 0.0060f
#endif
#include "erode.hpp"
#include "rubble.hpp"

static float axis(float x) { return 0.075f * std::sin(x * 1.35f + 0.5f) - 0.03f; }                    // 墙不是一条直线
static float half(float y) { return 0.365f - 0.080f * sat(y / 1.3f); }                                 // 底下厚，上头薄
static float topline(float x) {
	float t = 1.20f + 0.05f * gn(V(x * 1.7f, 0.3f, 0.2f), 11);
	t = mix(t, 1.04f, step01(0.9f, 1.3f, x));                                                            // 右头矮一截
	return t - 1.25f * std::fmax(-1.72f - x, 0.0f) - 0.75f * std::fmax(x - 1.70f, 0.0f);                    // 两头塌下去
}
static float hollow(float x, float y) { return std::fabs(x - 0.42f - 0.10f * y) - (0.13f + 0.40f * y + 0.07f * gn(V(x * 3.0f, y * 3.0f, 0.5f), 12)); }      // 豁口：负的在里头
// 墙当中填的土：顶比石头矮一拃，到塌口和两头就塌下去
static float core(float x) { return std::fmin(topline(x) - 0.20f, std::fmax(std::fmin(2.4f * (x + 2.20f), 1.35f * (0.22f - x)), std::fmin(1.8f * (x - 1.05f), 1.3f * (2.42f - x)))); }
static const v3 ROCK = {1.36f, 0.24f, 0.04f}, ROCKR = {0.52f, 0.42f, 0.44f};
static bool rock(float x, float y, float k) { return sqr((x - ROCK.x) / (ROCKR.x * k)) + sqr((y - ROCK.y) / (ROCKR.y * k)) < 1.0f; }

static void lay() {
	auto keep = [](float x, float y, float h) { return y + 0.30f * h < topline(x) && x > -2.30f && x < 2.36f && !rock(x, y, 0.90f); };
	auto front = [](float x, float y) { return axis(x) + half(y); };
	auto back = [](float x, float y) { return axis(x) - half(y); };
	std::vector<cellstone> F = dry(-2.3f, 2.4f, 0.0f, 1.25f, keep, front, 1.0f, 0.215f, 2301), B = dry(-2.3f, 2.4f, 0.0f, 1.25f, keep, back, -1.0f, 0.205f, 2417);
	pins(F, keep, front, 1.0f, 0.13f, 610); pins(B, keep, back, -1.0f, 0.10f, 620);
	// 当中的土芯：样子在 soil() 里，这几块只在滚石头的时候替它挡着
	for (float x = -1.95f; x < 0.0f; x += 0.40f) guard(V(x, -0.2f, axis(x + 0.2f) - 0.11f), V(x + 0.40f, core(x + 0.2f) - 0.06f, axis(x + 0.2f) + 0.11f));
	guard(V(1.62f, -0.2f, axis(1.9f) - 0.11f), V(2.15f, core(1.88f) - 0.06f, axis(1.9f) + 0.11f));
	hearting(-1.95f, -0.05f, 1.00f, 1.10f, axis(-1.0f), 0.22f, 26, 700, 0.085f);
	hearting(-0.25f, 0.12f, 0.30f, 1.00f, axis(0.0f), 0.22f, 16, 720, 0.085f);
	hearting(1.40f, 2.10f, 0.74f, 0.84f, axis(1.8f), 0.18f, 12, 730, 0.075f);
	// 右头那块挪不动的大石头，墙是靠着它垒的
	crag(ROCK, ROCKR, {{V(-0.34f, 0.92f, 0.16f), 0.36f}, {V(0.20f, 0.96f, 0.0f), 0.40f}, {V(-0.93f, 0.24f, 0.28f), 0.42f}, {V(0.98f, 0.10f, 0.05f), 0.50f}, {V(-0.18f, 0.12f, 1.0f), 0.40f}, {V(0.60f, 0.16f, 0.76f), 0.45f}, {V(0.05f, 0.12f, -1.0f), 0.40f}, {V(0, -1, 0), 0.45f}}, 88);
	// 盖顶的石板：剩四块，都让它自己坐实；塌口边上那块悬着半截
	freed(flag(V(-1.50f, 1.33f, axis(-1.50f) + 0.02f), 0.27f, 0.36f, 0.120f, 901, 12.0f, 1.5f, 5.0f));
	freed(flag(V(-0.98f, 1.33f, axis(-0.98f) - 0.03f), 0.21f, 0.31f, 0.075f, 902, -8.0f, -2.0f, -1.5f));
	freed(flag(V(-0.30f, 1.36f, axis(-0.30f) + 0.03f), 0.45f, 0.35f, 0.130f, 903, 7.0f, 1.5f, 1.0f)).tone = 1.0f;                       // 这一件的脸：迎着光，比别的石头亮半档
	// 塌口里的拿出来，让它们真的倒下去：前排往前倒，后排多半也往前，少几块往后；紧挨着的只松开，自己站得住就站着
	for (ash& s : STONES) if (s.kind == 3 && !s.loose && s.at.y > -0.05f && s.seed != 88) {
		const float h = hollow(s.at.x, s.at.y);
		if (h > 0.12f && s.at.x < 2.10f && s.at.x > -2.05f && s.at.y < topline(s.at.x) - 0.17f) continue;
		freed(s);
		if (h < 0.02f) s.kick = V(0.35f * (rnd1(s.seed, 51) - 0.35f), 0.0f, (rnd1(s.seed, 52) < 0.80f ? 1.0f : -0.8f) * (0.25f + 0.75f * sat(s.at.y)));
	}
	{ ash& s = flag(V(0.52f, 1.42f, 0.16f), 0.39f, 0.33f, 0.100f, 904, 20.0f, 10.0f, -6.0f); freed(s); s.kick = V(0.1f, 0, 0.9f); }
	{ ash& s = flag(V(1.02f, 1.55f, 0.02f), 0.25f, 0.29f, 0.085f, 905, -30.0f, 6.0f, -10.0f); freed(s); s.kick = V(-0.2f, 0, 0.5f); }
#ifndef UNSETTLED
	#include "settled/ruin_breach.inc"
#endif
	STONES[143].at.y -= 9.0f;                                                                              // 右边大石头肩上那一小块，看着像个小人儿，不要
	lump(V(1.485f, 0.850f, -0.02f), V(0.062f, 0.046f, 0.060f), 5941, 25.0f).mud = 0;                       // 右边那截墙头上还有一个针眼大的透光，拿碎石头塞上
}
static float soil(v3 p) {
	if (p.y > 1.30f) return 9.0f;
	static const float M[][5] = {
		{-1.70f, 0.08f, 0.88f, 0.66f, 0.085f}, {-0.70f, 0.02f, 0.90f, 0.62f, 0.060f}, { 0.46f, 0.10f, 0.66f, 0.70f, 0.170f},
		{ 0.62f, 0.72f, 0.82f, 0.62f, 0.070f}, { 1.45f, 0.10f, 0.80f, 0.72f, 0.080f}, { 2.05f, 0.00f, 0.60f, 0.62f, 0.060f},
	};
	float d = mound(p, M), z = p.z - axis(p.x);
	if (p.x > -2.4f && p.x < 2.5f && std::fabs(z) < 0.45f) {
		float w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67);
		d = smin(d, smax((std::fabs(z) - 0.200f + 0.085f * p.y + w) * 0.95f, (p.y - core(p.x) + 2.0f * w) * 0.58f, 0.05f), 0.06f);
	}
	return d;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 1.52f, 0.040f, 0.9f, 141}};
static const seam SEAM[] = {{0.00f, 0.014f, 0.015f, 171}, {0.55f, 0.011f, 0.012f, 177}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define RETONE {903, 0.84f}                              // 盖顶那块大石板是这一件的脸：比别的石头亮半档，但不过 6.5
#include "masonry_skin.hpp"
