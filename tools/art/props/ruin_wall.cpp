// 塌墙：左头还有一人半高，右半截让水掏空了墙根，整片坐下去、往右歪了五度，一道裂缝从顶上顺着砖缝走到脚，上头张开一拃。
// 右头一路塌成台阶，看得见墙当中填的碎石；塌下来的都往右滚，大的在墙脚，小的滚得远。
// 前后两面都能看，左头是咬口，能跟别的墙叠着接。
#include "core.hpp"
static const box BOX = {{-1.98f, -0.14f, -0.98f}, {3.06f, 3.16f, 1.26f}};
#include "erode.hpp"
#include "masonry.hpp"

static float crackline(float y, float z) { return 0.30f - 0.33f * y + 0.055f * gn(V(y * 2.1f, 0.7f, 0.1f), 9) + 0.12f * z; }
static void lay() {
	//            左头（前排、后排）      右头（前排、后排）
	static const float E[][4] = {
		{-1.80f, -1.78f,  1.86f,  1.90f},          // 0 垫脚的，露一点
		{-1.74f, -1.46f,  1.78f,  1.92f},          // 1
		{-1.44f, -1.74f,  1.62f,  1.36f},          // 2
		{-1.75f, -1.50f,  1.08f,  1.28f},          // 3
		{-1.51f, -1.73f,  0.96f,  0.70f},          // 4
		{-1.72f, -1.50f,  0.46f,  0.64f},          // 5
		{-1.50f, -1.72f,  0.10f, -0.06f},          // 6
		{-1.73f, -1.52f, -0.98f, -0.66f},          // 7（前排接着一块长的，探出去悬着）
		{-1.52f, -1.70f, -0.66f, -0.84f},          // 8
		{-1.69f, -1.44f, -1.14f, -1.22f},          // 9
	};
	const int N = sizeof E / sizeof E[0];
	joints j;
	for (int c = 0; c < N; c++) {
		size_t a = course(c, E[c][0], E[c][2], E[c][1], E[c][3], 4117, j, 0.0f, c ? WALL : WALL + 0.07f);
		if (c == 7) { ash& s = put(V(-0.62f, (LV[7] + LV[8]) * 0.5f, 0.21f), V(0.36f, 0.108f, 0.150f), 7301, 1.0f, 0, -0.8f); s.show = PZ | PX; s.wear = 0.020f; j.x[0].push_back(-0.26f); }
		if (!c) { for (size_t i = a; i < STONES.size(); i++) STONES[i].wear *= 1.7f; continue; }
		// 每一层靠塌口的那块：有的断了，有的整块还在、歪着
		size_t lastf = a, lastb = a;
		for (size_t i = a; i < STONES.size(); i++) if (STONES[i].kind == 0) (STONES[i].show & PZ ? lastf : lastb) = i;
		for (size_t i : {lastf, lastb}) {
			ash& s = STONES[i];
			uint32_t h = hsh((int)i, c, 3, 77);
			s.show |= PX;
			if (rnd(h) < 0.45f && s.r.x > 0.20f) { snap(s, V(1.0f, 0.55f * (rnd(mixh(h + 1)) - 0.35f), 0.5f * (rnd(mixh(h + 2)) - 0.5f)), s.r.x * (0.35f + 0.4f * rnd(mixh(h + 3)))); s.old = 0.35f + 0.5f * rnd(mixh(h + 4)); }
			else { swing(s, s.at, 7.0f * (rnd(mixh(h + 5)) - 0.5f), 0, -1.0f - 3.5f * rnd(mixh(h + 6)), V(0.02f, 0.004f, 0.03f * (rnd(mixh(h + 7)) - 0.5f))); }
			s.wear *= 1.5f;
		}
		// 塌口和顶上露出来的碎石
		const float end = std::fmin(E[c][2], E[c][3]), up = c + 1 < N ? std::fmin(E[c + 1][2], E[c + 1][3]) : -9.0f;
		hearting(end - 0.34f, end + 0.02f, LV[c], LV[c + 1] - 0.03f, 0, 0.17f, 7, 5200 + c * 17, 0.095f);
		if (end - up > 0.25f) hearting(std::fmax(up - 0.05f, -1.45f), end - 0.10f, LV[c + 1] - 0.10f, LV[c + 1] - 0.02f, 0, 0.17f, (int)(16 * (end - std::fmax(up, -1.45f))), 5600 + c * 17);
	}
	rift(0, crackline, V(0.30f, 0.0f, 0), -5.0f, V(0.015f, -0.055f, 0.012f));
	// 掉下来的：断开的大块在墙脚，小的滚得远
	static const float F[][7] = {
		// x      y      z     半宽   半高   半厚   转
		{ 2.14f, 0.40f, 0.20f, 0.40f, 0.21f, 0.17f,  24},          // 最大的一块，掉在墙脚
		{ 2.02f, 0.92f, 0.10f, 0.30f, 0.17f, 0.16f, -30},          // 压在它上头
		{ 2.50f, 0.36f,-0.34f, 0.27f, 0.17f, 0.15f,  70},
		{ 2.62f, 0.90f, 0.22f, 0.24f, 0.14f, 0.15f, -12},
		{ 1.50f, 0.30f, 0.62f, 0.22f, 0.13f, 0.14f,  38},
		{ 2.72f, 0.30f, 0.62f, 0.17f, 0.12f, 0.13f, -65},
		{ 1.12f, 1.92f, 0.04f, 0.21f, 0.12f, 0.14f,  24},          // 卡在台阶上的一块
		{ 1.66f, 1.36f, 0.05f, 0.19f, 0.10f, 0.12f, -20},
		{ 2.10f, 1.50f, 0.00f, 0.14f, 0.10f, 0.11f,  30},
	};
	int k = 0;
	for (auto& f : F) {
		ash& s = fall(V(f[0], f[1], f[2]), V(f[3], f[4], f[5]), 4700 + k * 13, f[6], 14.0f * (rnd1(k, 61) - 0.5f), 34.0f * (rnd1(k, 62) - 0.5f));
		if (rnd1(k, 63) < 0.65f) { snap(s, V(rnd1(k, 64) < 0.5f ? 1.0f : -1.0f, rnd1(k, 65) - 0.5f, 0.6f * (rnd1(k, 66) - 0.5f)), s.r.x * (0.40f + 0.35f * rnd1(k, 67))); s.old = 0.6f; }
		k++;
	}
	for (int i = 0; i < 15; i++) {
		float r = 0.055f + 0.075f * sqr(rnd1(i, 71));
		falling(V(1.85f + 1.00f * rnd1(i, 72), 1.75f + 0.17f * i, -0.40f + 1.00f * rnd1(i, 73)), V(r * 1.35f, r * 0.85f, r), 6100 + i, 360 * rnd1(i, 74), 60 * rnd1(i, 75), 0);
	}
#ifndef UNSETTLED
	#include "settled/ruin_wall.inc"
#endif
}
// 脚下的土：顺着墙根堆起来一圈，塌的那头厚，右半截前头让水掏下去一窝
static float soil(v3 p) {
	if (p.y > 0.40f) return 9.0f;
	static const float B[][5] = {
		{-1.10f,  0.02f, 1.05f, 0.66f, 0.055f}, { 0.10f, -0.10f, 1.10f, 0.58f, 0.030f}, { 1.25f, -0.16f, 0.90f, 0.60f, 0.040f},
		{ 2.05f,  0.16f, 0.82f, 0.74f, 0.105f}, { 1.45f,  0.50f, 0.70f, 0.40f, 0.020f},
	};
	return mound(p, B);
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
	{-1, -0.950f, 0.070f, 2.600f, 0.900f, 5},
};
#include "masonry_skin.hpp"
