// 往下走的石层（zc_cliff_s）底下的崖，十三米宽：石层从这面崖上挑出去，崖缩在后头半米到一米，跟着石层从左往右低下去三米。
// 路往下走，镜头跟着人往下，左边高处那段崖 zc_under_a 的脚（路面往下四米三）就露出来了；所以左边多伸出四米，在它脚下往外鼓出一道矮墩，顶上毛着，把那道平平的断口压住。
// 四根竖的石骨往右歪着下去，左边两墩矮的蹲在前头，宽窄高低都不一样。挨着石层的地方黑，越往下雾越厚，一直到路面往下七米六（右边低处那段路底下四米六）。
// 原点跟 zc_cliff_s 一样（八米正中、左头桥板面上）。左头接平走的那段崖 zc_under_a（同一个高低，正中摆在 x -12），右头接低了三米的 zc_under_a（x 12，y -3）。
#include "core.hpp"
#define FLOOR_Y -7.60f
static const box BOX = {{-8.40f, -7.60f, -3.95f}, {4.42f, -0.16f, -0.45f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(-0.215f, 1.0f, -0.06f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }
static inline float up_(float x) { return -3.0f * step01(-3.8f, 4.0f, x); }             // 这儿的崖比左头低多少
struct bone { float x, w, lean, z, yaw; };                    // 正中在哪儿、半宽、每高一米往右几米、前脸 z、脸往哪边转
static const bone B_[] = { {-4.05f, 1.15f, -0.05f, -1.98f, 0.06f}, {-1.35f, 1.10f, -0.20f, -1.88f, 0.12f}, {1.30f, 1.42f, -0.09f, -2.10f, -0.10f}, {3.95f, 1.15f, -0.05f, -1.98f, 0.06f} };
static float one(v3 p, const bone& b, int i, float y) {
	const float x = p.x - b.x - b.lean * (y + 2.0f), f = (p.z - b.z + b.yaw * x + 0.13f * (y + 2.0f)) * 0.985f;
	const float w = b.w - 0.42f * (notches(p.y + 19.0f - 0.25f * x, i & 1 ? 1.55f : 1.05f, i * 40 + (x > 0 ? 830 : 760)) - 0.4f);                    // 两边一截一截进出
	return smax(smax(f, 0.78f * (std::fabs(x) - w) + 0.62f * (p.z - b.z + 0.30f), 0.08f), std::fabs(x) - w - 0.42f, 0.08f);
}
// 左边脚下的矮墩：顶上高低不齐，往左低下去
static const bone LOW_[] = { {-7.05f, 1.20f, 0.10f, -1.62f, -0.12f}, {-4.70f, 1.05f, -0.07f, -1.46f, 0.10f} };
static const float LOW_TOP[] = { -4.02f, -3.42f };
static float mass(v3 z) {
	const float y = z.y - up_(z.x);
	float d = z.z + 2.95f + 0.13f * (y + 2.0f);
	for (int i = 0; i < 4; i++) d = smin(d, one(z, B_[i], i, z.y - up_(B_[i].x)), 0.06f);
	d = carve(d, smax((z.x + 4.38f + 0.35f * (z.z + 2.0f)) * 0.90f, -4.05f - z.y, 0.05f), 0.05f);                  // 左头上半截让给高处那段崖
	for (int i = 0; i < 2; i++) {
		const float top = LOW_TOP[i] + 0.20f * (z.x - LOW_[i].x) + 0.34f * (notches(z.x + 30.0f + 0.3f * z.z, 0.70f, 880 + i) - 0.5f) + 0.30f * (z.z + 1.6f);
		d = smin(d, smax(one(z, LOW_[i], 7 + i, z.y), (z.y - top) * 0.93f, 0.04f), 0.04f);
	}
	return smax(d, -8.33f - z.x, 0.05f);
}
static const shards S = shatter(V(-2.0f, -4.0f, -2.2f), V(7.2f, 4.4f, 2.0f), LAY, 5, {V(3.4f, 2.9f, 1.4f), V(0.8f, 0.6f, 0.4f), 0.045f, 4.0f, 0.12f, 0.16f}, 131, [](v3 p) { return 0.4f * step01(0.20f, 0.42f, gn(p * 0.5f + V(23, 0, 7), 95)); });
static float base(v3 p) {
	v3 w = warped(p, 1.8f, 0.10f, 9);
	const float d = cracked(w, S, mass) + 0.07f * chips(p * V(1.0f, 0.55f, 1.0f), 1.05f, 27) + 0.05f * fbm(p * 0.6f, 2, 79);
	const float top = p.x < 0 ? -0.55f - 0.25f * (p.x + 4.0f) : -1.55f - 0.50f * p.x;                                        // 顶上藏在石层后头，不许高过它的上沿
	return smax(d, (p.y - top + 0.40f - 0.24f * (p.z + 1.6f)) * 0.90f, 0.04f);
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { return 0.08f + 0.92f * step01(0.04f, 0.28f, gn(V(p.x * 0.7f, p.y * 0.09f, p.z * 0.4f + 15.0f), 87)); }

#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -2.0f, V(18.2f, 5.2f, 0), V(17.0f, 5.6f, 0), V(19.0f, 6.0f, 0), 6.4f, 9.0f, 1.70f, 0.80f, 0.26f); return c; }
extern "C" void prepare() {
	SHUT = 0.14f; EDGE = 0.7f; SLIM = 0.10f;
	hew(BOX, {0.034f, 0.0150f, 1.8f, 260, 0.0011f, 0.110f, 1.6f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 1.0f, 130.0f, 0.7f, 0.3f, 0.8f, 0.3f); return c; }
static const float TONE = 0.70f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3) { return 0.0f; }
#define CALM 0.7f
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
