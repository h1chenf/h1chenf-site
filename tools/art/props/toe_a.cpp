// 崖脚左下近处那块黑石头：一整块，从台阶底下斜着伸进水里，压住崖脚那屏的左下角。照主美的小样 C1（两条平石板那版他不要：上了料子像水泥预制板）。
// 石层跟崖、跟台阶一个斜法，往右下三十三度七：右边那条长斜边就是一个层面，一直斜到水里；顶上是让水和风啃断的石层头，高高低低差一两拃，不成齿。
// 主美要亮度 1 以下，只有朝右上的棱到 2：正对镜头的是断面，背着光；料子是湿透的黑石头。
// 小样里它在 z 2.3，可真水面在那儿会把它淹掉一多半（只露五十来个像素），所以往镜头这边挪了七米：画面上的大小、边都跟小样一样。
// 原点：第一章 (116, -0.87, 9.0)。顶上最高 1.1 米，在崖脚那屏正好到路沿，不挡脚。水面 -0.31 到 -0.38，埋到水下六十厘米。
#include "core.hpp"
#define FLOOR_Y -0.95f
static const box BOX = {{-4.75f, -0.95f, -3.30f}, {4.35f, 2.65f, 3.10f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float SD = 0.5547f, CD = 0.83205f;
static const v3 LAY = norm(V(SD, CD, 0.06f));
static inline float lvl(v3 p) { return SD * p.x + CD * p.y; }
static inline float along(v3 p) { return CD * p.x - SD * p.y; }
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }
// 一层一层，从上往下：顶、底、断头有多高（路面往上几米）、前脸比这一层该在的地方多探多少、右头断在哪儿（along）
struct sheet { float hi, lo, top, out, end; };
static const sheet C_[] = {
	{1.90f, 1.66f, 0.98f, -0.02f, 1.86f}, {1.69f, 1.44f, 1.10f, 0.10f, 2.62f}, {1.46f, 1.34f, 0.92f, -0.12f, 9.0f}, {1.36f, 0.62f, 1.07f, 0.22f, 9.0f}, {0.64f, 0.50f, 0.84f, -0.10f, 9.0f},
	{0.52f, 0.14f, 0.95f, 0.05f, 9.0f}, {0.16f, -0.62f, 1.10f, 0.30f, 9.0f}, {-0.60f, -0.72f, 0.80f, -0.08f, 9.0f}, {-0.70f, -1.08f, 0.72f, 0.12f, 9.0f}, {-1.06f, -1.20f, 0.60f, -0.10f, 9.0f}, {-1.18f, -2.05f, 0.82f, 0.26f, 9.0f}, {-2.03f, -2.20f, 0.35f, -0.06f, 9.0f}, {-2.18f, -4.6f, 0.52f, 0.20f, 9.0f},
};
struct chip_ { float s, t, z, hs, ht, hz, lean; };            // 前脸上崩走的几块
static const chip_ GONE[] = { {1.05f, 1.55f, 1.55f, 0.34f, 0.62f, 0.30f, 0.3f}, {-0.20f, -0.75f, 2.10f, 0.42f, 0.55f, 0.34f, -0.3f}, {0.35f, 2.35f, 1.95f, 0.36f, 0.48f, 0.30f, 0.5f}, {-1.55f, -2.10f, 2.55f, 0.40f, 0.60f, 0.30f, 0.2f} };
static float missing(v3 p) {
	const float s = lvl(p), t = along(p); float d = 9;
	for (const chip_& c : GONE) d = std::fmin(d, std::fmax(std::fmax(std::fabs(s - c.s) - c.hs, std::fabs(t - c.t + c.lean * (s - c.s)) - c.ht), std::fabs(p.z - c.z) - c.hz));
	return d;
}
static float form(v3 p) {
	const float s = lvl(p), t = along(p); float d = 9; int id = 0;
	for (const sheet& c : C_) {
		id += 7; const float up = s - c.hi, low = c.lo - s; if (std::fmax(up, low) > std::fmin(d, 0.9f) + 0.1f) continue;
		const float jog = 0.16f * (notches(t + 0.3f * p.z + 60.0f, 2.3f, 900 + id) - 0.45f);
		const float face = p.z - 0.95f - 0.42f * (1.9f - 0.5f * (c.hi + std::fmax(c.lo, -2.8f))) - c.out - jog;                                     // 越底下的层越往镜头这边探
		const float cut = (p.y - c.top - 0.25f * std::fmax(1.1f - p.x, 0.0f) + 0.26f * (notches(t + 40.0f, 0.62f, 940 + id) - 0.5f) + 0.10f * (notches(p.z + 20.0f + 0.4f * t, 0.45f, 960 + id) - 0.5f) - 0.20f * std::fmin(p.z - 0.8f, 0.0f)) * 0.95f;      // 断头：往后越低，背面镜头看不见
		const float end = t - c.end - 0.20f * (notches(p.z + 20.0f + 0.3f * s, 0.55f, 980 + id) - 0.5f);
		d = std::fmin(d, smax(smax(up, low, 0.02f), smax(std::fmax(face, end), cut, 0.02f), 0.02f));
	}
	return carve(d, missing(p), 0.02f);
}
static float torn(v3 p) { return sat(step01(0.50f, 0.06f, std::fabs(missing(p))) + 0.35f * step01(0.24f, 0.44f, gn(p * V(0.6f, 0.8f, 0.6f), 95))); }
static const shards S = shatter(V(0, 0, 0.6f), V(5.2f, 1.9f, 3.0f), LAY, 5, {V(4.2f, 1.9f, 1.8f), V(0.40f, 0.28f, 0.32f), 0.036f, 3.0f, 0.14f, 0.10f}, 57, torn);
// 脚边崩下来的几块，半截泡在水里
static const lumpq BITS[] = { knock({{3.42f, -0.36f, 1.55f}, {0.42f, 0.24f, 0.34f}, 0.5f, 0.1f, -0.35f, 23}), knock({{3.02f, -0.42f, 2.25f}, {0.30f, 0.19f, 0.26f}, -0.6f, 0.1f, 0.2f, 31}), knock({{3.95f, -0.40f, 0.85f}, {0.24f, 0.15f, 0.20f}, 1.1f, 0.0f, -0.2f, 37}), knock({{1.55f, -0.46f, 2.72f}, {0.26f, 0.15f, 0.20f}, 0.3f, 0.1f, 0.1f, 43}) };
static float bits(v3 p) { float d = 9; for (const lumpq& q : BITS) d = std::fmin(d, lump_d(p, q)); return d + 0.016f * chips(p, 0.20f, 149); }
static float base(v3 p) {
	const v3 w = warped(p, 1.7f, 0.05f, 1);
	float d = cracked(w, S, form) + 0.032f * chips(p * V(1.0f, 0.6f, 1.0f), 0.95f, 21) + 0.022f * fbm(p * 0.8f, 2, 77);
	const float s = p.y + 3.0f;
	d = smax(d, (-4.35f - p.x + 0.42f * p.y + 0.42f * (notches(s, 0.55f, 325) - 0.4f) + 0.20f * (notches(p.z + 9.0f, 0.8f, 327) - 0.5f)) * 0.85f, 0.03f);              // 左头
	d = smax(d, (-p.z - 1.75f + 0.85f * (p.y + 0.35f) + 0.30f * (notches(p.x + 20.0f, 1.1f, 331) - 0.5f)) * 0.65f, 0.04f);                                                    // 背面往后低下去，镜头看不见
	return std::fmin(d, bits(p));
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { return 0.10f + 0.90f * step01(0.02f, 0.26f, gn(V(p.x * 0.75f, p.y * 0.10f, p.z * 0.4f + 5.0f), 87)); }
#define LULL(p) V(0.25f, 0.28f, 1.0f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", 0.2f, V(5.2f, 4.7f, 0), V(7.0f, 5.0f, 0), V(4.0f, 4.0f, 0), 4.9f, 21.0f, 1.15f, 0.70f, 0.17f); return c; }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 20.0f, 0.6f, 0.2f, 0.8f, 0.3f); return c; }
extern "C" void prepare() {
	SHUT = 0.10f; EDGE = 0.8f; SLIM = 0.10f;
	hew(BOX, {0.028f, 0.0110f, 2.4f, 420, 0.0011f, 0.085f, 1.2f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const float TONE = 0.42f;                              // 湿透的黑石头
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.25f + 0.60f * step01(0.35f, -0.10f, p.y + 0.10f * gn(p * V(1.5f, 0, 1.5f), 83)); }
// 主美要的：整块 1 以下，只有朝右上的棱到 2。朝着光的面长一层水边的黑垢，又黑又不反光；背光的正面反倒浅一点，层理才看得出
#define OWN_SKIN
#include "hide.hpp"
static float skin(v3 p) { return hide_skin(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	static const v3 L = norm(V(0.45f, 0.55f, -0.70f)); Paint c = hide_paint(p, n, flow, ao, cave, edge);
	const float lit = step01(-0.05f, 0.45f, dot(face_of(p), L)), rim = step01(0.02f, 0.10f, jut(G, p, 0.06f));
	c.alb = c.alb * mix(1.45f, mix(0.24f, 0.42f, rim), lit); c.rough = mix(c.rough, 0.92f, 0.85f * lit); c.damp *= mix(0.7f, 0.15f, lit);
	return c;
}
#include "kernels.hpp"
#include "peek.hpp"
