// 雾里的干瀑（跟大竖褶一样，立在栈道、吊桥后头那层雾里，二十七米宽、二十一米高）：偏右一道水冲出来的深槽，从顶上拐着弯下来，没有水了，槽里全是雾，亮着；
// 槽在半腰有两道坎，坎底下往左掏进去一个窝。左边一整堵素墙，右边断成两级。人站在槽前头正好衬得出来。明暗差半格以内，不许抢戏。
// 原点在正面底下正中：z = 0 是最靠前的面，槽往里四米多。y 从 -9 到 12，上下都伸出画外。摆的时候前脸放在 z = -5.8，别让它投影子。
#include "core.hpp"
#define FLOOR_Y -9.0f
static const box BOX = {{-13.60f, -9.00f, -5.20f}, {13.60f, 12.00f, 0.55f}};
#include "cliff.hpp"
#include "scan.hpp"

static float ends(float x) { return 1.75f * step01(11.6f, 13.5f, std::fabs(x)); }      // 左右两头都收进去一米七，跟旁边一面在凹处叠着接
// 槽在每个高度上：正中、半宽、多深
static void chute(float y, float* c, float* w, float* deep) {
	static const float Q[][4] = {{13.0f, 5.9f, 1.9f, 3.6f}, {8.0f, 5.0f, 1.5f, 3.9f}, {4.6f, 3.6f, 1.05f, 4.2f}, {4.0f, 3.2f, 1.7f, 3.2f}, {1.8f, 2.5f, 1.95f, 3.4f}, {-1.6f, 2.9f, 1.15f, 4.0f}, {-2.3f, 2.5f, 1.9f, 3.0f}, {-5.0f, 2.1f, 2.2f, 3.4f}, {-10.0f, 3.0f, 2.8f, 3.8f}};
	for (int i = 0; i < 8; i++) if (y > Q[i + 1][0] || i == 7) { const float t = step01(0.0f, 1.0f, sat((y - Q[i + 1][0]) / (Q[i][0] - Q[i + 1][0]))); *c = mix(Q[i + 1][1], Q[i][1], t); *w = mix(Q[i + 1][2], Q[i][2], t); *deep = mix(Q[i + 1][3], Q[i][3], t); return; }
}
static float gorge(v3 p, float* back = nullptr) {
	const v3 q = V(p.x + 0.35f * gn(V(p.x * 0.14f, p.y * 0.14f, 0), 3), p.y + 0.35f * gn(V(p.x * 0.14f, p.y * 0.14f, 7), 4), p.z);
	float c, w, deep; chute(q.y, &c, &w, &deep);
	// 左边一整堵素墙，隔七八米一道横坎，上头那截往后缩一尺；右边断成两级，外头那级矮
	const float left = q.z + ends(q.x) + 0.05f * std::fabs(q.x + 6.0f) + 0.22f * step01(3.2f, 4.0f, q.y + 0.12f * q.x) + 0.26f * step01(-5.2f, -4.6f, q.y - 0.08f * q.x) + 0.30f * gn(V(q.x * 0.12f, q.y * 0.07f, 1), 5);
	const float step1 = smax(q.z + 0.55f + ends(q.x) + 0.24f * gn(V(q.x * 0.15f, q.y * 0.09f, 3), 6), 3.6f - q.x, 0.1f), step2 = smax(q.z + 0.05f + ends(q.x) + 0.20f * gn(V(q.x * 0.17f, q.y * 0.10f, 5), 7), smax(8.3f + 0.10f * q.y + 0.6f * (notches(q.y + 40.0f, 2.1f, 41) - 0.5f) - q.x, q.y - 5.6f - 0.25f * (q.x - 10.0f) - 0.5f * (notches(q.x + 40.0f, 1.7f, 43) - 0.5f) + 0.5f * (q.z + 0.5f), 0.12f), 0.12f);
	float d = std::fmin(smax(left, q.x - 5.7f - 0.10f * q.y - 1.1f * (notches(q.y + 40.0f, 2.4f, 45) - 0.5f) + 0.3f * (q.z + 0.4f), 0.1f), std::fmin(step1, step2));
	d = std::fmin(d, q.z + 1.0f);
	const float u = (q.x - c + 0.10f * q.z) / w, v = (q.z - 0.6f) / (deep + 0.6f), r = std::sqrt(u * u * (u < 0 ? 0.85f : 1.0f) + v * v), hole = (r - 1.0f) * w * 0.75f;      // 槽的横断面是半个鸡蛋，水磨圆的
	d = carve(d, hole, 0.30f);
	if (back) *back = hole < 0.25f ? -1.5f : (q.x > 5.4f && step2 > step1 ? -0.55f : 0.0f);
	return d;
}
static float base(v3 p) { return gorge(warped(p, 2.8f, 0.10f, 1)) + 0.055f * chips(p * V(0.9f, 0.6f, 1.0f), 1.9f, 21) + 0.05f * fbm(p * V(0.6f, 0.4f, 0.7f), 3, 77); }
static float fresh(v3 p) { return 0.0f; }
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 1.5f, V(17.0f, 5.6f, 0), V(38.0f, 6.0f, 0), V(38.0f, 6.0f, 0), 9.0f, 4.0f, 1.90f, 0.55f, 0.30f); return c; }
extern "C" void prepare() {
	EDGE = 0.10f; SHUT = 0.20f;
	hew(BOX, {0.055f, 0.0280f, 1.6f, 60, 0.0014f, 0.200f, 2.0f}, base, [](v3 p, v3 n) { return 0.5f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.60f, 0.7f, 5.0f, 0.4f, 0.9f, 0.6f, 0.3f); return c; }
static const float TONE = 0.8f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#define CALM 0.45f
static float depths(v3 p) { float z = 0; gorge(p, &z); return mix(0.66f, 1.12f, sat((z + 1.5f) / 1.5f)) * (1.0f + 0.22f * gn(V(p.x * 0.2f, p.y * 0.14f, 3), 81)); }      // 槽里深一点，两边浅
#define SHADE(p) depths(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
