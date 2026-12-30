// 泡死在水里的树：只剩一根灰白的光杆子，微微往左斜。根脚泡得一瓣一瓣往外撑；水涨水落，在上头留了一圈圈印子。
// 木头干裂，裂缝顺着纹理拧着往上爬；上半截让风拧断了，剩一片高高的尖茬。左边一根断枝还连着一条皮，倒挂在半空。
// 水面在 0.55 米高：放进水里就往下沉 0.55；放在干掉的塘底就不沉，印子露在外头。
#include "quick.hpp"
static const box BOX = {{-1.25f, -0.30f, -0.85f}, {1.92f, 6.45f, 0.90f}};
static const float TIDE = 0.55f;
struct strand; static float swell(const strand& q, float s, float u, float v);
#define FLESH(q, s, x, u, v, r) swell(q, s, u, v)
#define FLESH_TOP 1.34f
#include "grow.hpp"
static float swell(const strand& q, float s, float u, float v) {      // 根脚一瓣一瓣的：越往下撑得越开，沟越深
	if (q.seed != 201) return 1.0f;
	float foot = step01(1.75f, 0.25f, s); if (foot <= 0) return 1.0f;
	float th = std::atan2(v, u) + 0.55f * s, l = std::fabs(std::cos(3.5f * th + 0.8f * gn(V(std::cos(th) * 1.4f, s * 0.8f, std::sin(th) * 1.4f), 951)));
	return 1.0f + foot * (0.58f * std::sqrt(l) - 0.32f);
}
static int plant(int sd) {
	int a = thread({{0.26f, -0.30f, 0.00f, 0.400f}, {0.24f, 0.10f, 0.00f, 0.345f}, {0.19f, 0.60f, 0.00f, 0.272f}, {0.15f, 1.20f, 0.01f, 0.226f}, {0.13f, 1.95f, 0.02f, 0.204f}, {0.04f, 2.75f, 0.00f, 0.186f}, {-0.02f, 3.55f, -0.02f, 0.166f}, {-0.12f, 4.35f, 0.00f, 0.142f}, {-0.17f, 5.10f, 0.02f, 0.116f}, {-0.27f, 5.75f, 0.01f, 0.094f}, {-0.31f, 6.20f, 0.00f, 0.080f}}, 201, {0.020f, 0.30f, true, 0.030f, 1.55f});
	T[a].tear = 3.2f; fray(a, 7, 2.6f, 202);
	// 右边一根长的，往上挑着，断在一臂远
	int b = thread({{0.06f, 2.84f, 0.00f, 0.088f}, {0.36f, 3.02f, 0.10f, 0.080f}, {0.68f, 3.36f, 0.14f, 0.066f}, {0.94f, 3.48f, 0.20f, 0.054f}, {1.18f, 3.80f, 0.22f, 0.042f}}, 203, {0.020f, 0.55f, true});
	fray(b, 5, 2.2f, 204);
	// 左上那根：齐根折了，连着一条皮倒挂下来
	int c = thread({{-0.08f, 4.42f, 0.00f, 0.066f}, {-0.30f, 4.52f, 0.06f, 0.062f}, {-0.43f, 4.42f, 0.09f, 0.056f}, {-0.50f, 4.12f, 0.11f, 0.055f}, {-0.62f, 3.72f, 0.12f, 0.048f}, {-0.60f, 3.36f, 0.12f, 0.040f}, {-0.72f, 3.02f, 0.10f, 0.031f}, {-0.70f, 2.76f, 0.10f, 0.022f}}, 205, {0.016f, 0.45f});
	int e = thread({{-0.14f, 5.02f, 0.02f, 0.050f}, {0.10f, 5.20f, -0.05f, 0.044f}, {0.28f, 5.48f, -0.08f, 0.034f}, {0.52f, 5.60f, -0.10f, 0.024f}}, 206, {0.016f, 0.55f});
	peg(a, 0.330f, 22, 0.75f, 0.24f, 0.060f, 0.046f, 207); peg(a, 0.455f, 214, 0.55f, 0.30f, 0.044f, 0.034f, 208); peg(a, 0.585f, 28, -0.25f, 0.26f, 0.052f, 0.040f, 209); peg(a, 0.690f, 148, 0.55f, 0.20f, 0.040f, 0.034f, 210); peg(a, 0.845f, 164, -0.20f, 0.24f, 0.038f, 0.031f, 211);
	SCAR.push_back({V(0.12f, 2.38f, 0.19f), V(0.10f, 0.05f, 1.0f), V(-0.10f, 1, 0), 0.046f, 1.7f, 0.016f, 0.150f});      // 烂出来的洞
	SCAR.push_back({V(0.21f, 3.18f, 0.08f), V(1.0f, 0.05f, 0.35f), V(-0.10f, 1, 0), 0.034f, 1.4f, 0.012f, 0.060f});
	habit h; h.seed = sd; h.pull = V(-0.30f, -0.35f, 0); h.drag = 0.22f; h.longy = 0.80f; h.ang0 = 26; h.ang1 = 58; h.side = 0.45f; h.snap = 0.45f; h.lost = 0.20f; h.stub = 0.30f; h.room = 0.11f; h.kink = 0.40f;
	h.in = [](v3 p) { return p.y > 1.9f && p.y < 6.2f && p.x > -1.25f && p.x < 1.58f && std::fabs(p.z) < 0.70f ? 1.0f : 0.0f; };
	grower g(h); g.dress(b, 0.40f, 0.95f, 0.36f, 0.34f, 0.58f, 0.5f); g.dress(c, 0.40f, 0.98f, 0.34f, 0.34f, 0.58f, 0.0f); g.dress(e, 0.35f, 0.98f, 0.30f, 0.38f, 0.62f, 0.6f); g.lead(c); g.lead(e); g.run();
	return (int)T.size();
}
static const int PLANTED = plant(4);
#define MOSS(p, up) (1.1f * step01(0.30f, 0.0f, std::fabs((p).y - TIDE)) + 0.3f * (up) - 0.80f)
struct spot; static Paint tide(v3 p, v3 n, const spot&, Paint o);
#define TINT(p, n, h, o) tide(p, n, h, o)
#include "deadwood.hpp"
const hide HIDE = {0.050f, 0.30f, 0.014f, 0.009f, 0.9f, 0.5f};
static Paint tide(v3 p, v3 n, const spot&, Paint o) {              // 水印：水底下是黑的，水面上一道一道白碱
	(void)n;
	float y = p.y - TIDE + 0.030f * gn(p * 3.0f, 952) + 0.012f * gn(p * 11.0f, 953), wet = step01(0.03f, -0.05f, y);
	float salt = 0.75f * bell(y - 0.075f, 0.028f) + 0.50f * bell(y - 0.20f, 0.020f) + 0.35f * bell(y - 0.34f, 0.016f), damp = step01(0.45f, 0.05f, y);
	o.alb = o.alb * mix(1.0f, 0.55f, damp) * mix(1.0f, 0.55f, wet); o.alb = mix(o.alb, V(1.02f, 1.0f, 0.93f) * 0.46f, salt * (0.55f + 0.45f * gn(p * 40.0f, 954)) * (1.0f - wet)); o.damp = std::max(o.damp, 0.95f * wet); o.rough = mix(o.rough, 0.95f, 0.8f * salt);
	return o;
}
static float cover(v3 q, const spot& h) {                          // 皮早掉光了，只剩腰上一片还挂着
	if (h.t != 0) return -1.0f;
	return 1.15f * bell(q.y - 2.05f, 0.42f) * step01(0.05f, -0.10f, q.x - 0.10f) + 0.45f * gn(q * V(4.0f, 1.8f, 4.0f), 721) - 0.62f;
}
static const bool HASHED = (hash_all(BOX), true);
