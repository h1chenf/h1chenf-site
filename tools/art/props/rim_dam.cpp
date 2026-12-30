// 边石坝：水漫过沿儿流了几百年，流过的地方一层层结出薄石埂，弯弯扭扭，一级兜着一级的水。最高那道塌了个口，看得见埂子里一层层的断面，水从那儿漏下去。
// 四米宽。人踩的面是 y = 0（埂子最多高出两指），前头一级级降到 -0.60，跟路桥那条串的水岸对得上。
#include "core.hpp"
static const box BOX = {{-2.24f, -1.00f, -1.30f}, {2.24f, 0.20f, 1.72f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_scan.hpp"

static float bed(v3 p) { return p.y + 0.04f * gn(p * 0.8f, 71); }
// 每一道埂子在平面上走的线：一个弯接一个弯，弯往外鼓，弯和弯接上的地方是个往里的尖。at = 那些尖在哪儿（x）、往里收到哪儿（z），两头在 x = ±2 上收成一样的尖，
// 几块并排放的时候接头就藏在尖里
struct cusp { float x, z; };
struct rim { const cusp* at; int n; float bow, top, drop; int seed; };                // 弯多鼓（按弯的宽算）、沿儿多高、前头落下去多少
static const cusp A0[] = {{-2.0f, 0.20f}, {-0.86f, 0.14f}, {0.02f, 0.30f}, {2.0f, 0.20f}};
static const cusp A1[] = {{-2.0f, 0.66f}, {-1.36f, 0.62f}, {-0.86f, 0.78f}, {0.24f, 0.66f}, {0.98f, 0.80f}, {1.42f, 0.74f}, {2.0f, 0.66f}};
static const cusp A2[] = {{-2.0f, 1.14f}, {-1.52f, 1.10f}, {-1.02f, 1.22f}, {-0.30f, 1.18f}, {0.12f, 1.30f}, {0.60f, 1.24f}, {1.26f, 1.20f}, {1.56f, 1.26f}, {2.0f, 1.14f}};
static const rim R[] = {{A0, 4, 0.30f, 0.025f, 0.20f, 1}, {A1, 7, 0.40f, -0.150f, 0.24f, 2}, {A2, 9, 0.42f, -0.36f, 0.34f, 3}};
// 两头：各处的高低到这儿都收成一样，隔壁那一截接上来才没有缝
static inline float ends(float x) { return step01(1.99f, 1.70f, std::fabs(x)); }
static float rim_z(float x, const rim& k, float* scale = nullptr) {
	x += 0.05f * gn(V(x * 1.7f, k.seed * 1.9f, 0.3f), 21) * ends(x);
	x = clampf(x, -2.0f, 2.0f);                                                           // 过了格线就停在那个尖里，不再往外鼓：藏进隔壁那一截
	int i = 0;
	while (i < k.n - 2 && x > k.at[i + 1].x) i++;
	const cusp &a = k.at[i], &b = k.at[i + 1];
	float w = b.x - a.x, u = (x - a.x) / w, skew = 0.5f + 0.16f * (rnd1(i, k.seed + 30) - 0.5f) * 2.0f;       // 最鼓的地方不在正当中
	u = std::pow(sat(u), std::log(0.5f) / std::log(skew));
	if (scale) *scale = w;
	return mix(a.z, b.z, u) + k.bow * w * (0.75f + 0.5f * rnd1(i, k.seed + 31)) * std::pow(std::fmax(4.0f * u * (1.0f - u), 0.0f), 0.8f) + 0.020f * gn(V(x * 5.0f, k.seed * 2.7f, 0.9f), 22) * ends(x);
}
// 细的花边：一个小弯挨一个小弯，弯往外鼓，接头是往里的尖。w 平均多宽、bow 鼓多少，返回往外伸多少米
static inline float frill(float x, float w, float bow, int s) {
	const float q = x / w; int i = (int)std::floor(q);
	auto c = [&](int k) { return k + 0.76f * (rnd1(k, s) - 0.5f); };
	if (q < c(i)) i--; else if (q >= c(i + 1)) i++;
	const float a = c(i), b = c(i + 1), u = (q - a) / (b - a);
	return bow * (b - a) * w * (0.45f + 1.0f * rnd1(i, s + 1)) * (std::pow(std::fmax(4.0f * u * (1.0f - u), 0.0f) + 0.05f, 0.62f) - 0.156f) + 0.18f * w * bow * (rnd1(i, s + 2) - 0.5f) * step01(0.0f, 0.12f, u) * step01(1.0f, 0.88f, u);
}
static const float WATER[] = {-0.085f, -0.168f, -0.376f, -0.62f};                   // 四级水面。最高一级从塌口漏光了，只剩几洼
static float gapf(float x) { return step01(0.30f, 0.20f, std::fabs(x - 0.82f + 0.05f * gn(V(x * 7, 0.2f, 0.2f), 23))); }           // 最高那道塌掉的口
static float shape(v3 p) {
	const float en = ends(p.x);
	v3 w = p + V(gn(p * 2.2f, 1), 0, gn(p * 2.2f + V(0, 47, 0), 3)) * 0.045f * en;
	// 底：每一级池子的底。晒干的那级底上结着一圈套一圈的细埂，小水洼的边不是圆的
	const cell net = worley(V(p.x * 8.5f + 0.5f * gn(p * 5.0f, 13), 0.5f, p.z * 10.5f + 0.5f * gn(p * 5.0f, 14)), 15);
	float d = 9.0f, floor_ = -0.078f + (-0.050f * gn(V(p.x * 0.9f, 0.3f, p.z * 0.9f), 11) + 0.022f * gn(V(p.x * 2.9f, 0.3f, p.z * 3.7f), 16) + 0.008f * gn(V(p.x * 8.0f, 0.3f, p.z * 10.0f), 17) + 0.014f * step01(0.13f, 0.02f, net.f2 - net.f1) * step01(-0.15f, 0.25f, gn(V(p.x * 1.3f, 4.3f, p.z * 1.3f), 18))) * en + 0.035f * step01(-0.5f, -1.1f, p.z) + 0.05f * step01(-0.7f, -1.2f, p.z);
	for (int i = 0; i < 3; i++) {
		const rim& k = R[i];
		const float z = rim_z(w.x, k), e = w.z - z, down = std::fmax(k.top - p.y, 0.0f);       // e 正的在外头
		if (e > k.drop * 1.5f + 0.25f || e < -1.2f) { if (e < 0) { float fl = i == 0 ? floor_ : (WATER[i] - 0.06f); d = std::fmin(d, std::fmax(p.y - fl, e)); } continue; }
		float lip = k.top + (0.022f * gn(V(w.x * 3.1f, k.seed * 1.3f, 0.2f), 27) + 0.010f * gn(V(w.x * 9.0f, k.seed * 1.3f, 0.2f), 28)) * en;
		if (i == 0) lip -= 0.17f * gapf(w.x);
		// 前脸不是一堵墙：水一层叠一层往下淌，结成好几级小埂，一级比一级往外伸，每一级的边都是一兜一兜的，上头的压着下头的
		const int M = 3 + i;
		float a = 9.0f;
		for (int j = 0; j < M; j++) {
			const float q = j ? (j + 0.55f * (rnd1(j, k.seed * 17 + 9) - 0.5f)) / M : 0.0f, x = w.x + 0.37f * j, wide = mix(0.13f, 0.24f, rnd1(j, k.seed * 17 + 5));
			const float out = 0.012f + 0.72f * k.drop * std::pow(q, 0.85f) + frill(x, j ? wide : 0.30f, j ? 0.30f : 0.13f, k.seed * 100 + j * 7) * en + (j ? frill(x + 3.1f, 0.055f, 0.26f, k.seed * 100 + j * 7 + 3) * en : 0.0f);
			const float top = lip - k.drop * std::pow(q, 1.05f) - (j ? 0.012f : 0.0f) + (j ? (0.026f * gn(V(x * 2.2f, j * 2.3f, k.seed), 25) + 0.010f * gn(V(x * 7.0f, j * 2.3f, k.seed), 24)) * en : 0.0f), f = e - out;
			const float under = std::fmax(top - p.y, 0.0f);
			// 沿儿往上翻一点点，底下往里收，再慢慢鼓出来接到下一级
			const float face = f + 0.022f * step01(0.004f, 0.030f, under) - 0.10f * std::fmax(under - 0.030f, 0.0f);
			const float rise = p.y - top - 0.008f * bell(f + 0.014f, 0.011f) * (j ? 1.0f : 0.4f);
			const float one = smax(face * 0.86f, rise * 0.92f, 0.010f);
			a = j ? smin(a, one, 0.006f) : one;
		}
		const float back = 0.026f + 0.010f * gn(V(w.x * 4.0f, k.seed * 3.3f, 0.2f), 29) * en + 0.35f * down;       // 埂子的后背：上头薄，越往下越厚
		a = smax(a, (-e - back) * 0.86f, 0.010f);
		d = smin(d, a, 0.010f);
		// 后头这一级的池底
		float fl = i == 0 ? floor_ : (WATER[i] - 0.06f - 0.04f * gn(V(p.x * 1.3f, i * 2.0f, p.z * 1.3f), 12) * en);
		d = std::fmin(d, std::fmax(p.y - fl, e));
	}
	d = std::fmin(d, p.y + 0.80f);
	// 塌下来的埂子
	static const fallen F[] = {{{0.70f, -0.17f, 0.86f}, {0.17f, 0.030f, 0.09f}, 0.5f, 0.45f, 0.12f, 1, 0.010f}, {{1.02f, -0.18f, 0.80f}, {0.12f, 0.028f, 0.08f}, -0.6f, 0.30f, -0.25f, 2, 0.010f}, {{0.90f, -0.36f, 1.24f}, {0.10f, 0.03f, 0.07f}, 0.9f, 0.5f, 0.3f, 3, 0.010f}};
	for (const fallen& f : F) d = std::fmin(d, fallen_d(p, f));
	d += 0.12f * std::fmax(std::fabs(p.x) - 1.985f, 0.0f);                          // 过了格线往里缩一点，藏进隔壁那一截里头
	d = std::fmax(d, std::fabs(p.x) - 2.12f);
	return std::fmax(d, -1.24f - p.z);
}
// 给水面用：每个 x 上三道埂子的中线在哪（z），和水面多高
extern "C" void rims(int n, const float* x, float* z, float* y) {
	for (int k = 0; k < 3; k++) { y[k] = WATER[k]; for (int i = 0; i < n; i++) z[k * n + i] = rim_z(x[i], R[k]); }
}
static const coat& MAIN() { static const coat c("rock_2", 0.45f, 1.45f, 0.0f, 0.3f, 0.9f, 1.0f, 0.5f); return c; }
static const coat& FINE() { static const coat c("rock_08", 0.14f, 0.70f, 0.0f, 0.1f, 0.6f, 0.8f, 0.5f); return c; }
static float grit(v3 p) { return 0.45f; }
extern "C" void prepare() {
	const float c = QUICK ? 0.010f : 0.0065f;
	fill(G, BOX.lo, BOX.hi, c, shape, 2.0f);
	redistance(G, 4);
	keep_big(G);
	redistance(G, 2);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static float fresh(v3 p) { return gapf(p.x) * step01(0.30f, 0.12f, std::fabs(p.z - rim_z(p.x, R[0]))) * step01(-0.26f, -0.16f, p.y) * step01(0.05f, 0.0f, p.y); }
static const crack CRACK[] = {{norm(V(0.90f, -0.20f, 0.3f)), 9.90f, 0.05f, 0.8f, 141}};
static const seam SEAM[] = {{9.30f, 0.024f, 0.022f, 171}};
static const float LOW = 0.001f;
static const inkline INK[] = {{1, -9.0f, 0.0f, 3.2f, 0.9f, 1}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) { return sat(0.75f + 0.5f * gn(p * V(2.0f, 1.0f, 2.0f), 222)); }
static float polish(v3 p) { return 0.5f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 0.0f;
static const float PITS = 0.1f;
#define FOOT(p) 9.0f
#define FLOOR_Y -99.0f
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
