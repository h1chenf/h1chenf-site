// 往后山上去的长石阶：背朝镜头往里、往上爬，人按上键从街上走进去。原点在石阶脚下那条线的正中（街上 z -2.5），往里是 z 负的，u = -z 是往里走了多远。
// 镜头差不多平着看，离地 3.74 米：矮过它的几级看得见踏面，薄薄一条；再往上只看得见立着的那面和前沿。光从右后上方来，立面全黑，只有磨圆了的前沿接得到光。
// 所以这种石阶好不好看，全看前沿那一道道线：哪儿塌下去、哪儿磨圆、哪儿断。
// 用它的 .cpp 按这个顺序写：
//   VAR、U0（平地多长）、RUN、RISE、NSTEP（一级多长、多高、几级）、UMAX、BOX、CELL
//   #include "stair.hpp"
//   float wander(u)、wide(u)          让脚踩出来的那道槽，正中在 x 几、半边多宽
//   float wear(k)、lifted(k)           第 k 级磨掉几成（换过的新石头写小）、没磨的地方比人走的线高多少
//   void STONES(std::vector<block>&)  头 NT 块得是踏步（treads() 会摆），后头是平地的石板、两边的
//   float LAND(x, u)                   土多高
//   float extra(v3 p, int* k)、extra_skin、extra_paint
//   #include "stair_skin.hpp"
#pragma once
#ifndef FLOOR_Y
#define FLOOR_Y -0.30f
#endif
#include "core.hpp"
#include "block.hpp"
#include "erode.hpp"
#include <initializer_list>

static float wander(float u);
static float bend(float u);                                              // 整道石阶在这一段往左右挪了多少，直的就写 0
static float wide(float u);
static float wear(int k);
static float lifted(int k);
static float LAND(float x, float u);
static void STONES(std::vector<block>& q);
static float extra(v3 p, int* k);

static inline float line(float u) { return RISE * std::fmax(u - U0, 0.0f) / RUN; }                      // 人走的那条斜线：连着每一级的前沿
static inline float nose(int k) { return U0 + RUN * k; }                                                // 第 k 级的前沿在哪儿，0 是平地
static inline int tread_at(float u) { return std::max(0, std::min(NSTEP, (int)std::floor((u - U0) / RUN))); }
#ifndef SLOT_L
#define SLOT_L 1.0f                                                       // 槽左边、右边那半各多宽（乘 wide）。左边缓、右边陡，左边那片朝右的坡就冲着光
#define SLOT_R 1.0f
#endif
static inline v3 straight(v3 p) { p.x -= bend(-p.z); return p; }                                          // 弯的石阶先捋直了再算
static inline float slot(float x, float u) { const float o = x - wander(u), t = std::fabs(o) / (wide(u) * (o < 0 ? SLOT_L : SLOT_R)); return std::exp(-std::pow(t, 2.4f)); }      // 槽里是 1，外头是 0。x 是捋直以后的
// 磨过的第 k 级有多高。磨得最狠的是前沿那一拃：脚尖天天蹭
static inline float worn_top(float x, float u, int k) {
	const float s = u - nose(k), g = slot(x, u), a = wear(k) * g;
	return RISE * k + lifted(k) - (k ? a * (0.036f + 0.108f * std::pow(sat(1.0f - s / 0.32f), 1.20f)) : a * 0.028f) + 0.18f * step01(0.10f, 0.015f, g);
}
static float worn(v3 p) {
	const float u = -p.z; const int k = tread_at(u); float d = 9.0f;
	const float soft = 0.030f * gn(p * V(3.0f, 3.0f, 3.0f), VAR * 100 + 1) + 0.010f * gn(p * V(11.0f, 9.0f, 11.0f), VAR * 100 + 2), g = slot(p.x, u);
	for (int i = std::max(k - 1, 0); i <= std::min(k + 1, NSTEP); i++) {
		const float y = p.y - worn_top(p.x, u, i) - 0.25f * soft, f = i ? nose(i) - u + 0.35f * soft - 0.14f * step01(0.12f, 0.02f, g) : -1.0f;
		d = std::fmin(d, smax(y * 0.94f, f, 0.022f + 0.055f * g * wear(i)));
	}
	return d;
}
// 踏步：cut 里写每一级的缝在 x 几（从 1 级起），没写的一整条。两头长短不齐
struct joints { float a = 99, b = 99; };
static void treads(std::vector<block>& q, const std::vector<joints>& cut, float left, float right, int seed) {
	for (int k = 1; k <= NSTEP; k++) {
		auto r = [&](int i, int a) { return 2.0f * rnd1(k * 8 + i, seed + a) - 1.0f; };
		std::vector<float> at{left + 0.12f * r(0, 0)};
		if (k <= (int)cut.size()) { if (cut[k - 1].a < 50) at.push_back(cut[k - 1].a); if (cut[k - 1].b < 50) at.push_back(cut[k - 1].b); }
		at.push_back(right + 0.11f * r(1, 0));
		for (int i = 0; i + 1 < (int)at.size(); i++) {
			const float x0 = at[i] + 0.004f, x1 = at[i + 1] - 0.004f, hz = 0.300f + 0.020f * r(i, 1), hy = 0.118f + 0.012f * r(i, 2);
			block b{};
			b.at = V(0.5f * (x0 + x1), RISE * k + lifted(k) + 0.013f * r(i, 3) - hy, -(nose(k) + hz + 0.022f * r(i, 4)));
			b.half = V(0.5f * (x1 - x0), hy, hz); b.yaw = 0.036f * r(i, 5); b.pitch = 0.020f + 0.022f * r(i, 6); b.roll = 0.020f * r(i, 7);
			b.seed = seed * 10 + k * 4 + i; b.rough = 0.42f + 0.16f * rnd1(k * 8 + i, seed + 8); b.broken = rnd1(k * 8 + i, seed + 9) < 0.35f ? 1 : 0; b.tone = 0.82f + 0.30f * rnd1(k * 8 + i, seed + 10);
			b.snap = rnd1(k * 8 + i, seed + 11) < 0.45f ? 0.030f : 0.0f; b.ply = rnd1(k * 8 + i, seed + 12) < 0.4f ? 0.010f : 0.0f;
			q.push_back(b);
		}
	}
}
static float land(v3 p) {
	const float u = -p.z, y = p.y - LAND(p.x, u);
	return y * (y > 0.3f || y < -0.3f ? 0.62f : 0.80f);
}
