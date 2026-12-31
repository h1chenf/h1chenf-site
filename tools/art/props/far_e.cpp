// 雾里的崖圈和碎石坡（崖脚前一间后头左边，四十四米宽、二十六米高、六米厚）：山顶一圈直上直下的硬石头，往右断掉；底下是它自己几千年掉下来的碎石头，摊成一面素净的长坡，
// 从左上一路低下去，还没到歪树就落进雾里，树后头是空的。崖圈让几道竖裂缝劈开，裂缝底下各挂一把扇子一样的碎石头。
// 跟崖边路后头那座（far_d）是一条山，换个地方看：那边是石层的面，这边是断头。
// 原点：第一章 (119, -0.87, -34)，崖脚前试验间里就是 (0, 0, -34)。一薄片，不用再压扁。
#include "core.hpp"
#define FLOOR_Y -7.0f
#define BIG 4.0f                                          // 底下的数都照小的写，出来乘四
static const box BOX = {{-37.0f, -7.0f, -5.0f}, {9.0f, 19.6f, 5.6f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.10f, 1.0f, 0.05f));
static inline float lerp_(const float (*q)[2], int n, float x) { int k = 0; while (k < n - 2 && x > q[k + 1][0]) k++; const float f = sat((x - q[k][0]) / (q[k + 1][0] - q[k][0])); return mix(q[k][1], q[k + 1][1], f); }
// 碎石坡的顶线：贴着崖根，往右越走越缓
static const float APEX[][2] = {{-9.4f, 2.05f}, {-7.4f, 1.72f}, {-6.3f, 2.02f}, {-5.2f, 1.52f}, {-4.3f, 1.86f}, {-3.3f, 1.42f}, {-2.72f, 1.60f}, {-2.1f, 1.24f}, {-1.3f, 0.84f}, {-0.4f, 0.44f}, {0.6f, 0.02f}, {2.4f, -0.80f}};
static float scree(v3 q) {
	const float x = q.x + 0.10f * gn(q * V(0.7f, 0, 0.7f), 3), away = std::fmax(q.z - 0.10f, 0.0f);
	const float lanes = 0.030f * gn(V(x * 2.6f - q.z * 0.7f, 0, q.z * 0.35f), 7) + 0.018f * gn(V(x * 6.0f - q.z * 1.5f, 0, q.z * 0.6f), 8);      // 顺着坡往下的印子
	const float down = 0.72f + 2.7f * std::fmax(away - 0.25f, 0.0f);
	return (q.y - (lerp_(APEX, 12, x) - 0.72f * away - 1.35f * sqr(std::fmax(away - 0.25f, 0.0f)) + lanes + 0.035f * gn(q * V(0.9f, 0, 0.9f), 9))) / std::sqrt(1.3f + down * down);      // 越往前越陡：只做一薄片，前头那一刀得藏进雾里
}
// 崖圈的外沿：一整块，当中叫两道竖缝劈开，右头的角崩掉了，断面上再鼓出来一截。不是一根一根方柱子
static const float RIM[][2] = {{-10.60f, -2.00f}, {-10.60f, 4.75f}, {-9.40f, 4.66f}, {-8.50f, 4.38f}, {-7.70f, 4.32f}, {-7.52f, 3.60f}, {-7.34f, 3.86f}, {-6.75f, 3.92f}, {-6.10f, 3.66f}, {-5.15f, 3.56f}, {-4.70f, 3.40f}, {-4.55f, 3.10f}, {-4.20f, 3.16f}, {-3.72f, 3.04f}, {-3.62f, 2.86f}, {-3.28f, 2.70f}, {-3.12f, 2.58f}, {-3.06f, 1.98f}, {-2.88f, 1.86f}, {-2.72f, 1.62f}, {-2.62f, 1.10f}, {-2.62f, -2.00f}};
struct rib { float x, r, z; };                                  // 前脸：一根根往外鼓的石骨，挨着的地方自己成沟
static const rib B_[] = { {-9.9f, 0.9f, 0.10f}, {-8.55f, 0.85f, 0.24f}, {-6.95f, 0.50f, 0.02f}, {-5.35f, 0.95f, 0.30f}, {-4.00f, 0.42f, -0.02f}, {-3.22f, 0.40f, 0.14f} };
static float form(v3 q) {
	const float y = q.y + 0.10f * q.x, a = 0.10f * (notches(y + 20.0f, 0.60f, 11) - 0.5f) + 0.05f * (notches(y + 20.0f, 0.21f, 12) - 0.5f);
	float z = -9; for (const rib& b : B_) z = std::fmax(z, b.z - 0.30f * std::pow(std::fabs(q.x + 0.06f * (q.y - 2.5f) - b.x) / b.r, 1.3f));
	z = std::fmax(z, -0.50f) - 0.07f * (q.y - 1.6f) + 0.06f * gn(V(q.x * 1.1f, q.y * 0.7f, 1.0f), 13) - step01(-0.25f, 0.20f, gn(V(q.x * 0.8f, 3, 0), 15)) * (0.10f * bell(y - 2.62f, 0.05f) + 0.07f * bell(y - 1.90f, 0.035f)) + 0.05f * (notches(q.x + 0.12f * q.y + 40.0f, 0.33f, 14) - 0.5f);      // 两道软一点的薄层，有一段没一段地凹进去
	return smax(smax(poly_d(q.x + a, q.y - 0.4f * a, RIM, 22) + 0.30f * std::fmax(q.z, 0.0f), q.z - z, 0.045f), -1.20f - q.z, 0.02f);
}
static float broken(v3 q) { const float g = std::fmin(std::fabs(q.x + 3.0f), std::fmin(std::fabs(q.x + 7.5f), std::fabs(q.x + 4.45f) + 0.06f)); return sat(step01(0.24f, 0.04f, g) + 0.25f * step01(0.20f, 0.42f, gn(q * V(0.7f, 0.6f, 0.5f) + V(4, 0, 9), 95))); }
static const int SEED = 5;
static const shards S = shatter(V(-5.6f, 2.4f, -0.4f), V(4.6f, 2.8f, 1.2f), LAY, 12, {V(1.6f, 1.7f, 1.2f), V(0.24f, 0.22f, 0.24f), 0.040f, 5.0f, 0.14f, 0.14f}, SEED, broken);
// 滚到坡上的几块大的
static const lumpq BITS[] = { knock({{-1.95f, 1.06f, 0.30f}, {0.15f, 0.13f, 0.14f}, 0.4f, 0.2f, 0.6f, 31}), knock({{-3.6f, 0.62f, 1.05f}, {0.26f, 0.17f, 0.20f}, 0.9f, 0.1f, 0.2f, 37}), knock({{-5.9f, 0.95f, 0.98f}, {0.16f, 0.12f, 0.15f}, 0.2f, 0.3f, -0.2f, 41}), knock({{-0.7f, 0.42f, 0.42f}, {0.13f, 0.09f, 0.12f}, 1.2f, 0.0f, 0.1f, 43}) };
static float base(v3 p) {
	const v3 q = p * (1.0f / BIG), w = warped(q, 1.7f, 0.04f, 1);
	float d = cracked(w, S, form) + 0.035f * chips(q * V(1.0f, 0.7f, 1.0f), 0.60f, 21) + 0.015f * fbm(q * 0.9f, 2, 77);
	float g = scree(q); for (const lumpq& b : BITS) g = smin(g, lump_d(q, b), 0.03f);
	d = smin(d, g, 0.04f);
	return smax(smax(smax(d, -1.21f - q.z, 0.02f), q.x - 2.1f, 0.05f), q.z - 1.34f, 0.05f) * BIG;
}
static float fresh(v3 p) { return 0.0f; }
static inline float stone(v3 p) { return step01(-0.02f, 0.10f, scree(p * (1.0f / BIG))); }      // 1 是崖，0 是碎石坡
#define LULL(p) (V(0.35f, 0.12f, 1.0f) * mix(0.10f, 1.0f, stone(p)))
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 9.0f, V(66.0f, 5.2f, 0), V(70.0f, 5.2f, 0), V(62.0f, 5.0f, 0), 9.0f, 4.0f, 2.4f, 0.60f, 0.46f); return c; }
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
static float tint(v3 p) {                                    // 隔着雾看：崖圈深，裂缝最深，碎石坡浅一点；朝天的面压住，不然像积雪
	const v3 n = MID.up(p, 0.45f); const float lit = step01(-0.05f, 0.25f, dot(G.up(p, 0.14f), SUN)), k = stone(p);
	return mix(0.80f, 0.90f * (1.0f + 0.35f * step01(0.15f, 0.65f, n.x) - 0.25f * step01(0.10f, 0.65f, -n.x)), k) * mix(1.0f, mix(0.62f, 0.42f, k), lit) * mix(0.45f, 1.0f, step01(-0.55f, 0.30f, jut(G, p, 0.9f)));
}
#define SHADE(p) tint(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
