// 泥路拾陆：外头半边路要塌还没塌。一道弯缝顺着路沿裂开，外头那一长条左头还连着，右头断开了，往下耷拉着一尺，车辙到了缝那儿就断了；底下的土坎鼓出来一个肚子，肚子上横七竖八裂着细口。
// 谁做的：没人做，底下的胶泥泡软了，托不住。怎么坏的：正坏着呢。有人在缝里塞过几块石头，没用。
// 影子：路沿的亮线从左头分出来一条，往右越走越低，到右头齐齐断掉；两条线当中夹着一个黑的尖角。
#define TAME
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.8f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f, CELL = 0.0060f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 1.84f}};
static const int VAR = 84;
static inline float crack_z(float x) { const float u = std::fmin((x - 2.300f) / 1.700f, 0.0f); return 0.420f + 0.56f * u * u + 0.045f * gn(V(x * 2.1f, 0.5f, 0.5f), 9101) + 0.022f * gn(V(x * 7.0f, 0.5f, 0.5f), 9102) + 0.008f * gn(V(x * 21.0f, 0.5f, 0.5f), 9103); }
static inline float torn_x(float z, float y) { return 2.960f + 0.060f * gn(V(z * 2.6f, y * 3.0f, 0.5f), 9108) + 0.022f * gn(V(z * 9.0f, y * 9.0f, 0.5f), 9109) + 0.10f * (z - 0.8f); }          // 右头断开的地方
static inline float slid(float x) { return step01(0.66f, 1.10f, x) * step01(3.02f, 2.92f, x); }
static inline float drop_(float x) { const float t = sat((x - 0.70f) / 2.30f); return 0.012f + 0.262f * t * t * (1.6f - 0.6f * t); }
#define MUD_RUT(x) (1.0f - 0.90f * step01(0.86f, 1.30f, x) * step01(3.24f, 2.98f, x))
// 缝外头的往下坐，越往右越低，还往镜头这边歪。台阶那一下藏在缝里，缝是 cut 真挖出来的
static inline float broken(float x, float z, float y) {
	const float o = z - crack_z(x), t = x - torn_x(z, y); if (x < 0.66f || o < -0.02f || t > 0.02f) return y;
	const float out = step01(-0.012f, 0.012f, o) * step01(0.012f, -0.012f, t);
	y -= out * (drop_(x) * (0.86f + 0.24f * sat(o / 0.5f)) + 0.016f * gn(V(x * 1.4f, 0.5f, z * 1.4f), 9105) * step01(0.8f, 1.3f, x));
	y += out * step01(0.9f, 1.4f, x) * (0.022f * facets(V(x, 0.5f, z), 0.105f, 9133) + 0.012f * gn(V(x * 9.0f, 0.5f, z * 9.0f), 9134));                                             // 坐下来的那条颠松了，一坨一坨的
	const float o2 = o - 0.270f - 0.05f * gn(V(x * 2.6f, 4.5f, 0.5f), 9106), s2 = step01(1.40f, 1.70f, x) * step01(2.70f, 2.45f, x); return y - out * s2 * (0.030f * step01(-0.012f, 0.012f, o2) + 0.050f * bell(o2, 0.014f));          // 外头又裂了一道短的
}
#define MUD_MORE(x, z, y) broken(x, z, y)
#define MUD_BITE(p, y) (-0.130f * step01(0.90f, 1.60f, (p).x) * step01(3.20f, 2.90f, (p).x) * bell((y) + 0.54f, 0.16f) * (0.8f + 0.6f * gn(V((p).x * 1.6f, 0.5f, 0.5f), 9107)) + 0.030f * slid((p).x) * bell((y) + 0.30f, 0.06f))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.24f, -0.022f, -0.02f, 0.150f}, {0.58f, 0.026f, 0.02f, 0.085f}, {0.96f, 0.012f, -0.02f, 0.160f}, {1.62f, 0.030f, 0.00f, 0.120f}, {1.98f, 0.010f, -0.03f, 0.180f}, {2.60f, 0.040f, 0.01f, 0.110f}, {2.96f, 0.012f, -0.02f, 0.150f}, {3.36f, -0.026f, -0.02f, 0.155f}, {3.66f, 0.018f, 0.01f, 0.095f}, {3.84f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) (step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.900f, -0.140f, 0.480f), V(0.085f, 0.050f, 0.036f),  0.100f, 0.200f,  0.140f, 9111, 0.80f, 2, 0, 0.80f, 0, 0, 0.008f, 0},              // 塞在缝里的
	{V(2.120f, -0.175f, 0.455f), V(0.076f, 0.048f, 0.040f), -0.150f, 0.150f, -0.180f, 9112, 0.82f, 1, 0, 0.72f, 0, 0, 0, 0},
	{V(2.560f, -0.190f, 0.450f), V(0.110f, 0.056f, 0.050f),  0.200f, 0.250f,  0.080f, 9113, 0.80f, 2, 0, 0.84f, 0, 0, 0.008f, 0},
	{V(1.340f, -0.660f, 1.460f), V(0.090f, 0.052f, 0.070f),  0.400f, 0.120f,  0.130f, 9114, 0.86f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(2.840f, -0.670f, 1.500f), V(0.070f, 0.042f, 0.056f), -0.500f, 0.100f, -0.100f, 9115, 0.88f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(2.160f, -0.380f, 1.080f), V(0.075f, 0.046f, 0.060f),  0.200f, 0.060f,  0.100f, 9116, 0.88f, 2, 0, 0.58f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
#include "strand.hpp"
static const v3 A1[] = {V(1.500f, -0.075f, 0.440f), V(1.510f, -0.105f, 0.560f), V(1.490f, -0.150f, 0.680f), V(1.520f, -0.190f, 0.800f)};          // 横在缝上、绷断了的草根
static const v3 A2[] = {V(3.000f, -0.100f, 0.780f), V(2.930f, -0.150f, 0.800f), V(2.860f, -0.230f, 0.820f)};
static const v3 A3[] = {V(1.080f, -0.260f, 1.030f), V(1.090f, -0.350f, 1.090f), V(1.070f, -0.440f, 1.130f), V(1.100f, -0.520f, 1.180f)};
static const v3 A4[] = {V(2.480f, -0.240f, 1.040f), V(2.470f, -0.330f, 1.110f), V(2.500f, -0.420f, 1.150f)};
static const strand STRAND[] = {{A1, 4, 0.0105f, 0.0068f, 10, 9121}, {A2, 3, 0.0095f, 0.0066f, 10, 9122}, {A3, 4, 0.0100f, 0.0066f, 10, 9123}, {A4, 3, 0.0095f, 0.0066f, 10, 9124}};
static const bool STRUNG = (string_up(STRAND, 4, 0.45f), true);
static float dig(v3) { return 0.0f; }
// 缝：上宽下窄，越往右张得越开；右头还有一道横着的断口
static float cut(v3 p) {
	if (p.x < 0.70f || p.x > 3.25f || p.y < -0.50f) return 9.0f;
	const float s = step01(0.74f, 1.00f, p.x), t = p.x - torn_x(p.z, p.y), o = p.z - crack_z(p.x), n = 0.014f * facets(p, 0.09f, 9131) + 0.006f * gn(p * 16.0f, 9132), narrow = step01(-0.46f, -0.05f, p.y);
	const float w = (0.004f + 0.020f * s + 0.34f * drop_(p.x) * (0.8f + 0.5f * gn(V(p.x * 3.0f, 2.5f, 0.5f), 9104))) * (0.12f + 0.88f * narrow), along = std::fmax(std::fabs(o) * 0.88f - w, t);
	const float across = std::fmax(std::fabs(t + 0.030f) * 0.90f - 0.046f * (0.25f + 0.75f * narrow), -o);
	return std::fmax(std::fmin(along, across) + n, -0.44f - p.y);
}
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { const on_cord o = cords(p); *k = 10; float d = o.d; if (p.y < -0.32f && p.z > 0.8f && (p.x < 1.0f || p.x > 3.0f)) { const float t = fallen_mud(p); if (t < d) { d = t; *k = 2; } } return d; }
#define OTHER_SKIN
static float extra_skin(v3 p, float d, int) { const on_cord o = cords(p); return o.which < 0 ? d : bark_skin(d, o); }
static Paint extra_paint(v3 p, v3, float, float cave, float edge, int) { const on_cord o = cords(p); return o.which < 0 ? Paint{V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f} : bark_paint(p, o, cave, edge); }
#include "mudroad.hpp"
