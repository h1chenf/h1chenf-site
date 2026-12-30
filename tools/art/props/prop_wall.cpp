// 只在拍照时用的架子，不进资产库：一堵毛石头墙，平着一层一层垒的，右头塌下来一截，左头伸到画面外头去。给爬墙的藤（vine_wall）当底，朝镜头那面最鼓的地方正好在 z = 0。
#include "quick.hpp"
static const box BOX = {{-4.60f, -0.12f, -0.56f}, {3.30f, 4.10f, 0.42f}};
#include "grow.hpp"
static inline float rad(float deg) { return deg * 3.14159265f / 180.0f; }
struct block { float x, y, w, h, a, in, tx, ty, back; int seed; v3 nip[2]; };      // 正中、半宽半高、歪几度、往里缩多少、面往哪边仰、多厚；nip：磕掉的两个角（法线 x、y，离正中多远）
static std::vector<block> BK;
struct fallen { v3 at, half; float yaw, pitch, roll; int seed; };                    // 掉在墙脚的几块
static std::vector<fallen> FALL;
static float brow(float x) {      // 墙头塌成什么样：当中最高，右头一层一层退着往下掉
	static const float P[][2] = {{-4.60f, 2.72f}, {-3.40f, 2.86f}, {-2.70f, 3.52f}, {-1.40f, 3.74f}, {0.40f, 3.86f}, {1.36f, 3.80f}, {1.62f, 3.30f}, {1.84f, 2.38f}, {2.10f, 1.86f}, {2.32f, 1.02f}, {2.62f, 0.52f}, {2.92f, 0.20f}}; const int n = sizeof P / sizeof P[0];
	if (x < P[0][0] || x > P[n - 1][0]) return -1; for (int i = 0; i + 1 < n; i++) if (x <= P[i + 1][0]) return mix(P[i][1], P[i + 1][1], (x - P[i][0]) / (P[i + 1][0] - P[i][0])); return -1;
}
static int plant(int sd) {
	BK.clear(); FALL.clear(); dice d(sd + 70); float y = -0.14f; int row = 0;
	while (y < 4.0f) {
		const float H = row % 4 == 1 ? d(0.27f, 0.36f) : d(0.13f, 0.25f); float x = -4.9f + d(0.0f, 0.5f);
		while (x < 3.0f) {
			float W = std::max(H * d(1.2f, 3.4f), 0.24f); const bool two = H > 0.26f && d(0, 1) < 0.30f; const float cx = x + 0.5f * W;      // 高的那层里，有的地方拿两块薄的摞着
			for (int k = 0; k < (two ? 2 : 1); k++) {
				const float hh = two ? (k ? 0.44f : 0.56f) * H : H, cy = two ? (k ? y + 0.56f * H + 0.5f * hh : y + 0.5f * hh) : y + 0.5f * hh;
				if (cy + 0.30f * hh > std::min(brow(cx), std::min(brow(cx + 0.36f * W), brow(cx - 0.36f * W)))) continue;
				block b{cx + d(-0.02f, 0.02f), cy, 0.5f * W, 0.5f * hh, d(-2.2f, 2.2f), d(0.0f, 0.030f), d(-0.10f, 0.10f), d(-0.14f, 0.08f), d(0.40f, 0.50f), (int)BK.size() + 1, {}};
				for (int c = 0; c < 2; c++) { const float a = rad(90.0f * (int)d(0, 3.99f) + d(28, 62)); b.nip[c] = V(std::cos(a), std::sin(a), std::fabs(std::cos(a)) * b.w + std::fabs(std::sin(a)) * b.h - d(0.015f, 0.055f)); }
				BK.push_back(b);
			}
			x += W;
		}
		y += H; row++;
	}
	const float F[][7] = {{2.34f, 0.10f, 0.12f, 0.27f, 0.10f, 0.17f, 14}, {2.86f, 0.05f, -0.12f, 0.22f, 0.11f, 0.19f, -9}, {1.72f, 0.05f, 0.20f, 0.17f, 0.075f, 0.12f, -7}, {3.08f, 0.02f, 0.14f, 0.11f, 0.06f, 0.09f, 20}, {2.62f, 0.27f, -0.05f, 0.21f, 0.075f, 0.15f, 24}, {-0.70f, 0.02f, 0.20f, 0.13f, 0.055f, 0.10f, 5}};
	for (const auto& f : F) FALL.push_back({V(f[0], f[1], f[2]), V(f[3], f[4], f[5]), rad(d(-26, 26)), rad(d(-9, 9)), rad(f[6]), 900 + (int)FALL.size()});
	thread({{0.0f, 0.3f, -0.25f, 0.03f}, {0.1f, 0.5f, -0.25f, 0.03f}, {0.0f, 0.7f, -0.25f, 0.03f}}, 1, {0.01f});      // 藏在墙里的一根，配方里少不了一股
	return (int)T.size();
}
static const int PLANTED = plant(3);
#define EXTRA
#define MOSS(p, up) (0.6f * (up) + 0.5f * step01(0.7f, 0.0f, (p).y) - 1.45f)
#define MUD(p) (0.9f * step01(0.42f, 0.02f, (p).y))
#define STONE_SPECK 0.45f
#define STONE_WET 0.15f
#define STONE_TONE (0.33f * mix(1.0f, 0.40f, step01(0.20f, 0.70f, std::max(n.x, 0.8f * n.y))))      // 朝着逆光的断口压暗，不然塌的那条边一整道白
#include "deadwood.hpp"
const hide HIDE = {0.040f, 0.17f, 0.012f, 0.007f, 0.45f, 0.6f};
static float extra(v3 p, float d, spot* h, bool) {
	const float X = p.x + 0.012f * gn(p * V(5, 5, 2), 882), Y = p.y + 0.055f * gn(V(p.x * 0.55f, 3.0f, 0), 881) + 0.012f * gn(p * V(5, 5, 2), 884); float e = 0.30f;
	for (const block& b : BK) {
		float dx = X - b.x, dy = Y - b.y; if (std::fabs(dx) > b.w + 0.32f || std::fabs(dy) > b.h + 0.32f) continue;
		const float c = std::cos(rad(b.a)), s = std::sin(rad(b.a)), u = dx * c + dy * s, v = -dx * s + dy * c, k = b.seed * 1.3f, R = 0.030f;
		const float qx = std::fabs(u) - b.w + 0.006f + R, qy = std::fabs(v) - b.h + 0.006f + R; float q = std::sqrt(sqr(std::max(qx, 0.0f)) + sqr(std::max(qy, 0.0f))) + std::min(std::max(qx, qy), 0.0f) - R;
		for (const v3& n : b.nip) q = smax(q, u * n.x + v * n.y - n.z, 0.014f);
		q += 0.007f * gn(V(p.x * 9, p.y * 9, k), 888);
		const float face = p.z + b.in + 0.014f - b.tx * u * 0.5f - b.ty * v * 0.5f + 0.10f * sqr(u) - 0.016f * gn(V(p.x * 4.5f, p.y * 6.5f, k), 885) - 0.006f * gn(V(p.x * 15, p.y * 19, k), 886);
		q = smax(q, face, 0.026f); q = smax(q, -b.back - p.z + 0.03f * gn(V(p.x * 4, p.y * 4, k), 887), 0.03f); e = std::min(e, q * 0.85f);
	}
	for (const fallen& f : FALL) {
		if (len(p - f.at) > len(f.half) + 0.3f) continue; const v3 q = into(p - f.at, f.yaw, f.pitch, f.roll) + V(gn(p * 7.0f, f.seed), gn(p * 7.0f, f.seed + 1), gn(p * 7.0f, f.seed + 2)) * 0.010f; float g = brick(q, f.half, 0.028f);
		g = smax(g, dot(q, norm(V(0.7f, 0.6f, 0.5f))) - 0.80f * (0.7f * f.half.x + 0.6f * f.half.y + 0.5f * f.half.z) / 1.05f, 0.02f); e = std::min(e, (g + 0.006f * gn(p * 16.0f, f.seed + 3)) * 0.85f);
	}
	const float low = std::min(std::min(brow(p.x - 0.24f), brow(p.x + 0.24f)), std::min(brow(p.x - 0.12f), brow(p.x + 0.12f))) - 0.20f, core = smax(p.y - low, std::fabs(p.z + 0.215f + 0.012f * gn(p * V(4, 4, 1), 889)) - 0.165f, 0.03f) * 0.35f; e = std::min(e, core);      // 里头填的碎料，挡住从后头漏过来的光
	if (e < d) h->mat = 2;
	return std::min(d, e);
}
static float cover(v3, const spot&) { return -1.0f; }
static const bool HASHED = (SOIL = {{-3.2f, -0.12f, 1.6f, 0.34f, 0.06f}, {0.0f, -0.12f, 1.6f, 0.36f, 0.06f}, {2.4f, -0.12f, 1.0f, 0.42f, 0.08f}}, hash_all(BOX), true);
