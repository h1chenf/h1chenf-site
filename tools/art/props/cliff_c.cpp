// 夹石缝（人身后的崖，八米宽、八米多高）：左边一堵高的宽的，右边一堵矮的，中间一道缝整个往左上斜。顶上一个缺口，从缺口斜着劈到半腰是一线天，三五十公分宽，看得见后头的天。
// 一块大石滚下来，正好卡在一线天的底下，上面还搁着一块小的。石头以下黑到底，后头是封死的，看不见天（透了光就成了穿洞的山）。
// 背光从右后照进缝里，左边那堵崖的里墙亮成斜斜一条，卡着的石头顶上也亮。原点在底面正中，y = 0 是地面，正面大约在 z = 0。
#include "core.hpp"
static const box BOX = {{-4.62f, -0.34f, -3.20f}, {4.62f, 8.95f, 1.45f}};
#include "cliff.hpp"
#include "scan.hpp"

static const v3 LAY = norm(V(0.155f, 1.0f, 0.05f));
static const float NECK = 4.60f;                               // 一线天的底，多高
static const plane LF = thru(V(-0.10f, 0.075f, 0.99f), V(-1.6f, 4.0f, 0.10f)), RF = thru(V(0.15f, 0.090f, 0.98f), V(2.2f, 3.0f, 0.52f));
static const plane LF2 = thru(V(0.10f, 0.110f, 0.99f), V(-0.6f, 4.0f, -0.42f)), LE2 = thru(V(0.92f, 0.36f, 0.16f), V(-1.75f, 4.0f, 0.0f));               // 左边那堵的外皮只剩左半片，断边往左上斜
// 缝整道往左上斜。左边里墙：缝以下、缝以上，朝右朝上，背光正好打在上头；第三块是靠外头那条斜边，朝着人，亮的那一条是它。后头要直着穿出去，不然看不见天
static const plane IL[] = { thru(V(0.955f, 0.200f, 0.22f), V(0.26f, NECK, 0.0f)), thru(V(0.940f, 0.300f, 0.045f), V(0.26f, NECK, 0.0f)), thru(V(0.860f, 0.290f, 0.420f), V(0.13f, NECK, -0.95f)) };
static const plane IR[] = { thru(V(-0.970f, -0.225f, 0.08f), V(0.92f, NECK, 0.0f)), thru(V(-0.965f, -0.245f, 0.020f), V(0.92f, NECK, 0.0f)), thru(V(-0.790f, 0.610f, 0.05f), V(0.42f, 6.60f, 0.0f)) };        // 右边里墙，第三块是顶上那个缺口
static const plane LIDL = thru(V(0.20f, 1.0f, 0.25f), V(-2.2f, 8.25f, -0.6f)), LIDR = thru(V(0.27f, 1.0f, 0.22f), V(2.4f, 6.95f, -0.4f)), LIDR2 = thru(V(0.20f, 1.0f, 0.25f), V(3.6f, 5.45f, -0.4f)), STEPR = thru(V(0.95f, 0.26f, 0.14f), V(3.22f, 6.0f, 0.0f));
static const plane PLUG = thru(V(0.10f, 0.03f, 1.0f), V(0.0f, 2.0f, -1.95f)), PLID = thru(V(0.10f, 1.0f, 0.16f), V(0.6f, 4.35f, -2.1f));           // 缝底封死的后墙
static const plane LEFT = thru(V(-0.92f, 0.07f, 0.39f), V(-3.45f, 4.0f, 0.10f)), RIGHT = thru(V(0.92f, 0.07f, 0.38f), V(3.55f, 3.0f, 0.30f));
static const plane CORNER[] = { thru(V(0.66f, -0.75f, 0.05f), V(-3.30f, 7.60f, 0)), thru(V(-0.35f, -0.93f, 0.10f), V(-3.60f, 6.55f, 0)) };                 // 左边那堵的左上角早年崩掉了
static const plane CUT[] = { thru(V(-0.95f, 0.25f, 0.0f), V(2.55f, 2.2f, 0)), thru(V(0.25f, -0.92f, 0.10f), V(3.0f, 2.35f, 0)), thru(V(0.05f, 0.05f, -1.0f), V(3.0f, 1.5f, 0.12f)) };       // 右边墙脚掰掉的一块

static const lump WEDGE_ = {{0.60f, 4.42f, 0.02f}, {0.60f, 0.47f, 0.62f}, 0.42f, 0.20f, 0.30f, 12}, CHOCK_[] = { {{0.80f, 3.70f, 0.02f}, {0.25f, 0.18f, 0.22f}, -0.5f, 0.2f, 0.3f, 23}, {{0.34f, 4.98f, -0.25f}, {0.20f, 0.13f, 0.18f}, 0.8f, -0.1f, -0.30f, 31}, {{-2.92f, 7.62f, -1.16f}, {0.42f, 0.25f, 0.44f}, 0.3f, 0.1f, 0.25f, 37},
	{{1.42f, 0.44f, 0.05f}, {0.66f, 0.46f, 0.52f}, 0.5f, 0.15f, 0.35f, 43}, {{0.62f, 0.14f, 0.55f}, {0.38f, 0.26f, 0.31f}, -0.7f, 0.1f, -0.3f, 47}, {{2.22f, 0.12f, 0.82f}, {0.31f, 0.21f, 0.26f}, 1.2f, 0.2f, 0.15f, 53}, {{1.40f, 1.10f, -0.65f}, {0.40f, 0.30f, 0.34f}, 0.2f, 0.5f, -0.4f, 59}, {{1.72f, 0.02f, 1.02f}, {0.17f, 0.12f, 0.15f}, 0.9f, 0.2f, -0.2f, 61} };
static const int STONES = 8;
static const lumpq WEDGE = knock(WEDGE_), CHOCK[STONES] = { knock(CHOCK_[0]), knock(CHOCK_[1]), knock(CHOCK_[2]), knock(CHOCK_[3]), knock(CHOCK_[4]), knock(CHOCK_[5]), knock(CHOCK_[6]), knock(CHOCK_[7]) };

static float wall3(v3 p, const plane* w) { return std::fmax(std::fmax(out(p, w[0]), out(p, w[1])), out(p, w[2])); }
static float gapin(v3 p) { return -std::fmin(wall3(p, IL), wall3(p, IR)); }        // 在缝里头是负的
static float topl(v3 p) { return out(p, LIDL); }
static float topr(v3 p) { return std::fmin(smax(out(p, LIDR), out(p, STEPR), 0.03f), out(p, LIDR2)); }
static float sides(v3 p) { return std::fmax(std::fmax(out(p, LEFT) + 0.42f * (notches(p.y, 1.75f, 5) - 0.4f), out(p, RIGHT) + 0.40f * (notches(p.y + 0.6f, 1.45f, 9) - 0.4f)), std::fabs(p.x) - 4.12f - 0.34f * notches(p.y + (p.x > 0 ? 3.1f : 0.0f), 1.3f, 15) + 0.075f * std::fmax(p.y - 3.0f, 0.0f)); }
static float broken(v3 p) {
	float g = std::fmin(std::fabs(wall3(p, IL)), std::fabs(wall3(p, IR)));
	g = std::fmin(g, std::fmin(std::fabs(topl(p)) + (p.x > 0.4f ? 3 : 0), std::fabs(topr(p)) + (p.x < 0.6f ? 3 : 0)));
	g = std::fmin(g, std::fmin(std::fmin(std::fabs(inside(p, CUT, 3)), std::fabs(inside(p, CORNER, 2))), std::fabs(out(p, LE2)) + (p.x > 0.4f ? 3 : 0) + std::fmax(out(p, LF), 0.0f)));
	g = std::fmin(g, std::fabs(sides(p)) + 0.1f);
	return sat(step01(0.65f, 0.06f, g + 0.20f * std::fmax(-p.z - 0.6f, 0.0f)) + 0.30f * step01(0.15f, 0.40f, gn(p * 0.6f + V(4, 0, 2), 95)));
}
static const shards S = shatter(V(0, 4.3f, -1.0f), V(6.0f, 6.0f, 3.4f), LAY, 4, {V(2.4f, 2.6f, 1.1f), V(0.42f, 0.46f, 0.34f), 0.050f, 4.5f, 0.22f, 0.13f}, 417, broken);
static float form(v3 z) {
	const float in = wall3(z, IL);
	float l = std::fmin(out(z, LF2), smax(smax(out(z, LF), out(z, LE2), 0.02f), topl(z) + 1.35f, 0.03f));
	l = carve(smax(smax(l, in, 0.03f), topl(z), 0.04f), inside(z, CORNER, 2), 0.02f);
	float r = smax(smax(out(z, RF), wall3(z, IR), 0.03f), topr(z), 0.04f);
	r = carve(r, inside(z, CUT, 3), 0.02f);
	float d = std::fmin(std::fmin(l, r), std::fmax(out(z, PLUG), out(z, PLID)));
	return smax(d, sides(z), 0.03f);
}
static float loose(v3 p) {                                    // 卡着的那块、上头下头散着的
	float d = lump_d(p, WEDGE, 0.03f) + 0.05f * chips(p, 0.55f, 41);
	for (const lumpq& b : CHOCK) d = smin(d, lump_d(p, b, 0.012f) + 0.018f * chips(p, 0.20f, 43), 0.010f);
	return d;
}
static float base(v3 p) {
	v3 w = warped(p, 2.0f, 0.13f, 1);
	float d = cracked(w, S, form);
	static const fan F1 = {-1.9f, -0.55f, 3, 1, 0.19f, 3.0f, 0.10f, 41}, F2 = {1.75f, 2.95f, 3, 0, 0.15f, 2.4f, 0.04f, 57};
	if (d < 0.8f && d > -0.8f) d += (w.x < 0.7f ? fan_d(w.x, -out(w, LIDL), F1) : fan_d(w.x, -out(w, LIDR), F2)) * step01(-1.3f, -0.6f, w.z);
	d += 0.08f * chips(p * V(1.0f, 0.55f, 1.0f), 1.10f, 21) + 0.05f * fbm(p * 0.7f, 2, 77);
	const float slit = std::fmax(std::fabs(p.x - 0.53f + 0.30f * (p.y - NECK) - 0.07f * gn(V(p.y * 0.9f, 5, 0), 62)) - 0.29f - 0.05f * gn(V(p.y * 1.7f, 0, p.x > 0.5f ? 3.0f : 0.0f), 63) - 0.10f * sat((p.y - 6.2f) / 2.0f), 4.35f - p.y);
	d = smax(d, -slit, 0.05f);                                  // 一线天，照直往后穿出去，上头那些鼓的包都让开它
	d = smin(d, loose(p), 0.012f);
	float foot = p.y + 0.02f - 0.36f * step01(1.3f, -0.9f, p.z) - 0.08f * gn(p * V(0.8f, 0, 0.8f), 61) - 0.03f * gn(p * V(2.6f, 0, 2.6f), 62);
	return smin(d, foot * 0.85f, 0.06f);
}
static float fresh(v3 p) { return 0.8f * step01(0.12f, -0.02f, inside(p, CUT, 3)); }
static float zone(v3 p) { return 0.08f + 0.92f * step01(0.02f, 0.26f, gn(V(p.x * 0.9f, p.y * 0.08f, p.z * 0.4f + 3.0f), 87)); }

#define OWN_TURN
static const field& APART();
static v3 turned(v3 p, v3& n) {
	if (APART().at(p) > 0) return p;
	const lumpq* b = &WEDGE; float m = lump_d(p, WEDGE);
	for (const lumpq& q : CHOCK) { float t = lump_d(p, q); if (t < m) m = t, b = &q; }
	n = into(n, b->yaw + 0.5f, b->pitch, b->roll + 1.1f);
	return into(p - b->at, b->yaw + 0.5f, b->pitch, b->roll + 1.1f) + V(5.3f, 2.2f, 3.7f);
}
static float slitx(float y) { return 0.53f - 0.30f * (y - NECK) + 0.07f * gn(V(y * 0.9f, 5, 0), 62); }        // 一线天在这个高度的正中
#define LULL(p) (V(1, 1, 1) * mix(0.18f, 1.0f, step01(0.30f, 1.35f, std::fmax(std::fabs((p).x - slitx((p).y)), 4.1f - (p).y))))        // 缝两边的墙不许往里鼓，不然天又给堵上了
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_01", 4.4f, V(24.3f, 5.2f, 0), V(15.0f, 4.2f, 0), V(20.0f, 5.0f, 0), 7.0f, 7.0f, 1.05f, 0.80f, 0.28f); return c; }
static const field& APART() { static const field f = whose([](v3 p) { return loose(p) - cracked(warped(p, 2.0f, 0.13f, 1), S, form); }); return f; }
extern "C" void prepare() {
	SHUT = 0.13f; EDGE = 0.7f; SLIM = 0.16f;
	hew(BOX, {0.030f, 0.0100f, 2.2f, 520, 0.0011f, 0.100f, 1.8f}, base, [](v3 p, v3 n) {
		return (n.y > -0.25f ? 1.0f : 0.0f) * (1.0f - 0.8f * fresh(p)) * zone(p) * step01(0.4f, 1.2f, p.y) * step01(-0.7f, -0.2f, p.z); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 0.9f, 75.0f, 1.3f, 0.5f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) {
	if (gapin(p) < 0.10f && p.y < 4.3f) return std::fmax(4.2f - p.y, 0.0f) * 0.6f;                                 // 卡着的石头底下，两边墙上都挂水痕
	return std::fmax(-(p.x < 0.7f ? topl(p) : topr(p)), 0.0f);
}
static float wetfoot(v3 p) { return step01(0.50f, 0.08f, p.y + 0.18f * gn(p * 1.3f, 233)); }
// 左边那堵外皮深、里头浅，右边那堵居中
static float shade(v3 p) { float w = 0.10f * gn(p * 1.1f, 97) + 0.03f * gn(p * 5.0f, 98); return APART().at(p) < 0 ? 1.18f : p.x < 0.7f ? mix(0.70f, 1.12f, step01(-0.05f, 0.05f, out(p, LE2) + w)) : 0.92f; }
#define SHADE(p) shade(p)
#define CALM 0.70f
#define DEEP(p) (step01(4.4f, 3.8f, (p).y) * step01(-0.45f, -1.35f, (p).z))                                              // 缝里头黑到底
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
