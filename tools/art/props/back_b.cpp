// 雾里的崩口崖（跟大竖褶一样，立在栈道、吊桥后头那层雾里，二十七米宽、二十一米高）：右上一大半整个垮下去过，只剩左下一道厚厚的山肩，两大级往右下退；
// 垮掉的那片是几个大平面，新茬，靠上还悬着一截没掉下来的；右底下是塌下来的一摊大石头，叫雾埋着半截。明暗差半格以内，给人垫背，不许抢戏。
// 原点在正面底下正中：z = 0 是最靠前的面，往后最深两米多。y 从 -9 到 12，上下都伸出画外。摆的时候前脸放在 z = -5.8，别让它投影子。
#include "core.hpp"
#define FLOOR_Y -9.0f
static const box BOX = {{-13.60f, -9.00f, -3.60f}, {13.60f, 12.00f, 0.55f}};
#include "cliff.hpp"
#include "scan.hpp"

static float ends(float x) { return 1.75f * step01(11.6f, 13.5f, std::fabs(x)); }      // 左右两头都收进去一米七，跟旁边一面在凹处叠着接
static float cut(v3 p, v3 at, v3 n) { return dot(p - at, norm(n)); }
// 垮掉的那片的边：从左上往右下退，两大级，底下那级长
static float brink(float y) { static const float Q[][2] = {{13.0f, -9.4f}, {7.3f, -8.0f}, {6.5f, -4.0f}, {0.4f, -1.9f}, {-0.6f, 3.9f}, {-10.0f, 7.0f}}; for (int i = 0; i < 5; i++) if (y > Q[i + 1][0]) return mix(Q[i + 1][1], Q[i][1], (y - Q[i + 1][0]) / (Q[i][0] - Q[i + 1][0])) + 0.7f * (notches(y + 40.0f, 1.45f, 29) - 0.5f); return 7.0f; }
// 塌下来的大石头：最大的比最小的大三倍多
static const chunk FELL[] = { {6.4f, -6.2f, -1.55f, 1.75f, 1.10f, 1.0f, 0.5f, 0.2f, 0.42f}, {9.6f, -6.3f, -1.80f, 1.30f, 0.80f, 0.9f, -0.6f, -0.1f, -0.30f}, {3.5f, -7.9f, -1.35f, 1.20f, 0.75f, 0.9f, 0.9f, 0.3f, -0.22f}, {8.8f, -7.7f, -1.00f, 1.55f, 0.95f, 0.8f, 0.2f, -0.2f, 0.16f}, {11.9f, -7.0f, -1.35f, 0.85f, 1.05f, 0.8f, 1.2f, 0.2f, 0.55f}, {4.9f, -4.7f, -2.05f, 0.65f, 0.45f, 0.6f, 0.4f, 0.1f, -0.5f}, {7.7f, -3.8f, -2.05f, 0.55f, 0.40f, 0.5f, 1.0f, 0.3f, 0.3f}, {11.8f, -3.6f, -1.95f, 0.75f, 0.42f, 0.6f, 0.3f, 0.2f, 0.2f} };
static float wall(v3 p, float* back = nullptr) {
	const v3 q = V(p.x + 0.40f * gn(V(p.x * 0.14f, p.y * 0.14f, 0), 3), p.y + 0.40f * gn(V(p.x * 0.14f, p.y * 0.14f, 7), 4), p.z);
	// 山肩：前脸两三个大面，顶上那道边往后斜
	const float face = q.z + 0.28f + ends(q.x) + 0.10f * std::fabs(q.x + 7.5f) * step01(-7.5f, -12.0f, q.x) + 0.035f * std::fmax(q.x + 4.0f, 0.0f) - 0.02f * (q.y + 2.0f) + 0.24f * gn(V(q.x * 0.13f, q.y * 0.10f, 1), 5);
	float shoulder = smax(face, (q.x - brink(q.y) + 0.30f * (q.z + 0.4f)) * 0.80f, 0.12f);
	// 当中一道斜着的大裂缝，山肩也快裂成两半
	shoulder = carve(shoulder, std::fmax(std::fabs(q.x + 8.2f + 0.34f * (q.y - 2.0f) + 0.5f * gn(V(q.y * 0.3f, 1, 0), 9)) - 0.10f - 0.02f * (4.0f - q.y), -1.5f - q.z), 0.08f);
	// 垮掉以后的面：三个大平面凑起来，当中凹
	const float scar = ends(q.x) * 0.3f + std::fmin(std::fmin(cut(q, V(0.0f, 6.0f, -2.00f), V(-0.06f, 0.05f, 1.0f)), smax(cut(q, V(6.5f, 3.0f, -2.70f), V(0.09f, 0.10f, 1.0f)), 1.5f + 0.25f * q.y - q.x, 0.05f)), smax(cut(q, V(10.5f, -2.0f, -2.10f), V(-0.17f, -0.03f, 1.0f)), 6.0f - 0.3f * q.y - q.x, 0.05f));
	// 靠上悬着没掉的一截
	const float hang = smax(smax(cut(q, V(9.0f, 9.0f, -0.85f), V(0.05f, -0.06f, 1.0f)) + ends(q.x), 7.2f + 0.16f * (q.x - 9.0f) + 0.5f * (notches(q.x + 30.0f, 1.9f, 31) - 0.5f) - q.y, 0.12f), 6.4f + 0.55f * (9.5f - q.y) * -0.5f + 0.5f * (notches(q.y + 30.0f, 1.6f, 33) - 0.5f) - q.x, 0.12f);
	// 右底下塌下来的一摊
	float pile = smax((q.z + 2.00f + 0.45f * (q.y + 6.2f - 0.25f * (q.x - 6.0f)) + 0.45f * gn(V(q.x * 0.45f, q.y * 0.45f, q.z * 0.45f), 35)) * 0.87f, 2.0f - q.x, 0.2f);
	for (const chunk& c : FELL) { const v3 o = into(q - V(c.x, c.y, c.z), c.yaw, c.pitch, c.roll); pile = std::fmin(pile, brick(o, V(c.hx, c.hy, c.hz), 0.10f) + 0.22f * chips(o + V(c.x * 9.0f, c.y * 5.0f, 0), 1.3f, 39)); }
	float d = std::fmin(std::fmin(shoulder, scar), std::fmin(hang, std::fmax(pile, q.z + 0.15f + ends(q.x))));
	if (back) *back = shoulder <= d + 0.02f ? 0.0f : (hang <= d + 0.02f ? -0.5f : (scar <= d + 0.02f ? -1.6f : -0.9f));
	return d;
}
static float old(v3 p) { float z = 0; wall(p, &z); return sat((z + 1.6f) / 1.1f); }                             // 老崖面 1，垮掉以后的新茬 0：新茬是平的，真崖的起伏只留三成
#define LULL(p) V(mix(0.30f, 1.0f, old(p)), mix(0.30f, 1.0f, old(p)), mix(0.30f, 1.0f, old(p)))
static float base(v3 p) { return wall(warped(p, 2.6f, 0.12f, 1)) + 0.060f * chips(p * V(0.9f, 0.7f, 1.0f), 1.9f, 21) + 0.05f * fbm(p * V(0.6f, 0.5f, 0.7f), 3, 77); }
static float fresh(v3 p) { return 0.0f; }
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", 1.5f, V(14.0f, 5.0f, 0), V(30.0f, 5.0f, 0), V(30.0f, 5.0f, 0), 9.0f, 12.0f, 1.90f, 0.60f, 0.32f); return c; }
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.20f;
	hew(BOX, {0.055f, 0.0280f, 1.6f, 60, 0.0014f, 0.200f, 2.0f}, base, [](v3 p, v3 n) { return 0.4f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.60f, 0.7f, 70.0f, 0.1f, 0.7f, 0.6f, 0.3f); return c; }
static const float TONE = 0.8f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define CALM 0.45f
static float depths(v3 p) { float z = 0; wall(p, &z); return mix(0.62f, 1.15f, sat((z + 1.6f) / 1.6f)) * (1.0f + 0.22f * gn(V(p.x * 0.2f, p.y * 0.2f, 3), 81)); }      // 垮掉的那片深，山肩浅
#define SHADE(p) depths(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
