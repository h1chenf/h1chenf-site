// 栈道后头的石层之三（八米宽）：竖着裂的。别的几段全是一层一层横着，这一段的层是立起来的，都往左歪十来度：最左边宽宽一整条，中间一条窄的，右边一条不宽不窄的，当中的黑缝里夹着几片薄的。
// 最宽的是最窄的三倍；宽的那条右下揭掉一大层皮，窄的那条横着断过一回，右边那条崩掉了右上角。底边从左到右往上收，不是一排牙。
// 缝开在哪儿照那段真崖（coastal_cliff_02 二十七米到三十一米）上的裂缝来。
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
	{-3.30f, 3.30f, -1.92f, -0.20f, -1.78f, 0.20f, 0.10f, 0.2f, 0.2f, 0.050f, 0, 0},                 // 竖缝后头垫实，不然看得穿
	{2.30f, 3.30f, -0.02f, 0.20f, -1.38f, 0.5f, 0.6f, 0.4f, 0.4f, 0.030f, -0.05f, 0.06f},            // 顶上还压着薄薄一片，断开那条平线
};
static const bite GONE[] = { {{0, 40.0f, 0}, {0.1f, 0.1f, 0.1f}, 0, 0} };
static const int SEED = 131;
#define SOLID
// 立着的石层：宽的一整条，缝里夹几片薄的，窄的一条，再几片薄的，最右边不宽不窄的一条。都往左歪十度。缝开在哪儿照那段真崖上的裂缝来，起伏跟大形合得上
static float stair(float x, float wide, int seed) { float c = x / wide + 0.4f * gn(V(x * 0.7f, 0, 0), seed), f = std::floor(c); const int i = (int)f; c -= f; return mix(rnd1(i, seed), rnd1(i + 1, seed), step01(0.86f, 1.0f, c)) * 2 - 1; }      // 断面走着走着错一小级
struct post { float x0, x1, top, bot, z, lean, skew0, skew1, rise, tilt; };      // 左右（y = -1.2 那儿）、顶、底、前脸、往左歪多少、左右断面斜着进去多少、底边每往右一米高多少、顶边每往右一米低多少
static float plank(v3 p, const post& b, int i, float k) {
	const float s = p.y + 1.2f, x = p.x + b.lean * s + 0.045f * gn(V(i * 7.0f, p.y * 0.8f, p.z * 0.6f), 313) + 0.018f * stair(p.y + 0.3f * p.z, 0.55f, 330 + i), u = x - 0.5f * (b.x0 + b.x1), in = std::fmax(b.z - p.z, 0.0f);
	const float l = (b.x0 - x - b.skew0 * in) / std::sqrt(1 + b.skew0 * b.skew0), r = (x - b.x1 - b.skew1 * in) / std::sqrt(1 + b.skew1 * b.skew1), up = p.y - b.top + b.tilt * u - 0.26f * (p.z + 1.30f) - 0.03f * stair(x + 0.3f * p.z, 0.6f, 340 + i), low = b.bot + b.rise * u + 0.30f * in + 0.05f * stair(x - 0.4f * p.z, 0.45f, 350 + i) - p.y;
	return smax(smax(l, r, k), smax(up, low / std::sqrt(1 + b.rise * b.rise), k), k);      // 前脸另算
}
static float cutby(v3 p, v3 at, v3 n) { return dot(p - at, norm(n)); }                    // 一刀：法线那边的去掉
static float posts(v3 p) {
	float d = 9;
	{	// 宽的一整条：前脸一道斜棱分两面，右下揭掉一大层，留一道斜茬；右下角断掉
		const post b = {-3.72f, -0.70f, 0.03f, -2.92f, -1.15f, 0.17f, 0.10f, 0.34f, 0.10f, 0.07f};
		const float u = p.x + 2.2f, crest = u - 0.55f * (p.y + 1.2f) + 0.10f * gn(V(p.x, p.y, 3) * 0.8f, 361), face = p.z - b.z + 0.10f * std::fmax(crest, 0.0f) + 0.05f * std::fmax(-crest, 0.0f) - 0.04f * gn(V(p.x * 0.5f, p.y * 0.5f, 1), 362);
		const float scar = std::fmin(-(p.y + 1.52f + 0.50f * u + 0.10f * gn(V(p.x * 1.4f, p.y * 1.4f, 5), 363)), u + 0.75f + 0.3f * (p.y + 2.0f));      // 揭掉的那一片，正的在里头
		float f = std::fmax(face, std::fmin(face + 0.10f, scar * 0.9f));
		float q = smax(plank(p, b, 1, 0.025f), f, 0.03f);
		q = smax(q, cutby(p, V(-1.10f, -2.42f, -1.2f), V(0.75f, -0.62f, 0.25f)), 0.03f);
		d = std::fmin(d, q);
	}
	{	// 缝里两片薄的，一片长一片短
		const post b[2] = {{-0.66f, -0.30f, -0.24f, -1.72f, -1.50f, 0.15f, 0.0f, 0.0f, 0.5f, 0.3f}, {-0.27f, -0.03f, -0.12f, -1.98f, -1.41f, 0.17f, 0.0f, 0.2f, -0.6f, 0.2f}};
		for (int i = 0; i < 2; i++) d = std::fmin(d, smax(plank(p, b[i], 11 + i, 0.012f), p.z - b[i].z, 0.015f));
	}
	{	// 窄的一条：横着断过一回，上半截往里缩一拃
		const post b = {-0.02f, 0.90f, -0.10f, -2.26f, -1.27f, 0.155f, 0.08f, 0.30f, -0.24f, 0.10f};
		const float joint = p.y + 0.98f - 0.32f * (p.x - 0.4f), z = p.z - b.z + 0.06f * (p.x - 0.4f);
		float q = smax(plank(p, b, 2, 0.022f), z + 0.075f * step01(-0.012f, 0.012f, joint), 0.028f);
		d = std::fmin(d, q);
	}
	{	// 这边一片薄的，再过去就是黑的
		const post b[1] = {{0.96f, 1.26f, -0.20f, -1.94f, -1.46f, 0.15f, 0.0f, 0.2f, -0.5f, 0.2f}};
		for (int i = 0; i < 1; i++) d = std::fmin(d, smax(plank(p, b[i], 21 + i, 0.012f), p.z - b[i].z, 0.015f));
	}
	{	// 右边不宽不窄的一条：右上角崩掉一大块，断口朝右朝上，接得着光
		const post b = {1.42f, 3.74f, 0.0f, -2.46f, -1.20f, 0.16f, 0.06f, 0.34f, 0.20f, 0.05f};
		const float u = p.x - 2.5f, face = p.z - b.z + 0.07f * std::fmax(u + 0.45f * (p.y + 1.0f), 0.0f) + 0.04f * std::fmax(-u, 0.0f) - 0.04f * gn(V(p.x * 0.6f, p.y * 0.6f, 9), 364);
		float q = smax(plank(p, b, 3, 0.025f), face, 0.03f);
		q = smax(q, cutby(p, V(3.42f, -0.42f, -1.2f), V(0.86f, 0.46f, 0.24f)), 0.02f); q = smax(q, cutby(p, V(3.10f, -2.06f, -1.2f), V(0.62f, -0.74f, 0.2f)), 0.03f);
		d = std::fmin(d, q);
	}
	return d;
}
#define MORE posts
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", -1.2f, V(27.6f, 4.6f, 0), V(12.0f, 5.0f, 0), V(24.0f, 5.0f, 0), 6.0f, -13.0f, 0.95f, 0.75f, 0.15f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.20f, 1.0f, 95.0f, 0.3f, 1.1f, 0.8f, 0.3f); return c; }
#include "ledge_end.hpp"
