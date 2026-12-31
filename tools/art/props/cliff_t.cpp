// 顶着路的石墩（栈道 zc_gallery_rib 底下）：一道石棱从雾里直着顶上来，正好垫在那段栈道自己带的几块石头脚下，路就从它肩膀上翻过去。
// 当中一根最高，从左下斜着顶上来，一道斜裂缝从左上劈到右下；右边一根矮两米，往外撇着；左脚下还靠着半截断的。脚化在雾里。断头高低差得开，不像桥墩。
// 后头横着一道跟桥板一般高的石层，两米来厚，底下是空的，看得见雾；两头各留豁口，左右接 zc_cliff_e、zc_cliff_f 那样的石层。
// 原点在栈道正中、桥板的面上。墩子顶在 -1.35 上下，栈道自己的石头插进去三四十厘米；往镜头这边伸到 z 1.6。
#include "core.hpp"
#define FLOOR_Y -7.6f
static const box BOX = {{-4.35f, -7.60f, -4.40f}, {4.75f, 0.75f, 2.55f}};
#define SIDE_U 0.42f
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.140f, 1.0f, -0.10f));
static float bed(v3 p) { return dot(LAY, p) + 0.05f * gn(p * 0.6f, 71) + 0.012f * gn(p * 2.7f, 72); }
struct post { float xl, xr, top, z, flare, lean; int seed; };          // 左沿、右沿（顶上那儿）、顶多高、前脸、往下每米往外撇多少、每往下一米往左几米
static const post P_[] = { {0.52f, 1.62f, -3.75f, 0.42f, 0.05f, -0.05f, 2}, {-3.15f, -2.05f, -5.75f, 0.34f, 0.08f, 0.12f, 3}, {-0.75f, 1.35f, -2.00f, -0.62f, 0.12f, 0.03f, 4} };      // 末了那根是垫在当中的，缩在后头，黑的
static float one(v3 p, const post& b) {
	const float h = std::fmax(b.top - p.y, -0.5f), s = bed(p) + 20.0f, a = notches(s, 2.7f, 500 + b.seed) - 0.45f, c = notches(s + 0.4f, 0.66f, 510 + b.seed) - 0.5f, mid = -b.lean * h;
	const float zf = b.z + 0.05f * h - 0.30f * (notches(s + 0.7f, 2.4f, 520 + b.seed) - 0.4f) - 0.03f * c;
	const float xr = b.xr + mid + b.flare * h - 0.50f * a - 0.03f * c, xl = b.xl + mid - b.flare * h + 0.50f * (notches(s + 0.9f, 3.1f, 530 + b.seed) - 0.4f) + 0.03f * c;
	const float r = (p.x - xr) * 0.90f + (p.z - zf) * 0.44f, l = (xl - p.x) * 0.84f + (p.z - zf) * 0.54f;
	const float top = p.y - b.top + 0.10f * (p.x - 0.5f * (b.xl + b.xr)) - 0.16f * (p.z - 0.4f) * step01(-1.2f, 0.2f, p.z) + 0.16f * (notches(p.x + 30.0f + 0.5f * p.z, 0.62f, 540 + b.seed) - 0.5f);
	const float side = std::fmax(p.x - xr - 0.42f, xl - 0.38f - p.x) * 0.95f;                                        // 两边的面往里斜着进去，不收住，后半截会撑成一整堵墙
	return smax(smax(smax(smax(p.z - zf, r, 0.03f), l, 0.03f), side, 0.05f), top, 0.03f);
}
// 当中那根：整根是一片斜着的石板，从左下顶到右上。前脸从顶上到 -4.4 是一整面素的，底下才退出一道坎；左沿往下一级一级撇出去，右沿 -2.3 往下缩进去一截，探着头
// 栈道自己带的四块石头（前脸 z 0.67 到 0.85，底在 -1.45 到 -1.78）就是它顶上裂开的那几瓣：顶沿跟着它们一瓣高一瓣低，前脸只比它们靠前一拃，看着是一块石头
static float cliffy(float s, float at, float by) { return by * step01(at + 0.03f, at - 0.03f, s); }                  // 到这一层往下，多出去（或者缩进去）这么多，利利的一道坎
static float main_(v3 p) {
	const float s = bed(p), h = -1.2f - p.y, c = notches(s + 20.4f, 0.55f, 511) - 0.5f, mid = -0.205f * h;
	const float zf = 0.98f + 0.045f * h + 0.05f * (p.x + 0.1f) + cliffy(s, -4.45f, 0.34f) + cliffy(s, -5.9f, 0.22f) - 0.025f * c;
	const float xr = 1.10f + mid + 0.075f * h - cliffy(s, -2.35f, 0.34f) + cliffy(s, -4.45f, 0.46f) + cliffy(s, -6.3f, 0.30f) - 0.03f * c;
	const float xl = -1.24f + mid - 0.050f * h - cliffy(s, -1.95f, 0.16f) - cliffy(s, -3.35f, 0.38f) - cliffy(s, -5.2f, 0.42f) + 0.03f * c;
	const float r = (p.x - xr) * 0.94f + (p.z - zf) * 0.34f, l = (xl - p.x) * 0.84f + (p.z - zf) * 0.54f, side = std::fmax(p.x - xr - 0.78f, xl - 0.04f - p.x) * 0.95f;      // 右边那片朝着光，要宽；左边不许比前脸的沿再出去，出去了从正面看是贴在边上的两粒黑渣
	const float x = p.x + 0.16f * (p.z - 0.8f) + 0.05f * gn(V(1, p.y * 1.7f, p.z * 0.9f), 547), t = -0.92f - 0.14f * step01(-0.66f, -0.58f, x) - 0.08f * step01(0.00f, 0.08f, x) - 0.06f * step01(0.62f, 0.70f, x) - 0.12f * step01(0.94f, 1.0f, x);      // 顶是歪的：左边高，右边低大半米，一瓣一瓣矮下去
	const float top = p.y - t - 0.10f * (p.z - 0.8f) + 0.12f * (p.x + 0.1f) + 0.07f * (notches(p.x + 30.0f + 0.5f * p.z, 0.23f, 541) - 0.5f);
	return smax(smax(smax(smax(p.z - zf, r, 0.03f), l, 0.03f), side, 0.05f), top, 0.02f);
}
// 后头连着的石层：跟桥板一般高，前脸 z -1.32，两米来厚
static float shelf(v3 p) {
	const float s = bed(p) + 20.0f, a = notches(s, 0.62f, 561) - 0.5f, c = notches(s + 0.2f, 0.23f, 563) - 0.5f;
	const float top = p.y - 0.12f + 0.34f * step01(-0.86f, -0.98f, p.x) + 0.30f * step01(1.30f, 1.42f, p.x + 0.2f * p.z) - 0.26f * (p.z + 1.30f) + 0.05f * (notches(p.x + 30.0f, 0.8f, 567) - 0.5f);      // 当中高，两头各低一阶
	const float low = -2.10f - 0.14f * p.x + 0.45f * step01(1.05f, 1.20f, p.x) - 0.40f * step01(-1.75f, -1.95f, p.x) + 0.16f * (notches(p.x + 40.0f, 0.7f, 573) - 0.5f) + 0.20f * (p.z + 1.3f) - p.y;
	const float r = (p.x - 2.92f + 0.55f * (notches(s + 0.5f, 1.3f, 569) - 0.4f) - 0.10f * (p.y + 1.0f) + 0.35f * (p.z + 1.3f)) * 0.93f, l = (-2.98f - p.x + 0.50f * (notches(s + 0.8f, 1.1f, 571) - 0.4f) - 0.06f * (p.y + 1.0f) + 0.25f * (p.z + 1.3f)) * 0.96f;
	return smax(smax(smax(p.z + 1.32f + 0.20f * a + 0.05f * c, r, 0.03f), l, 0.03f), smax(top, low, 0.02f), 0.02f);
}
static float form(v3 p) { float d = std::fmin(shelf(p), main_(p)); for (const post& b : P_) d = std::fmin(d, one(p, b)); return d; }
// 当中那根上的斜裂缝：左上到右下，越往下越宽
static float rift(v3 p) { return std::fabs(dot(p - V(-0.55f, -3.7f, 1.0f), norm(V(0.86f, 0.42f, 0.10f))) + 0.07f * gn(V(p.y * 0.9f, 1, p.z * 0.6f), 583)) - 0.035f - 0.018f * sat(-3.0f - p.y); }
static const shards S = shatter(V(0.1f, -3.6f, -0.6f), V(4.4f, 4.6f, 2.9f), LAY, 9, {V(3.4f, 2.6f, 2.2f), V(0.40f, 0.26f, 0.34f), 0.040f, 3.0f, 0.12f, 0.10f}, 683, [](v3 p) { return 0.7f * step01(0.26f, 0.46f, gn(p * V(0.45f, 0.40f, 0.4f) + V(3, 0, 9), 95)); });
static const lumpq BITS[] = { knock({{1.16f, -3.80f, 0.12f}, {0.32f, 0.20f, 0.26f}, 0.5f, 0.24f, 0.32f, 811}), knock({{-2.62f, -5.80f, 0.02f}, {0.26f, 0.17f, 0.22f}, -0.6f, 0.2f, -0.24f, 813}) };      // 落在矮的那两根顶上的
static float base(v3 p) {
	const v3 w = warped(p, 1.9f, 0.06f, 1);
	float d = cracked(w, S, form) + 0.055f * chips(p * V(1.0f, 0.75f, 1.0f), 1.05f, 21) + 0.035f * fbm(p * 0.65f, 2, 77);
	d = carve(d, std::fmax(rift(p), 0.10f - p.z), 0.03f);
	for (const lumpq& q : BITS) d = smin(d, lump_d(p, q) + 0.014f * chips(p, 0.20f, 43), 0.010f);
	return d;
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { return 0.08f + 0.60f * step01(0.04f, 0.28f, gn(V(p.x * 0.7f, p.y * 0.09f, p.z * 0.4f + 5.0f), 87)); }
#define LULL(p) V(0.42f, 1, 1)                                // 朝右的亮面压平，起伏给足了像木头
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", -3.4f, V(8.4f, 5.0f, 0), V(18.5f, 5.0f, 0), V(10.0f, 5.0f, 0), 5.4f, -10.0f, 1.15f, 0.70f, 0.18f); return c; }
extern "C" void prepare() {
	SHUT = 0.12f; EDGE = 0.7f; SLIM = 0.12f;
	hew(BOX, {0.028f, 0.0115f, 2.2f, 400, 0.0010f, 0.090f, 1.4f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(-1.0f, -1.5f, p.y) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("dry_riverbed_rock", 0.12f, 1.0f, 35.0f, 0.5f, 0.3f, 0.9f, 0.3f); return c; }
static const float TONE = 0.72f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3) { return 0.0f; }
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
