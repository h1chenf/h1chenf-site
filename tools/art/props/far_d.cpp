// 雾里的单面山（崖边路后头左边那座，四十米宽、二十七米高、五米厚）：石层整个往右下栽，山坡就是石层的面。
// 顶上那层厚的断在半坡，一下低三米；底下那层再往右伸四米，也断了，往右全是雾，灯就在那片空里。上头那条长边顺着往下延，正好落在灯上。
// 前脸几层厚薄差得多：两层厚的当中凹进去一道薄的。不许做成一级一级匀着的台阶。
// 原点：第一章 (106, 2.33, -30)，崖边路试验间里就是 (0, 0, -30)。做的就是一薄片，不用再前后压扁。
#include "core.hpp"
#define FLOOR_Y -7.0f
#define BIG 4.0f                                          // 底下的数都照小的写，出来乘四
static const box BOX = {{-37.2f, -7.0f, -5.0f}, {4.6f, 21.4f, 2.0f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.50f, 1.0f, 0.06f));                     // 石层往右下栽二十六度半
static inline float level(v3 q) { return dot(LAY, q) + 0.035f * gn(V(q.x * 0.35f, q.y * 0.35f, 2.0f), 5); }
struct sheet { float top, low, z; v3 at, n; float rag; int seed; };      // 从哪一层到哪一层、前脸在哪儿、右头断在哪儿、断面朝哪边、断口多毛
static const sheet T_[] = {
	{1.62f, 0.72f, -0.26f, {-5.45f, 3.7f, 0.0f}, {0.96f, 0.16f, 0.22f}, 0.20f, 11},
	{0.70f, 0.55f, -0.06f, {-3.55f, 2.4f, 0.0f}, {0.95f, 0.30f, -0.04f}, 0.05f, 13},          // 面上一张薄皮，揭到半坡
	{0.55f, 0.02f, 0.03f, {-2.16f, 1.4f, 0.0f}, {0.96f, 0.10f, 0.28f}, 0.17f, 17},          // 顶上那层厚的，断在半坡，一下低两米半
	{0.02f, -0.12f, -0.22f, {-2.06f, 0.9f, 0.0f}, {0.95f, 0.15f, 0.26f}, 0.08f, 19},         // 夹在当中的薄层，往里缩
	{-0.12f, -1.24f, 0.13f, {-1.10f, 0.2f, 0.0f}, {0.955f, 0.12f, 0.27f}, 0.24f, 23},
	{-1.24f, -1.42f, -0.12f, {-0.92f, -0.8f, 0.0f}, {0.95f, 0.10f, 0.26f}, 0.10f, 29},
	{-1.42f, -9.0f, 0.26f, {0.30f, -1.2f, 0.0f}, {0.90f, 0.30f, 0.30f}, 0.30f, 31},
};
static const int N_ = 7;
static inline float along(v3 q) { return 0.894f * q.x - 0.447f * q.y; }
// 顺着山坡看过去的断缝：垂直石层，一道宽一道窄，隔得不一样远
struct gash { float u, s0, s1, half, bend, tilt; int seed; };
static const gash G_[] = { {-3.95f, 0.02f, 0.80f, 0.030f, 0.10f, 0.16f, 41}, {-6.10f, 0.05f, 0.80f, 0.022f, 0.12f, -0.20f, 43}, {-2.62f, -1.30f, -0.05f, 0.026f, 0.16f, 0.22f, 47}, {-5.05f, -1.30f, -0.05f, 0.034f, 0.20f, -0.12f, 53} };
static float form(v3 q) {
	const float s = level(q), u = along(q); float d = 9;
	for (int i = 0; i < N_; i++) {
		const sheet& t = T_[i];
		const float top = s - t.top - 0.030f * (notches(u + 30.0f, 0.95f, t.seed + 2) - 0.5f) + 0.035f * step01(0.0f, -0.6f, q.z), low = t.low - s;
		const float end = dot(norm(t.n), q - t.at) + t.rag * (notches(q.y + 0.25f * q.z + 20.0f, 0.36f, t.seed) - 0.5f) + 0.4f * t.rag * (notches(q.y + 20.0f, 0.13f, t.seed + 1) - 0.5f);
		const float face = q.z - t.z + 0.055f * (q.y + 1.0f) + 0.10f * gn(V(u * 0.55f, s * 0.5f, 3.0f), t.seed + 3) + 0.09f * (notches(u + 40.0f, 1.55f, t.seed + 4) - 0.5f);
		d = std::fmin(d, smax(smax(top, low, 0.01f), smax(end, face, 0.015f), 0.015f));
	}
	for (const gash& g : G_) { const float a = std::fabs(u - g.u + g.tilt * (s - g.s0) + g.bend * gn(V(s * 1.6f, 1, 0), g.seed)) - g.half; d = carve(d, std::fmax(a, std::fmax(g.s0 - s, s - g.s1)), 0.012f); }
	return smax(smax(d, -7.6f / 1.0f - q.x * 1.0f - 1.55f, 0.02f), -1.18f - q.z, 0.02f);
}
static float broken(v3 q) {
	float g = 9; for (int i = 2; i < N_; i++) g = std::fmin(g, std::fmax(std::fabs(dot(norm(T_[i].n), q - T_[i].at)), std::fmax(level(q) - T_[i].top, T_[i].low - level(q)) * 0.8f));
	return sat(step01(0.34f, 0.05f, g) + 0.20f * step01(0.22f, 0.42f, gn(q * V(0.6f, 0.8f, 0.5f) + V(4, 0, 9), 95)));
}
static const int SEED = 7;
static const shards S = shatter(V(-4.2f, 1.6f, -0.4f), V(5.6f, 4.4f, 1.2f), LAY, 9, {V(3.4f, 1.25f, 1.3f), V(0.34f, 0.17f, 0.26f), 0.040f, 6.0f, 0.14f, 0.14f}, SEED, broken);
static float base(v3 p) {
	const v3 q = p * (1.0f / BIG), w = warped(q, 1.7f, 0.05f, 1);
	return (cracked(w, S, form) + 0.045f * chips(q * V(1.0f, 0.7f, 1.0f), 0.85f, 21) + 0.02f * fbm(q * 0.9f, 2, 77)) * BIG;
}
static float fresh(v3 p) { return 0.0f; }
#define LULL(p) V(0.30f, 0.12f, 1.0f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 6.0f, V(40.0f, 5.4f, 0), V(44.0f, 5.4f, 0), V(38.0f, 5.0f, 0), 8.0f, 26.0f, 2.6f, 0.60f, 0.50f); return c; }
extern "C" void prepare() {
	SHUT = 0.30f; EDGE = 0.0f; SLIM = 0.40f;
	hew(BOX, {0.15f, 0.062f, 2.3f, 26, 0.0032f, 0.36f, 5.0f}, base, [](v3 p, v3 n) { return n.y > -0.25f ? 0.7f : 0.0f; });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 1.2f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.85f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
// 隔着雾，正面照不到光，层看不出来：凹进去的薄层画深，朝右的断面画浅一点点。山脊只许比山身亮一点点，不然缩小了像积雪
static float tint(v3 p) {
	const v3 n = MID.up(p, 0.45f); const float lit = step01(-0.05f, 0.25f, dot(G.up(p, 0.14f), SUN));
	return (1.0f + 0.35f * step01(0.15f, 0.65f, n.x) - 0.25f * step01(0.10f, 0.65f, -n.x)) * mix(1.0f, 0.42f, lit) * mix(0.45f, 1.0f, step01(-0.55f, 0.30f, jut(G, p, 0.9f)));
}
#define SHADE(p) tint(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
