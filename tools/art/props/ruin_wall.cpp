// 塌墙：左头还有一人半高，往右一路塌成台阶。墙根让水掏空了，右半截整个坐下去两寸，一道裂缝从顶上顺着砖缝走到脚；
// 塌下来的石头都往右滚，越远越小。前后两面都能看，左头是咬口，能跟别的墙叠着接。
#include "core.hpp"
static const box BOX = {{-1.90f, -0.14f, -0.95f}, {2.75f, 3.06f, 1.15f}};
#define CELL 0.0065f
#include "erode.hpp"
#include "masonry.hpp"

static float lean_x = 0.0f;
static void lay() {
	//            左头（前排、后排）      右头（前排、后排）
	static const float E[][4] = {
		{-1.72f, -1.72f,  1.95f,  1.98f},          // 0 垫脚的，露一点
		{-1.70f, -1.50f,  1.86f,  1.95f},          // 1
		{-1.48f, -1.68f,  1.52f,  1.30f},          // 2
		{-1.71f, -1.47f,  0.98f,  1.20f},          // 3
		{-1.49f, -1.70f,  0.70f,  0.52f},          // 4
		{-1.70f, -1.48f,  0.28f,  0.44f},          // 5
		{-1.47f, -1.71f, -0.20f,  0.02f},          // 6
		{-1.72f, -1.49f, -0.30f, -0.52f},          // 7
		{-1.50f, -1.69f, -0.86f, -0.70f},          // 8
		{-1.68f, -1.40f, -1.02f, -1.10f},          // 9
	};
	joints j;
	for (int c = 0; c < 10; c++) {
		size_t a = course(c, E[c][0], E[c][2], E[c][1], E[c][3], 4100, j, 0.0f, c ? WALL : WALL + 0.07f);
		// 每一层靠塌口的那块：有的断了，有的整块还在、歪着
		size_t lastf = a, lastb = a;
		for (size_t i = a; i < STONES.size(); i++) (STONES[i].show == PZ ? lastf : lastb) = i;
		if (!c) { for (size_t i = a; i < STONES.size(); i++) { STONES[i].wear *= 1.8f; STONES[i].at.y += 0.085f + 0.05f * (rnd1((int)i, 5) - 0.5f); } continue; }
		for (size_t i : {lastf, lastb}) {
			ash& s = STONES[i];
			uint32_t h = hsh((int)i, c, 3, 77);
			s.show |= PX;
			if (rnd(h) < 0.55f && s.r.x > 0.24f) { snap(s, V(1.0f, 0.55f * (rnd(mixh(h + 1)) - 0.35f), 0.5f * (rnd(mixh(h + 2)) - 0.5f)), s.r.x * (0.35f + 0.4f * rnd(mixh(h + 3)))); s.old = 0.35f + 0.5f * rnd(mixh(h + 4)); }
			else { aim(s, 5.0f * (rnd(mixh(h + 5)) - 0.5f), 0, -1.0f - 3.0f * rnd(mixh(h + 6))); s.at = s.at + V(0.015f, 0.006f, 0.02f * (rnd(mixh(h + 7)) - 0.5f)); }
			s.wear *= 1.5f;
		}
	}
	// 裂缝往右的坐下去、往右歪：照离裂缝多远慢慢加，不是一刀切
	for (ash& s : STONES) {
		float line = -0.52f + 0.62f * (1.0f - s.at.y / 2.9f) + 0.10f * gn(V(s.at.y * 2.3f, 0.7f, 0.1f), 9);          // 裂缝在这一层走到哪儿
		float x = s.at.x - line;
		if (x > 0 && s.at.y > -0.1f) {
			float t = step01(0.0f, 0.25f, x);
			s.at = s.at + V(0.030f * t + 0.012f * s.at.y * t, -(0.030f + 0.030f * std::fmin(x, 1.6f)) * t, 0.010f * t);
			float r = -1.5f * t * 0.01745329f, c = std::cos(r), n = std::sin(r);
			auto turn = [&](v3 v) { return V(c * v.x - n * v.y, n * v.x + c * v.y, v.z); };
			s.ax = turn(s.ax); s.ay = turn(s.ay);
		}
	}
	(void)lean_x;
	// 掉下来的：大的在墙脚，小的滚得远
	static const float F[][7] = {
		// x      y      z     半宽   半高   半厚   转
		{ 1.55f, 2.30f, 0.10f, 0.30f, 0.17f, 0.17f,  30},
		{ 1.10f, 2.75f, 0.42f, 0.27f, 0.16f, 0.18f, -20},
		{ 1.95f, 2.90f, 0.34f, 0.24f, 0.15f, 0.16f,  65},
		{ 1.70f, 3.40f,-0.30f, 0.33f, 0.16f, 0.17f,  10},
		{ 2.25f, 3.20f, 0.05f, 0.19f, 0.14f, 0.15f, -50},
		{ 0.92f, 3.60f, 0.66f, 0.21f, 0.14f, 0.13f,  80},
		{ 2.10f, 3.90f, 0.55f, 0.15f, 0.11f, 0.12f,  20},
		{ 0.35f, 4.00f, 0.62f, 0.14f, 0.10f, 0.11f, -35},
		{ 1.40f, 4.20f, 0.70f, 0.12f, 0.08f, 0.10f,  50},
		{ 2.40f, 4.40f, 0.30f, 0.11f, 0.08f, 0.09f, -10},
		{ 2.30f, 4.50f,-0.45f, 0.14f, 0.10f, 0.12f,  35},
		{ 0.98f, 1.95f, 0.02f, 0.25f, 0.14f, 0.20f,  24},          // 卡在台阶上的一块
	};
	int k = 0;
	for (auto& f : F) {
		ash& s = fall(V(f[0], f[1], f[2]), V(f[3], f[4], f[5]), 4700 + k * 13, f[6], 12.0f * (rnd1(k, 61) - 0.5f), 30.0f * (rnd1(k, 62) - 0.5f));
		if (rnd1(k, 63) < 0.6f) { snap(s, V(rnd1(k, 64) < 0.5f ? 1.0f : -1.0f, rnd1(k, 65) - 0.5f, 0.6f * (rnd1(k, 66) - 0.5f)), s.r.x * (0.45f + 0.35f * rnd1(k, 67))); s.old = 0.6f; }
		k++;
	}
#ifndef UNSETTLED
	#include "settled/ruin_wall.inc"
#endif
}
// 脚下的土：顺着墙根堆起来一圈，塌的那头厚
static float soil(v3 p) {
	if (p.y > 0.45f) return 9.0f;
	float dx = std::fmax(std::fabs(p.x - 0.15f) - 1.75f, 0.0f), dz = std::fmax(std::fabs(p.z) - 0.40f, 0.0f), r = std::sqrt(dx * dx + dz * dz);
	float right = step01(0.2f, 1.9f, p.x), tall = 0.055f + 0.10f * right;
	r = std::fmin(r, std::fmax(len(V((p.x - 1.75f) * 0.75f, 0, (p.z - 0.10f) * 1.0f)) - 0.42f, 0.0f));
	float h = tall * std::exp(-sqr(r / (0.17f + 0.14f * right))) - 0.050f * step01(0.10f, 0.45f, r) + 0.030f * gn(V(p.x, 0, p.z) * 3.1f, 61) * step01(0.6f, 0.1f, r) + 0.010f * gn(V(p.x, 0, p.z) * 9.0f, 62);
	return (p.y - h) * 0.85f;
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {
	{norm(V(0.80f, 0.58f, 0.10f)), -0.62f, 0.040f, 0.8f, 141},
	{norm(V(0.92f, -0.28f, 0.20f)), 0.36f, 0.030f, 0.7f, 151},
};
static const seam SEAM[] = {{0.00f, 0.016f, 0.016f, 171}, {0.62f, 0.012f, 0.012f, 177}};
static const inkline INK[] = {
	{ 1, -1.190f, 0.085f, 2.900f, 1.250f, 1},
	{ 1, -0.780f, 0.026f, 2.480f, 1.700f, 2},
	{ 1, -0.330f, 0.030f, 2.100f, 0.950f, 3},
	{ 1,  0.560f, 0.022f, 1.480f, 0.700f, 4},
	{-1, -0.950f, 0.070f, 2.600f, 0.900f, 5},
	{-1, -1.420f, 0.024f, 2.900f, 2.000f, 6},
	{-1,  0.200f, 0.028f, 1.800f, 0.900f, 7},
};
#include "masonry_skin.hpp"
