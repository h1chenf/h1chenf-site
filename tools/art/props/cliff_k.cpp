// 往上爬的探石层（栈道 zc_gallery_up1 接 zc_gallery_up2 后头，八米宽，从 0 爬到 3 米）：平走的那道硬石层到这儿断了，断下来的几大块像瓦一样一块压一块往右上叠。
// 最底下一块最长最厚，五米多，只翘十度；压在它背上的薄些，翘十七度；最上头一块最小最薄，翘二十度。每块的断头立在人身后，是两级大台阶；右边底下另垫着一墩厚的。
// 桥板走的线比每块石板都陡，所以石头的上沿一会儿到膝盖、一会儿低下桥板一拃，不会跟桥板平行着走。
// 原点在八米正中、左头（up1 起头）的桥板面上：up1 摆在 (-2, 0, 0)，up2 摆在 (2, 1, 0)。前脸 z = -1.30 上下 15 厘米，梁、斜撑、踏步插进去的地方都是实的。左头到 -3.7，右头到 4.1，跟前后两件当中留出豁口。
#include "core.hpp"
#define FLOOR_Y -3.0f
static const box BOX = {{-4.05f, -2.35f, -4.40f}, {4.35f, 3.65f, -0.92f}};
#include "cliff.hpp"
#include "pile.hpp"
#include "scan.hpp"

static const float FALL = 0.26f;                             // 顶面往后每米低多少：比镜头低头的角度陡，看不见顶面，只剩前沿一条细亮边
static const leaf L_[] = {                                   // x 顺着石板（0 是正中），y 0 是顶，z 0 往前 1.1 米是前脸
	// 0 最底下那块：顶上两层薄的，当中一层厚的，底下一层往里缩、两头都短，再底下还吊着一片
	{-2.16f, -1.6f, 5, {{-1.90f, -1.55f, 0.72f, 0.90f}, {-1.34f, -1.95f, 1.86f, 1.00f}, {-0.42f, -2.98f, 2.52f, 1.12f}, {-0.17f, -2.90f, 2.84f, 1.03f}, {0.0f, -2.76f, 2.75f, 1.14f}}, 611},
	// 1 压在它背上的
	{-0.58f, -1.6f, 2, {{-0.20f, -1.66f, 1.85f, 1.12f}, {0.0f, -1.72f, 1.80f, 1.02f}}, 621},
	// 2 最上头的
	{-0.50f, -1.6f, 2, {{-0.15f, -1.05f, 1.16f, 1.05f}, {0.0f, -0.98f, 1.00f, 1.13f}}, 631},
	// 3 右边底下垫着的一墩
	{-1.55f, -1.6f, 3, {{-0.98f, -0.62f, 0.86f, 0.92f}, {-0.28f, -1.02f, 1.12f, 1.08f}, {0.0f, -0.95f, 1.05f, 0.94f}}, 641},
};
static const plane Q_[] = {
	// 0 左头底下斜着崩掉一大块；右头一样
	side(-0.62f, -0.78f, 0.05f, 3.00f), side(0.84f, -0.52f, 0.10f, 2.62f), side(-0.30f, -0.60f, 0.74f, 2.30f),
	// 1
	side(-0.90f, 0.38f, 0.22f, 1.66f), side(0.70f, -0.70f, 0.12f, 1.62f), side(0.05f, -0.55f, 0.83f, 1.20f),
	// 2
	side(-0.93f, 0.30f, 0.22f, 1.00f), side(0.97f, -0.22f, 0.12f, 1.17f), side(0.10f, -0.52f, 0.85f, 1.24f),
	// 3
	side(-0.88f, -0.46f, 0.12f, 1.30f), side(0.86f, -0.48f, 0.12f, 1.42f), side(0.10f, -0.50f, 0.86f, 1.46f),
};
static const tumbled B_[] = {
	{V(-0.90f, 0.775f, -2.40f), 0.025f, 0.0f, 0.175f, 0, 3, 4.2f, 0.95f, 241, V(-1.0f, 0.0f, 0.0f)},
	{V(1.62f, 1.98f, -2.42f), -0.035f, 0.0f, 0.297f, 3, 3, 3.2f, 0.75f, 243, V(13.0f, -0.5f, 0.0f)},
	{V(3.02f, 2.92f, -2.38f), 0.045f, 0.0f, 0.350f, 6, 3, 2.7f, 0.60f, 247, V(17.0f, -1.2f, 0.0f)},
	{V(2.72f, 1.72f, -2.46f), 0.05f, 0.0f, 0.250f, 9, 3, 2.8f, 0.80f, 251, V(3.2f, 0.4f, 0.0f)},
};
static const int N_B = 4;
static float near_(float d) { return step01(0.50f, 0.05f, std::fabs(d)); }
static const shards S_[N_B] = {                             // 大面整着，只有两头的断口劈碎
	shatter(V(0, -0.9f, -0.2f), V(3.4f, 1.3f, 1.8f), V(0.02f, 1, 0.05f), 4, {V(3.4f, 1.6f, 2.4f), V(0.36f, 0.20f, 0.30f), 0.040f, 3.0f, 0.18f, 0.06f}, 261, [](v3 p) { return 0.8f * std::fmax(near_(p.x + 2.75f), near_(p.x - 2.5f)); }),
	shatter(V(0, -0.3f, -0.2f), V(2.2f, 0.7f, 1.8f), V(0.02f, 1, 0.05f), -5, {V(2.6f, 0.9f, 2.4f), V(0.30f, 0.17f, 0.28f), 0.040f, 3.0f, 0.22f, 0.06f}, 267, [](v3 p) { return 0.8f * near_(p.x + 1.7f); }),
	shatter(V(0, -0.2f, -0.2f), V(1.5f, 0.6f, 1.8f), V(0.02f, 1, 0.05f), 6, {V(2.4f, 0.8f, 2.2f), V(0.28f, 0.16f, 0.28f), 0.040f, 3.0f, 0.20f, 0.06f}, 271, [](v3 p) { return 0.8f * std::fmax(near_(p.x + 1.0f), near_(p.x - 1.05f)); }),
	shatter(V(0, -0.7f, -0.2f), V(1.6f, 1.0f, 1.8f), V(0.02f, 1, 0.05f), 8, {V(2.6f, 1.1f, 2.2f), V(0.32f, 0.20f, 0.30f), 0.040f, 3.0f, 0.20f, 0.06f}, 277, [](v3 p) { return 0.7f * near_(p.x + 1.0f); }),
};
static float one(v3 w, int i) {
	const tumbled& b = B_[i]; const v3 z = lie(w - b.at, b); const float l = len(z) - b.far; if (l > 0.5f) return l;
	return cracked(z, S_[i], [&](v3 u) { return 0.96f * smax(leaf_d(V(u.x, u.y + FALL * (1.1f - u.z), u.z), L_[i]), inside(u, Q_ + b.from, b.n, 0.02f), 0.02f); }) + 0.026f * chips(z * V(0.8f, 1.4f, 0.9f), b.big, b.seed);
}
static inline v3 bow(v3 p) { return warped(p, 1.7f, 0.035f, 1); }
// 几块当中的空后头垫着的：缩进去四十厘米，黑的，不垫就看得穿
static const float BACK_[][2] = {{-3.35f, -0.95f}, {-3.45f, 0.10f}, {-0.10f, 0.72f}, {0.15f, 1.25f}, {1.95f, 1.85f}, {2.20f, 2.25f}, {3.85f, 2.85f}, {3.55f, 1.55f}, {2.35f, 1.05f}, {1.75f, 0.70f}, {1.20f, 0.22f}, {-0.6f, -0.62f}, {-2.4f, -1.18f}};
static float stand(v3 w) {
	const float s = w.y - 0.3f * w.x + 9.0f, e = 0.16f * (notches(s, 0.34f, 281) - 0.5f);
	return smax(poly_d(w.x + e, w.y + FALL * (-1.7f - w.z), BACK_, 13), w.z + 1.70f - 0.10f * notches(s, 0.27f, 283), 0.03f) * 0.86f;
}
static const whom& WHO() {
	static const whom f = owned(BOX, 0.08f, [](v3 p) { const v3 w = bow(p); float m = stand(w); int k = 0; for (int b = 0; b < N_B; b++) { const float d = one(w, b); if (d < m) m = d, k = b + 1; } return k; });
	return f;
}
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) { const int i = WHO().at(p); if (!i) return p; const tumbled& b = B_[i - 1]; n = lie(n, b); return lie(p - b.at, b) + b.slide; }
static float base(v3 p) {
	const v3 w = bow(p);
	float d = stand(w); for (int i = 0; i < N_B; i++) d = std::fmin(d, one(w, i));
	return d + 0.020f * fbm(p * 0.8f, 2, 77);
}
static float fresh(v3 p) { const v3 z = lie(p - B_[1].at, B_[1]); return step01(-1.45f, -1.65f, z.x) * step01(0.75f, 0.60f, std::fabs(z.y + 0.3f)) * step01(-0.5f, 0.1f, gn(p * 0.8f, 91)); }      // 第二块的断头

#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 0.0f, V(40.5f, 5.6f, 0), V(56.0f, 6.0f, 0), V(42.0f, 5.6f, 0), 5.0f, 0.0f, 0.90f, 0.55f, 0.13f); return c; }
extern "C" void prepare() {
	EDGE = 0.75f; SHUT = 0.07f;
	hew(BOX, {0.026f, 0.0110f, 2.2f, 500, 0.0008f, 0.070f, 1.0f}, base, [](v3 p, v3 n) { return step01(-0.05f, 0.40f, n.y) * (1 - 0.8f * fresh(p)); });      // 栈道和上头的崖挡着雨，立着的面淋不着：只刻朝天的面
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.22f, 1.0f, 25.0f, 0.7f, 0.2f, 0.8f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
