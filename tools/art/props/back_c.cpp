// 雾里的斜层崖（跟大竖褶一样，立在栈道、吊桥后头那层雾里，二十七米宽、二十一米高）：石层全往左下栽，三十来度，厚的一层五六米，薄的只有几十厘米，凹进去，黑成一道一道斜线；
// 厚层从当中断过几回，掉了几大块，留着一级一级的茬。别的几面都是竖的、横的，就这一面是斜的。明暗差半格以内，给人垫背，不许抢戏。
// 原点在正面底下正中：z = 0 是最靠前的层，往后最深两米。y 从 -9 到 12，上下都伸出画外。摆的时候前脸放在 z = -5.8，别让它投影子。
#include "core.hpp"
#define FLOOR_Y -9.0f
static const box BOX = {{-13.60f, -9.00f, -3.20f}, {13.60f, 12.00f, 0.55f}};
#include "cliff.hpp"
#include "scan.hpp"

static float ends(float x) { return 1.75f * step01(11.6f, 13.5f, std::fabs(x)); }      // 左右两头都收进去一米七，跟旁边一面在凹处叠着接
static const float CT = 0.838f, ST = 0.545f;                  // 三十三度，往左下栽
// 一层：底、顶在第几层，沿着层从哪儿到哪儿，前脸
struct sheet { float s0, s1, t0, t1, z; };
static const sheet LAYERS[] = {
	{-17.0f, -11.4f, -30, 30, -0.55f},
	{-10.7f, -5.2f, -30, -1.6f, -0.10f}, {-10.7f, -5.2f, -1.4f, 30, -0.80f},                                  // 断过一回，右边那截缩进去
	{-5.0f, -3.4f, -30, 3.0f, -1.00f}, {-4.3f, -3.0f, 3.3f, 30, -0.55f},
	{-2.7f, 3.7f, -30, -5.9f, -0.70f}, {-2.7f, 3.7f, -5.7f, 5.2f, 0.0f}, {-2.7f, 1.1f, 5.4f, 30, -0.35f}, {1.2f, 3.7f, 5.4f, 9.3f, -1.05f}, {1.2f, 3.7f, 9.5f, 30, -0.50f},      // 最厚的一层，断成几大块，右上角掉了一块
	{4.5f, 5.0f, 2.0f, 11.0f, -1.15f}, {4.3f, 7.0f, -30, 0.4f, -0.50f}, {5.4f, 7.0f, 0.7f, 30, -0.95f},
	{7.5f, 11.9f, -30, 2.6f, -0.05f}, {7.5f, 11.9f, 2.8f, 30, -0.75f}, {12.5f, 19.0f, -30, 30, -0.45f},
};
static float shelf(v3 p, float* back = nullptr) {
	const float bx = p.x + 0.35f * gn(V(p.x * 0.12f, p.y * 0.12f, 0), 3), by = p.y + 0.45f * gn(V(p.x * 0.10f, p.y * 0.14f, 5), 4), t = bx * CT + by * ST, s = by * CT - bx * ST - 0.0115f * sqr(t + 3.0f) + 0.55f * gn(V(t * 0.11f, 7, 0), 8);      // 整叠往下弯：左底下躺平，右上头翘起来
	float d = p.z + 1.75f + ends(p.x) * 0.3f; int i = 0;
	for (const sheet& a : LAYERS) {
		i++; const float mid = (s - 0.5f * (a.s0 + a.s1)) / (0.5f * (a.s1 - a.s0)), zf = a.z - ends(p.x) - 0.16f * mid * mid - 0.14f * std::fmax(-mid, 0.0f) + 0.22f * gn(V(t * 0.16f, s * 0.2f, i * 3.0f), 5);
		const float a0 = a.s0 + 0.16f * (notches(t + 60.0f, 2.3f, 20 + i) - 0.5f), a1 = a.s1 + 0.13f * (notches(t + 60.0f, 3.1f, 50 + i) - 0.5f);
		const float e0 = a.t0 + 0.55f * (notches(s + 40.0f, 1.3f, 80 + i) - 0.5f) + 0.22f * (s - a.s0), e1 = a.t1 + 0.55f * (notches(s + 40.0f, 1.5f, 80 + i) - 0.5f) + 0.22f * (s - a.s0) + 0.25f * (p.z - zf);
		const float q = smax(smax(smax(a0 - s, s - a1, 0.10f), smax(e0 - t, t - e1, 0.10f), 0.10f), p.z - zf, 0.14f);
		if (back && q < d) *back = a.z; d = std::fmin(d, q);
	}
	return d;
}
static float base(v3 p) { return shelf(warped(p, 2.4f, 0.10f, 1)) + 0.060f * chips(p * V(0.8f, 0.8f, 1.0f), 1.9f, 21) + 0.05f * fbm(p * V(0.6f, 0.6f, 0.7f), 3, 77); }
static float fresh(v3 p) { return 0.0f; }
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 1.5f, V(46.0f, 5.6f, 0), V(60.0f, 6.0f, 0), V(60.0f, 6.0f, 0), 9.0f, -33.0f, 1.80f, 0.60f, 0.32f); return c; }
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.20f;
	hew(BOX, {0.055f, 0.0280f, 1.6f, 60, 0.0014f, 0.200f, 2.0f}, base, [](v3 p, v3 n) { return 0.4f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.60f, 0.7f, 35.0f, 0.6f, 0.3f, 0.6f, 0.3f); return c; }
static const float TONE = 0.8f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define CALM 0.45f
static float depths(v3 p) { float z = -1.8f; shelf(p, &z); return mix(0.60f, 1.15f, sat((z + 1.3f) / 1.3f)) * (1.0f + 0.22f * gn(V(p.x * 0.2f, p.y * 0.2f, 3), 81)); }      // 凹进去的深、靠前的浅
#define SHADE(p) depths(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
