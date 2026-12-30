// 停在明暗线上的拖架：两根长木杆绑成的，人在前头拉着走。人撒手走了：两根弯把手落在晴天里的地上，套在胸前拉的带子摊在前头；
// 箱子正好压在线上，左半边晒得发白、干裂、板缝张开、盖板翘起来，右半边泡在雨里，黑的，长了厚苔。
// 世界里 x = 0 就是那条线。镜头那边是雨，左头是晴天。
#include "core.hpp"
static const box BOX{V(-2.72f, -0.05f, -0.62f), V(1.30f, 0.74f, 0.66f)};
static const float CELL = 0.0058f, LOW = 0.12f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static inline v3 loc(v3 p) { return p; }
static v3 wor(v3 q) { return q; }
// 杆子：后头平躺在地上，前头是天生的弯把，拱起来再落到地上
static const limb NEAR_ = grow({V(-2.090f, 0.026f, 0.214f), V(-1.900f, 0.090f, 0.226f), V(-1.560f, 0.182f, 0.246f), V(-1.160f, 0.186f, 0.272f), V(-0.780f, 0.090f, 0.302f), V(-0.440f, 0.036f, 0.326f), V(0.0f, 0.033f, 0.352f), V(0.620f, 0.040f, 0.392f), V(1.190f, 0.028f, 0.430f)}, {0.0200f, 0.0215f, 0.0240f, 0.0270f, 0.0300f, 0.0320f, 0.0330f, 0.0350f, 0.0340f}, 1, 1.0f, 8);
static const limb FAR_ = grow({V(-1.900f, 0.026f, -0.190f), V(-1.740f, 0.120f, -0.206f), V(-1.430f, 0.236f, -0.232f), V(-1.050f, 0.216f, -0.266f), V(-0.720f, 0.096f, -0.300f), V(-0.420f, 0.036f, -0.322f), V(0.0f, 0.033f, -0.346f), V(0.600f, 0.030f, -0.388f), V(1.120f, 0.036f, -0.420f)}, {0.0205f, 0.0215f, 0.0240f, 0.0270f, 0.0300f, 0.0320f, 0.0330f, 0.0350f, 0.0350f}, 2, 1.0f, 8);
static const spine SN{&NEAR_}, SF{&FAR_};
static float along(const limb& m, float x) { const strand& k = m.k; for (size_t i = 1; i < k.q.size(); i++) if (k.q[i].x >= x) return k.s[i - 1] + (x - k.q[i - 1].x) / std::fmax(k.q[i].x - k.q[i - 1].x, 1e-6f) * (k.s[i] - k.s[i - 1]); return k.s.back(); }
struct rung_ { float x, over, y, r; int id; };
static const rung_ RU[] = {{-1.290f, 0.055f, 0.034f, 0.0190f, 11}, {-0.700f, 0.070f, 0.040f, 0.0175f, 12}, {-0.180f, 0.090f, 0.050f, 0.0165f, 13}, {0.340f, 0.070f, 0.052f, 0.0180f, 14}, {0.900f, 0.100f, 0.048f, 0.0170f, 15}};
static v3 rung_end(const rung_& r, float side) { v3 a = SN.at(along(NEAR_, r.x)), b = SF.at(along(FAR_, r.x + 0.03f * (r.id % 3 - 1))), d = norm(a - b); return (side > 0 ? a + d * r.over : b - d * (r.over + 0.02f)) + V(0, r.y, 0); }
static std::vector<strand> lashes() {                                                              // 横档绑在杆子上：绕四五道
	std::vector<strand> k; int n = 101;
	for (const rung_& r : RU) for (float g : {1.0f, -1.0f}) {
		const spine& S = g > 0 ? SN : SF; float at = g > 0 ? along(NEAR_, r.x) : along(FAR_, r.x + 0.03f * (r.id % 3 - 1)), pr = S.r(at), up = 0.5f * (r.y + r.r - pr), tall = 0.5f * (pr + r.y + r.r) + 0.0058f; v3 c = S.at(at) + V(0, up, 0); std::vector<v3> q;
		for (int i = 0; i <= 34; i++) { float a = i * 0.7854f, w = 0.012f * std::sin(i * 0.39f + r.id), wide = 1.06f * std::fmax(pr, r.r) + 0.0062f; v3 u = norm(V(0.70f, 0, (((int)(i / 8)) & 1) ? 0.72f : -0.72f)); q.push_back(c + V(0, tall * std::sin(a), 0) + u * (wide * std::cos(a)) + V(w * 0.5f, 0, w * 0.5f)); }
		k.push_back(lay(q, 0.0068f, n++, 1.1f, 0.0f, false, 2));
	}
	return k;
}
static const std::vector<strand> LASH = lashes();
static const plank DECK[] = {
	{V(0.020f, 0.110f, 0.235f), V(0.680f, 0.0105f, 0.070f), 0.0f, 0.0f, 0.0f, 21, true, 0.005f}, {V(-0.050f, 0.110f, 0.075f), V(0.700f, 0.0105f, 0.078f), 0.01f, 0.0f, 0.0f, 22, true, 0.005f}, {V(0.040f, 0.110f, -0.090f), V(0.690f, 0.0105f, 0.074f), -0.01f, 0.0f, 0.0f, 23, true, 0.005f}, {V(-0.020f, 0.110f, -0.245f), V(0.660f, 0.0105f, 0.070f), 0.0f, 0.0f, 0.0f, 24, true, 0.005f}};

// 大箱子八十多公分长，方方正正（再长一点就像棺材了）；后头跟着一只小的，滑下来斜靠着它
static const v3 TC = V(0.000f, 0.336f, 0.004f), TR = V(0.428f, 0.214f, 0.240f);
static const float TY = 0.030f;
static inline v3 in_box(v3 q) { return into(q - TC, TY, 0.0f, 0.0f); }
static inline v3 of_box(v3 b) { return roty(b, -TY) + TC; }
static void trunk(v3 q, hit& h) {
	v3 b = in_box(q); float far = brick(b, TR + V(0.05f, 0.09f, 0.05f), 0.0f); if (far > 0.08f) { h.d = std::fmin(h.d, far); return; }
	const float th = 0.0115f; int id = 30;
	for (int side = 0; side < 2; side++) for (int i = 0; i < 3; i++) {                       // 前后两面各三块横板，晒干的那头缩了，板缝张开
		float g = side ? -1.0f : 1.0f, H = TR.y / 3.0f, y = -TR.y + H * (2 * i + 1); int n = id + side * 3 + i;
		hit k = board(b, {V(0.004f * (i - 1), y, g * (TR.z - th)), V(TR.x, H - 0.0010f - 0.0f, th), 0, 0, 0.004f * (rnd1(n, 744) - 0.5f), n, false, 0.0045f}); float dry = step01(0.05f, -0.36f, b.x);
		k.d = smax(k.d, std::fabs(b.y - y) - H + 0.0010f + 0.0042f * dry, 0.003f); k.d += 0.0f; put(h, k);
	}
	for (int e = 0; e < 2; e++) for (int i = 0; i < 2; i++) { float g = e ? -1.0f : 1.0f, H = TR.y / 2.0f; int n = id + 6 + e * 2 + i; put(h, board(b, {V(g * (TR.x - th), -TR.y + H * (2 * i + 1), 0), V(TR.z - 2 * th, H - 0.0012f, th), Q, 0, 0, n, false, 0.004f})); }
	{ hit c; c.id = 45; c.tone = 0.25f; c.d = brick(b, TR - V(2 * th, 2 * th, 2 * th), 0.002f); c.t = b.x; c.a = b.y; c.b = b.z; put(h, c); }
	const float LW[3] = {0.082f, 0.094f, 0.072f}; float z = -TR.z - 0.014f;                // 盖子三块顺着长的板，晒着的那头翘起来
	for (int i = 0; i < 3; i++) { float zc = z + LW[i]; z += 2 * LW[i]; float s = sat((-b.x - 0.02f) / 0.43f), lift = (i == 0 ? 0.026f : i == 1 ? 0.056f : 0.014f) * s * s; put(h, board(b - V(0, lift, 0), {V(-0.008f + 0.010f * (i - 1), TR.y + 0.0110f, zc), V(TR.x + 0.022f, 0.0110f, LW[i] - 0.0014f), 0, 0.0f, 0, 46 + i, true, 0.005f, 0.0f, 0.004f * s})); }
	for (float x : {-0.265f, 0.285f}) {                                                        // 两道铁箍
		float o = std::fmax(std::fabs(b.y - 0.012f) - TR.y - 0.013f, std::fabs(b.z) - TR.z - 0.0015f), lift = x < 0 ? 0.004f : 0.0f; put(h, iron(smax(std::fabs(o - 0.0022f - lift) - 0.0022f, std::fabs(b.x - x - 0.003f * gn(V(b.y * 9.0f, b.z * 9.0f, x), 736)) - 0.0170f, 0.0018f), V(b.x - x, b.y, b.z), x < 0 ? 51 : 52, 0.15f));
	}
	hit rot; rot.d = len(V((b.x - 0.440f) / 1.25f, b.y + 0.240f, b.z - 0.20f)) - 0.125f * (1.0f + 0.45f * gn(b * 17.0f, 752) + 0.25f * gn(b * 52.0f, 753)); h.d = far < 0.06f && b.x > 0.20f && h.mat == WOOD && h.id >= 30 && h.id < 50 ? smax(h.d, -rot.d, 0.004f) : h.d;      // 泡在雨里的那头，底角烂穿了
}
static const seat SM = {V(0.640f, 0.256f, 0.020f), 0.20f, 0.0f, 0.075f, }; 
static const crate SMALL = {V(0.165f, 0.132f, 0.185f), 0.0100f, 2, 2, 2, false, false, true, 200, 0.6f, 0.95f};
static void little(v3 q, hit& h) {
	v3 b = in_(q, SM); float far = brick(b, SMALL.r + V(0.03f, 0.03f, 0.03f), 0.0f); if (far > 0.05f) { h.d = std::fmin(h.d, far); return; }
	hit k; crated(k, b, SMALL); k.d = smax(k.d, -(len(V(b.x - 0.175f, b.y + 0.145f, (b.z - 0.10f) * 0.8f)) - 0.075f * (1.0f + 0.5f * gn(b * 21.0f, 754))), 0.003f); put(h, k);      // 角上烂掉一口
	for (float g : {1.0f, -1.0f}) put(h, iron(smax(std::fabs(std::fmax(std::fabs(b.y) - SMALL.r.y, std::fabs(b.z) - SMALL.r.z) - 0.0015f) - 0.0016f, std::fabs(b.x - g * 0.118f) - 0.0125f, 0.0014f), b, 240 + (g > 0), 0.1f));
}
static std::vector<strand> binds() {
	const float w = 0.0125f, X = TR.x, Y = TR.y, Z = TR.z; std::vector<strand> k; auto at = [&](float x, float y, float z) { return of_box(V(x, y, z)); };
	k.push_back(route({at(-0.120f, Y + 0.026f + w, 0.10f), at(-0.116f, Y + 0.024f + w, Z + w), at(-0.110f, -Y - 0.140f, Z + 0.115f), at(-0.110f, -Y - 0.160f, -Z - 0.100f), at(-0.122f, Y + 0.024f + w, -Z - w)}, 0.022f, 0.0098f, 61, true, 0.003f, 1.25f));
	k.push_back(route({at(0.150f, Y + 0.022f + w, 0.10f), at(0.156f, Y + 0.022f + w, Z + w), at(0.176f, -Y - 0.140f, Z + 0.130f), at(0.176f, -Y - 0.160f, -Z - 0.120f), at(0.146f, Y + 0.022f + w, -Z - w)}, 0.022f, 0.0098f, 62, true, 0.003f, 1.25f));
	k.push_back(route({V(-0.690f, 0.060f, 0.05f), V(-0.712f, 0.152f, 0.052f), at(-X - w - 0.030f, Y + 0.030f + w, 0.050f), at(-0.120f, Y + 0.036f + 2 * w, 0.045f), at(0.152f, Y + 0.030f + 2 * w, 0.040f), at(X + w + 0.022f, Y + 0.022f + w, 0.036f), V(0.560f, 0.406f, 0.034f), V(0.800f, 0.386f, 0.030f), V(0.845f, 0.364f, 0.030f), V(0.890f, 0.116f, 0.036f), V(0.905f, 0.054f, 0.036f)}, 0.026f, 0.0098f, 63, false, 0.003f, 1.25f));
	v3 n0 = at(-0.114f, 0.040f, Z + 0.036f); k.push_back(trefoil(n0, V(0, 0.2f, 1), V(0, 1, 0), 0.031f, 0.0098f, 64, 1.25f, 0.6f, 0.3f));
	k.push_back(lay({n0 + V(-0.008f, -0.02f, 0.012f), n0 + V(-0.036f, -0.080f, 0.030f), n0 + V(-0.040f, -0.180f, 0.038f), n0 + V(-0.014f, -0.300f, 0.046f)}, 0.0094f, 65, 1.2f, 0.9f)); k.push_back(lay({n0 + V(0.010f, -0.02f, 0.012f), n0 + V(0.028f, -0.070f, 0.024f), n0 + V(0.030f, -0.150f, 0.030f)}, 0.0094f, 66, 1.2f, 0.9f));
	// 套在胸前拉的带子：几股并成一条，两头还系在把手上，中间那截编得硬，撒手以后立着边摊在亮地上
	auto band = [](int i, float o) { static const v3 C[] = {V(-1.690f, 0.176f, 0.262f), V(-1.720f, 0.196f, 0.246f), V(-1.752f, 0.150f, 0.222f), V(-1.800f, 0.050f, 0.300f), V(-1.920f, 0.016f, 0.400f), V(-2.160f, 0.016f, 0.420f), V(-2.420f, 0.040f, 0.330f), V(-2.570f, 0.046f, 0.110f), V(-2.560f, 0.046f, -0.130f), V(-2.390f, 0.038f, -0.330f), V(-2.110f, 0.014f, -0.390f), V(-1.840f, 0.014f, -0.350f), V(-1.640f, 0.060f, -0.290f), V(-1.560f, 0.190f, -0.250f), V(-1.530f, 0.236f, -0.222f), V(-1.500f, 0.206f, -0.200f)};
		static const float UPR[] = {0.2f, 0.0f, 0.2f, 0.5f, 0.2f, 0.25f, 0.95f, 1.0f, 1.0f, 0.90f, 0.20f, 0.10f, 0.4f, 0.2f, 0.0f, 0.2f}; v3 d = i ? C[i] - C[i - 1] : C[1] - C[0], side = norm(V(-d.z, 0, d.x)); float u = UPR[i]; return C[i] + (V(0, 1, 0) * u + side * (1.0f - u)) * o; };
	for (int j = 0; j < 5; j++) { std::vector<v3> q; for (int i = 0; i < 16; i++) q.push_back(band(i, 0.0145f * (j - 2.0f))); k.push_back(lay(q, 0.0084f, 71 + j, 1.15f)); }
	return k;
}
static const std::vector<strand> TIE = binds();
static const v3 T0 = V(1.185f, 0, 0.430f), T1 = V(1.115f, 0, -0.420f), T2 = V(-2.080f, 0, 0.214f), T3 = V(-1.890f, 0, -0.190f);

static void build(v3 p, hit& h) {
	v3 q = loc(p);
	for (const limb* m : {&NEAR_, &FAR_}) { hit t = branch(q, *m, 0.7f); t.deep = 0.7f; t.W = 0.03f; float x0 = m == &NEAR_ ? -2.080f : -1.890f; t.d = smax(t.d, x0 - q.x, 0.004f); t.worn = step01(-1.50f, -1.72f, q.x); put(h, t); }
	for (const rung_& r : RU) { hit t = stick(q, rung_end(r, -1), rung_end(r, 1), r.r, r.r * 0.92f, r.id, 0.95f, 0.006f, 0.006f); put(h, t); }
	if (std::fabs(q.y - 0.110f) < 0.06f) for (const plank& b : DECK) put(h, board(q, b));
	trunk(q, h); little(q, h);
	for (const strand& k : LASH) put(h, rope(q, k));
	for (const strand& k : TIE) put(h, rope(q, k));
	{   // 雨里那半边：盖板上、小箱子上、板子上盖着的苔，一垫一垫的，过了线就没了
		v3 b = in_box(q), s = in_(q, SM); float n = 0.5f + 0.5f * gn(q * V(11, 5, 11), 741) + 0.45f * gn(q * V(31, 9, 31), 742), on = step01(0.02f, 0.20f, q.x + 0.05f * gn(q * V(9, 9, 9), 743)), tall = 0.030f * on * sat(1.35f * n) - 0.004f;
		float a = smax(std::fmax(b.y - TR.y - 0.022f - tall, TR.y + 0.004f - b.y), std::fmax(std::fabs(b.x - 0.10f) - 0.345f, std::fabs(b.z) - TR.z - 0.006f), 0.014f), c = smax(std::fmax(s.y - SMALL.r.y - 0.8f * tall, SMALL.r.y - 0.010f - s.y), std::fmax(std::fabs(s.x) - SMALL.r.x + 0.004f, std::fabs(s.z) - SMALL.r.z + 0.004f), 0.012f);
		float e = smax(std::fmax(q.y - 0.121f - 1.1f * tall, 0.112f - q.y), std::fmax(std::fabs(q.x - 0.44f) - 0.27f, std::fabs(q.z) - 0.31f), 0.012f); if (tall > 0.0f) put(h, cushion(std::fmin(a, std::fmin(c, e)) * 0.8f, q, 95));
	}
	if (p.y < 0.14f) for (int i = 0; i < 4; i++) { v3 c = i == 0 ? T0 : i == 1 ? T1 : i == 2 ? T2 : T3; float wide = i < 2 ? 0.13f : 0.07f, tall = i < 2 ? 0.040f : 0.018f, dx = std::fmax(std::fabs(p.x - c.x + (i < 2 ? 0.02f : -0.05f)) - 0.09f, 0.0f); put(h, silt(p, std::sqrt(dx * dx + sqr(std::fmax(std::fabs(p.z - c.z) - 0.02f, 0.0f))), tall, wide, 92 + i)); }
}
extern "C" void prepare() { cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float dry_at(v3 p) { return step01(0.045f, -0.045f, p.x + 0.030f * gn(V(p.x * 7.0f, p.y * 7.0f, p.z * 7.0f), 746) + 0.012f * gn(p * 34.0f, 747)); }      // 1 = 晴天那边。线在箱子上不是刀切的，来回渗过几寸
static float soak(v3 p) { float w = 1.0f - dry_at(p); return w * (0.55f * step01(0.42f, 0.10f, p.y + 0.10f * gn(p * V(5, 3, 5), 818)) + 0.25f); }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) {
	float dry = dry_at(p); v3 b = in_box(p), g = V(q.a * 60.0f, q.t * 2.0f + q.id * 3.7f, q.b * 60.0f);
	if (q.mat == WOOD) {
		// 晒着的：灰白，纹里头还留着一点暖，裂缝黑；正对太阳的顶面最白
		float h = 0.5f + 0.5f * gn(g, 748), up = step01(0.2f, 0.8f, n.y), was = dot(c.alb, V(0.3f, 0.6f, 0.1f)) / mix(0.36f, 0.17f, up); v3 sun = V(1.0f, 0.985f, 0.94f) * ((0.50f + 0.16f * h + 0.10f * gn(p * V(5, 5, 5), 749) + 0.07f * up) * clampf(0.25f + 0.80f * was, 0.22f, 1.18f) * mix(1.0f, 0.30f, checks(q)));
		c.alb = mix(c.alb * 0.72f, sun, dry); c.rough = mix(c.rough, 0.92f, dry); c.damp = mix(c.damp + 0.25f, 0.0f, dry);
		if (dry < 0.98f) { float a = (1.0f - dry) * step01(-0.10f, 0.40f, n.y + 0.40f * gn(p * 9.0f, 838)) * step01(-0.05f, 0.25f, gn(p * V(6, 5, 6), 839) + 0.45f * gn(p * V(19, 15, 19), 840)); c.alb = mix(c.alb, moss_tone(p, 0.0f, 0.0f), 0.85f * a); c.rough = mix(c.rough, 0.97f, a); c.damp = mix(c.damp, 0.35f, a); }
		float tide = bell(p.x + 0.030f * gn(V(p.x * 7.0f, p.y * 7.0f, p.z * 7.0f), 746) - 0.040f, 0.012f) * (0.5f + 0.5f * gn(p * 40.0f, 750)); c.alb = mix(c.alb, V(0.40f, 0.39f, 0.36f), 0.45f * tide);                                  // 水退到哪儿，一道白碱
		for (float x : {-0.265f, 0.285f}) if (q.id >= 30 && q.id < 50) rust(c, b.x - x, 0.10f - b.y, 0.26f, 0.020f, x < 0 ? 0.35f : 0.85f, b + V(x, 0, 0));
	}
	if (q.mat == ROPE) { c.alb = mix(c.alb * 0.70f, V(0.66f, 0.62f, 0.52f) * (0.55f + 0.55f * lay_of(q.a, q.t, q.W)) * (1.0f + 0.25f * gn(p * 24.0f, 54)), dry); c.damp = mix(c.damp + 0.2f, 0.0f, dry); }
	if (q.mat == IRON) { c.alb = mix(c.alb, c.alb * 1.6f + V(0.030f, 0.016f, 0.008f), dry); c.rough = mix(c.rough, 0.90f, dry); c.damp = mix(c.damp, 0.0f, dry); }
	if (q.mat == MUD) { c.alb = mix(c.alb, V(0.34f, 0.31f, 0.26f) * (1.0f + 0.3f * gn(p * 60.0f, 751)), dry); c.rough = mix(c.rough, 0.95f, dry); c.damp = mix(c.damp, 0.0f, dry); }
	if (q.mat == WOOD || q.mat == IRON) splash(p, n, c, 0.10f, 0.6f * (1.0f - 0.7f * dry));
	if (q.mat == WOOD && q.id < 20) { c.damp *= 0.5f; c.rough = mix(c.rough, 0.90f, 0.5f); }          // 杆子和横档：湿减一半。棱上一线一线的反光比一个像素还细，人一走就闪
}
#include "goods_end.hpp"
