// 晒坪左边那根木桩：绳子拽了多少年，往布那边歪过去了。脚底下右边塞过一截劈开的木头顶着，左边的石头让根带得翘起来。
// 桩头砍成斜的，好走雨水。拴绳的地方一圈压一圈，底下还勒着两圈早年剪断了没解的旧绳。左边留着一截枝杈，挂过东西。
#include "core.hpp"
static const box BOX{V(-0.52f, -0.10f, -0.44f), V(1.02f, 3.86f, 0.46f)};
static const float CELL = 0.0066f, LOW = 0.18f;
#include "goods.hpp"
#include "rods.hpp"
#include "wisp.hpp"
#include "posts.hpp"

static const limb POLE = grow({V(-0.085f, -0.34f, -0.01f), V(0.0f, 0.02f, 0.0f), V(0.088f, 0.52f, 0.022f), V(0.158f, 1.02f, 0.010f), V(0.290f, 1.66f, -0.016f), V(0.420f, 2.26f, 0.004f), V(0.520f, 2.82f, 0.020f), V(0.640f, 3.36f, 0.015f), V(0.716f, 3.74f, 0.010f)},
	{0.092f, 0.088f, 0.080f, 0.077f, 0.071f, 0.068f, 0.061f, 0.057f, 0.053f}, 5, 0.90f, 10);
static const spine SP{&POLE};
static const limb STUB = grow({V(0.450f, 2.40f, 0.008f), V(0.392f, 2.495f, 0.030f), V(0.318f, 2.590f, 0.046f), V(0.262f, 2.700f, 0.048f)}, {0.040f, 0.031f, 0.026f, 0.022f}, 6, 0.86f, 6);
static hit pole(v3 p) {
	hit h = branch(p, POLE, 1.35f); if (h.d > 0.06f) return h;
	hewn(h, SP, 0.52f, 2.86f, 0.80f, 1);
	hit b = branch(p, STUB, 0.4f); b.d = smax(b.d, (p.y - 2.655f - 0.55f * (p.x - 0.29f) + 0.010f * gn(p * 60.0f, 861)) * 0.8f, 0.002f); if (b.d < h.d + 0.02f) { float d = smin(h.d, b.d, 0.026f); if (b.d < h.d) h = b; h.d = d; }
	h.deep = 1.20f; h.W = 0.066f; v3 tip = V(0.700f, 3.655f, 0.010f), n = norm(V(-0.62f, 1.0f, 0.18f)); h.d = smax(h.d, dot(p - tip, n) + 0.0030f * std::cos(p.z * 95.0f) + 0.0020f * gn(p * 55.0f, 862), 0.0035f);      // 桩头斜着两三斧子砍下来的
	float s = p.y; h.d += 0.0050f * step01(0.022f, 0.004f, std::fabs(s - 3.372f)) - 0.0f; h.worn = 0.55f * bell(s - 1.36f, 0.20f) * step01(-0.04f, 0.05f, p.z);              // 齐胸那一段让手扶光了；拴绳的地方勒进去半指深
	return h;
}
// 脚下：右边一截劈开的木头斜着顶住，石头围一圈
static const rock_ PILE[] = {{V(-0.205f, 0.075f, 0.040f), V(0.150f, 0.095f, 0.125f), 0.3f, -0.46f, 11}, {V(-0.060f, 0.040f, 0.225f), V(0.135f, 0.088f, 0.095f), 1.2f, -0.08f, 12}, {V(0.150f, 0.030f, 0.205f), V(0.110f, 0.072f, 0.088f), 0.4f, 0.12f, 13}, {V(-0.070f, 0.052f, -0.215f), V(0.155f, 0.108f, 0.100f), 0.2f, -0.12f, 14}, {V(0.190f, 0.036f, -0.190f), V(0.120f, 0.078f, 0.090f), 2.0f, 0.10f, 15}, {V(-0.395f, 0.018f, 0.130f), V(0.075f, 0.050f, 0.066f), 0.9f, 0.10f, 16}};
static hit wedge_(v3 p) { hit h = stick(p, V(0.120f, 0.330f, 0.055f), V(0.420f, -0.060f, 0.100f), 0.034f, 0.060f, 21, 0.96f, 0.010f, 0.0f); if (h.d < 0.03f) { h.d = smax(h.d, dot(p - V(0.27f, 0.135f, 0.078f), norm(V(0.62f, 0.62f, 0.42f))) - 0.014f, 0.004f); h.deep = 1.0f; } return h; }      // 劈开的，有一面是平的
static const float R = 0.0125f;
static const strand C1 = coil(SP, 3.730f, 3.3f, R, 71, 0.05f, 0.0265f, 0.92f, {V(0.012f, -0.030f, 0.020f), V(0.020f, -0.120f, 0.030f), V(0.010f, -0.240f, 0.024f), V(0.026f, -0.360f, 0.030f)}, 1.0f);
static const strand C2 = coil(SP, 3.520f, 2.1f, 0.0095f, 72, 2.6f, 0.0200f, 0.72f, {V(-0.020f, -0.026f, 0.012f), V(-0.026f, -0.070f, 0.014f)}, 1.2f);
static const strand C3 = coil(SP, 2.985f, 1.6f, 0.0085f, 73, 4.0f, 0.0190f, 0.62f, {V(0.012f, -0.024f, 0.016f), V(0.010f, -0.055f, 0.020f)}, 1.3f, 0.006f);
static const spine SB{&STUB};
static const strand LOOP = coil(SB, 0.215f, 2.3f, 0.0085f, 74, 1.0f, 0.0190f, 0.66f, {V(-0.012f, -0.024f, 0.012f), V(-0.018f, -0.085f, 0.018f), V(-0.010f, -0.160f, 0.016f), V(-0.022f, -0.215f, 0.022f)}, 1.3f);      // 枝杈上也拴过一道，剩个绳头
static const std::vector<const strand*> CORDS = {&C1, &C2, &C3, &LOOP};
static void build(v3 p, hit& h) {
	put(h, pole(p)); if (p.y > 2.1f && !NO_THIN) for (const strand* k : CORDS) put(h, rope(p, *k));
	if (p.y < 0.50f) { put(h, wedge_(p)); footing(p, h, PILE, 0.020f, 0.050f, 95); }
}
static bool sew() { for (const strand* k : CORDS) THIN.push_back(thread(*k, 0.0018f, 7)); return true; }
static const bool SEWN_ = sew();
extern "C" void prepare() { cast_thin(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat == WOOD && q.id < 20) c.alb = c.alb * mix(1.0f, 0.62f, step01(0.20f, 0.70f, n.x) * step01(1.25f, 0.55f, p.y));      // 脚底下溅得透湿，更黑：削平的那一面正对着太阳，亮棱才压得在 3 到 4 格
	if (q.mat == WOOD && q.id < 20) { float w = step01(0.42f, 0.10f, std::fabs(p.y - 3.05f + 0.10f * gn(p * V(9, 3, 9), 863)) * 1.0f) * step01(0.10f, 0.45f, gn(V(p.x * 40.0f, p.y * 2.2f, p.z * 40.0f), 864)); c.alb = c.alb * mix(1.0f, 0.55f, w); }      // 绳子底下滴下来的水，一道道深的
}
#include "goods_end.hpp"
