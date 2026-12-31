// 洞壁·掉下一整块的：厚厚的岩层上，两道斜着的裂缝在里头碰了头，当中割出一块上宽下窄的楔子；整块滑了出来，留下一个斜口的窝，
// 窝里三个面都是新断开的平面，左边那面接着光，右边那面黑到底，头顶上是上一层石头的底。
// 掉下来的那块就扎在脚下的泥里，尖朝下，歪着，仰着；它的边跟那个窝对得上，脸上的横纹也跟墙上的是同一道，只是转了个方向。五米宽、五米半高。
#include "core.hpp"
static const box BOX = {{-2.86f, -0.34f, -1.50f}, {2.80f, 5.62f, 1.62f}};
#include "erode.hpp"
#include "cave.hpp"
#include "cave_wall.hpp"
#define OWN_TURN
#define SQUASH 0.25f
#include "cave_scan.hpp"

#ifndef SEED_S
#define SEED_S 127                                                                 // 裂缝怎么分、大面怎么折：换个数就换一副
#endif
#ifndef SEED_P
#define SEED_P 107
#endif
static const float DIP = 0.135f;                                                   // 岩层右低左高七八度，不是一条条平行的直线
static float bed(v3 p) { return p.y + DIP * p.x - 0.04f * p.z + 0.17f * gn(p * V(0.42f, 0.30f, 0.4f), 71) + 0.022f * gn(p * 1.9f, 72); }
static const span EDGE[] = {{-0.30f, -2.50f, 2.30f}, {0.45f, -2.42f, 2.36f}, {1.10f, -2.20f, 2.20f}, {1.90f, -2.32f, 2.42f}, {2.60f, -2.02f, 2.22f}, {3.30f, -2.12f, 2.34f}, {4.00f, -1.76f, 2.02f}, {4.70f, -1.88f, 2.14f}, {5.60f, -1.66f, 1.90f}};
static inline float top_y(float x) { const float u = x + 0.10f * gn(V(x * 2.0f, 0.4f, 0.9f), 75); return 5.10f - 0.10f * u - 0.28f * step01(-1.22f, -1.36f, u) + 0.22f * step01(0.20f, 0.04f, u) - 0.30f * step01(1.36f, 1.50f, u); }
static const layer LAY[] = {{0.74f, false}, {1.36f, false}, {3.52f, false}, {3.62f, true}, {40.0f, false}};
static const float OUT[] = {-0.04f, -0.16f, 0.10f, -0.16f, 0.36f};
// 一整面石头不是平的：一大片一大片各朝各的，片和片之间一道折
static inline float planes(v3 p, float near_) { return 0.18f * facets(V(p.x, 0.9f * p.y, 0.25f * p.z), 1.70f, SEED_P) + (near_ > 0.0f ? 0.026f * near_ * facets(V(p.x, p.y, 0.25f * p.z), 0.50f, 92) : 0.0f); }
// 细缝都往掉了块的那个窝边上归：窝边上碎，一米往外是整块的光面；掉下来那块的当中也是整的
static inline float torn_(float x, float y) { return step01(0.85f, 0.15f, std::fabs(std::hypot(x - 0.62f, 1.05f * (y - 2.72f)) - 0.98f)); }
static float wall0(v3 p) {                                                         // 石壁，那块还没掉的时候
	const v3 w = p + V(gn(p * 0.9f, 1), 0.3f * gn(p * 0.9f + V(31, 0, 0), 2), 0) * 0.07f;
	const float b = bed(w);
	const shard s = shards(w.x, b, -3.3f, -0.7f, 3.3f, 6.3f, 5, SEED_S, 0.30f, -DIP, [](float x, float y, float a, float h) { return std::fmin(a, h) > 2.7f ? 0.04f : mix(0.98f, 0.35f, torn_(x, y)); });
	const float near_ = torn_(w.x, w.y), r = shard_out(s, w.x, b, 0.16f, 0.24f, 0.16f, (0.003f + 0.030f * near_) * mix(0.15f, 1.5f, step01(-0.30f, 0.35f, gn(V(w.x * 1.4f, b * 1.4f, 0.7f), 93))));          // 缝有宽有窄，走着走着就没了
	return pile(b, LAY, [&](int i) {
		const float wide = 2.2f + 1.4f * rnd1(i, 281), u = (w.x + (rnd1(i, 286) < 0.5f ? 0.55f : -0.65f) * (b - 2.5f) + 0.10f * gn(V(w.x * 2.0f, b * 2.0f, 0.4f), 82)) / wide + 3.3f * i;
		const int k = (int)std::floor(u);
		return (p.z - OUT[i] - (LAY[i].soft ? 0.3f : 1.0f) * (0.20f * (rnd1(k, 284 + i * 7) - 0.5f) + 0.22f * (rnd1(k, 285 + i * 7) - 0.5f) * (u - k - 0.5f)) - 0.7f * r - planes(w, near_)) * 0.88f;
	});
}
// ---------------- 掉下来的那块：左右两道裂缝往里往下收，顶上是层面，后头断在一个斜面上 ----------------
static const v3 MID = V(0.62f, 2.62f, 0.10f);                                         // 它原来在哪
static float block(v3 q) {                                                          // q 是墙上的坐标；里头是负的
	const v3 c = q - MID; const float b = bed(q);
	static const v3 L = norm(V(-0.80f, -0.50f, -0.40f)), R = norm(V(0.88f, -0.34f, -0.46f)), D = norm(V(0.24f, -1.0f, -0.24f)), K = norm(V(0.20f, 0.12f, -1.0f));
	return std::fmax(std::fmax(b - 3.53f, dot(c, D) - 0.94f), std::fmax(std::fmax(dot(c, L) - 0.52f, dot(c, R) - 0.52f), dot(c, K) - 0.80f));
}
static float jag(v3 q) { return 0.050f * facets(q, 0.52f, 27) + 0.016f * facets(q, 0.17f, 28); }                 // 断面上崩开的一片一片
static const v3 AT = V(-0.72f, 0.50f, 0.86f);                                          // 它现在在哪
static const float YAW = 0.30f, PITCH = -0.74f, ROLL = 0.56f;
static inline v3 back(v3 p) { return MID + V(0, 0, 0.02f) + into(p - AT, YAW, PITCH, ROLL); }                     // 放回墙上去是哪一点
static float lump(v3 p) {
	const v3 q = back(p);
	if (len(p - AT) > 1.9f) return len(p - AT) - 1.5f;
	const float crack_ = dot(q - MID, norm(V(0.80f, 0.55f, 0.10f))) - 0.62f + 0.05f * facets(q, 0.30f, 29);            // 落地的时候一个角震裂了，张着一道口
	return smax(smax(wall0(q), block(q) + jag(q) + 0.012f, 0.020f), 0.016f - std::fabs(crack_), 0.008f) * 0.95f;
}
static const fallen B[] = {
	{{ 0.86f, 0.17f, 0.84f}, {0.28f, 0.18f, 0.22f},  0.44f,  0.14f, -0.24f, 21, 0.016f},          // 掉的时候崩下来的
	{{ 1.40f, 0.10f, 1.04f}, {0.17f, 0.11f, 0.14f}, -0.50f,  0.20f,  0.16f, 22, 0.014f},
	{{ 0.52f, 0.07f, 1.24f}, {0.13f, 0.08f, 0.10f},  0.80f,  0.10f,  0.12f, 23, 0.012f},
	{{-1.86f, 0.10f, 0.92f}, {0.16f, 0.11f, 0.14f},  0.34f, -0.12f,  0.22f, 24, 0.014f},
	{{ 0.86f, 1.79f, -0.16f}, {0.17f, 0.12f, 0.14f}, 0.50f,  0.10f, -0.24f, 25, 0.014f},          // 窝底没掉的一小块
};
static float blocks_d(v3 p) { float d = 9.0f; for (const fallen& k : B) d = std::fmin(d, fallen_d(p, k)); return d; }
static inline float heap(float x, float z) { return 0.05f + 0.15f * step01(0.70f, 0.10f, z) * (0.6f + 0.6f * gn(V(x * 0.8f, 0.3f, 0.4f), 62)) - 0.42f * step01(1.15f, 1.55f, z + 0.16f * gn(V(x * 1.1f, 0.3f, 0.6f), 65)) + 0.04f * gn(V(x * 1.7f, 0.2f, z * 1.7f), 63); }
static float shape(v3 p) {
	const float b = bed(p);
	float d = wall0(p);
	if (p.y > 1.0f && p.y < 4.0f) d = smax(d, -(block(p) + jag(p) - 0.012f), 0.012f);
	const float in = from_side(p, EDGE, b, 0.110f, 61);
	d = trim(d, p, in, 0.62f, 1.70f);
	d = smax(d, (p.y - top_y(p.x) + 0.14f * facets(p * V(1, 0.4f, 1), 0.7f, 72)) * 0.9f, 0.04f);
	d = std::fmax(d, -1.34f - p.z);
	d = std::fmin(d, std::fmin(lump(p), blocks_d(p)));
	const float ends = std::fmax(-2.46f - p.x, p.x - 2.42f + 0.12f * gn(V(p.z * 2.0f, 0.3f, 0.2f), 66));
	d = smin(d, std::fmax((p.y - heap(p.x, p.z) - 0.02f * gn(p * 5.1f, 64)) * 0.9f, ends), 0.04f);
	if (p.y < 0.6f) d = std::fmin(d, scree(p, 0.075f, 319, [](float x, float z) { return step01(-2.3f, -2.1f, x) * step01(2.4f, 2.1f, x) * step01(1.50f, 1.15f, z) * (0.25f + 0.6f * bell(x - 0.6f, 0.9f)); }, heap));
	if (p.y < 0.5f) d = std::fmin(d, scree(p, 0.036f, 323, [](float x, float z) { return 0.6f * step01(-2.3f, -2.1f, x) * step01(2.4f, 2.1f, x) * (0.35f + 0.65f * bell(x - 0.3f, 1.3f)) * step01(1.52f, 1.2f, z); }, heap));
	return d;
}
static v3 turned(v3 p, v3& n) {
	if (lump(p) < 0.03f) { p = back(p); n = into(n, YAW, PITCH, ROLL); return facing(p, n); }              // 石纹跟着它一块转：脸上的横纹跟墙上的是一回事
	return blocks_d(p) < 0.03f ? follow(B, p, n) : facing(p, n);
}
static const coat& MAIN() { static const coat c("marble_cliff_05", 0.90f, 0.62f, -14.0f, 10.8f, 3.3f); return c; }          // 跟洞口、崖壁同一张，取另一处
static const coat& FINE() { static const coat c("rock_face_03", 0.28f, 0.95f, 9.0f, 1.6f, 0.9f, 0.9f, 0.45f); return c; }
static float grit(v3 p) { return mix(0.65f, 1.0f, step01(-0.12f, 0.22f, gn(p * 0.6f, 93))); }
extern "C" void prepare() {
	const float c = DRY ? 0.022f : QUICK ? 0.018f : 0.012f;
	fill(G, BOX.lo, BOX.hi, c, [](v3 p) { return shape(p) + 0.003f * gn(p * 11.0f, 81); }, 2.6f);
	redistance(G, 6);
	if (DRY) { keep_big(G); return; }
	knock(G, QUICK ? 420 : 700, 0.026f, 0.12f, 5, [](v3 p, v3 n) { return step01(0.05f, 0.25f, p.y); });
	knock(G, QUICK ? 420 : 900, 0.016f, 0.075f, 7, [](v3 p, v3 n) { return 0.6f * step01(0.05f, 0.25f, p.y); }, true);
	redistance(G, 6);
	field big = G;
	const float f = QUICK ? 0.0135f : 0.0085f;
	LOD_G = MAIN().lod(f);
	fill(G, BOX.lo, BOX.hi, f, [&](v3 p) { return crust(big, p, big.at(p)); }, 1.8f);
	keep_big(G, 0.002f, 1500);
	redistance(G, 4);
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
// 新断开的面：窝里头三面，和掉下来那块的背后、两边
static float fresh(v3 p) {
	const v3 q = lump(p) < 0.03f ? back(p) : p;
	return 0.75f * step01(0.10f, 0.03f, std::fabs(block(q) + jag(q))) * step01(0.05f, -0.06f, wall0(q)) * step01(-0.35f, 0.05f, gn(p * 0.9f + V(0, 9, 4), 91));
}
static const crack CRACK[] = {{norm(V(0.90f, 0.28f, 0.1f)), -0.90f, 0.05f, 0.9f, 141}, {norm(V(0.86f, -0.40f, 0.1f)), 0.10f, 0.06f, 0.6f, 145}};
static const seam SEAM[] = {{1.36f, 0.022f, 0.020f, 171}, {3.57f, 0.022f, 0.020f, 173}};
static const float LOW = 0.25f;
static const inkline INK[] = {{1, -1.30f, 0.09f, 4.20f, 1.3f, 1}, {1, -0.92f, 0.04f, 4.10f, 2.0f, 2}, {1, 1.86f, 0.05f, 4.10f, 2.2f, 3}};
static float crown(v3 p) { return 0.0f; }
static float sore(v3 p) { return 0.0f; }
static float seep(v3 p, v3 n, float flow) {
	const float hang = gn(V(p.x * 6.0f, p.y * 0.8f, p.z * 6.0f), 222) + 0.5f * gn(V(p.x * 17.0f, p.y * 1.9f, p.z * 17.0f), 227);
	return sat(0.50f * step01(0.7f, 0.1f, p.y) + 0.35f * hang + 0.45f * sat(flow - 0.4f) + 0.15f) * (1.0f - 0.7f * fresh(p));
}
static float polish(v3 p) { return 0.0f; }
static float flood(v3 p) { return 0.0f; }
static float gloom(v3 p) { return 0.0f; }
static const float FILM = 1.0f;
static const float PITS = 0.4f;
#define UNDER
#include "cave_rock.hpp"
#include "kernels.hpp"
#include "bake_near.hpp"
#include "cave_look.hpp"
