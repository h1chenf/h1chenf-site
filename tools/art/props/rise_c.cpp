// 石阶底下的崖身之三：一条陡沟，叫山上滚下来的大石头塞住了，石阶就从石头背上过去。三块比人高的卡在当中，一块压一块，当中是黑窟窿；
// 有一块自己裂成两半，裂开一拃。左右两边是没动过的山崖，右边那堵直上直下。底下堆着小一号的，往下没进雾里。
#include "core.hpp"
#define FLOOR_Y -10.60f
static const box BOX = {{-4.62f, -10.60f, -1.80f}, {4.62f, 3.95f, 3.75f}};
#include "cliff.hpp"
#include "scan.hpp"
#include "rise.hpp"
static const v3 LAY = norm(V(0.14f, 1.0f, 0.08f));
static const int SEED = 53;
#define TURN_ 17
#define CHOP {V(4.4f, 3.4f, 1.5f), V(0.38f, 0.25f, 0.28f), 0.050f, 9.0f, 0.12f, 0.18f}
static const plane LEFT = thru(V(-0.92f, 0.03f, 0.39f), V(-3.58f, -2.0f, 1.62f)), RIGHT = thru(V(0.95f, 0.04f, 0.31f), V(3.60f, 1.0f, 1.90f));
static const plane WL[] = { thru(V(-0.10f, 0.08f, 0.99f), V(-3.2f, -1.5f, 1.72f)), thru(V(0.93f, -0.30f, 0.20f), V(-2.35f, -1.5f, 1.5f)) }, WR[] = { thru(V(0.16f, 0.05f, 0.985f), V(3.0f, 0.5f, 1.98f)), thru(V(-0.96f, 0.17f, 0.20f), V(2.15f, 0.0f, 1.7f)) };
static const plane BED_[] = { thru(V(0.20f, 1.0f, 0.34f), V(-1.4f, -6.62f, 2.0f)), thru(V(-0.07f, 0.10f, 0.99f), V(-0.6f, -8.4f, 2.74f)) }, BED2[] = { thru(V(-0.16f, 1.0f, 0.24f), V(2.2f, -8.55f, 2.6f)), thru(V(0.10f, 0.06f, 0.99f), V(2.0f, -9.4f, 2.96f)) };      // 沟脚的石床，两级
static const lumpq BIG[] = {
	knock({{-0.95f, -0.60f, 0.95f}, {1.52f, 1.05f, 1.18f}, 0.35f, 0.06f, 0.36f, 101}),             // 上头那块，最大，斜着架在两边
	knock({{1.02f, -2.50f, 1.12f}, {1.48f, 1.36f, 1.16f}, -0.32f, 0.10f, -0.24f, 107}),            // 当中的，顶着上头那块
	knock({{-1.80f, -3.72f, 1.50f}, {0.98f, 0.60f, 0.86f}, 0.55f, -0.12f, 0.30f, 113}),            // 左边的，小一半，陷在底下
	knock({{0.30f, -5.35f, 1.75f}, {1.62f, 0.92f, 1.10f}, 0.20f, 0.10f, 0.14f, 127}),              // 底下的
	knock({{1.42f, 0.70f, 0.78f}, {0.90f, 0.52f, 0.84f}, 0.36f, 0.10f, 0.22f, 257}),               // 右上角塞着的
	knock({{-0.72f, -2.62f, 1.18f}, {0.66f, 0.34f, 0.62f}, -0.55f, 0.15f, 0.45f, 173}) };           // 夹在三块当中的一片
static const lumpq SMALL[] = { knock({{-0.35f, -2.15f, 1.85f}, {0.34f, 0.24f, 0.30f}, 0.5f, 0.2f, 0.4f, 137}), knock({{-2.35f, -4.75f, 2.10f}, {0.62f, 0.44f, 0.52f}, -0.4f, 0.1f, -0.3f, 139}), knock({{1.02f, -4.00f, 1.86f}, {0.74f, 0.42f, 0.52f}, 0.42f, 0.1f, 0.3f, 149}), knock({{-1.35f, -5.10f, 2.45f}, {0.40f, 0.28f, 0.34f}, 0.2f, 0.3f, 0.2f, 151}), knock({{0.35f, 0.42f, 1.48f}, {0.26f, 0.19f, 0.24f}, 0.8f, 0.1f, -0.2f, 157}), knock({{-2.75f, -6.05f, 2.30f}, {0.58f, 0.36f, 0.46f}, 0.15f, 0.1f, 0.4f, 163}), knock({{1.95f, -7.15f, 2.55f}, {0.36f, 0.26f, 0.32f}, -0.5f, 0.2f, 0.2f, 167}) };
static float form(v3 z) {
	const float k = 0.03f;
	float d = std::fmin(smax(out(z, WL[0]), out(z, WL[1]) + 0.30f * (notches(z.y + 9.0f, 1.7f, 221) - 0.5f), k), smax(out(z, WR[0]), out(z, WR[1]) + 0.26f * (notches(z.y + 9.0f, 1.4f, 223) - 0.5f), k));
	d = std::fmin(d, z.z + 0.15f);                               // 沟底：黑窟窿看进去一米多，看不穿
	d = std::fmin(d, smax(out(z, BED_[0]) + 0.16f * (notches(z.x + 21.0f, 2.0f, 225) - 0.5f), out(z, BED_[1]) + 0.18f * (notches(z.x + 11.0f, 2.6f, 227) - 0.5f), k));
	d = std::fmin(d, smax(out(z, BED2[0]), smax(out(z, BED2[1]), 0.4f - z.x + 0.30f * z.y + 2.6f, k), k));
	return smax(d, ends(z, LEFT, RIGHT, 65), 0.03f);
}
static float broken(v3 p) {
	float g = std::fmin(std::fabs(ends(p, LEFT, RIGHT, 65)) + 0.15f, std::fmin(std::fabs(out(p, WL[1])), std::fabs(out(p, WR[1]))) + 0.12f);
	g = std::fmin(g, std::fabs(p.y - deck(p)) + 0.25f);
	return sat(step01(0.42f, 0.06f, g) + 0.20f * step01(0.22f, 0.42f, gn(p * V(0.5f, 0.7f, 0.5f) + V(4, 0, 9), 95)));
}
static float rubble(v3 p, v3 w) {
	float d = 9;
	for (int i = 0; i < 6; i++) d = std::fmin(d, lump_d(w, BIG[i], 0.05f) + 0.05f * chips(p + V(0, 0, i * 3.0f), 0.75f, 41 + i));
	for (const lumpq& q : SMALL) d = std::fmin(d, lump_d(p, q) + 0.02f * chips(p, 0.30f, 43));
	return smax(d, (p.y - deck(p) + 0.04f) / std::sqrt(1 + RISE * RISE), 0.05f);
}
#define MORE rubble
#include "rise_mid.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_04", -1.4f, V(12.5f, 5.2f, 0), V(12.5f, 6.1f, 0), V(12.5f, 4.3f, 0), 9.0f, 90.0f, 1.15f, 0.65f, 0.24f); return c; }      // 真崖横过来贴：层理是立着的，跟沟两边直上直下的崖一个走向；八米到二十米那段够长，十四米高的一件不用折回来
static const coat& FINE() { static const coat c("rock_face_03", 0.25f, 1.0f, 60.0f, 0, 0, 0.8f, 0.3f); return c; }
#include "rise_end.hpp"
