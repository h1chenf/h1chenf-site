// 雾里的大竖褶（栈道、石层后头那道崖，二十七米宽、二十一米高）：离镜头四米半往后，整面化在雾里，只剩七道三到五米宽的大褶，一道深一道浅，
// 往右歪着一点，有的走到半腰就平下去、让旁边一道接过去。褶都是缓的，没有尖棱，逆光擦不出白线。明暗差半格以内，是给人垫背的，不许抢戏。
// 原点在正面底下正中：z = 0 是最靠前的褶，往后最深两米。y 从 -9 到 12，上下都伸出画外；左右两头都收在谷里，跟旁边一块在谷里叠着接。摆的时候前脸放在 z = -5.8，别让它投影子（会把逆光全挡掉）。
#include "core.hpp"
#define FLOOR_Y -9.0f
static const box BOX = {{-13.60f, -9.00f, -3.20f}, {13.60f, 12.00f, 0.55f}};
#include "cliff.hpp"
#include "scan.hpp"

// 每道褶：左边的谷在哪儿、脊在哪儿、脊多靠前（米）。脊偏右：左边一面长而缓，右边一面短
static const int FOLDS = 8;
static const float FOLD[FOLDS][3] = { {-15.2f, -13.0f, -0.6f}, {-12.1f, -9.55f, -0.15f}, {-8.75f, -6.60f, -0.75f}, {-5.70f, -2.10f, 0.0f}, {-1.05f, 0.95f, -0.70f}, {2.00f, 5.05f, -0.10f}, {6.20f, 8.15f, -0.55f}, {9.30f, 12.3f, -0.20f} };
static float swell(float x, float y, float* mid = nullptr) {    // 面在哪儿（z）；mid = 在褶的哪儿：0 谷里，1 脊上
	float u = x + 0.085f * y + 0.85f * gn(V(x * 0.15f, y * 0.13f, 0), 3) + 0.24f * gn(V(x * 0.55f, y * 0.33f, 0), 4);
	for (int i = 0; i < FOLDS; i++) {
		const float b = i + 1 < FOLDS ? FOLD[i + 1][0] : 13.9f; if (u >= b && i + 1 < FOLDS) continue;
		const float a = FOLD[i][0], r = FOLD[i][1], low = step01(0.10f, -0.32f, gn(V(i * 7.7f, y * 0.115f, 0), 6)), top = FOLD[i][2] - 1.0f * low, da = -1.75f - 0.25f * rnd1(i, 5), db = -1.75f - 0.25f * rnd1(i + 1, 5);
		const float up = u < r ? std::pow(sat((u - a) / (r - a)), 0.80f) * 0.55f + 0.45f * step01(a, r, u) : 1 - step01(r, b, u);
		if (mid) *mid = up * (1 - 0.6f * low);
		return u < r ? mix(da, top, up) : mix(db, top, up);
	}
	return -1.8f;
}
static float base(v3 p) {
	float z = swell(p.x, p.y);
	z += 0.30f * gn(V(p.x * 0.42f, p.y * 0.20f, 1), 7) + 0.10f * gn(V(p.x * 1.5f, p.y * 0.30f, 2), 9);                         // 褶里再套小褶，都是竖的
	float y = p.y + 0.16f * p.x + 0.35f * gn(V(p.x * 0.25f, p.y * 0.3f, 4), 13); int i = (int)std::floor(y / 2.7f + 20); float f = y / 2.7f + 20 - i;       // 隔两三米一道层，上头那层比下头的缩进去一点
	z += 0.09f * (rnd1(i, 17) - 0.5f) * 2 * step01(0.0f, 0.12f, f) + 0.09f * (rnd1(i - 1, 17) - 0.5f) * 2 * step01(0.12f, 0.0f, f);
	float d = (p.z - z) * 0.80f;
	d += 0.060f * chips(p * V(1.0f, 0.42f, 1.0f), 1.9f, 21) + 0.05f * fbm(p * V(0.7f, 0.45f, 0.7f), 3, 77);
	return d;
}
static float fresh(v3 p) { return 0.0f; }
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 1.5f, V(73.0f, 6.4f, 0), V(60.0f, 6.0f, 0), V(60.0f, 6.0f, 0), 9.0f, 5.0f, 1.90f, 0.55f, 0.35f); return c; }
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.20f;
	hew(BOX, {0.055f, 0.0280f, 1.6f, 60, 0.0014f, 0.200f, 2.0f}, base, [](v3 p, v3 n) { return 0.5f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.60f, 0.7f, 15.0f, 0.2f, 0.5f, 0.6f, 0.3f); return c; }
static const float TONE = 0.8f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define CALM 0.45f
static float folds(v3 p) { float m = 0; swell(p.x, p.y, &m); return mix(0.62f, 1.18f, m) * (1.0f + 0.25f * gn(V(p.x * 0.5f, p.y * 0.12f, 3), 81)); }      // 谷里深、脊上浅：隔着雾还得看得见是一道一道的
#define SHADE(p) folds(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
