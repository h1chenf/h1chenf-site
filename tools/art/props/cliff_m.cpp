// 立层崖（靠绑档梯 zc_ladder_pole 的，四米高）：石层在这儿立起来了，一片一片像靠在架子上的书，都往左仰着十二度。每一片断在不一样的地方，厚的两三片往前探，薄的缩进去，
// 探出来的那几片右边露着一条朝光的侧面。最右头整整一大片层面就是梯子靠的那一面。左边有一片从半腰折断了，只剩一人高的一截桩，斜的断口朝右上，接得着光。
// 绑档梯放 (0, 0, 0)，朝右转 66 度：那一面朝右转 66 度、每高一米往后退 22 厘米，z 从 -1 到 0.6 那一条差不到五厘米。
#include "core.hpp"
#define FLOOR_Y -0.45f
static const box BOX = {{-7.25f, -0.45f, -2.70f}, {0.95f, 4.55f, 2.95f}};
#include "cliff.hpp"
#include "pile.hpp"
#define SIDE_U 0.42f
#include "scan.hpp"
static const float HIGH = 4.0f, BARE = -2.05f;
#define RIM(x) (0.32f * step01(-5.4f, -3.8f, x) * step01(-1.6f, -2.3f, x))
#include "ladder.hpp"

static const v3 N = norm(V(0.892f, 0.215f, 0.397f)), W = norm(V(-0.407f, 0.0f, 0.914f)), U = cross(W, N);                 // 层面朝哪边；层面里平着朝镜头的；层面里往上的
static inline v3 lay_(v3 p) { return V(dot(p, W), dot(p, U), dot(p, N)); }                                               // 放平来看：x 平着往镜头来，y 顺着层往上，z 是第几层（右边大）
struct leafy { float a, b, z, high; int seed; };                                                                     // 这一片从第几米到第几米厚，前脸在 z 多少，多高往上断没了（没断就写 9）
static const leafy P_[] = { {-0.80f, -0.03f, 1.55f, 9, 1}, {-1.12f, -0.80f, 0.92f, 9, 2}, {-2.52f, -1.12f, 1.98f, 9, 3}, {-2.78f, -2.52f, 1.26f, 9, 4}, {-4.30f, -2.78f, 2.06f, 1.42f, 6}, {-4.30f, -2.78f, 1.12f, 9, 5}, {-4.72f, -4.30f, 0.86f, 9, 7}, {-7.60f, -4.72f, 1.86f, 9, 8} };
static float form(v3 z) {
	const v3 q = lay_(z); float d = 9;
	for (const leafy& p : P_) {
		const float w = 0.05f * gn(V(q.x * 0.5f, q.y * 0.5f, p.seed * 7.0f), 73), s = q.y + 20.0f + 0.35f * q.x;
		const float front = z.z - p.z - 0.20f * (notches(s, 1.25f, 400 + p.seed) - 0.5f) - 0.07f * (notches(s, 0.34f, 420 + p.seed) - 0.5f) - 0.06f * z.y + 0.12f;
		float e = smax(std::fmax(q.z - p.b - (p.seed == 1 ? 0.0f : w), p.a - 0.04f - q.z), front, 0.02f);
		if (p.high < 5) e = smax(e, (z.y + 0.62f * (z.x + 3.9f) + 0.15f * (z.z - 1.6f) - p.high - 0.22f * (notches(z.x + 9.0f + 0.4f * z.z, 0.46f, 430 + p.seed) - 0.5f)) * 0.82f, 0.02f);
		d = std::fmin(d, e);
	}
	return std::fmin(d, std::fmax(z.z - 0.62f, out(z, thru(N, V(-1.2f, 0, 0)))));                                          // 后头整的
}
static const shards S = shatter(V(-3.2f, 1.9f, 0.0f), V(4.6f, 4.0f, 3.4f), N, 0, {V(3.4f, 2.6f, 2.6f), V(0.42f, 0.26f, 0.34f), 0.040f, 3.0f, 0.12f, 0.08f}, 361, [](v3 p) { return 0.8f * step01(0.30f, 0.46f, gn(p * 0.55f + V(4, 0, 17), 95)) * step01(-1.0f, -1.8f, p.x); });
static const lumpq BITS[] = { knock({{-2.62f, 0.10f, 2.16f}, {0.52f, 0.30f, 0.36f}, 0.5f, 0.1f, 0.30f, 37}), knock({{-1.92f, -0.04f, 2.36f}, {0.20f, 0.14f, 0.17f}, 1.3f, 0.0f, -0.1f, 43}), knock({{-1.35f, -0.03f, 1.98f}, {0.26f, 0.17f, 0.21f}, -0.3f, 0.1f, 0.1f, 53}), knock({{-6.35f, 0.02f, 2.20f}, {0.32f, 0.22f, 0.26f}, 0.8f, 0.1f, 0.1f, 59}) };
static inline v3 bow(v3 p) { return mix(p, warped(p, 1.9f, 0.07f, 3), step01(-0.9f, -2.0f, p.x)); }
static float whole(v3 p) { return cracked(bow(p), S, form); }
#define OWN_TURN
static inline v3 turned(v3 p, v3& n) {                        // 石纹顺着立起来的层：真崖上横着的层理转成竖的
	const float c = 0.9763f, s = 0.2164f; const v3 q = p; n = V(s * n.x + c * n.y, -c * n.x + s * n.y, n.z); return V(s * q.x + c * q.y, -c * q.x + s * q.y, q.z);
}
static float base(v3 p) {
	const float still = step01(-0.9f, -2.0f, p.x);
	float d = whole(p) + 0.05f * chips(p * V(1.0f, 0.55f, 1.0f), 1.20f, 41) * mix(0.35f, 1.0f, still);
	d = smax(d, std::fmax(-7.05f + 0.35f * (notches(p.y + 9.0f, 1.2f, 25) - 0.5f) - p.x, -2.55f - p.z), 0.03f);
	d = smax(d, roof(p), 0.03f);
	for (const lumpq& q : BITS) d = smin(d, lump_d(p, q) + 0.014f * chips(p, 0.22f, 49), 0.010f);
	return smin(d, foot(p, 2.15f), 0.03f);
}
static float fresh(v3 p) { return 0; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
#define LULL_ALL
#define LULL(p) (V(mix(0.35f, 1.0f, step01(-1.0f, -1.7f, (p).x)), std::fmax(step01(3.36f, 2.9f, (p).y), 0.6f * step01(-1.75f, -1.95f, (p).z)), 1) * step01(0.05f, 0.35f, foot(p, 2.15f)))      // 靠梯子的面、台面、泥上不许起伏
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 0.0f, V(78.0f, 8.6f, 0), V(80.0f, 6.0f, 0), V(79.0f, 6.0f, 0), 5.0f, 0.0f, 1.10f, 0.70f, 0.18f); return c; }
extern "C" void prepare() {
	SHUT = 0.09f; EDGE = 0.7f;
	hew(BOX, {0.028f, 0.0110f, 2.2f, 460, 0.0010f, 0.090f, 1.4f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p) * step01(HIGH - 0.75f, HIGH - 1.1f, p.y) * mix(0.05f, 1.0f, step01(0.12f, 0.40f, -dot(p, N))); });      // 靠梯子的那一面几乎不淋，道理同铁梯那面
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 80.0f, 0.6f, 0.1f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) { return std::fmax(HIGH - 0.6f - p.y, 0.0f); }
static float wetfoot(v3 p) { return step01(0.7f, 0.05f, p.y); }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
