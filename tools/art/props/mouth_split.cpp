// 洞口·斜裂口：左边一整块厚石头像船头一样探出来，右边那摞岩层滑下去大半米、一级一级往里缩，
// 中间张开一道往右歪的口子，下宽上尖，顶上收成一条缝，一直黑到底；口脚下斜靠着一块从右边滑下来的大板。
// 口沿不是一条线：硬的岩层一层一个头，各自断在不一样的地方，软的缩进去。口沿上不挂钟乳石：露天的地方长不出来，这么粗的网格也做不出细尖。
// 右边每一级的肩膀都顺着同一组斜节理断开，朝右、朝上、朝镜头，逆光正好扫亮这三片，别处留黑。
// 八米宽八米高，两头照崖那条串的办法往里折成竖缝。
#include "core.hpp"
static const box BOX = {{-4.30f, -0.34f, -3.10f}, {5.00f, 8.70f, 1.40f}};
#include "erode.hpp"
#include "cave.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

static const float DIP = 0.158f, LEAN = 0.185f;                                    // 岩层右低左高斜九度；竖缝往右歪
static float lay_of(v3 p) { return p.y + DIP * p.x - 0.05f * p.z + 0.09f * gn(p * 0.42f, 71) + 0.022f * gn(p * 1.7f, 72); }
static const float SLIP = 0.74f;                                                   // 右边滑下去多少
// 岩层从下往上：硬、软、硬……第五层是半米厚的一摞薄片
static const layer LAY[] = {{1.34f, false}, {1.50f, true}, {3.04f, false}, {3.13f, true}, {4.98f, false}, {5.48f, true}, {6.72f, false}, {6.82f, true}, {40.0f, false}};
static const v3 SLANT = norm(V(0.58f, 0.71f, 0.39f));                               // 那一组斜节理朝哪边：逆光里最亮、镜头又看得见的角度
static inline float slant(v3 p, float x, float y, float z) { return dot(SLANT, p - V(x, y, z)); }

// ---------------- 左边：船头 ----------------
static const float LX[] = {-1.25f, -1.10f, -0.76f, -0.80f,  0.02f, -0.02f, 0.68f, 0.52f, 0.86f};       // 每一层的头伸到哪儿
static const float LY[] = {0.70f, 1.42f, 2.27f, 3.08f, 4.05f, 5.23f, 6.10f, 6.77f, 7.40f};             // 每一层的正中多高
static const float LZ[] = { 0.04f, -0.10f, 0.05f, -0.16f, 0.00f, -0.10f, 0.11f, -0.20f, 0.02f};        // 正面各层的进出
static const float LL[] = {-3.30f, -3.15f, -3.36f, -3.20f, -3.06f, -2.42f, -2.10f, -1.45f, -1.10f};     // 左头断在哪儿：越往上越缩进来，肩膀一级一级矮下去，不然像单立着的一墩
// ---------------- 右边：滑下去的那一摞 ----------------
static const float RX[] = {1.62f, 1.74f, 1.40f, 1.56f, 0.98f, 1.12f, 0.82f, 0.95f, 0.88f};              // 裂口这边的头
static const float RY[] = {0.10f, 0.45f, 1.30f, 2.10f, 3.08f, 4.25f, 5.12f, 5.79f, 6.20f};
static const float RZ[] = {0.40f, 0.10f, 0.32f, 0.00f, 0.02f, -0.38f, -0.28f, -0.52f, -0.50f};
static const float RR[] = {4.02f, 3.70f, 3.86f, 3.45f, 3.62f, 2.80f, 2.98f, 1.95f, 1.80f};              // 右头

static inline float lip_l(float y) { return -1.02f + 0.262f * y; }
static float relief_on(v3 w, float slip, int seed, float calm_, float amp) {        // 正面顺着节理一片一片地崩：大面安静，靠裂口和边上碎
	float y = w.y + slip, near_lip = bell(w.x - lip_l(w.y) - (seed > 20 ? 0.6f : -0.2f), 0.75f);
	shard s = shards(w.x, y, -4.6f, -0.8f, 4.6f, 8.8f, 9, seed, LEAN, DIP, [&](float cx, float cy, float a, float b) {
		float small = step01(1.5f, 0.55f, std::fmin(a, b));                          // 已经小了就多半停
		return sat(small * 0.9f + calm_ * step01(3.4f, 1.4f, std::fmax(a, b)) - 0.45f * bell(cx - lip_l(cy) - (seed > 20 ? 0.6f : -0.2f), 0.7f));
	});
	return shard_out(s, w.x, y, amp, 0.12f + 0.12f * near_lip, 0.16f, 0.050f);
}
static float crest(v3 p, float tall) {                                              // 顶上让雨啃出来的尖和槽：只在后沿上，前头是斜着断开的大面
	float a = ridge(V(p.x * 0.95f + 0.3f * p.z, 0.4f, p.z * 0.75f), 2, 65), b = std::fabs(gn(V(p.x * 2.9f, 0.2f, p.z * 1.4f), 67));
	return tall * (0.62f - 0.75f * a + 0.55f * b);
}
// 顶上斜着断开的几片：从左到右一片比一片低，片和片之间是一道坎。朝右、朝前，逆光扫得到，镜头也看得见
static const plane LID[] = {through(0.20f, 1.0f, 0.34f, -2.30f, 7.52f, -0.30f), through(0.30f, 1.0f, 0.30f, -0.75f, 8.00f, -0.30f), through(0.42f, 1.0f, 0.26f, 0.42f, 7.52f, -0.30f)};
static const float CUTX[] = {-1.72f, 0.02f};                                       // 坎在哪儿
static float lid(v3 p) {
	float x = p.x + 0.16f * gn(V(p.z * 1.4f, p.y * 0.7f, 0.3f), 311) + 0.10f * p.z;
	int i = x < CUTX[0] ? 0 : x < CUTX[1] ? 1 : 2;
	auto at = [&](int k) { return dot(LID[k].n, p) - LID[k].d; };
	float d = at(i);
	for (int k = 0; k < 2; k++) { float v = std::fabs(x - CUTX[k]); int o = i == k ? k + 1 : i == k + 1 ? k : -1; if (o >= 0 && v < std::fabs(d)) { float e = at(o); d = d > 0 ? std::fmin(d, std::hypot(std::fmax(e, 0.0f), v)) : std::fmax(d, -std::hypot(std::fmax(-e, 0.0f), v)); } }
	return d;
}
// 船头上新崩掉的一片：上头平着断，左边斜着断，往右下敞开。负的在里头
static float scar_at(v3 w) {
	float u = w.x + 1.05f, v = w.y - 3.30f;
	return std::fmax(std::fmax(v - 0.62f + 0.12f * u, -u - 0.95f - 0.45f * v), std::fmax(u - 1.7f, -v - 0.95f)) + 0.03f * gn(w * 4.0f, 95);
}
static const plane PIER[] = {                                                       // 左头一根矮些的，缩在后头
	through(-0.34f, 0.05f, 1.0f,  -3.55f, 3.0f, -0.58f), through(-0.42f, 1.0f, 0.16f, -3.70f, 4.70f, 0), through(1, 0, 0, -2.6f, 0, 0), through(-1.0f, 0.03f, 0.10f, -4.10f, 3.0f, 0)};
static const plane PIER2[] = {
	through(-0.20f, 0.02f, 1.0f,  -3.60f, 2.0f, -0.22f), through(-0.34f, 1.0f, 0.35f, -3.55f, 3.30f, -0.3f), through(1, 0, 0, -2.6f, 0, 0), through(-1.0f, 0.16f, 0.30f, -4.00f, 2.0f, -0.4f)};
static const plane FOOT[] = {                                                       // 船头底下那一层，矮，往前多出来一截
	through(0.10f, 0.10f, 1.0f,  -2.60f, 0.70f, 0.54f), through(0.20f, 1.0f, 0.24f, -2.50f, 1.26f, 0.3f), through(1.0f, 0.25f, 0.55f, -1.34f, 0.6f, 0.2f), through(-1.0f, 0.10f, 0.45f, -3.72f, 0.6f, 0.1f)};
static const plane RG[] = {                                                         // 右头缩在后头的
	through(0.22f, 0.05f, 1.0f,   3.70f, 2.0f, -0.92f), {SLANT, dot(SLANT, V(3.55f, 3.70f, -0.95f))}, through(-1, 0, 0, 2.6f, 0, 0), through(1.0f, 0.17f, 0.10f, 3.98f, 2.0f, 0)};
static const plane CORE[] = {                                                       // 后头垫着的
	through(0.0f, 0.03f, 1.0f, 0, 3.0f, -1.30f), through(0.158f, 1.0f, 0.0f, 0.0f, 5.75f, 0), through(-1, 0, 0, -4.10f, 0, 0), through(1, 0, 0, 3.7f, 0, 0), through(-0.62f, 1.0f, 0.10f, -3.0f, 5.35f, -1.5f)};
static const plane PLUG[] = {                                                       // 裂缝顶上后头堵着的，不透天
	through(0.1f, 0.0f, 1.0f, 0.5f, 6.0f, -0.80f), through(0.25f, 1.0f, 0.1f, 0.4f, 6.75f, 0), through(1, 0.34f, 0, 1.02f, 5.6f, 0), through(-1.0f, 0.55f, 0, -1.55f, 6.6f, 0), through(0, -1, 0, 0, 4.9f, 0)};
static const fallen SLAB = {{3.28f, 4.32f, -0.42f}, {0.60f, 0.10f, 0.46f}, 0.42f, 0.36f, -0.72f, 23, 0.02f};      // 从上头滑下来、搭在第二级台上的一块板

// 口沿上崩掉的块：上下顺着岩层，左右顺着斜节理，边是弯的。照横平竖直的格子崩，走近了像抠出来的方格
static v3 chip(v3 w, float b) {
	const float y = b + 0.045f * gn(w * 3.1f, 271) + 0.016f * gn(w * 9.0f, 272);
	return V(w.x - 0.55f * w.y + 0.30f * w.z + 0.060f * gn(w * 2.7f, 273) + 0.018f * gn(w * 9.0f, 274), y, w.z + 0.35f * w.x + 0.05f * gn(w * 3.0f, 275));
}
// 右边口沿：从口子的尖上起，斜着断成朝右、朝上、稍稍朝前的一溜，一层一个坎。光从右后上方来，正好贴着口沿扫亮窄窄一条，正面还是暗的
static float brow(v3 w) {
	const float b = lay_of(w) + SLIP;
	return slant(w, 1.02f, 5.06f, -0.20f) + 0.085f * strata(b, w, 0.34f, 281, 1.1f) + 0.075f * facets(w * V(1, 0.7f, 1), 0.46f, 282) + 0.10f * gn(w * 1.4f, 283);
}
static float rocks(v3 p, float* in_hole = nullptr) {
	v3 w = p + V(gn(p * 0.6f, 1), 0.4f * gn(p * 0.6f + V(31, 0, 0), 2), gn(p * 0.6f + V(0, 47, 0), 3)) * 0.13f;
	float rl = relief_on(w, 0.0f, 3, 0.66f, 0.13f), rr = relief_on(w, SLIP, 24, 0.55f, 0.12f);
	float bl = lay_of(w), br = bl + SLIP;
	float tl = thin_beds(bl, w.x, 4.98f, 5.48f, 0.26f, 31), tr = thin_beds(br, w.x, 4.98f, 5.48f, 0.20f, 31);       // 两边本来是同一摞，右边跟着滑下去大半米：一眼看得出这儿断过
	float facet = 0.028f * facets(p * V(1, 0.8f, 1), 0.36f, 9);
	float top = crest(w, 0.42f), k = 0.045f;
	rl -= 0.20f * step01(0.02f, -0.03f, scar_at(w)) * (1.0f + 0.35f * facets(w * V(1, 1, 0.4f), 0.42f, 96));
	const float jag = 0.12f * strata(w.x < 0 ? bl : br, w, 0.62f, 33, 1.4f) + 0.05f * strata(w.x < 0 ? bl : br, w, 0.21f, 34, 0.9f);
	const v3 e = V(w.x + (w.x < 0 ? jag : -jag), w.y, w.z);                               // 两头的边也一层一层地出来进去，不是一刀切齐
	// 左
	const float bite = w.x + 0.30f * gn(V(w.x * 0.5f, 0.3f, 4.4f), 207) + 0.16f * facets(V(w.x, 0.0f, w.z), 0.55f, 208);
	const float shelf = step01(-1.55f, -1.95f, bite);                                     // 第三层往上缩进去半米，留下一级台子，朝前、朝右斜着，逆光扫得到
	float a = pile(bl, LAY, [&](int i) {
		float jz = 0.13f * gn(V(w.z * 1.0f, i * 3.7f, 1.0f), 201) + 0.05f * gn(V(w.z * 3.1f, i * 3.7f, w.y), 202), jx = 0.05f * gn(V(w.x * 0.8f, i * 2.9f, 4.0f), 203);
		float f1 = 0.300f * (w.x + 1.90f) - 0.055f * (w.y - 4.5f) + 0.95f * (w.z - 0.32f), f2 = -0.260f * (w.x + 1.90f) - 0.045f * (w.y - 4.5f) + 0.965f * (w.z - 0.32f);
		float front = smax(f1, f2, 0.05f) - LZ[i] - jx - rl + tl;
		if (i >= 3) front += shelf * (i == 3 ? 0.60f : 0.46f);
		if (i == 6) front += 0.42f * step01(-2.26f, -2.34f, w.x + 0.05f * gn(V(w.y * 2.0f, 0, 0), 204) + 0.10f * (w.y - 6.0f));       // 左上角掉了一大块
		if (i < 2) front += (i ? 0.40f : 0.58f) * step01(-3.5f, -1.5f, w.x + 0.25f * gn(V(w.x * 1.3f, 0.7f, 0.2f), 206));       // 船头底下掏进去，越靠近口子越深
		float lip = (w.x - (LX[i] + 0.11f * (w.y - LY[i]) - 0.22f * w.z + jz)) * 0.97f + 1.15f * tl;
		static const float LK[] = {0.0f, 0.1f, -0.06f, 0.2f, 0.12f, 0.5f, 0.38f, -0.2f, 0.62f};                     // 左头各歪各的，不是一级一级的方台阶
		const float up_ = std::fmax(0.0f, w.y - LY[i] - 0.10f - 0.5f * rnd1(i, 261));                                          // 上角顺着斜节理崩掉
		float back = (LL[i] + 0.10f * gn(V(i * 5.1f, w.z, 0.3f), 205) + 0.10f * facets(V(w.x, w.y, w.z), 0.45f, 263) - w.x + LK[i] * (w.y - LY[i]) + 0.9f * up_ * rnd1(i, 262) + 0.2f * w.z) / std::sqrt(1.04f + sqr(LK[i] + 0.5f));
		const float gone = shed(chip(w, bl) + V(0.13f * i, 0, 0), std::fabs(front - lip), V(0.36f, 0.24f, 0.32f), 221 + i, 0.42f, 0.50f, 0.17f);       // 口沿上一块一块地崩掉
		return std::fmax(std::fmax(front, lip) + gone, back);
	});
	a = smax(a, std::fmax(lid(w) + 0.035f * facets(w * V(1, 0.6f, 1), 0.62f, 99), bl - 8.10f + 0.6f * top * step01(-0.5f, -1.1f, w.z)), 0.03f);
	a = smax(a, slant(w, 0.30f, 7.25f, 0.20f) + 0.05f * facets(p, 0.5f, 98), 0.03f);
	{	// 台面：从里头的墙脚往前往右斜下来，一块一块断得高低不齐
		static const v3 N = norm(V(0.24f, 1.0f, 0.40f));
		const float in = 0.20f + 0.30f * (w.x + 1.90f) * (w.x > -1.90f ? -1.0f : 1.0f), step_ = 0.13f * (rnd1((int)std::floor(bite * 1.6f + 0.2f), 209) - 0.5f);
		const float cut = dot(N, w - V(-2.8f, 3.06f + 0.158f * 2.8f + step_, in - 0.12f)) + 0.045f * facets(w * V(1, 0.6f, 1), 0.40f, 210);
		if (bl < 3.20f) a = smax(a, std::fmin(cut, 9.0f) - 4.0f * (1.0f - shelf), 0.02f);
	}
	a = std::fmin(a, mass(e, PIER, rl * 0.8f, 0.45f * top, k));
	a = std::fmin(a, mass(e, PIER2, rl * 0.6f, 0.25f * top, k));
	a = std::fmin(a, mass(w, FOOT, rl * 0.7f, 0.10f * top, k));
	// 右
	float b = pile(br, LAY, [&](int i) {
		float jz = 0.12f * gn(V(w.z * 1.0f, i * 3.7f, 7.0f), 211) + 0.05f * gn(V(w.z * 3.1f, i * 3.7f, w.y), 212), jx = 0.07f * gn(V(w.x * 0.9f, i * 2.9f, 9.0f), 213);
		float front = 0.975f * (w.z - RZ[i]) + 0.215f * (w.x - 2.4f) - 0.02f * (w.y - 3.0f) - rr + tr - jx;
		float left = (RX[i] - 0.10f * (w.y - RY[i]) + 0.42f * (w.z - RZ[i]) + jz - w.x) * 0.92f + 0.8f * tr;
		static const float RK[] = {0.26f, 0.0f, -0.20f, 0.1f, 0.24f, 0.1f, 0.12f, 0.0f, 0.0f};                    // 各歪各的，不是一条直边
		float right = (w.x - RR[i] + 0.25f * (w.z - RZ[i]) - jz + RK[i] * (w.y - RY[i]) + 0.10f * facets(w, 0.45f, 264)) * 0.90f;
		float s = std::fmax(std::fmax(front, left) + shed(chip(w, br) + V(0, 0, 0.11f * i), std::fabs(front - left), V(0.30f, 0.21f, 0.34f), 241 + i, 0.40f, 0.52f, 0.16f), right);
		if (i == 2) s = smax(s, slant(w, 3.16f, 1.72f, 0.18f) + facet, 0.02f);
		if (i == 4) s = smax(s, slant(w, 2.86f, 3.66f, -0.06f) + facet, 0.02f);
		if (i >= 5) s = smax(s, brow(w), 0.02f);
		return s;
	});
	b = smax(b, br - 7.25f + 0.25f * top, k);
	b = std::fmin(b, mass(e, RG, 0.0f, 0.1f * top, k));
	b = std::fmin(b, fallen_d(p, SLAB));
	float core = mass(e, CORE, 0.0f, 0.3f * top, k);
	if (w.x > 0.4f) core = smax(core, std::fmin(brow(w) + 0.03f, 9.0f * (w.x - 0.95f)), 0.02f);          // 后头垫的也让开，光才过得来
	core = std::fmin(core, mass(w, PLUG, 0.0f, 0.4f * top, k));
	// 洞：左边贴着船头的里侧，右边跟着一级一级的岩层，往里走往左拐，后头是死的
	float in = std::fmax(-0.15f - w.z, 0.0f);
	float xa = lip_l(w.y) - 0.35f - 0.10f * in, xb = 1.62f - 0.031f * w.y * w.y - 0.10f * in + 0.45f * step01(-0.95f, -0.25f, w.z);
	float hole = smax(xa - w.x, w.x - xb, 0.10f) * 0.93f;
	hole = smax(hole, (0.02f + 0.13f * in + 0.07f * gn(p * 1.7f, 31)) - p.y, 0.16f);
	hole = std::fmax(hole, -2.50f - p.z);
	if (in_hole) *in_hole = hole;
	core = smax(core, -hole, 0.05f);
	b = smax(b, -(hole + 0.05f), 0.05f);
	return std::fmin(std::fmin(a, b), core) + facet;
}
static const fallen F[] = {
	{{ 1.16f, 0.40f,  0.02f}, {0.74f, 0.15f, 0.44f},  0.35f, -0.30f,  0.86f, 1, 0.02f},          // 靠在右壁上的一块大板
	{{-0.66f, 0.10f,  0.66f}, {0.40f, 0.22f, 0.30f}, -0.30f,  0.15f, -0.16f, 2, 0.03f},
	{{ 2.02f, 0.12f,  0.80f}, {0.50f, 0.30f, 0.34f},  0.22f,  0.12f,  0.20f, 3, 0.03f},
	{{-3.12f, 0.02f,  0.86f}, {0.30f, 0.20f, 0.22f},  0.55f,  0.12f,  0.20f, 5, 0.03f},
	{{ 0.24f, 0.03f,  0.94f}, {0.20f, 0.12f, 0.16f},  0.85f,  0.12f,  0.10f, 6, 0.02f},
	{{ 2.95f, 0.04f,  0.92f}, {0.24f, 0.17f, 0.20f},  0.15f,  0.22f, -0.30f, 7, 0.02f},
	// 右头塌下来的几块，一块压一块，把那条边接进地里
	{{ 3.98f, 0.30f,  0.06f}, {0.60f, 0.38f, 0.46f},  0.42f,  0.16f, -0.30f, 9, 0.03f},
	{{ 3.92f, 0.98f, -0.40f}, {0.46f, 0.24f, 0.38f}, -0.35f,  0.12f,  0.52f, 10, 0.03f},
	{{ 4.52f, 0.02f,  0.36f}, {0.34f, 0.24f, 0.28f}, -0.60f,  0.20f,  0.24f, 12, 0.02f},
	{{ 3.62f, 0.02f,  0.90f}, {0.26f, 0.16f, 0.20f},  0.95f, -0.14f,  0.22f, 13, 0.02f},
};
static v3 turned(v3 p, v3& n) { return follow(F, p, n); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.95f, 0.80f, -8.0f, 13.8f, 9.7f, 1.35f); return c; }      // 跟崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 35.0f, 0.7f, 0.4f, 0.9f, 0.4f); return c; }            // 崖壁那几件的细处也是这一张
static float grit(v3 p) { return mix(0.55f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.55f, 93))); }      // 一片静一片碎
static float floor_y(float x, float z) { return 0.14f - 0.40f * step01(0.10f, 1.20f, z) - 0.34f * step01(3.5f, 4.8f, x) + 0.09f * gn(V(x * 1.3f, 0, z * 1.3f), 61) + 0.05f * gn(V(x * 3.1f, 0, z * 3.1f), 62); }
static float shape(v3 p) {
	float d = rocks(p);
	for (const fallen& f : F) { float e = fallen_d(p, f); d = smin(d, e, 0.02f); }
	float side_ = std::fmax(-3.6f - p.x, p.x - 4.7f);
	d = smin(d, std::fmax(p.y - floor_y(p.x, p.z), side_), 0.08f);
	if (p.y < 0.7f) d = std::fmin(d, scree(p, 0.115f, 311, [](float x, float z) { return step01(-3.7f, -3.3f, x) * step01(4.8f, 4.4f, x) * step01(1.25f, 0.55f, z) * (0.40f + 0.75f * step01(-0.15f, 0.25f, gn(V(x * 1.1f, 0.2f, z * 1.4f), 63)) + 0.3f * bell(x - 0.2f, 1.1f)); }, floor_y));
	return d;
}
static bool slid(v3 p) { return p.x > lip_l(p.y) + 0.12f; }
static float bed(v3 p) { return lay_of(p) + (slid(p) ? SLIP : 0.0f); }
static float inside(v3 p) { return step01(-0.75f, -1.6f, p.z) * step01(3.2f, 2.6f, std::fabs(p.x)); }      // 进到洞里几成
static float fresh(v3 p) { return slid(p) ? 0.0f : step01(0.03f, -0.02f, scar_at(p)) * step01(-0.6f, -0.2f, p.z); }

// 雨冲出沟来的只有几处：船头顶上那一圈，左头和右头各一道；别处的层和平面留着
static float gutter(v3 p) {
	float b = lay_of(p), hang = gn(V(p.x * 1.7f, p.y * 0.25f, p.z * 1.7f), 89);
	float cap = slid(p) ? 0.45f * step01(5.2f, 5.9f, b + 0.7f * hang) * step01(0.05f, 0.35f, gn(V(p.x * 1.9f, 0.3f, p.z * 1.2f), 86)) : 0.8f * step01(6.6f, 7.5f, b + 1.3f * hang) * step01(0.02f, 0.30f, gn(V(p.x * 1.5f, 0.7f, p.z * 0.9f), 85));      // 一处一处地冲，中间留着完整的棱
	float run = bell(p.x + 2.95f + 0.10f * gn(V(p.y * 0.8f, 0, 0), 87), 0.24f) * step01(2.2f, 3.4f, p.y) + 0.8f * bell(p.x - 3.30f, 0.30f) * step01(1.0f, 1.8f, p.y);
	return sat(std::fmax(cap, run)) * (1.0f - fresh(p));
}
extern "C" void prepare() {
	auto rainy = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * gutter(p); };
	auto drizzle = [](v3 p, v3 n) { return step01(0.25f, 0.8f, p.y) * (n.y > -0.3f ? 1.0f : 0.0f) * (1.0f - inside(p)) * mix(0.30f, 1.0f, gutter(p)); };
	const float c = DRY ? 0.050f : QUICK ? 0.044f : 0.030f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.008f * gn(p * 5.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 500 : 800, 0.045f, 0.20f, 5, [&](v3 p, v3 n) { return step01(0.10f, 0.35f, p.y) * (n.y > -0.6f ? 1.0f : 0.4f); });
	erode(G, QUICK ? 40000 : 70000, QUICK ? 200 : 300, 0.0016f, 0.075f, 1.10f, 0.55f, 1, rainy);
	redistance(G, 6);
	field big = G;
	LOD_G = MAIN().lod(c * 0.5f);
	fill(G, BOX.lo, BOX.hi, c * 0.5f, [&](v3 p) {
		float d = big.at(p);
		if (std::fabs(d) > 0.12f) return d;
		return crust(big, p, d) + 0.010f * facets(p * V(1.3f, 1, 1.3f), 0.20f, 97) * step01(-0.1f, 0.25f, gn(p * 1.4f, 98)) - 0.032f * strata(bed(p), p, 0.150f, 27, 0.8f) * step01(-0.15f, 0.30f, gn(p * 0.7f, 99));
	});
	erode(G, QUICK ? 60000 : 130000, QUICK ? 200 : 300, 0.0006f, 0.036f, 0.60f, 0.45f, 2, drizzle);
	knock(G, QUICK ? 600 : 1300, 0.025f, 0.13f, 7, [&](v3 p, v3 n) { return step01(0.08f, 0.2f, p.y) * std::fmax(0.35f, fresh(p)) * step01(-0.15f, 0.2f, gn(p * 1.3f, 88) + 0.3f * fresh(p)); }, true);
	keep_big(G);
	redistance(G, 5);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }

static const crack CRACK[] = {
	{norm(V(0.86f, -0.22f,  0.30f)), -2.30f, 0.060f, 1.0f, 141},
	{norm(V(0.92f,  0.26f, -0.20f)),  3.10f, 0.050f, 0.8f, 151},
};
static const seam SEAM[] = {{2.05f, 0.030f, 0.028f, 171}, {6.45f, 0.026f, 0.024f, 177}};
static const float LOW = 0.35f;
// 黑水痕从薄层那道坎底下挂下来，一宽三细，长短不一
static const inkline INK[] = {{1, -2.42f, 0.15f, 5.30f, 2.9f, 1}, {1, -2.02f, 0.045f, 5.22f, 3.8f, 2}, {1, -2.78f, 0.035f, 5.36f, 4.3f, 3}, {1, 2.30f, 0.09f, 4.05f, 2.4f, 4}, {1, -1.45f, 0.030f, 5.14f, 4.4f, 5}};
// 右肩离口沿一拃往后：黑下去。光只留在口沿上窄窄一条
static float behind(v3 p) {
	const float z0 = mix(-0.15f, -0.70f, step01(2.0f, 4.6f, p.y)) + 0.10f * gn(p * 2.3f, 341);
	return step01(z0, z0 - 0.26f, p.z) * step01(0.70f, 1.10f, p.x) * step01(0.9f, 1.8f, p.y);
}
static float crown(v3 p) { return std::fmax(0.8f * behind(p), slid(p) ? 0.35f * step01(0.5f, 0.0f, 7.25f - bed(p)) : 0.55f * step01(1.1f, 0.05f, -lid(p))); }
static float sore(v3 p) { return step01(0.10f, 0.35f, gn(p * 0.7f + V(2, 0, 5), 113)) * std::fmax(bell(bed(p) - 1.62f, 0.28f), bell(bed(p) - 4.92f, 0.16f)); }
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) {                                                          // 洞里没有光：越往里越黑，光照不照都黑
	return step01(-0.45f, -1.7f, p.z) * step01(1.95f, 1.5f, p.x) * step01(-3.0f, -2.4f, p.x) * step01(6.0f, 5.2f, p.y);
}
// 口沿那一圈：里头潮气一进一出，青黑的东西长不住，石头是干净的浅色。宽窄不一，一段浓一段淡，进了洞就没了
#define PALE
static float pale(v3 p) {
	const float l = lip_l(p.y) - 0.10f - p.x, r = p.x - (1.50f - 0.031f * p.y * p.y), y = p.y;          // 离左沿、右沿多远
	const float w = 0.34f + 0.30f * gn(V(p.x * 0.7f, p.y * 1.1f, 0.4f), 331) + 0.10f * gn(p * 4.0f, 332);
	const float by = std::fmin(std::fabs(l), std::fabs(r)), over = y > 5.0f ? step01(0.9f, 0.2f, y - 5.4f) : 1.0f;
	return step01(w + 0.18f, w * 0.35f, by) * over * step01(-0.62f, -0.10f, p.z) * step01(0.25f, 0.8f, y) * step01(-0.38f, 0.10f, gn(p * V(1.3f, 0.8f, 1.3f), 333) + 0.18f);
}
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#define OWN_COAT
#include "cave_rock.hpp"
static float skin(v3 p) { return rock_face(p); }
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	const float k = behind(p);                                                      // 那儿的水早淌干了，不反光
	c.alb = c.alb * (1.0f - 0.50f * k); c.rough = mix(c.rough, 0.95f, k); c.damp *= 1.0f - 0.9f * k;
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
