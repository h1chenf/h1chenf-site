// 洞顶一块·钟乳石沿着一道斜缝长：水只从那道缝里渗，所以石头也只沿着它长。一根特别长的，两根中的，断了两根，剩下一堆细的，疏密不匀。
// 石头不是蜡：身上是往里凹的竖沟，沟和沟之间是利脊；一节一节，节口往外翻一道棱；头是尖的；断口平，看得见一圈一圈的纹。
// 四米宽，原点在最长那根的尖底下，洞顶的底面大约在 1.70。两头往上折。
#include "core.hpp"
static const box BOX = {{-2.24f, -0.06f, -1.00f}, {2.24f, 2.62f, 1.02f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_drip.hpp"
#include "cave_scan.hpp"

static float bed(v3 p) { return p.y + 0.09f * p.x + 0.05f * gn(p * 0.6f, 71) + 0.015f * gn(p * 2.1f, 72); }
static const float ROOF = 1.72f;
// 那道缝：从左后头斜到右前头
static inline float seam_z(float x) { return -0.02f + 0.20f * x + 0.10f * gn(V(x * 0.9f, 0.3f, 0.7f), 21) + 0.03f * gn(V(x * 3.0f, 0.3f, 0.7f), 22); }

static inline drip hang(float x, float off, float len, float r, float bx, float bz, int flutes, float cut, int seed) { return {V(x, ROOF + 0.07f, seam_z(x) + off), len, r, bx, bz, flutes, cut, seed}; }
static const drip D[] = {
	hang(-1.66f,  0.02f, 0.34f, 0.046f,  0.02f, 0.00f, 5, 0.0f,  1),
	hang(-1.38f, -0.02f, 0.74f, 0.125f, -0.03f, 0.01f, 7, 0.42f, 2),      // 断了的
	hang(-1.21f,  0.06f, 0.17f, 0.034f,  0.01f, 0.00f, 5, 0.0f,  3),
	hang(-0.97f, -0.04f, 0.50f, 0.056f,  0.03f, 0.00f, 6, 0.0f,  4),
	hang(-0.86f,  0.05f, 0.21f, 0.036f,  0.00f, 0.00f, 5, 0.0f,  5),
	hang(-0.10f,  0.00f, 1.79f, 0.190f,  0.10f, 0.04f, 9, 0.0f,  6),      // 最长的一根
	hang(-0.36f,  0.04f, 0.74f, 0.085f,  0.07f, 0.01f, 6, 0.0f, 16),      // 并在它左边长的，尖往它那边靠
	hang( 0.21f,  0.06f, 1.02f, 0.092f,  0.03f, 0.02f, 7, 0.0f,  7),      // 右边一根中的
	hang( 0.40f, -0.05f, 0.28f, 0.042f,  0.01f, 0.00f, 5, 0.0f,  8),
	hang( 0.52f,  0.03f, 0.13f, 0.032f,  0.00f, 0.00f, 5, 0.0f,  9),
	hang( 0.80f, -0.02f, 0.24f, 0.042f,  0.02f, 0.00f, 6, 0.0f, 10),
	hang( 1.24f,  0.00f, 0.95f, 0.150f,  0.05f, 0.00f, 8, 0.25f, 12),     // 断得只剩个根
	hang( 1.44f,  0.04f, 0.15f, 0.034f,  0.00f, 0.00f, 5, 0.0f, 11),
	hang( 1.58f,  0.03f, 0.54f, 0.062f, -0.02f, 0.00f, 6, 0.0f, 13),
	hang( 1.70f, -0.03f, 0.19f, 0.034f,  0.00f, 0.00f, 5, 0.0f, 14),
	hang( 1.82f,  0.02f, 0.10f, 0.032f,  0.01f, 0.00f, 5, 0.0f, 15),
};
// 细细的一丛管子：刚开始长的都是这样，挤在几处，长短不齐
static inline float straws(v3 p) {
	float d = 9.0f;
	if (p.y > ROOF + 0.12f || p.y < ROOF - 0.42f) return d;
	const float w = 0.052f; const int c = (int)std::floor(p.x / w);
	for (int i = c - 1; i <= c + 1; i++) {
		const float x = (i + 0.2f + 0.6f * rnd1(i, 301)) * w, many = step01(-0.05f, 0.30f, gn(V(x * 1.9f, 0.4f, 0.7f), 302));
		if (rnd1(i, 303) > 0.75f * many || std::fabs(x) > 1.95f) continue;
		const float z = seam_z(x) + 0.075f * (rnd1(i, 304) - 0.5f) * 2.0f, L = 0.04f + 0.27f * sqr(rnd1(i, 305)) * many, q = (ROOF + 0.02f - p.y) / L, dx = p.x - x - 0.006f * gn(V(p.y * 9.0f, i * 1.3f, 0.2f), 306), dz = p.z - z;
		d = std::fmin(d, std::fmax(std::sqrt(dx * dx + dz * dz) - (0.0140f - 0.0045f * sat(q)) - 0.02f * sqr(sat(1.0f - q * L / 0.03f)), (q - 1.0f) * L * 0.9f));
	}
	return d;
}
static float stems(v3 p, on_drip* at = nullptr) {
	float d = 9.0f;
	if (p.y > ROOF + 0.30f) return d;
	d = straws(p);
	for (const drip& k : D) {
		if (std::fabs(p.x - k.at.x - 0.5f * k.bx) > 3.0f * k.r + 0.16f) continue;
		on_drip o{0, 0, 9, 1, 0, 0}; float e = drip_d(p, k, &o);
		if (at && e < d && o.i) *at = o;
		d = at ? std::fmin(d, e) : smin(d, e, 0.012f);
	}
	return d;
}
static const layer LAY[] = {{2.02f, false}, {2.12f, true}, {2.33f, false}, {40.0f, false}};
static float roof(v3 p) {
	v3 w = p + V(gn(p * 1.2f, 1), 0.4f * gn(p * 1.2f + V(31, 0, 0), 2), gn(p * 1.2f + V(0, 47, 0), 3)) * 0.06f;
	float b = bed(w);
	// 底面：一片一片掉下来过，几块平的，高低错开；缝那儿往下鼓出一道石脊
	shard s = shards(w.x, w.z, -2.6f, -1.4f, 2.6f, 1.4f, 7, 61, 0.25f, 0.1f, [](float, float, float a, float c) { return step01(0.8f, 0.35f, std::fmin(a, c)); });
	float under = ROOF + 0.05f + shard_out(s, w.x, w.z, 0.20f, 0.30f, -0.12f, -0.03f) - 0.10f * sqr(w.x * 0.5f);
	float sz = seam_z(w.x), keel = std::fabs(w.z - sz);
	under -= (0.060f + 0.05f * gn(V(w.x * 1.7f, 0.2f, 0.2f), 41)) * sat(1.0f - keel / 0.10f) + 0.02f * sat(1.0f - keel / 0.30f);
	under += 0.05f * bell(keel, 0.010f) * step01(-0.1f, 0.3f, gn(V(w.x * 2.2f, 3.2f, 0.2f), 42));
	under += 0.75f * sqr(step01(1.70f, 2.16f, std::fabs(p.x) + 0.08f * gn(V(p.x, p.z * 1.4f, 0.4f), 43)));
	float d = (under - w.y) * 0.85f;
	// 前头的断面：几层厚石头，一层比一层伸得短，每层自己断几截；中间夹一条薄的，掏进去
	static const float OUT[4] = {0.74f, 0.40f, 0.62f, 0.46f}, WIDE[4] = {0.92f, 0.33f, 0.66f, 0.8f};
	d = std::fmax(d, pile(b, LAY, [&](int i) {
		float q = w.x / WIDE[i] + 3.7f * i + 0.10f * gn(V(w.x * 2.0f, b * 3.0f, 0.3f), 46);
		auto edge = [&](int k) { return k + 0.70f * (rnd1(k, 80 + i) - 0.5f) + 0.9f * (b - 2.0f) * (rnd1(k, 90 + i) - 0.5f); };
		int k = (int)std::floor(q); if (q < edge(k)) k--; else if (q >= edge(k + 1)) k++;
		float e0 = q - edge(k), e1 = edge(k + 1) - q, mid = (e0 - e1) * 0.5f * WIDE[i];
		float front = OUT[i] + 0.09f * gn(V(w.x * 0.8f, i * 3.0f, 0.4f), 44) + 0.24f * (rnd1(k, 100 + i) - 0.55f) + 0.34f * (rnd1(k, 110 + i) - 0.5f) * mid - 0.05f * bell(std::fmin(e0, e1) * WIDE[i], 0.020f);
		return (w.z - front - 0.022f * facets(w * V(1, 1.4f, 0.5f), 0.24f, 47)) * 0.9f;
	}));
	d = smax(d, -0.86f - p.z, 0.03f);
	d = smax(d, p.y - 2.44f - 0.06f * facets(p * V(1, 0.3f, 1), 0.5f, 74), 0.02f);
	d = std::fmax(d, std::fabs(p.x) - 2.15f);
	return d + 0.010f * facets(p, 0.20f, 73);
}
static float shape(v3 p) { return smin(roof(p), stems(p), 0.022f); }
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.70f, 0.70f, 4.0f, 2.1f, 6.3f, 1.0f, 0.5f); return c; }          // 跟洞壁、洞口同一张，取另一处
static const coat& FINE() { static const coat c("rock_2", 0.20f, 0.85f, 0.0f, 0.4f, 0.2f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return p.y > ROOF + 0.35f ? 1.0f : mix(0.22f, 1.0f, step01(0.015f, 0.06f, stems(p))); }                 // 钟乳石身上只贴一点岩石的纹
extern "C" void prepare() {
	const float c = QUICK ? 0.012f : 0.008f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.4f);
	redistance(G, 4);
	if (!DRY) {
		auto rock = [](v3 p) { return step01(0.02f, 0.05f, stems(p)); };
		knock(G, QUICK ? 160 : 260, 0.022f, 0.09f, 5, [&](v3 p, v3 n) { return rock(p); });
		knock(G, QUICK ? 160 : 300, 0.012f, 0.05f, 7, [&](v3 p, v3 n) { return 0.5f * rock(p); }, true);
	}
	field big = G;
	const float f = QUICK ? 0.010f : 0.0055f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const float FLOOD = 1.12f;                                                 // 地底涨过一回水，淹到这儿：底下半截发暗
static float stemmed(v3 p) { float d = stems(p); return step01(0.030f, 0.008f, d) * step01(ROOF + 0.10f, ROOF - 0.06f, p.y); }      // 是不是钟乳石（不是洞顶的岩石）
static float fresh(v3 p) { return 0.0f; }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 0.70f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{2.22f, 0.018f, 0.018f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.75f * stemmed(p) + 0.7f * bell(p.z - seam_z(p.x), 0.22f) * step01(ROOF + 0.35f, ROOF, p.y) + 0.35f * gn(p * V(4.0f, 1.0f, 4.0f), 222)); }
static float polish(v3 p) { return 0.55f * stemmed(p); }
static float flood(v3 p) { return step01(FLOOD + 0.012f, FLOOD - 0.004f, p.y + 0.012f * gn(V(p.x * 3.0f, 0.2f, p.z * 3.0f), 93)); }
static float gloom(v3 p) { return 0.0f; }
#define FLOOD_Y FLOOD
static const float FILM = 1.0f;
static const float PITS = 0.2f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#define OWN_COAT
#include "cave_rock.hpp"
// 石头的皮之外，钟乳石自己的：身上一圈圈细细的水纹，断口上的年轮
static float skin(v3 p) {
	float d = rock_face(p);
	if (d > 0.03f || d < -0.03f || p.y > ROOF + 0.05f) return d;
	on_drip a{0, 0, 9, 1, 0, 0};
	if (stems(p, &a) > 0.02f || !a.i) return d;
	float hole; float ring = drip_rings(a, &hole);
	return d + a.face * (0.0007f * ring + 0.006f * hole) - (1.0f - a.face) * 0.0009f * gn(V(a.ang * 2.0f, p.y * 95.0f, a.i * 3.1f), 751);
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	if (p.y > ROOF + 0.05f) return c;
	on_drip a{0, 0, 9, 1, 0, 0};
	if (stems(p, &a) > 0.02f || !a.i) return c;
	// 一绺一绺竖着的深浅：水从哪儿淌，哪儿就干净发白，两边沾着泥
	float wash = gn(V(std::cos(a.ang) * 2.2f + a.i, p.y * 0.8f, std::sin(a.ang) * 2.2f), 753) + 0.5f * gn(V(std::cos(a.ang) * 6.0f + a.i, p.y * 1.6f, std::sin(a.ang) * 6.0f), 754);
	c.alb = c.alb * (1.0f + 0.45f * wash) * mix(0.72f, 1.10f, step01(0.0f, 0.6f, a.t));
	if (a.face < 0.05f) return c;
	float hole; float ring = drip_rings(a, &hole);
	c.alb = mix(c.alb, V(0.46f, 0.44f, 0.40f) * (1.0f + 0.42f * ring) * (1.0f - 0.85f * hole), 0.9f * a.face);
	c.rough = mix(c.rough, 0.80f, a.face); c.damp *= 1.0f - 0.6f * a.face;
	return c;
}
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
