// 往后山上去的长石阶，第二道（上廊桥的那道）：从一道石梁当中劈出来的路。
// 石层往右下斜（跟下崖那段石阶是同一种石头、同一个斜法），稍稍仰着朝镜头：左边一层一层揭开，层面冲着光，亮成几大片斜的；右边是断茬，一层压一层，背着光，全黑。
// 半道上一大块从左边层面上溜下来，半路自己折断了：左半截悬在头顶上，右半截斜插在右边台阶外头，当中敞着天。
// 谁做的：开路的人顺着石层的缝劈的，台阶就着石底凿，凿到哪儿算哪儿，前沿跟着石纹往右下歪，一截高一截低。怎么坏的：石层自己往下溜，溜一层塌一层。
#define ROUGH_PITS 0.24f
#include "core.hpp"
static const float U0 = 2.10f, RUN = 0.48f, RISE = 0.167429f;               // 三十五级，到头升 5.86
static const int NSTEP = 35, VAR = 31;
static const float USPLIT = 2.10f + 0.48f * 15.0f - 0.004f;                    // 上下两截在第十五级的立面那儿断开
#if HALF == 0
static const box BOX = {{-3.30f, -0.50f, -9.72f}, {3.36f, 5.10f, 0.10f}};
#ifndef CELL
#define CELL 0.0125f
#endif
#elif HALF == 1
static const box BOX = {{-4.86f, 1.60f, -19.42f}, {4.40f, 9.60f, -8.86f}};
#ifndef CELL
#define CELL 0.0155f
#endif
#else
static const box BOX = {{-4.86f, -0.50f, -19.42f}, {4.40f, 9.60f, 0.10f}};
#endif
#include "stair.hpp"
#include "block.hpp"
// 这一道没有踩塌的槽，这几样 stair.hpp 要，写个平的
static float wander(float) { return 0.0f; }
static float bend(float) { return 0.0f; }
static float wide(float) { return 0.55f; }
static float wear(int) { return 0.20f; }
static float lifted(int) { return 0.05f; }
// ---------------- 石层：一张一张斜着的厚板 ----------------
static const float DIP = 0.588f, TIP = 0.236f;                                  // 往右下斜三十三度七，朝镜头这边仰十三度半
struct frame { v3 X, Y, Z; };
static frame tilted(float yaw, float pitch, float roll) { return {out_of(V(1, 0, 0), yaw, pitch, roll), out_of(V(0, 1, 0), yaw, pitch, roll), out_of(V(0, 0, 1), yaw, pitch, roll)}; }
static const frame BED = tilted(0.0f, TIP, -DIP);
static inline float bed_at(v3 p) { return dot(p, BED.Y); }
struct plate { v3 at, half; frame f; int seed; float peel, wedge = 0, rip = 0; };      // peel：顶上那一薄层揭掉几成；wedge：左头比右头厚几成；rip：断口斜多少米，正的断在右头（底下的唇探出去），负的断在左头
static std::vector<plate> lay_plates() {
	std::vector<plate> q; int s = 3200;
	// 右沿（往下斜的那头）搁在路边：x、u 是右沿顶上那条棱的正中，h 比路面高多少，a 顺着斜往左上多长，b 多厚，c 往里多长
	auto lee = [&](float x, float u, float h, float a, float b, float c, float yaw, float peel) { frame f = tilted(yaw, TIP, -DIP); const v3 P = V(x, line(u) + h, -u); q.push_back({P - f.X * a - f.Y * b, V(a, b, c), f, s++, peel}); };
	// 左沿（断茬那头）搁在路边，往右下斜下去
	auto scarp = [&](float x, float u, float h, float a, float b, float c, float yaw, float peel) { frame f = tilted(yaw, TIP, -DIP); const v3 P = V(x, line(u) + h, -u); q.push_back({P + f.X * a - f.Y * b, V(a, b, c), f, s++, peel}); };
	// 下半截：两边有房子夹着，窄。左边一张长的低低地趴着，再往上猛地高起来；右边先高后矮
	lee(-1.26f, 3.55f, 0.16f, 0.60f, 0.44f, 1.42f, 0.05f, 0.4f);
	lee(-1.58f, 4.70f, 0.56f, 0.46f, 0.26f, 0.60f, 0.16f, 0.6f);
	lee(-1.22f, 6.70f, 0.92f, 0.74f, 0.66f, 0.80f, -0.06f, 0.5f);
	lee(-1.30f, 8.45f, 0.30f, 0.95f, 0.42f, 0.86f, 0.08f, 0.3f);
	scarp(1.26f, 2.50f, 0.20f, 0.80f, 0.30f, 0.46f, 0.12f, 0.4f);
	scarp(1.22f, 4.55f, 1.04f, 0.86f, 0.74f, 1.22f, -0.04f, 0.5f);
	scarp(1.62f, 5.30f, 1.42f, 0.55f, 0.24f, 0.66f, 0.10f, 0.6f);
	scarp(1.36f, 7.05f, 0.42f, 0.90f, 0.40f, 0.90f, 0.05f, 0.4f);
	scarp(1.24f, 8.70f, 0.80f, 1.00f, 0.52f, 0.60f, -0.08f, 0.5f);
	// 上半截：出了房子，石梁铺开。左边整整一堵，横石就是从它顶上溜下来的
	lee(-1.24f, 10.95f, 1.50f, 2.05f, 1.05f, 1.34f, -0.03f, 0.4f);                     // 顶面顺着石层从石阶边上往左上抬，别叠高：高了、细了，涂黑就是个伸着脖子的兽
	lee(-1.95f, 10.10f, 1.30f, 1.90f, 0.62f, 0.90f, 0.12f, 0.5f);
	lee(-1.36f, 13.55f, 0.96f, 1.75f, 0.62f, 1.18f, 0.06f, 0.5f);
	lee(-2.55f, 13.20f, 2.20f, 1.05f, 0.40f, 1.30f, 0.10f, 0.6f);
	lee(-1.28f, 16.40f, 0.30f, 1.60f, 0.42f, 1.75f, -0.05f, 0.4f);
	lee(-2.40f, 17.10f, 1.16f, 1.20f, 0.36f, 0.95f, 0.05f, 0.6f);
	scarp(1.32f, 10.05f, 1.02f, 1.30f, 0.66f, 0.82f, 0.05f, 0.4f);
	scarp(1.16f, 11.60f, 1.66f, 1.60f, 0.66f, 1.02f, -0.04f, 0.5f);                      // 横石的右头顶在这上头。底下掏空半米：再厚，石脚就伸到人走的那条线上来了
	scarp(2.05f, 12.75f, 1.34f, 0.95f, 0.40f, 0.86f, 0.10f, 0.6f);
	scarp(1.40f, 14.35f, 0.66f, 1.45f, 0.52f, 1.40f, 0.04f, 0.4f);
	scarp(1.26f, 17.20f, 0.94f, 1.30f, 0.60f, 1.05f, -0.05f, 0.5f);
	// 从左边崖顶上溜下来的那一大块，半路上自己折断了：左半截还压在崖顶上；
	// 右半截掉下去，斜着插在右边台阶外头。当中敞着，露着天，人走到顶上正好衬在那块亮里（别搭到右边去，两边立着、上头横一块，头一眼就是个门框）
	// 左半截的断口从石阶左边上起，往左上斜着退回去：探到台阶头上去，涂黑了是个张着嘴的兽头
	{ const frame f = tilted(0.21f, 0.12f, -0.49f); q.push_back({V(-2.23f, line(11.35f) + 2.42f, -11.35f), V(1.00f, 0.42f, 0.86f), f, 3240, 0.4f, 0.15f, 0.96f}); }
	{ const frame f = tilted(-0.16f, 0.20f, -0.90f); q.push_back({V(2.46f, line(10.55f) + 1.10f, -10.55f), V(1.12f, 0.43f, 0.80f), f, 3241, 0.4f, 0.30f, -0.50f}); }
	// 左边那一堵底下再垫两层，一直垫到坡里：底下空着，上头就成了脖子上顶着个脑袋
	lee(-2.28f, 10.75f, 0.30f, 1.80f, 0.74f, 1.12f, 0.04f, 0.4f);
	lee(-2.75f, 10.95f, -0.75f, 1.60f, 0.72f, 1.25f, -0.06f, 0.5f);
	return q;
}
static const std::vector<plate> PLATES = lay_plates();
static float rocks(v3 p) {
	// 石梁两头顺着竖节理断掉：断面跟层面垂直，参差着，不是一刀切
	const float jag = 0.16f * gn(p * 0.8f, 3122) + 0.075f * facets(p, 0.42f, 3123) + 0.05f * strata(bed_at(p), p, 0.21f, 3124, 0.7f), u = -p.z;
	const float l = mix(-2.62f, -4.42f, step01(8.9f, 9.6f, u)), r = mix(2.86f, 4.02f, step01(8.9f, 9.6f, u)), up = p.y - line(u);
	const float ends = smax(l + (0.18f + 0.10f * step01(9.5f, 10.1f, u)) * up - p.x + jag, p.x - r - 0.30f * up + jag, 0.03f);
	float d = 0.60f;
	const v3 w = p + V(gn(p * 0.9f, 3101), gn(p * 0.9f, 3102), gn(p * 0.9f, 3103)) * 0.085f + V(gn(p * 2.7f, 3104), gn(p * 2.7f, 3105), gn(p * 2.7f, 3106)) * 0.022f;
	for (const plate& b : PLATES) {
		const v3 o = w - b.at, e = V(dot(o, b.f.X), dot(o, b.f.Y), dot(o, b.f.Z)); const float torn = b.rip != 0.0f && e.x * b.rip > 0.0f ? 1.0f : 0.0f;
		const bool deep = std::fabs(b.rip) > b.half.x;                              // 断口斜过了当中：不分左右半边，一刀斜到底
		const float gone = torn > 0.0f || deep ? std::fabs(b.rip) * sat(0.5f + 0.5f * e.y / b.half.y * (b.rip > 0.0f ? 1.0f : -1.0f)) + 0.20f * facets(p, 0.46f, 3125) + 0.10f * gn(p * 1.9f, 3126) : 0.0f;
		const v3 a = V(deep ? std::fmax(std::fabs(e.x) - b.half.x, (b.rip > 0.0f ? e.x : -e.x) - b.half.x + gone) : std::fabs(e.x) - b.half.x + gone, std::fabs(e.y) - b.half.y * (1.0f - b.wedge * (e.y < 0 ? e.x / b.half.x : 0.25f * e.x / b.half.x)), std::fabs(e.z) - b.half.z);
		const float rude = std::fmax(a.x, std::fmax(a.y, a.z));
		if (rude > 0.42f) { d = std::fmin(d, rude - 0.20f); continue; }
		if (rude < -0.45f) return smax(rude + 0.25f, ends, 0.03f);                    // 埋得深的地方也要问两头断没断，不然断口外头留着一个方芯子
		// 一层一层：厚薄不一，每一层又断成长长短短几截，进进出出
		// 厚的一层半米多，整整一块；厚的当中夹着几页薄的，薄的才看得见一道一道
		const float yy = e.y + b.half.y, T = yy / 0.58f + 0.55f * gn(V(0.3f, yy * 1.7f, b.seed * 0.7f), 3107) + 0.10f * gn(V(e.x * 0.6f, 0.5f, e.z * 0.6f), 3106); const int J = (int)std::floor(T); const float gg = T - J, cut = 0.26f + 0.34f * rnd1(J, b.seed + 120);      // 每一厚层顶上那 cut 成是薄页
		const bool thin = gg > 1.0f - cut; const float tt = (gg - 1.0f + cut) / cut * (2.0f + std::floor(2.9f * rnd1(J, b.seed + 121)));
		const int j = J * 8 + (thin ? 1 + (int)tt : 0); const float g = thin ? tt - std::floor(tt) : gg / (1.0f - cut);
		auto out = [&](int i, float s, int side) { const float L = 0.42f + 0.95f * rnd1(i * 7 + side, b.seed); const float q = s / L + 9.1f * rnd1(i, b.seed + 40); const int c = (int)std::floor(q); const float r = rnd(hsh(i, c, side, b.seed)), n = rnd(hsh(i, c + 1, side, b.seed)); const float v = step01(0.965f, 1.0f, q - c); return 0.26f * (mix(r, n, v) - 0.55f) + 0.20f * (rnd1(i * 3 + side, b.seed + 80) - 0.5f); };
		const float slack = thin ? 0.034f * step01(0.80f, 0.97f, g) + 0.020f * step01(0.20f, 0.03f, g) + 0.030f * rnd1(j, b.seed + 122) : 0.040f * step01(0.975f, 0.998f, g) + 0.020f * step01(0.03f, 0.004f, g);
		const float fx = a.x - out(j, e.z, e.x > 0 ? 1 : 2) + slack, fz = a.z - out(j, e.x, e.z > 0 ? 3 : 4) + slack;
		// 顶上：薄薄的几层揭得一块一块的，边是碎的
		const float n = gn(V(e.x * 0.95f, b.seed * 1.3f, e.z * 0.75f), 3108) + 0.40f * gn(V(e.x * 2.6f, b.seed * 1.3f, e.z * 2.2f), 3109) + 0.16f * facets(V(e.x, 0.0f, e.z), 0.17f, 3110) + 0.9f * (b.peel - 0.5f);
		const float peel = 0.052f * step01(-0.02f, 0.02f, n) + 0.060f * step01(0.36f, 0.40f, n + 0.15f * gn(V(e.x * 5.0f, 1.5f, e.z * 5.0f), 3111));
		const float fy = e.y > 0 ? a.y + peel + 0.012f * gn(e * 3.1f, 3112) : a.y;
		float v = smax(smax(fx, fz, 0.030f), fy, 0.022f);
		v += 0.022f * facets(p, 0.30f, 3113) + 0.012f * std::fmax(chips(p, 0.12f, 3114), 0.0f);
		d = std::fmin(d, v);
	}
	return smax(d, ends, 0.03f);
}
// ---------------- 就着石底凿的台阶 ----------------
struct piece_ { float a, b, y, z, tilt, yaw, lean, whole; };                        // 从 x 几到几；高低、前后差多少；往右下歪多少；前沿转多少；whole：这一级总的歪多少
static std::vector<std::vector<piece_>> hew() {
	std::vector<std::vector<piece_>> q(NSTEP + 1);
	for (int k = 0; k <= NSTEP; k++) {
		auto r = [&](int i, int a) { return 2.0f * rnd1(k * 4 + i, 3120 + a) - 1.0f; };
		std::vector<float> c{-1.60f}; const float u = rnd1(k, 3130);
		if (k && u > 0.22f) c.push_back(mix(-0.75f, 0.05f, rnd1(k, 3131)) + (k % 2 ? 0.45f : 0.0f));
		if (k && u > 0.62f) c.push_back(c.back() + 0.55f + 0.35f * rnd1(k, 3132));
		c.push_back(1.75f);
		const float common = k ? 0.095f + 0.035f * r(0, 0) : 0.02f;                        // 这一级总的歪多少
		for (size_t i = 0; i + 1 < c.size(); i++) {
			const float mid = 0.5f * (std::fmax(c[i], -1.1f) + std::fmin(c[i + 1], 1.1f)), t = common + 0.030f * r(i, 1);
			q[k].push_back({c[i], c[i + 1], -common * mid * 0.55f + 0.022f * r(i, 2), 0.045f * r(i, 3), t, 0.060f * r(i, 4), 0.16f + 0.16f * r(i, 5), common});
		}
	}
	return q;
}
static const std::vector<std::vector<piece_>> HEW = hew();
static float hewn(v3 p, int* on, float* over) {
	const float u = -p.z; const int k0 = tread_at(u); float d = 9.0f;
	const float rag = 0.028f * facets(p * V(1.0f, 1.0f, 1.0f), 0.26f, 3115) + 0.016f * gn(p * V(4.0f, 4.0f, 4.0f), 3116), step = 0.030f * strata(bed_at(p), p, 0.085f, 3117, 0.8f);
	const float calm = mix(0.25f, 1.0f, step01(0.35f, 0.85f, std::fabs(p.x)));         // 当中人走的那一米是齐的，一块高一块低、一截进一截出都放到两边去
	for (int k = std::max(k0 - 1, 0); k <= std::min(k0 + 1, NSTEP); k++) {
		for (size_t i = 0; i < HEW[k].size(); i++) {
			const piece_& s = HEW[k][i]; const float m = 0.5f * (std::fmax(s.a, -1.1f) + std::fmin(s.b, 1.1f)), y0 = RISE * k + 0.045f + mix(-0.75f * s.whole * p.x, s.y - s.tilt * (p.x - m), calm);
			const float back = u - nose(k) - (s.z + s.yaw * (p.x - m)) * calm, worn = bell(p.x, 0.55f);
			const float y = y0 + 0.030f * std::fmin(back, 0.45f) - worn * 0.030f * sqr(step01(0.16f, 0.0f, back)) + 0.011f * gn(V(p.x * 3.3f, k * 2.1f + i, u * 3.3f), 3118);
			const float top = p.y - y, face = k ? -(back) - s.lean * (p.y - y0) * -1.0f + (rag + step) * mix(0.55f, 1.0f, calm) : 0.34f + 0.20f * gn(V(p.x * 0.9f, 0.5f, 0.5f), 3143) - u + 0.5f * (p.y - y0) + 2.2f * rag;      // 脚下这一片石底，前头那条边碎着没进土里
			const float side = std::fmax(s.a - p.x, p.x - s.b) + 0.020f * gn(V(p.y * 3.0f, k * 1.7f, u * 3.0f), 3119);
			const float v = smax(smax(top, face * 0.92f, 0.014f + 0.020f * worn), side, 0.012f);
			if (v < d) { d = v; if (on) *on = k * 4 + (int)i; if (over) *over = top; }
		}
	}
	return d;
}
static float rock(v3 p) {
	float d = rocks(p);
	const float h = hewn(p, nullptr, nullptr);
	d = std::fmin(d, h);
	d += 0.016f * std::fmax(chips(p, 0.10f, 3121), 0.0f) * step01(-0.02f, 0.01f, d);
	return d;
}
static float LAND(float x, float u) {
	const float y = line(u), n = 0.10f * gn(V(x * 1.1f, 0.5f, u * 0.9f), 3140) + 0.045f * gn(V(x * 3.4f, 0.5f, u * 3.0f), 3141);
	const float left = y - 0.06f - 1.5f * sqr(std::fmax(-1.95f - x, 0.0f)) + 0.62f * std::fmax(std::fmin(-1.30f - x, 0.75f), 0.0f) * step01(0.30f, 3.20f, u + 0.5f * gn(V(x * 0.8f, 1.5f, 0.0f), 3142)) + n, right = y - 0.04f + (0.36f * step01(1.25f, 1.8f, x) - 0.42f * std::fmax(x - 1.9f, 0.0f)) * step01(0.10f, 1.90f, u) - 0.9f * sqr(std::fmax(x - 2.55f, 0.0f)) + n;
	const float low = 1.10f * step01(10.6f, 9.4f, u) * step01(8.2f, 9.2f, u) * step01(2.0f, 2.8f, std::fabs(x));                      // 上半截朝前那一刀：两边的土先矮下去，好埋进坡里
	float h = mix(y - mix(0.05f, 0.30f, step01(0.15f, 0.75f, u)), left - low, step01(-1.10f, -1.34f, x)); h = mix(h, right - low, step01(1.10f, 1.34f, x));
	return h - 0.12f * step01(0.10f, -0.08f, u);
}
static void STONES(std::vector<block>& q) {                                        // 溜下来的碎块：墙脚、横石底下塞着的、滚到路边的
	auto put = [&](float x, float u, float over, v3 h, float yaw, float pitch, float roll, int seed, int broken, float tone) { q.push_back({V(x, line(u) + over, -u), h, yaw, pitch, roll, seed, 1.0f, broken, 0, tone, 0, 0, 0.020f, 0}); };
	put(-1.62f, 1.55f, 0.10f, V(0.36f, 0.20f, 0.30f), 0.42f, 0.10f, -0.34f, 3301, 3, 1.0f);
	put(1.62f, 1.40f, 0.06f, V(0.30f, 0.17f, 0.26f), -0.30f, 0.08f, -0.26f, 3302, 2, 0.95f);
	put(2.18f, 1.95f, 0.08f, V(0.26f, 0.20f, 0.30f), 0.20f, 0.05f, -0.20f, 3303, 2, 0.95f);
	put(-1.40f, 8.42f, 0.30f, V(0.30f, 0.17f, 0.34f), 0.30f, 0.16f, -0.46f, 3304, 3, 1.05f);
	put(1.46f, 9.10f, 0.62f, V(0.24f, 0.16f, 0.26f), -0.40f, 0.10f, -0.50f, 3305, 2, 0.95f);
	put(1.34f, 10.86f, 1.64f, V(0.26f, 0.18f, 0.30f), 0.35f, 0.05f, -0.40f, 3306, 2, 0.95f);                    // 塞在横石右头底下的
	put(-1.50f, 14.55f, 0.52f, V(0.30f, 0.19f, 0.26f), 0.50f, 0.12f, -0.42f, 3307, 3, 1.05f);
	put(1.42f, 14.70f, 0.50f, V(0.22f, 0.16f, 0.24f), -0.25f, 0.12f, -0.36f, 3308, 2, 0.95f);
	for (int i = 0; i < 34; i++) {
		const float r = 0.035f + 0.075f * std::pow(rnd1(i, 3142), 2.0f), u = 0.6f + 17.8f * rnd1(i, 3143), l = rnd1(i, 3144) < 0.55f ? -1.0f : 1.0f, x = l * (1.06f + 0.34f * rnd1(i, 3145));
		q.push_back({V(x, line(u) + 0.03f + r * 0.5f, -u), V(r * 1.4f, r * 0.8f, r), 6.28f * rnd1(i, 3146), 0.5f * rnd1(i, 3147) - 0.25f, 0.5f * rnd1(i, 3148) - 0.25f, 3320 + i, 1.0f, 1, 0, 0.95f, 0, 0, 0, 0});
	}
}
static float extra(v3 p, int* k) { *k = 4; return rock(p); }
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }

// ==== 细处和颜色 ====
static std::vector<block> make_stones() { std::vector<block> q; STONES(q); return q; }
static const std::vector<block> STONE_LIST = make_stones();
static const block* const BLOCK = STONE_LIST.data();
static const int NB = (int)STONE_LIST.size();
static const bool AWAKE = (lay(BLOCK, NB, BOX), true);
struct hit { float d; int kind, id; v3 e; float over; };
static hit nearest(v3 p) {
	int w; v3 e = p; hit h{0.30f, 2, -1, p, 9};
	const float b = blocks(BLOCK, p, &w, &e); h = {b, w >= 0 ? 3 : 2, w, w >= 0 ? e : p, 9};
	const float x = rock(p); if (x < h.d) h = {x, 4, -1, p, 9};
	const float g = land(p); if (g < h.d - 0.003f || h.kind == 2) h = {g, 2, -1, p, 9};
	return h;
}
static float base(v3 p) {
	float g = land(p);
	if (g < 0.10f && g > -0.12f) g += 0.018f * gn(p * 6.0f, 3151) + 0.008f * gn(p * 17.0f, 3152);
	return smin(smin(g, blocks(BLOCK, p, nullptr, nullptr), 0.020f), rock(p), 0.016f);
}
static inline float loose(v3 p) { const float u = -p.z; return step01(0.02f, 0.20f, std::fabs(u - USPLIT)) * step01(-0.02f, 0.20f, u); }
extern "C" void prepare() {
	if (form_only(base)) return;
	fill(G, BOX.lo, BOX.hi, CELL, [](v3 p) { return base(p); }, 2.6f);
	no_fins(G, 0.012f);
	auto trod = [](v3 p) { return bell(p.x, 0.70f) * step01(0.45f, 0.25f, p.y - line(-p.z)); };
	knock(G, 1100, 0.016f, 0.110f, 3161, [&](v3 p, v3 n) { return loose(p) * (n.y > -0.4f ? 1.0f : 0.3f) * mix(1.0f, 0.25f, trod(p)); });
	soften(G, 1, 0.40f, [](v3) { return 1.0f; });
	erode(G, 120000, 260, 0.00012f, 0.018f, 0.26f, 0.45f, 3162, [&](v3 p, v3 n) { return loose(p) * step01(-0.3f, 0.0f, n.y) * step01(0.97f, 0.80f, n.y) * mix(1.0f, 0.4f, trod(p)); });
	soften(G, 1, 0.35f, [](v3) { return 1.0f; });
	redistance(G, 4);
	knock(G, 900, 0.012f, 0.060f, 3163, [&](v3 p, v3) { return 0.7f * loose(p) * mix(1.0f, 0.4f, trod(p)); }, true);
	keep_big(G);
	redistance(G, 5);
}
static float body(v3 p) { return G.at(p); }
static inline float earth(v3 p) { return land(p); }
static inline float pebbles(v3) { return 9.0f; }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.x, 0.60f); }
static float FRESH(v3 p) { return 0.45f * SCAR.at(p); }
#define FOOT(p) ((p).y - LAND((p).x, -(p).z))
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#define ROCK_BED(p) bed_at(p)
#define ROCK_LIP(p) 9.0f
#define LAST_COAT(p, n, c) dim(p, n, c)
static void dim(v3 p, v3 n, Paint& c);
#include "stonework.hpp"
static float walk(v3 p) {
	if (AT.kind != 4 || std::fabs(p.x) > 1.45f) return -1.0f;
	float o = 9; const float h = hewn(p, nullptr, &o); if (h > 0.05f) return -1.0f;
	return o > -0.10f ? o * 0.35f : o;
}
static void dim(v3 p, v3 n, Paint& c) {
	const float sky = step01(0.45f, 0.78f, n.y), turned = 1.0f - sky, up = walk(p);
	if (AT.kind == 2) { c.alb = c.alb * 0.62f; c.rough = std::fmax(c.rough, 0.90f); c.damp *= 0.5f; LEANING = 0.42f * sky; return; }
	const float lit = step01(0.02f, 0.40f, 0.45f * n.x + 0.55f * n.y - 0.70f * n.z);                                   // 朝不朝着光
	const float dark = turned * (1.0f - 0.8f * lit);
	c.alb = c.alb * mix(1.0f, 0.42f, dark); c.rough = mix(c.rough, 0.87f, 0.65f * dark);
	if (up > -0.12f) {                                                                                                // 踏面：靠里压下去，前沿留亮
		const float u = -p.z, s = std::fmod(std::fmax(u - U0, 0.0f), RUN), lip = step01(0.22f, 0.06f, s);
		c.alb = c.alb * mix(1.0f, mix(0.58f, 1.0f, lip), sky); c.rough = mix(c.rough, mix(0.90f, 0.70f, lip), sky); c.damp *= mix(1.0f, mix(0.30f, 0.65f, lip), sky);
		LEANING = 0.32f * sky * (1.0f - lip);
	} else {                                                                                                          // 揭开的层面：一道一道水痕，别亮成一整片
		const float wash = step01(-0.10f, 0.40f, gn(V(dot(p, BED.Z) * 2.6f, 0.5f, dot(p, BED.X) * 0.45f), 3170) + 0.4f * gn(V(dot(p, BED.Z) * 8.0f, 0.5f, dot(p, BED.X) * 1.1f), 3171));
		c.alb = c.alb * mix(1.0f, mix(0.55f, 1.0f, wash), sky); LEANING = 0.10f * sky;
	}
	const float glare = step01(0.74f, 0.94f, dot(n, V(0.56f, 0.75f, 0.37f)));                                          // 层面往右下歪，正好把逆光照进镜头；湿着就晃成一整块白，比灯火还亮。这个方向的面糙一点、干一点
	c.alb = c.alb * mix(1.0f, 0.78f, glare); c.rough = mix(c.rough, std::fmax(c.rough, 0.86f), glare); c.damp *= mix(1.0f, 0.25f, glare);
}
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		const v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), std::fmin(line(-p.z) - 0.36f, LAND(p.x, -p.z) - 0.25f) - p.y);                      // 埋在底下的不要
	}
}
