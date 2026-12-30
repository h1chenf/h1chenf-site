// 往上爬的那道石层（zc_cliff_k）底下的崖，八米宽：石层从这面崖上挑出去，崖缩在后头半米到一米，跟着石层从左往右越来越高。
// 四根竖的石骨、三道沟，当中那根最宽、往右歪着，沟一道宽一道窄；挨着石层的地方黑，越往下、越往沟里雾越厚。
// 原点跟 zc_cliff_k 一样（八米正中、左头桥板面上）。左头半根石骨接平走的那段崖 zc_under_a（同一个高低），右头半根接高了三米的 zc_under_a。
#include "core.hpp"
#define FLOOR_Y -4.30f
static const box BOX = {{-4.42f, -4.30f, -3.70f}, {4.42f, 2.75f, -1.05f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(-0.20f, 1.0f, -0.06f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.7f, 71) + 0.012f * gn(p * 2.9f, 72); }
static inline float up_(float x) { return 3.0f * step01(-3.2f, 4.2f, x); }              // 这儿的崖脚比左头高多少：左头对着 0，右头对着 3 米
struct bone { float x, w, lean, z, yaw; };                    // 正中在哪儿、半宽、每高一米往右几米、前脸 z、脸往哪边转
static const bone B_[] = { {-4.05f, 1.15f, -0.05f, -1.98f, 0.06f}, {-1.20f, 1.38f, 0.17f, -1.90f, -0.09f}, {1.62f, 0.98f, 0.11f, -2.10f, 0.13f}, {3.95f, 1.15f, -0.05f, -1.98f, 0.06f} };
static float one(v3 p, const bone& b, int i) {
	const float y = p.y - up_(b.x), x = p.x - b.x - b.lean * (y + 2.0f), f = (p.z - b.z + b.yaw * x + 0.13f * (y + 2.0f)) * 0.985f;
	const float w = b.w - 0.38f * (notches(p.y + 9.0f - 0.25f * x, i & 1 ? 1.25f : 0.85f, i * 40 + (x > 0 ? 310 : 520)) - 0.4f);                    // 两边一截一截进出，不然一道道笔直的像帘子
	return smax(smax(f, 0.78f * (std::fabs(x) - w) + 0.62f * (p.z - b.z + 0.30f), 0.08f), std::fabs(x) - w - 0.42f, 0.08f);
}
static float mass(v3 z) {
	float d = z.z + 2.95f + 0.13f * (z.y - up_(z.x) + 2.0f);
	for (int i = 0; i < 4; i++) d = smin(d, one(z, B_[i], i), 0.06f);
	const float y = z.y + 1.55f + 0.20f * gn(V(z.x * 1.3f, 0, z.z * 1.3f), 96), edge = 3.62f + 0.62f * (notches(-y + 0.22f * z.x, 1.05f, 741) - 0.5f) - 0.14f * y + 0.10f * gn(V(z.y * 1.6f, 0, z.z * 1.6f), 97);      // 右头接高了三米的那段，它的脚只到这儿；再往下是露在外头的，得是一道自己断的边，不能一刀切齐
	const float h = z.y + 0.30f * z.x - 1.2f + 0.05f * gn(V(z.y * 2.3f, 9, z.z * 1.3f), 99), side = 4.34f - 0.50f * (step01(1.20f, 1.08f, h) - step01(0.38f, 0.24f, h)) - 0.66f * step01(-0.52f, -0.66f, h) + 0.08f * gn(V(z.y * 1.9f, 3, z.z * 1.3f), 98);        // 上半截右边压在后头那段崖上，边也得是一截一截断的：一刀切齐了，看着是靠墙立着一块板
	d = carve(d, (side - z.x - 0.35f * (z.z + 2.0f)) * 0.90f, 0.05f);
	return carve(d, smax((edge - z.x - 0.30f * (z.z + 2.0f)) * 0.92f, y * 0.92f, 0.10f), 0.06f);
}
static const shards S = shatter(V(0, -0.8f, -2.4f), V(5.0f, 4.2f, 1.7f), LAY, 5, {V(3.2f, 2.8f, 1.3f), V(0.8f, 0.6f, 0.4f), 0.045f, 4.0f, 0.12f, 0.16f}, 101, [](v3 p) { return 0.4f * step01(0.20f, 0.42f, gn(p * 0.5f + V(13, 0, 7), 95)); });
static float base(v3 p) {
	v3 w = warped(p, 1.8f, 0.10f, 5);
	const float d = cracked(w, S, mass) + 0.06f * chips(p * V(1.0f, 0.55f, 1.0f), 0.90f, 27) + 0.05f * fbm(p * 0.6f, 2, 78);
	const float top = p.x < 0 ? 0.22f + 0.22f * (p.x + 4.0f) : 1.10f + 0.40f * p.x;                                          // 顶上藏在石层后头，不许高过它的上沿
	return smax(d, (p.y - top + 0.62f - 0.24f * (p.z + 1.6f)) * 0.92f, 0.04f);
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { return 0.08f + 0.92f * step01(0.04f, 0.28f, gn(V(p.x * 0.7f, p.y * 0.09f, p.z * 0.4f + 5.0f), 87)); }

#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -1.2f, V(30.8f, 5.2f, 0), V(28.6f, 6.0f, 0), V(32.0f, 6.6f, 0), 4.6f, -8.0f, 1.80f, 0.80f, 0.26f); return c; }
extern "C" void prepare() {
	SHUT = 0.14f; EDGE = 0.7f; SLIM = 0.10f;
	hew(BOX, {0.034f, 0.0150f, 1.8f, 260, 0.0011f, 0.110f, 1.6f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 1.0f, 40.0f, 0.2f, 0.6f, 0.8f, 0.3f); return c; }
static const float TONE = 0.70f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3) { return 0.0f; }
#define CALM 0.7f
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
