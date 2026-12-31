// 路前头的地，第二十八件：最安静的一块。踩得实实的草地，平平地往外摊开，草短短的；当中一道旧车辙早就长平了，只在雨天才看得出来，断断续续汪着几条长水。
// 谁做的：没人动过。怎么坏的：没坏，就是老了。前后都是有东西的地方，中间要有这么一块歇眼睛。
// 影子：一片黑，几条又细又长的亮，断断续续连成一线，从右后头斜到左前头。
#include "core.hpp"
#include "block.hpp"
static const int VAR = 131;
#define VERGE_TOP -0.30f
#define NO_EXTRA
#include "verge.hpp"
#include "verge_bits.hpp"
static const trail R = {{6.90f, 0, 2.05f}, {5.70f, 0, 2.95f}, {4.35f, 0, 3.75f}, {3.25f, 0, 4.90f}, {2.35f, 0, 6.45f}, {1.30f, 0, 7.80f}, {0.90f, 0, 9.40f}};
struct trace { float t, s, w; };
static trace at_seam(float x, float z) {
	float s; const float a = R.at(x, z, &s) + 0.10f * gn(V(x * 0.9f, 0.5f, z * 0.9f), 13601) + 0.03f * gn(V(x * 3.6f, 0.5f, z * 3.6f), 13602), n = gn(V(s * 0.62f, 0.5f, 0.5f), 13603) + 0.4f * gn(V(s * 1.7f, 0.5f, 0.5f), 13604);
	const float w = 0.13f + 0.30f * step01(-0.10f, 0.42f, n); return {std::fabs(a) / w, s, step01(-0.22f, 0.02f, n)};          // w：这一截存不存得住水
}
static float LAND(float x, float z, float y) {
	const float far = step01(1.35f, 2.4f, z); const trace q = at_seam(x, z);
	y += far * (0.034f * gn(V(x * 0.42f, 0.5f, z * 0.34f), 13605) + 0.014f * gn(V(x * 1.3f, 0.5f, z * 1.0f), 13606)) * step01(0.6f, 2.6f, q.t) + far * 0.052f * tuft(x, z, 13610) * step01(1.1f, 2.0f, q.t);
	y = mix(y, std::fmin(y, lie(z) - 0.030f - 0.034f * q.w + 0.007f * gn(V(x * 5.0f, 0.5f, z * 5.0f), 13607)), far * step01(1.45f, 0.70f, q.t));
	y += far * (0.075f * mound(x, z, 6.20f, 7.40f, 1.30f, 1.5f, 13620) + 0.055f * mound(x, z, 1.60f, 3.10f, 1.1f, 0.8f, 13621));
	return y;
}
static float WATER(float x, float z) { const trace q = at_seam(x, z); return q.t < 1.4f && z > 1.8f ? lie(z) - 0.042f : -9.0f; }
static const float STONE_LIT = 0.66f;
static float BRIGHT(float x, float z) { const trace q = at_seam(x, z); return step01(1.5f, 1.0f, q.t) * step01(1.6f, 2.4f, z) * mix(0.35f, 1.0f, q.w); }
static float SPARED(float x, float z) { const trace q = at_seam(x, z); return mix(0.5f, 0.15f, tuft(x, z, 13610)) * step01(1.2f, 2.4f, q.t); }
static mixes TILT(float x, float z) {
	const trace q = at_seam(x, z); const float in = step01(1.5f, 1.0f, q.t); mixes m{0.0f, 0.0f, 0.0f};
	m.sod = 0.38f * (1.0f - in) - 0.9f * in - 0.25f * step01(2.0f, 1.5f, z); m.grit = 0.10f * in - 0.18f; m.litter = 0.16f * in - 0.04f; m.bar = 0.4f * in;
	return m;
}
static void STONES(std::vector<block>& q) {
	drop_stone(q, 5.05f, 4.05f, V(0.230f, 0.080f, 0.150f), 0.50f, 0.06f, 0.05f, 13630, 0.44f, 0.80f, 0.8f, 2, 0.014f); drop_stone(q, 4.72f, 4.22f, V(0.095f, 0.050f, 0.075f), 1.40f, 0.05f, 0.09f, 13631, 0.40f, 0.76f, 0.9f, 2, 0.012f);
	drop_stone(q, 2.05f, 7.95f, V(0.170f, 0.065f, 0.120f), 0.20f, 0.05f, -0.06f, 13632, 0.42f, 0.74f, 0.8f, 3, 0.014f);
	scatter(q, 16, 13640, [](float x, float z) { return at_seam(x, z).t < 1.4f ? 0.0f : 0.8f; });
}
#include "verge_skin.hpp"
