// 拖船坡（路前头的水边，八米宽）：一面烂泥坡慢慢滑进水里。当中一道槽，是船一趟一趟拖上拖下磨出来的：槽底圆圆的，正中还有一根龙骨犁出来的细沟，
// 泥往两边挤出两道卷边；水顺着槽伸进岸里来，像一小条巷子。左边还有一道更老的，快淤平了。
// 很久没拖过船了：卷边裂了，槽口塌了一块。亮的是湿槽底和卷边的顶，别的都沉在黑里。
// 原点在路中线、走路的面上。水面 y = -0.90，台面 -0.60；z 1.58 往后、-0.60 往上空出来给路。两头落到台面，跟旁边一块接。
#include "core.hpp"
#define FLOOR_Y -0.90f
static const box BOX = {{-4.17f, -1.24f, 1.20f}, {4.17f, 0.06f, 4.62f}};
#include "cliff.hpp"
#include "scan.hpp"
static const float WATER = -0.90f;
static float ends(float x) { return step01(2.75f, 4.05f, std::fabs(x)); }                                                 // 两头往里收、往下落
struct rut { float x0, z0, x1, z1, bow, half, deep, curl; };      // 一道槽：上头、下头、弯多少、半宽、多深、卷边多高
static const rut RUT[2] = { {-0.95f, 1.45f, 1.55f, 4.75f, 0.26f, 0.68f, 0.350f, 0.165f}, {-3.05f, 1.55f, -2.05f, 4.70f, -0.16f, 0.50f, 0.105f, 0.050f} };
static inline float along(const rut& r, float x, float z, float* u) {                                                     // 答离槽正中多远（右正左负），u = 顺着走了几成
	const float dx = r.x1 - r.x0, dz = r.z1 - r.z0, l = std::hypot(dx, dz), q = ((x - r.x0) * dx + (z - r.z0) * dz) / (l * l); *u = q;
	return ((x - r.x0) * dz - (z - r.z0) * dx) / l - r.bow * 4.0f * q * (1 - q);
}
static float slope_(float x, float z) {                          // 没拖过船的坡：上头缓，过了半腰陡一点，进水又缓
	const float s = (z - 1.55f) / 3.0f, y = -0.10f - 0.30f * std::pow(sat(s), 1.25f) * 1.6f - 0.62f * step01(0.35f, 1.15f, s);
	return y + 0.050f * gn(V(x * 0.8f, 0, z * 0.8f), 3) + 0.026f * gn(V(x * 2.4f, 0, z * 2.4f), 4) + 0.012f * gn(V(x * 6.5f, 0, z * 6.5f), 5) - 0.50f * ends(x) * step01(3.6f, 1.8f, z) - 0.035f * x / 4.0f;
}
static float land(float x, float t) {
	const float z = -t, wx = x + 0.05f * gn(V(x * 1.4f, 0, z * 1.4f), 11) + 0.016f * gn(V(x * 5.0f, 0, z * 5.0f), 12); float y = slope_(x, z);
	for (int i = 0; i < 2; i++) {
		const rut& r = RUT[i]; float q; const float e = along(r, wx, z, &q), w = r.half * (1.0f + 0.16f * gn(V(q * 4.0f, i * 5.0f, 0), 13)), a = std::fabs(e) / w, in = step01(-0.02f, 0.16f, q);
		if (a > 2.4f) continue;
		const float bowl = -r.deep * std::sqrt(std::fmax(0.0f, 1.0f - sqr(std::fmin(a, 1.0f)))) * (0.85f + 0.25f * gn(V(q * 5.0f, i * 3.0f, 0), 14));
		const float side = e > 0 ? 1.0f : 0.72f, curl = r.curl * side * bell(a - 1.16f, 0.20f) * (0.75f + 0.75f * gn(V(q * 6.5f, i * 3.0f + (e > 0 ? 9.0f : 0.0f), 0), 15)) * step01(1.02f, 0.80f, q);                 // 卷边：高一段低一段，右边那道高
		const float keel = -0.042f * bell(e - 0.03f * gn(V(q * 7.0f, 4, 0), 16), 0.040f) * step01(1.1f, 0.9f, q) * (i ? 0.4f : 1.0f);
		y += in * (bowl + curl + keel);
		y += in * -0.05f * bell(e - r.half * 1.75f, 0.14f) * (i ? 0.4f : 1.0f);                                                             // 卷边外头跟着陷下去一溜
	}
	return y;
}
static float env(const char* n, float d) { const char* e = getenv(n); return e ? (float)atof(e) : d; }
static int LAND() { return 0; }
#define LAND_HALF 4.12f
#define LAND_T0 -4.6f
#define LAND_T1 -1.25f
#define LAND_K 0.3f
static float clods(v3 p) { return 0.030f * crumbs(p + V(gn(p * 4.0f, 86), gn(p * 4.0f, 87), gn(p * 4.0f, 88)) * 0.03f, 0.120f, 91) + 0.014f * crumbs(p, 0.050f, 92); }
static float base(v3 p) {
	float d = (p.y - land(p.x, -p.z)) * 0.80f;
	d += 0.012f * fbm(p * 2.2f, 3, 77);
	if (std::fabs(d) < 0.12f) {                                 // 槽里磨得光，坡上疙疙瘩瘩；进了水就化开
		float in = 0; for (int i = 0; i < 2; i++) { float q; const float e = along(RUT[i], p.x, p.z, &q); in = std::fmax(in, step01(1.05f, 0.80f, std::fabs(e) / RUT[i].half) * (i ? 0.6f : 1.0f)); }
		d -= clods(p) * (1 - in) * step01(-0.92f, -0.74f, p.y) * step01(-0.25f, 0.25f, gn(p * V(1.0f, 0, 1.0f), 93) + 0.1f);
	}
	const float at = 1.80f + 0.10f * gn(p * V(0.9f, 1.4f, 0.9f), 61) * step01(4.1f, 3.4f, std::fabs(p.x));                       // 路底下那一溜：跟旁边的接得上
	d = smin(d, smax(p.z - at, p.y + 0.64f, 0.05f), 0.04f);
	d = smax(smax(d, std::fabs(p.x) - 4.08f, 0.03f), p.z - 4.55f, 0.05f);
	return carve(d, std::fmax(p.z - 1.58f, -0.605f - p.y), 0.012f);
}
static float fresh(v3 p) { return 0.0f; }
static const earth& MAIN() { static const earth c{coat("brown_mud_03", 0.26f, 1.0f, 75.0f, 0.2f, 0.4f, 1.0f, 0.5f), coat("damp_beach_sand_02", 0.22f, 0.8f, 10.0f, 0.3f, 0.2f, 0.9f, 0.5f), 0.55f, 0.86f}; return c; }
#include "dress.hpp"
extern "C" void prepare() {
	EDGE = 0.06f; SHUT = 0.04f;
	quarry(BOX, {0.020f, 0.0085f, 1.8f, 500, 0.0010f, 0.045f, 0.8f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * step01(WATER, WATER + 0.10f, p.y) * mix(0.02f, 0.10f, step01(0.0f, 0.35f, gn(V(p.x * 0.9f, 0, p.z * 0.9f), 74))); });      // 雨啃多了整面坡一排细沟，像一排牙
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("brown_mud_03", 0.06f, 0.7f, 70.0f, 0.4f, 0.9f, 0.6f, 0.4f); return c; }
static const float TONE = 2.0f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float under(v3 p) { return 0.30f; }
static float wet_at(v3 p) {                                   // 槽底一直汪着一层水，越往下越亮
	float in = 0; for (int i = 0; i < 2; i++) { float q; const float e = along(RUT[i], p.x, p.z, &q); in = std::fmax(in, step01(0.80f, 0.35f, std::fabs(e) / RUT[i].half) * step01(0.05f, 0.40f, q) * (i ? 0.5f : 0.9f)); }
	return std::fmax(in, step01(0.24f, 0.04f, p.y - WATER + 0.05f * gn(p * V(1.4f, 0.5f, 1.4f), 411) + 0.02f * gn(p * 6.0f, 412)));
}
#define OWN_SKIN
#include "soil.hpp"
#include "kernels.hpp"
#include "peek.hpp"
