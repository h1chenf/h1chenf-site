// 停在明暗线上的拖架：两根长木杆绑成的，人在前头拉着走。把手已经到了晴天里，箱子正好压在线上：左半边晒得发白干裂，右半边泡在雨里长了苔。
// 世界里 x = 0 就是那条线。
#include "core.hpp"
static const box BOX{V(-2.26f, -0.06f, -0.62f), V(1.30f, 1.06f, 0.66f)};
static const float CELL = 0.0062f, LOW = 0.20f;
#define OWNED
#include "case.hpp"
#include "posts.hpp"

static const float TILT = -0.255f, H0 = 0.318f;                            // 拖架往哪边翘；箱子正中那儿杆子离地多高
static inline v3 loc(v3 p) { return into(p - V(0, H0, 0), 0.0f, 0.0f, TILT); }
static v3 wor(v3 q) { float c = std::cos(TILT), s = std::sin(TILT); return V(c * q.x - s * q.y, s * q.x + c * q.y + H0, q.z); }
// 杆子（拖架自己的坐标：x 往后，y 朝上）
static const limb NEAR_ = grow({V(-2.120f, 0.022f, 0.232f), V(-1.500f, 0.004f, 0.250f), V(-0.800f, -0.014f, 0.300f), V(0.0f, 0.000f, 0.352f), V(0.620f, 0.012f, 0.392f), V(1.190f, -0.006f, 0.430f)}, {0.0190f, 0.0235f, 0.0290f, 0.0330f, 0.0350f, 0.0340f}, 1, 1.0f, 8);
static const limb FAR_ = grow({V(-1.980f, 0.040f, -0.214f), V(-1.420f, 0.012f, -0.240f), V(-0.760f, 0.004f, -0.300f), V(0.0f, 0.004f, -0.346f), V(0.600f, -0.010f, -0.388f), V(1.120f, 0.004f, -0.420f)}, {0.0200f, 0.0230f, 0.0280f, 0.0320f, 0.0350f, 0.0350f}, 2, 1.0f, 8);
static const spine SN{&NEAR_}, SF{&FAR_};
static float along(const limb& m, float x) { const strand& k = m.k; for (size_t i = 1; i < k.q.size(); i++) if (k.q[i].x >= x) return k.s[i - 1] + (x - k.q[i - 1].x) / std::fmax(k.q[i].x - k.q[i - 1].x, 1e-6f) * (k.s[i] - k.s[i - 1]); return k.s.back(); }
struct rung_ { float x, over, y, r; int id; };
static const rung_ RU[] = {{-1.290f, 0.055f, -0.040f, 0.0200f, 11}, {-0.700f, 0.070f, 0.046f, 0.0175f, 12}, {-0.180f, 0.090f, 0.050f, 0.0165f, 13}, {0.340f, 0.070f, 0.052f, 0.0180f, 14}, {0.900f, 0.100f, 0.048f, 0.0170f, 15}};
static v3 rung_end(const rung_& r, float side) { v3 a = SN.at(along(NEAR_, r.x)), b = SF.at(along(FAR_, r.x + 0.03f * (r.id % 3 - 1))), d = norm(a - b); return (side > 0 ? a + d * r.over : b - d * (r.over + 0.02f)) + V(0, r.y, 0); }
static std::vector<strand> lashes() {                                                              // 横档绑在杆子上：绕四五道
	std::vector<strand> k; int n = 101;
	for (const rung_& r : RU) for (float g : {1.0f, -1.0f}) {
		v3 c = g > 0 ? SN.at(along(NEAR_, r.x)) : SF.at(along(FAR_, r.x + 0.03f * (r.id % 3 - 1))); float big = 0.032f + r.r; std::vector<v3> q;
		for (int i = 0; i <= 34; i++) { float a = i * 0.7854f, w = 0.020f * std::sin(i * 0.39f + r.id), s = i & 1 ? 0.0f : 0.0f; v3 u = norm(V(0.70f, 0, (((int)(i / 8)) & 1) ? 0.72f : -0.72f)); q.push_back(c + V(0, r.y * 0.5f + (big + std::fabs(r.y) * 0.32f) * std::sin(a), 0) + u * (big * 0.92f * std::cos(a)) + V(w * 0.4f + s, 0, w * 0.4f)); }
		k.push_back(lay(q, 0.0068f, n++, 1.1f, 0.0f, false, 2));
	}
	return k;
}
static const std::vector<strand> LASH = lashes();
static const plank DECK[] = {
	{V(0.020f, 0.076f, 0.235f), V(0.680f, 0.0105f, 0.070f), 0.0f, 0.0f, 0.0f, 21, true, 0.005f}, {V(-0.050f, 0.076f, 0.075f), V(0.700f, 0.0105f, 0.078f), 0.01f, 0.0f, 0.0f, 22, true, 0.005f}, {V(0.040f, 0.076f, -0.090f), V(0.690f, 0.0105f, 0.074f), -0.01f, 0.0f, 0.0f, 23, true, 0.005f}, {V(-0.020f, 0.076f, -0.245f), V(0.660f, 0.0105f, 0.070f), 0.0f, 0.0f, 0.0f, 24, true, 0.005f}};

// 大箱子八十多公分长，方方正正（再长一点就像棺材了）；后头跟着一只小的，滑下来斜靠着它
static const v3 TC = V(0.000f, 0.302f, 0.004f), TR = V(0.428f, 0.214f, 0.240f);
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
static const seat SM = {V(0.640f, 0.222f, 0.020f), 0.20f, 0.0f, 0.075f, }; 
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
	k.push_back(route({V(-0.700f, 0.020f, 0.05f), V(-0.720f, 0.082f, 0.052f), at(-X - w - 0.030f, Y + 0.030f + w, 0.050f), at(-0.120f, Y + 0.036f + 2 * w, 0.045f), at(0.152f, Y + 0.030f + 2 * w, 0.040f), at(X + w + 0.022f, Y + 0.022f + w, 0.036f), V(0.560f, 0.372f, 0.034f), V(0.800f, 0.352f, 0.030f), V(0.845f, 0.330f, 0.030f), V(0.890f, 0.082f, 0.036f), V(0.905f, 0.020f, 0.036f)}, 0.026f, 0.0098f, 63, false, 0.003f, 1.25f));
	v3 n0 = at(-0.114f, 0.040f, Z + 0.036f); k.push_back(trefoil(n0, V(0, 0.2f, 1), V(0, 1, 0), 0.031f, 0.0098f, 64, 1.25f, 0.6f, 0.3f));
	k.push_back(lay({n0 + V(-0.008f, -0.02f, 0.012f), n0 + V(-0.036f, -0.080f, 0.030f), n0 + V(-0.040f, -0.180f, 0.038f), n0 + V(-0.014f, -0.300f, 0.046f)}, 0.0094f, 65, 1.2f, 0.9f)); k.push_back(lay({n0 + V(0.010f, -0.02f, 0.012f), n0 + V(0.028f, -0.070f, 0.024f), n0 + V(0.030f, -0.150f, 0.030f)}, 0.0094f, 66, 1.2f, 0.9f));
	// 套在胸前拉的带子：几股并成一条，挂在把手上，空着垂下来
	for (int i = 0; i < 4; i++) { float o = 0.0135f * (i - 1.5f); k.push_back(lay({V(-1.800f + o, 0.030f, 0.250f), V(-1.818f + o, 0.036f, 0.290f), V(-1.830f + o, -0.060f, 0.292f), V(-1.800f + o * 0.9f, -0.250f, 0.230f), V(-1.735f + o * 0.7f, -0.405f, 0.090f), V(-1.720f + o * 0.7f, -0.420f, -0.060f), V(-1.760f + o * 0.9f, -0.300f, -0.190f), V(-1.800f + o, -0.080f, -0.262f), V(-1.796f + o, 0.030f, -0.250f), V(-1.790f + o, 0.042f, -0.215f)}, 0.0080f, 71 + i, 1.15f)); }
	return k;
}
static const std::vector<strand> TIE = binds();
// 撑着前头的叉棍：人歇下来的时候随手支上的，一直支到现在
static const v3 REST = wor(V(-1.290f, -0.066f, 0.010f));
static const limb FORK[] = {
	grow({V(REST.x + 0.120f, -0.22f, 0.050f), V(REST.x + 0.090f, 0.02f, 0.040f), V(REST.x + 0.036f, 0.30f, 0.020f), V(REST.x + 0.004f, REST.y - 0.060f, 0.010f)}, {0.027f, 0.0265f, 0.0240f, 0.0250f}, 81, 0.95f, 6),
	grow({V(REST.x + 0.010f, REST.y - 0.090f, 0.012f), V(REST.x - 0.046f, REST.y - 0.010f, 0.008f), V(REST.x - 0.074f, REST.y + 0.110f, 0.0f), V(REST.x - 0.068f, REST.y + 0.190f, 0.0f)}, {0.0210f, 0.0190f, 0.0160f, 0.0130f}, 82, 0.95f, 6),
	grow({V(REST.x + 0.006f, REST.y - 0.080f, 0.010f), V(REST.x + 0.052f, REST.y - 0.004f, 0.012f), V(REST.x + 0.086f, REST.y + 0.080f, 0.020f)}, {0.0200f, 0.0175f, 0.0150f}, 83, 0.95f, 6)};
static const v3 T0 = wor(V(1.185f, -0.03f, 0.430f)), T1 = wor(V(1.115f, -0.03f, -0.420f)), GR = V(REST.x + 0.095f, 0, 0.042f);

static void build(v3 p, hit& h) {
	v3 q = loc(p);
	for (const limb* m : {&NEAR_, &FAR_}) { hit t = branch(q, *m, 0.7f); t.deep = 0.7f; t.W = 0.03f; float x0 = m == &NEAR_ ? -2.110f : -1.970f; t.d = smax(t.d, x0 - q.x, 0.004f); t.d = smax(t.d, (0.012f - p.y) * 1.0f, 0.004f); t.worn = step01(-1.62f, -1.80f, q.x); put(h, t); }      // 后头让地磨斜了
	for (const rung_& r : RU) { hit t = stick(q, rung_end(r, -1), rung_end(r, 1), r.r, r.r * 0.92f, r.id, 0.95f, 0.006f, 0.006f); put(h, t); }
	if (std::fabs(q.y - 0.076f) < 0.06f) for (const plank& b : DECK) put(h, board(q, b));
	trunk(q, h); little(q, h);
	for (const strand& k : LASH) put(h, rope(q, k));
	for (const strand& k : TIE) put(h, rope(q, k));
	for (const limb& m : FORK) { hit t = branch(p, m, 0.8f); t.deep = 0.6f; if (m.k.id != 81) { float s = t.t + t.L - m.k.s.back() + 0.008f; t.d = smax(t.d, s, 0.003f); } put(h, t); }
	if (p.y < 0.14f) {
		put(h, silt(p, len(V(p.x - GR.x, 0, p.z - GR.z)) - 0.026f, 0.040f, 0.11f, 91));
		for (int i = 0; i < 2; i++) { v3 c = i ? T1 : T0; float dx = std::fmax(std::fabs(p.x - c.x + 0.02f) - 0.09f, 0.0f); put(h, silt(p, std::sqrt(dx * dx + sqr(std::fmax(std::fabs(p.z - c.z) - 0.02f, 0.0f))), 0.046f, 0.13f, 92 + i)); }
	}
}
extern "C" void prepare() { cast(1.7f, true); }
// ==== 往下只管细处和颜色 ====
static float soak(v3 p) { (void)p; return 0.0f; }
static float own_in(v3 p, const hit& q) { return case_in(p, q); }
static void own_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
static void stain(v3 p, v3 n, const hit& q, Paint& c) { (void)p; (void)n; (void)q; (void)c; }
#include "goods_end.hpp"
