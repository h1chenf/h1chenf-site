// 只在拍照时用的架子，不进资产库：一堵毛石头垒的墙，两头塌了，给爬墙的藤（vine_wall）当底。石头大小不一、不成层；朝镜头那面最鼓的地方正好在 z = 0。
#include "quick.hpp"
static const box BOX = {{-2.80f, -0.12f, -0.52f}, {2.85f, 4.05f, 0.10f}};
#include "grow.hpp"
struct block { float x, y, r, z, tx, ty; int seed; bool on; std::vector<v3> cut; };      // 正中（y 乘过 1.35）、多大、面往里缩多少、歪多少；cut：跟旁边几块的分界（法线 x、y，离正中多远）
static std::vector<block> BK;
static float brow(float x) {      // 墙头塌成什么样
	static const float P[][2] = {{-2.75f, 0.45f}, {-2.45f, 0.95f}, {-2.20f, 1.50f}, {-1.95f, 1.90f}, {-1.70f, 3.45f}, {-1.20f, 3.80f}, {-0.30f, 3.62f}, {0.60f, 3.92f}, {1.30f, 3.80f}, {1.72f, 3.98f}, {1.95f, 3.78f}, {2.05f, 2.70f}, {2.20f, 0.70f}};
	if (x < P[0][0] || x > P[12][0]) return -1; for (int i = 0; i < 12; i++) if (x <= P[i + 1][0]) return mix(P[i][1], P[i + 1][1], (x - P[i][0]) / (P[i + 1][0] - P[i][0])); return -1;
}
static int plant(int sd) {
	BK.clear(); dice d(sd + 70);
	for (int pass = 0; pass < 3; pass++) for (int i = 0; i < 5000; i++) {
		const float r = pass == 0 ? d(0.32f, 0.44f) : pass == 1 ? d(0.19f, 0.30f) : d(0.10f, 0.15f), x = d(-2.9f, 2.95f), y = d(-0.2f, 5.6f); if (pass == 0 && i > 60) break; bool ok = true;
		for (const block& b : BK) if (sqr(b.x - x) + sqr(b.y - y) < sqr(0.86f * (b.r + r))) { ok = false; break; }
		if (ok) BK.push_back({x, y, r, d(0.0f, 0.026f), d(-0.16f, 0.16f), d(-0.20f, 0.14f), (int)BK.size() + 1, false, {}});
	}
	for (block& b : BK) {
		b.on = b.y / 1.35f + 0.10f < brow(b.x);
		for (const block& c : BK) { const float ex = c.x - b.x, ey = c.y - b.y, L = std::sqrt(ex * ex + ey * ey); if (L > 1e-4f && L < 1.0f) b.cut.push_back({ex / L, ey / L, 0.5f * (L + (b.r * b.r - c.r * c.r) / L)}); }
	}
	thread({{0.0f, 0.3f, -0.25f, 0.03f}, {0.1f, 0.5f, -0.25f, 0.03f}, {0.0f, 0.7f, -0.25f, 0.03f}}, 1, {0.01f});      // 藏在墙里的一根，配方里少不了一股
	return (int)T.size();
}
static const int PLANTED = plant(2);
#define EXTRA
#define MOSS(p, up) (0.7f * (up) + 0.5f * step01(0.8f, 0.0f, (p).y) - 0.80f)
#include "deadwood.hpp"
const hide HIDE = {0.040f, 0.17f, 0.012f, 0.007f, 0.45f, 0.6f};
static float extra(v3 p, float d, spot* h, bool) {
	const float X = p.x + 0.020f * gn(p * V(3.1f, 3.1f, 1.0f), 881) + 0.008f * gn(p * V(9, 9, 3), 882), Y = 1.35f * (p.y + 0.020f * gn(p * V(3.1f, 3.1f, 1.0f), 883) + 0.008f * gn(p * V(9, 9, 3), 884)); float e = 0.30f;
	for (const block& b : BK) if (b.on) {
		const float dx = X - b.x, dy = Y - b.y; if (dx * dx + dy * dy > sqr(b.r * 1.6f + 0.35f)) continue;
		float q = -9; for (const v3& c : b.cut) q = smax(q, dx * c.x + dy * c.y - c.z + 0.007f, 0.022f);
		const float bulge = 0.05f * (dx * dx + dy * dy) / b.r, k = b.seed * 1.3f;
		q = smax(q, p.z + b.z + bulge + 0.012f - b.tx * dx * 0.5f - b.ty * dy * 0.5f - 0.014f * gn(V(p.x * 5.0f, p.y * 5.0f, k), 885) - 0.005f * gn(V(p.x * 17.0f, p.y * 17.0f, k), 886), 0.022f); q = smax(q, -0.46f - p.z + 0.02f * gn(V(p.x * 4.0f, p.y * 4.0f, k), 887), 0.03f);
		e = std::min(e, q * 0.80f);
	}
	const float core = smax(p.y - std::min(std::min(brow(p.x - 0.20f), brow(p.x + 0.20f)), std::min(brow(p.x - 0.10f), brow(p.x + 0.10f))) + 0.16f, std::fabs(p.z + 0.215f + 0.012f * gn(p * V(4, 4, 1), 889)) - 0.175f, 0.03f) * 0.35f; e = std::min(e, core);      // 里头填的碎料，挡住从后头漏过来的光
	if (e < d) h->mat = 2;
	return std::min(d, e);
}
static float cover(v3, const spot&) { return -1.0f; }
static const bool HASHED = (SOIL = {{-1.4f, -0.12f, 1.2f, 0.34f, 0.06f}, {1.2f, -0.12f, 1.3f, 0.34f, 0.07f}}, hash_all(BOX), true);
