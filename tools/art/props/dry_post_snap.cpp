// 晒坪右边那根木桩：半当腰上头断了，上半截没全掉下来，茬子连着皮，头朝下挂在旁边。早年拴在桩头上的绳子跟着它耷拉到地上；后来的人在断口底下重新拴了一道，布就越挂越低。原点是它的脚。
#include "core.hpp"
static const box BOX{V(-0.46f, -0.10f, -0.42f), V(1.06f, 2.72f, 0.44f)};
static const float CELL = 0.0066f, LOW = 0.18f;
#include "goods.hpp"
#include "rods.hpp"
#include "wisp.hpp"
#include "posts.hpp"

static const limb POLE = grow({V(0.040f, -0.34f, 0.0f), V(0.0f, 0.02f, 0.0f), V(-0.030f, 0.60f, 0.012f), V(-0.026f, 1.20f, -0.010f), V(-0.060f, 1.75f, 0.004f), V(-0.072f, 2.18f, 0.010f), V(-0.066f, 2.62f, 0.014f)}, {0.098f, 0.093f, 0.086f, 0.082f, 0.077f, 0.073f, 0.070f}, 5, 0.92f, 10);
static const limb TOP_ = grow({V(-0.020f, 2.470f, 0.020f), V(0.075f, 2.300f, 0.030f), V(0.190f, 2.020f, 0.036f), V(0.330f, 1.640f, 0.052f), V(0.452f, 1.270f, 0.050f), V(0.540f, 0.930f, 0.062f)}, {0.066f, 0.069f, 0.065f, 0.060f, 0.055f, 0.050f}, 6, 0.90f, 10);
static const spine SP{&POLE}, ST{&TOP_};
static float shards(float a, float b, int s) { return 0.6f * gn(V(a * 52.0f, b * 52.0f, 0.5f), s) + 0.4f * gn(V(a * 140.0f, b * 140.0f, 3.5f), s + 1); }
static hit pole(v3 p) {
	hit h = branch(p, POLE, 1.35f); h.deep = 1.25f; h.W = 0.078f; hewn(h, SP, 0.46f, 2.36f, 0.79f, 4);
	if (h.d < 0.06f && p.y > 1.9f) {                                       // 断口：左边撕起来一片高的，右边低，当中劈下去一道缝
		float u = p.x + 0.066f, f = shards(p.x, p.z, 861), top = 2.300f + 0.190f * step01(0.012f, -0.052f, u + 0.012f * f) + 0.075f * f - 0.060f * step01(0.0f, 0.05f, u), split = 0.150f * step01(0.0075f, 0.0010f, std::fabs(u + 0.004f - 0.06f * (p.y - 2.2f) + 0.004f * f)); h.d = smax(h.d, (p.y - top + split) * 0.34f, 0.0014f);
	}
	if (p.x > -0.16f && p.y > 0.7f) {
		hit t = branch(p, TOP_, 1.2f); t.deep = 1.2f; t.W = 0.062f; hewn(t, ST, 0.06f, 1.34f, 0.82f, 5, -1.0f);
		if (t.d < 0.06f) { float s = t.t + t.L, f = shards(t.a, t.b, 865); t.d = smax(t.d, (0.085f + 0.050f * f + 0.55f * (t.b) - s) * 0.34f, 0.0014f); v3 e = V(0.548f, 0.965f, 0.060f), n = norm(V(0.52f, -1.0f, 0.22f)); t.d = smax(t.d, dot(p - e, n) + 0.0025f * gn(p * 55.0f, 867), 0.0035f); }      // 朝下的那头还是当年砍斜了的桩头
		put(h, t);
	}
	// 还连着的几缕木筋和皮
	if (len(p - V(-0.01f, 2.34f, 0.02f)) < 0.34f) for (int i = 0; i < 6; i++) { float g = rnd1(i, 868) - 0.5f, k = rnd1(i, 869), r = 0.0045f + 0.0055f * k; v3 a = V(-0.030f + 0.030f * k, 2.215f - 0.05f * k, 0.052f * g * 2.0f + 0.012f), b = V(0.004f + 0.020f * k, 2.385f + 0.03f * k, 0.060f * g * 2.0f + 0.018f), c = V(0.075f + 0.030f * k, 2.255f - 0.08f * k, 0.056f * g * 2.0f + 0.026f); hit t = stick(p, a, b, r * 1.3f, r, 40 + i, 1.05f), u = stick(p, b, c, r, r * 1.2f, 40 + i, 1.05f); t.deep = u.deep = 0.6f; put(h, t); put(h, u); }
	return h;
}
static const rock_ PILE[] = {{V(0.185f, 0.050f, 0.070f), V(0.150f, 0.095f, 0.125f), 0.5f, 0.14f, 51}, {V(-0.190f, 0.060f, 0.030f), V(0.130f, 0.115f, 0.120f), -0.3f, -0.20f, 52}, {V(-0.040f, 0.034f, 0.225f), V(0.140f, 0.074f, 0.090f), 1.0f, 0.02f, 53}, {V(0.050f, 0.046f, -0.210f), V(0.160f, 0.092f, 0.100f), 0.3f, 0.06f, 54}, {V(0.450f, 0.016f, 0.170f), V(0.085f, 0.050f, 0.070f), 1.9f, -0.08f, 55}};
static const float R = 0.0125f;
static const strand C1 = coil(SP, 2.480f, 3.2f, R, 71, 3.2f, 0.0265f, 0.92f, {V(-0.010f, -0.030f, 0.020f), V(-0.004f, -0.110f, 0.030f), V(-0.016f, -0.210f, 0.024f)}, 1.0f);
// 旧绳：还拴在掉下来那截的头上，剩的一截耷拉到地上
static const strand C2 = coil(ST, 1.440f, 2.4f, 0.0100f, 72, 0.4f, 0.0210f, 0.64f, {V(0.016f, -0.030f, 0.012f), V(0.034f, -0.110f, 0.020f), V(0.030f, -0.260f, 0.030f), V(0.046f, -0.440f, 0.032f), V(0.040f, -0.640f, 0.044f), V(0.056f, -0.860f, 0.056f), V(0.090f, -1.020f, 0.074f), V(0.180f, -1.086f, 0.104f), V(0.290f, -1.090f, 0.080f), V(0.350f, -1.092f, 0.020f)}, 1.2f);
static const std::vector<const strand*> CORDS = {&C1, &C2};
static void build(v3 p, hit& h) { put(h, pole(p)); if (!NO_THIN) for (const strand* k : CORDS) put(h, rope(p, *k)); if (p.y < 0.42f) footing(p, h, PILE, 0.020f, 0.050f, 95); }
static bool sew() { for (const strand* k : CORDS) THIN.push_back(thread(*k, 0.0018f, 7)); return true; }
static const bool SEWN_ = sew();
extern "C" void prepare() { cast_thin(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { return 0.0f; }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	if (q.mat != WOOD || q.id > 60) return;
	if (p.y > 2.12f && q.id == 5) { float in = step01(0.060f, 0.045f, std::sqrt(sqr(p.x + 0.068f) + sqr(p.z - 0.012f))) * step01(2.18f, 2.26f, p.y); c.alb = c.alb * mix(1.0f, 1.35f, in); }                     // 断口里头的木头没晒到，浅一点
	if (p.x < 0.25f) c.alb = c.alb * mix(1.0f, 0.66f, step01(0.20f, 0.70f, n.x));                                    // 削平的那一面正对着太阳，泡得更透、更黑，亮棱才压得在 3 到 4 格
	float w = step01(0.10f, 0.45f, gn(V(p.x * 40.0f, p.y * 2.2f, p.z * 40.0f), 864)) * step01(1.1f, 2.0f, p.y); c.alb = c.alb * mix(1.0f, 0.60f, w);
}
#include "goods_end.hpp"
