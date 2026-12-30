#pragma once
// 出城门洞那座山（第一章底图 1 号，村里 x -56 到 -33）：一整座石灰岩的山头，当中一个大洞口，石墙和拱门在洞里头横着（那是白墙房子那条的）。切成两件：gate_a 左、gate_b 右，用同一个形状。
// 石层整个往右下斜二十二度。洞口是从这些石层里塌出来的：顶是一个层面，顺着石层往右下收，塌剩的一层断在半道上，成一级台阶；左边是一道立着的裂面。不是圆拱，也不许挂一排钟乳石。
// 坐标：底下的函数里 x 是村里的 x 加 43.5（一屏的正中是 0），y 从路面量，z 朝镜头。两件各自的原点：x = AT，路面，路中线。
// 写之前先定：AT、BOX、FLOOR_Y
#include "cliff.hpp"
#include "pile.hpp"
#include "scan.hpp"

static inline v3 W(v3 p) { return V(p.x + AT, p.y, p.z); }
static const float SD = 0.3746f, CD = 0.9272f;
static const v3 LAY = norm(V(SD, CD, 0.06f));
static inline float lvl(v3 w) { return SD * w.x + CD * w.y; }                              // 在石层里多高
static inline float along(v3 w) { return CD * w.x - SD * w.y; }                            // 顺着石层往右下多远
static float bed(v3 p) { const v3 w = W(p); return lvl(w) + 0.06f * w.z + 0.07f * gn(w * 0.5f, 71) + 0.015f * gn(w * 2.3f, 72); }

// 洞口一圈（关卡策划从白墙房子那条的黑影子里量的），右沿一条
static const float HOLE[][2] = {{-8.6f, -1.5f}, {2.6f, -1.5f}, {2.6f, 0.0f}, {2.5f, 1.4f}, {2.0f, 3.5f}, {1.0f, 5.3f}, {-0.8f, 6.7f}, {-3.1f, 7.8f}, {-5.4f, 8.2f}, {-7.3f, 7.5f}, {-8.4f, 5.7f}, {-8.9f, 3.0f}, {-8.6f, 0.0f}};
// 右沿比关卡策划给的线往里收了二十到七十厘米：断口、真崖的起伏、崩口还要往外长这么多，长完正好在线上
static const float EDGE_[][2] = {{9.45f, -1.0f}, {9.45f, 0.0f}, {8.95f, 1.0f}, {8.60f, 2.4f}, {8.92f, 4.4f}, {7.68f, 6.2f}, {7.95f, 8.4f}, {6.98f, 10.4f}, {7.10f, 13.5f}, {6.90f, 16.0f}};
static float edge_x(float y) { for (int i = 1; i < 10; i++) if (y < EDGE_[i][1]) return mix(EDGE_[i - 1][0], EDGE_[i][0], sat((y - EDGE_[i - 1][1]) / (EDGE_[i][1] - EDGE_[i - 1][1]))); return EDGE_[9][0]; }

// 一层一层：顶、底（lvl）、前脸比 z -1.5 探出来多少、洞口在这一层上往外退多少（正的是洞大一点）
struct sheet { float hi, lo, z, open; };
static const sheet C_[] = {                                  // 三米厚的大石层夹着几道薄的：宽的地方空着，密的地方才有线，不许一条一条匀着排
	{99.0f, 13.6f, 0.05f, 0.0f},
	{13.6f, 10.3f, 0.36f, 0.0f},
	{10.3f, 9.98f, -0.14f, 0.0f},
	{9.98f, 9.52f, 0.12f, 0.0f},
	{9.52f, 9.32f, -0.20f, 0.0f},
	{9.32f, 8.78f, 0.02f, 0.0f},
	{8.78f, 8.58f, -0.24f, 0.0f},
	{8.58f, 5.72f, 0.56f, -0.10f},                             // 洞口的门额：最厚、探得最出来，底就是洞顶
	{5.72f, 5.05f, 0.12f, 0.28f},                              // 塌剩的那一层：断在洞口右上角，成一级台阶
	{5.05f, 4.80f, -0.20f, 0.36f},
	{4.80f, 2.30f, 0.34f, -0.05f},
	{2.30f, 2.06f, -0.20f, 0.22f},
	{2.06f, 1.58f, 0.10f, 0.02f},
	{1.58f, 1.36f, -0.16f, 0.20f},
	{1.36f, -1.95f, 0.30f, -0.10f},
	{-1.95f, -2.25f, -0.16f, 0.18f},
	{-2.25f, -2.80f, 0.12f, 0.05f},
	{-2.80f, -3.05f, -0.12f, 0.20f},
	{-3.05f, -9.0f, 0.30f, -0.08f},
};
// 石墙是斜着的：前脸从 (-9.6, -2.4) 到 (3.7, -8.9)。墙后头隔一米多全是实的石头，洞是个死的，除了门别处看不见天
static inline float behind(v3 w) { return -0.439f * (w.x + 9.6f) - 0.898f * (w.z + 2.4f); }
// 洞：离洞壁多远，洞里是负的。洞口一圈照关卡策划的点；往里不是一圈一圈缩小（那样像隧道），是一层一层来的：
// 顶上塌剩的石层到一米半深就矮下来一级；左边一道立着的裂面，退一步；右边一块一块往里错着收，每层石头错在不一样深的地方。石墙后头全是实的
static inline float inward(v3 w, int seed) { const float s = lvl(w); return -1.55f - w.z + 1.7f * (notches(s + 40.0f, 1.75f, seed) - 0.5f) + 0.25f * gn(w * V(0.9f, 0.9f, 0.3f), seed + 1); }
// 洞口两边不是照着那圈点剪出来的弯线：石头一层一层断，每个断头都垂直着石层。所以先把高低归成一级一级的，再去问那圈点
static inline v3 blocky(v3 w) {
	const float t = along(w), s = lvl(w) + 0.55f * gn(V(t * 0.12f, w.z * 0.20f, 3.0f), 93) + 40.0f, h = 1.75f, k = s / h, i = std::floor(k), q = h * (i + 0.5f + step01(0.86f, 0.97f, k - i)) - 40.0f;
	return V(CD * t + SD * q, CD * q - SD * t, w.z);
}
static float hollow(v3 w, float open, int id) {
	const float s = lvl(w), t = along(w), jag = 0.34f * (notches(s + 40.0f, 1.45f, 300 + id) - 0.5f) + 0.12f * (notches(s + 40.0f, 0.41f, 310 + id) - 0.5f) + 0.10f * (notches(w.z + 40.0f + 0.3f * s, 0.85f, 320 + id) - 0.5f), q = inward(w, 91);
	const float right = 0.50f * step01(1.15f, 1.25f, q) + 0.85f * step01(4.6f, 4.75f, q), left = 0.40f * step01(0.75f, 0.85f, q);
	const v3 b = w + (blocky(w) - w) * mix(0.45f, 0.80f, step01(-7.0f, -2.5f, w.x));       // 左边那面几乎是立着的，全照层理断会断成一排锯齿，像一张侧脸
	 const float ring = poly_d(b.x + mix(-left, right, step01(-7.0f, -2.5f, w.x)), std::fmax(b.y, std::fmin(w.y, 0.6f)), HOLE, 13) - open + jag;
	const float deep = -1.5f - w.z - 1.1f * (notches(t + 40.0f, 2.3f, 350) - 0.3f), roof = s - mix(9.0f, 5.05f, step01(0.55f, 0.62f, deep)) - 0.10f * (notches(t + 40.0f + 0.4f * w.z, 1.1f, 360) - 0.5f);
	return smax(smax(ring * 0.8f, roof, 0.03f), behind(w) - 2.9f - 0.7f * (notches(t + 40.0f, 1.9f, 340) - 0.5f), 0.05f);
}
// 掉下去的块：从门额、右边的石层上崩走的，让长长的斜线断开（lvl、along、z、三个半长、歪多少）
struct chip_ { float s, t, z, hs, ht, hz, lean; };
static const chip_ GONE[] = { {8.62f, 1.8f, -0.85f, 0.46f, 1.6f, 0.45f, -0.2f}, {10.2f, -5.4f, -0.95f, 0.50f, 1.5f, 0.45f, 0.4f}, {4.75f, 5.4f, -1.0f, 0.42f, 1.3f, 0.45f, 0.3f}, {2.0f, 8.4f, -1.1f, 0.42f, 0.9f, 0.5f, -0.4f},
	{1.30f, -11.6f, -0.95f, 0.55f, 1.1f, 0.5f, 0.3f}, {13.5f, -2.4f, -0.9f, 0.7f, 1.8f, 0.5f, -0.3f}, {-2.2f, -13.0f, -1.0f, 0.5f, 0.9f, 0.5f, 0.2f} };
static float missing(v3 w) {
	const float s = lvl(w), t = along(w); float d = 9;
	for (const chip_& c : GONE) d = std::fmin(d, std::fmax(std::fmax(std::fabs(s - c.s) - c.hs, std::fabs(t - c.t + c.lean * (s - c.s)) - c.ht), std::fabs(w.z - c.z) - c.hz));
	return d;
}
static float strata(v3 w) {
	const float s = lvl(w), t = along(w); float d = 9;
	for (const sheet& c : C_) {
		const float up = s - c.hi, low = c.lo - s; if (std::fmax(up, low) > std::fmin(d, 0.9f) + 0.1f) continue;
		const int id = (int)(c.hi * 10); const bool soft = c.hi - c.lo < 0.5f;
		const float jog = (soft ? 0.12f : 0.34f) * (notches(t + 0.3f * w.z + 60.0f, soft ? 1.7f : 4.3f, 900 + id) - 0.45f);
		const float front = w.z + 1.5f - c.z - jog - 0.035f * std::fmax(w.y, 0.0f);                                     // 往上微微前倾：压在人头上
		const float right = w.x - edge_x(w.y) + 0.42f * (notches(s + 30.0f, 0.86f, 500) - 0.5f) + 0.25f * (notches(w.z + 40.0f, 1.3f, 520 + id) - 0.5f) + (soft ? 0.22f : 0.0f);
		d = std::fmin(d, smax(smax(up, low, 0.03f), smax(smax(front, right, 0.03f), -hollow(w, c.open, id), 0.03f), 0.03f));
	}
	return carve(d, missing(w), 0.03f);
}
static float form(v3 w) { return strata(w); }
static float torn(v3 w) {                                    // 哪儿碎：洞口一圈、崩掉的地方；大面整着
	const float g = std::fmin(std::fabs(missing(w)) + 0.10f, std::fabs(hollow(w, 0, 0)) + 0.05f);
	return sat(step01(0.80f, 0.10f, g) + 0.35f * step01(0.24f, 0.44f, gn(w * V(0.4f, 0.6f, 0.4f), 95)));
}
