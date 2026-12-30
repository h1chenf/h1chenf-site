// 远灰崖（下崖那屏右边，第一章 z -15 往里）：二十多米高的一整座山头，高得出画，左沿一折一折往外探，脚下化进雾里。永远隔着雾看，所以只要一张脸、几道大棱，不做小东西。
// 几道竖着的大棱往右后歪着，朝右的那半边窄、迎光，朝左的那半边宽、背光；棱和棱当中是深沟，雾就停在沟里。照主美的小样 V13。
// 原点在 第一章 (125.85, -0.87, -15)。脚伸到地面底下 4 米，脚底那三四米留给雾，不做细。
// 头一版是照 z -30 做的，搭房间的那边试过，放远了在崖边路那屏会先露出来，所以挪到 z -15、整个缩到 FIT 倍：下崖那屏里跟原来一样大。底下的数都是原来的米数，big() 换算。
#include "core.hpp"
#define FLOOR_Y -4.1f
static const box BOX = {{-10.4f, -4.1f, -3.65f}, {16.8f, 21.9f, 2.05f}};
static constexpr float FIT = 0.785f;
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.26f, 1.0f, 0.05f));                       // 层理往左高
static inline v3 big(v3 p) { return (p - V(0, 1.77f, 0)) * (1.0f / FIT); }
static float bed(v3 p) { p = big(p); return FIT * ( dot(LAY, p) + 0.3f * gn(p * 0.12f, 71) + 0.08f * gn(p * 0.5f, 72)); }
// 外沿：左边照小样描的，右边自己收下去，单独摆着也是一座山头
// 每一折都是一长段直的陡面接一个窄台，不许鼓一下凹一下：头一版一鼓一凹，看着是一张侧脸
// 脚底不往左撇，直着插进雾里：撇出去的那一截会在崖边路那屏的右边先露出来
static const float RIM[][2] = {{-10.8f, -8.5f}, {-10.5f, -0.4f}, {-9.75f, 4.3f}, {-8.55f, 5.0f}, {-7.85f, 9.6f}, {-6.95f, 10.1f}, {-6.35f, 13.0f}, {-4.25f, 14.1f}, {-3.05f, 18.6f}, {-1.75f, 19.3f}, {-0.35f, 23.6f}, {1.9f, 24.9f}, {5.6f, 24.2f}, {7.4f, 21.3f}, {9.9f, 19.6f}, {10.8f, 15.9f}, {13.6f, 13.6f}, {14.4f, 9.4f}, {17.0f, 6.6f}, {18.2f, 1.2f}, {20.6f, -8.5f}};
struct rib { float x, z, top, lean, left, right; };                      // 地面那儿棱在哪、多靠前、顶多高、往上一米往右歪多少、两边的面各斜多少
static const rib R_[] = {
	{-9.6f, -1.15f, 9.1f, 0.30f, 0.62f, 0.95f}, {-6.1f, -0.30f, 14.9f, 0.31f, 0.55f, 1.25f}, {-1.2f, 0.75f, 21.6f, 0.20f, 0.48f, 1.05f}, {4.9f, 1.35f, 24.6f, 0.06f, 0.42f, 1.35f}, {10.4f, 0.55f, 19.3f, -0.05f, 0.50f, 1.10f}, {15.2f, -0.55f, 8.6f, -0.10f, 0.55f, 0.90f},
};
static inline v3 bow(v3 p) { return warped(p, 7.0f, 0.12f, 1); }
static float base(v3 p) {
	p = big(p); const v3 w = bow(p); const float s = dot(LAY, w) + 60.0f, r = s + 0.45f * gn(V(w.x * 0.1f, s * 0.55f, 3.0f), 17), torn = step01(-0.05f, 0.25f, gn(V(w.x * 0.08f, s * 0.30f, 7.0f), 19));
	const float a = 0.36f * (notches(s, 1.9f, 11) - 0.5f) + mix(0.12f, 0.36f, torn) * (notches(r, 0.74f, 12) - 0.5f) + 0.13f * torn * (notches(r, 0.31f, 13) - 0.5f);      // 外沿上三种大小的断口，碎的地方碎、整的地方整：远看也得是石头断的，不是纸板剪的
	float d = w.z + 3.3f + a;                                             // 沟底
	for (int i = 0; i < 6; i++) {
		const rib& r = R_[i]; const float h = notches(s + 3.7f * i, 4.6f, 20 + i), u = w.x - r.x - r.lean * w.y - 0.7f * (h - 0.5f), k = r.z - 0.042f * std::fmax(w.y, -4.0f) - 1.8f * step01(-1.2f, 0.6f, w.y - r.top + 0.5f * u * r.lean);
		const float l = 1.0f / std::sqrt(1 + sqr(r.left)), q = 1.0f / std::sqrt(1 + sqr(r.right));
		d = std::fmin(d, std::fmax((w.z - k - r.left * u) * l, (w.z - k + r.right * u) * q) + 0.22f * (notches(s + 1.9f * i, 1.7f, 30 + i) - 0.5f));
	}
	d = smax(d, poly_d(w.x + a, w.y - 0.3f * a, RIM, 21), 0.04f);
	return std::fmax(d, -4.4f - w.z) * 0.80f * FIT;
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { p = big(p); return 0.15f + 0.85f * step01(0.0f, 0.25f, gn(V(p.x * 0.16f, p.y * 0.03f, 5.0f), 87)); }

#define LULL(p) V(0.18f, 0.18f, 1.0f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", 8.8f, V(4.6f, 5.2f, 0), V(3.0f, 5.0f, 0), V(5.0f, 4.6f, 0), 5.5f, 12.0f, 2.5f, 0.55f, 0.35f); return c; }
extern "C" void prepare() {
	SHUT = 0.27f; EDGE = 0.0f; SLIM = 0.31f;
	hew(BOX, {0.10f, 0.043f, 2.4f, 45, 0.0032f, 0.27f, 4.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.8f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
// 隔着雾，正面照不到光，棱全看不出来：把朝右的半边画浅、朝左的画深，层理压几道深线，沟底最深。雾会冲掉一多半，剩下的正好隐隐约约
static float tint(v3 p) {
	const v3 n = MID.up(p, 0.30f), q = big(p); const float s = dot(LAY, bow(q)) + 60.0f, f = s / 1.7f - std::floor(s / 1.7f), g = s / 0.62f - std::floor(s / 0.62f);
	return (1.0f + 0.75f * step01(0.10f, 0.65f, n.x) - 0.42f * step01(0.10f, 0.65f, -n.x)) * (1.0f - 0.50f * step01(0.12f, 0.02f, std::fabs(f - 0.88f))) * (1.0f - 0.28f * step01(0.16f, 0.04f, std::fabs(g - 0.88f))) * mix(0.55f, 1.0f, step01(-0.5f, 0.3f, jut(G, p, 0.6f)));
}
#define SHADE(p) tint(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
