// 让土埋了半截的墙：挡土的矮墙，后头本来是一片高地。雨下久了，高地上的土从右头漫过墙头滑下来，摊成一面朝右的缓坡，把那半截墙吞了，只剩几块石头露着头；
// 左边的墙还挡着，可是肚子已经鼓出来，顶上缺了一口，掉了几块在墙脚。滑坡的土一层推着一层，留下几道坎，脚下是一道圆鼓鼓的边，卷着它带下来的石头。
// 光从右后上方来，正好扫着这面坡。矮、长、安静，拿来垫高低差、接别的墙。上头是平的，能长草。
#include "core.hpp"
static const box BOX = {{-2.26f, -0.14f, -1.22f}, {2.26f, 1.52f, 1.62f}};
#ifndef CELL
#define CELL 0.0062f
#endif
#include "erode.hpp"
#include "rubble.hpp"

static float bulge(float x, float y) { return 0.20f * std::exp(-sqr((x + 0.62f) / 0.60f) - sqr((y - 0.55f) / 0.42f)) + 0.045f * std::sin(x * 1.7f + 0.4f); }      // 肚子鼓出来多少
static float topline(float x) { return 1.12f + 0.06f * gn(V(x * 1.9f, 0.3f, 0.2f), 11) - 0.95f * std::fmax(-1.74f - x, 0.0f) - 0.42f * step01(0.25f, 1.20f, x); }
static float lean(float y) { return -0.10f * y; }                                                      // 挡土墙本来就往后仰一点
// 滑下来的土：从右头的墙上漫过来，朝右前方摊开。返回这儿的土面有多高（出了边就很快掉下去）
static float tongue(float x, float z) {
	const float wx = x + 0.10f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 21), wz = z + 0.10f * gn(V(x * 1.4f, 7.5f, z * 1.4f), 22), ex = wx - 0.30f, ez = wz + 0.55f;
	const float s = 0.86f * ex + 0.51f * ez, t = -0.51f * ex + 0.86f * ez, m = sat(s / 1.86f);           // s 顺着滑的方向，t 横着
	float h = mix(1.17f, 0.17f, 1.0f - std::pow(1.0f - m, 1.55f));                                        // 上头陡，越往下越平，脚下还有一拃厚
	h += 0.030f * std::sin(17.0f * (s - 0.20f * t * t) + 1.5f * gn(V(x * 1.7f, 0.5f, z * 1.7f), 23)) * step01(0.15f, 0.5f, s) * step01(1.95f, 1.6f, s);      // 一层推着一层的坎，当中往前弓
	h -= 0.045f * step01(0.10f, 0.0f, std::fabs(t - 0.22f - 0.10f * std::sin(3.0f * s))) * step01(0.3f, 0.7f, s);      // 水冲的一道浅沟
	const float side = std::fmax(t - 0.58f - 0.14f * s, 0.0f), toe = std::fmax(s - 1.86f, 0.0f);
	return h - 1.0f * side - 1.9f * side * side - 9.0f * toe * toe - 0.8f * toe;
}
static void lay() {
	auto keep = [](float x, float y, float h) { return y + 0.28f * h < topline(x) && x > -2.10f && x < 1.50f; };
	auto front = [](float x, float y) { return 0.22f + lean(y) + bulge(x, y); };
	std::vector<cellstone> F = dry(-2.12f, 1.6f, 0.0f, 1.18f, keep, front, 1.0f, 0.205f, 8803);
	pins(F, keep, front, 1.0f, 0.12f, 880);
	// 顶上一溜大块压着，当中缺一口
	float x = -1.96f;
	for (int i = 0; i < 12 && x < 0.62f; i++) {
		const float w = 0.19f + 0.15f * rnd1(i, 8821), t = 0.065f + 0.040f * rnd1(i, 8822), c = x + w;
		if (std::fabs(c + 0.62f) > 0.30f) freed(flag(V(c, topline(c) + 0.10f, 0.03f + 0.8f * bulge(c, 0.9f)), w, 0.25f + 0.07f * rnd1(i, 8823), t, 8830 + i, 16.0f * (rnd1(i, 8824) - 0.5f), 7.0f * rnd1(i, 8825), 5.0f * (rnd1(i, 8826) - 0.5f))).kick = V(0, 0, 0.10f * rnd1(i, 8827));
		x += 2 * w + 0.03f;
	}
	// 鼓肚子上头缺的那一口：推下来的
	for (ash& s : STONES) if (s.kind == 3 && !s.loose && s.at.y > 0.62f && std::fabs(s.at.x + 0.60f) < 0.42f - 0.55f * (topline(s.at.x) - s.at.y)) { freed(s); s.kick = V(0.25f * (rnd1(s.seed, 51) - 0.6f), 0, 0.9f + 0.5f * rnd1(s.seed, 52)); }
	auto drop = [](int n, float x0, float x1, float z0, float z1, float big, int seed) { for (int i = 0; i < n; i++) { const float r = big * (0.42f + 0.75f * sqr(rnd1(i, seed))); falling(V(mix(x0, x1, rnd1(i, seed + 1)), 0.45f + 0.09f * i, mix(z0, z1, rnd1(i, seed + 2))), V(r * (1.2f + 0.45f * rnd1(i, seed + 3)), r * (0.58f + 0.25f * rnd1(i, seed + 4)), r), seed + 10 + i, 360.0f * rnd1(i, seed + 5), 50.0f * (rnd1(i, seed + 6) - 0.5f), 0); } };
	drop(8, -1.35f, -0.05f, 0.62f, 0.98f, 0.150f, 8850);
	// 土坡上露着头的、脚下卷着的
	for (int i = 0; i < 26; i++) {
		const bool toe = i > 13;
		const float s = toe ? 1.72f + 0.22f * rnd1(i, 8871) : 0.25f + 1.35f * rnd1(i, 8871), t = -0.75f + 1.60f * rnd1(i, 8872), X = 0.30f + 0.86f * s - 0.51f * t, Z = -0.55f + 0.51f * s + 0.86f * t, r = (toe ? 0.055f : 0.070f) + 0.085f * sqr(rnd1(i, 8874));
		if (Z < -0.95f || X > 2.05f) continue;
		lump(V(X, std::fmax(tongue(X, Z), -0.02f) + (toe ? 0.35f : 0.12f) * r, Z), V(r * 1.40f, r * 0.80f, r), 8880 + i, 360.0f * rnd1(i, 8875), 40.0f * (rnd1(i, 8876) - 0.5f), -28.0f + 40.0f * (rnd1(i, 8877) - 0.5f)).mud = 0;
	}
	// 坡当中架着的一块大石板，是墙顶上带下来的，正好迎着光
	flag(V(1.02f, tongue(1.02f, 0.12f) + 0.045f, 0.12f), 0.34f, 0.25f, 0.095f, 8911, 24.0f, 3.0f, -24.0f).mud = 0;
	guard(V(-2.06f, -0.2f, -1.2f), V(0.7f, 0.96f, -0.10f)); guard(V(0.45f, -0.2f, -0.6f), V(1.0f, 0.62f, 0.40f));
#ifndef UNSETTLED
	#include "settled/ruin_slip.inc"
#endif
}
static float soil(v3 p) {
	static const float M[][5] = {{1.70f, 0.60f, 0.70f, 0.70f, 0.060f}, {-0.60f, 0.45f, 0.95f, 0.52f, 0.070f}, {-1.60f, 0.25f, 0.60f, 0.46f, 0.055f}};
	const float w = 0.030f * gn(p * 3.7f, 66) + 0.012f * gn(p * 11.0f, 67) + 0.055f * gn(V(p.x, 0, p.z) * 1.6f, 68);
	float d = mound(p, M);
	// 墙后头的高地：到墙背为止；左头缓缓落下去
	const float bank = std::fmin(topline(p.x) - 0.13f + 0.13f * step01(-0.2f, -1.0f, p.z), 1.04f) - 0.55f * std::fmax(-1.80f - p.x, 0.0f) - 3.0f * std::fmax(p.x - 0.75f, 0.0f);
	d = smin(d, smax((p.y - bank + w) * 0.80f, (p.z - (-0.02f + lean(p.y) + 0.6f * bulge(p.x, p.y)) + 0.5f * w) * 0.9f, 0.05f), 0.05f);
	d = smin(d, (p.y - tongue(p.x, p.z) + 0.6f * w) * 0.55f, 0.06f);
	return std::fmax(d, -p.z - 1.17f);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static const crack CRACK[] = {{norm(V(0.80f, 0.58f, 0.10f)), 0.62f, 0.040f, 0.9f, 241}};
static const seam SEAM[] = {{0.05f, 0.014f, 0.015f, 271}, {0.55f, 0.011f, 0.012f, 277}};
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
#include "masonry_skin.hpp"
