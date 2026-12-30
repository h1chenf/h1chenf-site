// 泥路捌：坎当中塌了一个口子。土从里头坐下来，摊成一面往外的软坡，坡上歪着几坨带草皮的土，雨水在上头划了几道细沟；两边断口上的草皮还探着。
// 谁做的：没人动过，是底下那层胶泥泡软了，托不住上头。怎么坏的：先裂一道弯缝，一坨一坨往下坐，再往前栽；后来每下一场雨就再带下来一点。
// 影子：平平的路沿到当中忽然没了，一个弯弯的豁口，里头一面坡，坡上三两坨歪着的黑土，顶上那一片朝着天。
#include "core.hpp"
#include "block.hpp"
#define DIRT(x) 1.0f
#define PLUG 0.0f
#define GULLY 0.9f
#define NICKS 0
#define SOIL_STONES 0.0f
#define MELT 1
static const float LEN = 4.0f, RISE = 0.0f, R0 = 0.0f, R1 = 1.0f;
static const box BOX = {{-0.44f, -0.80f, -1.16f}, {4.04f, 0.14f, 2.06f}};
static const int VAR = 45;
static const float CELL = 0.0060f;
#define MUD_RUT(x) (1.0f - 0.75f * step01(1.0f, 1.5f, x) * step01(3.1f, 2.6f, x))
#define MUD_BITE(p, y) (-0.62f * step01(1.02f, 1.30f, (p).x + 0.06f * gn(V(0.5f, y * 3.0f, 0.5f), 4501)) * step01(3.06f, 2.78f, (p).x + 0.06f * gn(V(1.5f, y * 3.0f, 0.5f), 4501)))
#define MUD_LIP {{0.00f, 0.000f, 0.00f, 0.125f}, {0.22f, -0.034f, -0.02f, 0.150f}, {0.46f, 0.026f, 0.01f, 0.085f}, {0.74f, -0.028f, -0.03f, 0.175f}, {1.12f, 0.040f, 0.04f, 0.070f}, {1.34f, 0.000f, 0.00f, 0.060f}, {2.74f, 0.036f, 0.03f, 0.070f}, {2.96f, -0.038f, -0.05f, 0.190f}, {3.30f, 0.030f, 0.02f, 0.080f}, {3.52f, -0.020f, 0.00f, 0.140f}, {3.80f, 0.000f, 0.00f, 0.125f}}
#define SPARE(p) ((p).z > 0.35f && (p).x > 1.0f && (p).x < 3.1f ? 0.42f : step01(0.05f, 0.45f, (p).x) * step01(LEN - 0.05f, LEN - 0.45f, (p).x))
static const slab S[] = {{0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};
static const int N = 0, FRONT = 0;
static const block BLOCK[] = {
	{V(1.330f, -0.560f, 1.420f), V(0.100f, 0.060f, 0.078f),  0.400f,  0.120f, 0.150f,  4501, 0.88f, 2, 0, 0.70f, 0, 0, 0, 0},
	{V(2.930f, -0.590f, 1.440f), V(0.120f, 0.066f, 0.090f), -0.300f,  0.150f, -0.120f, 4502, 0.88f, 2, 0, 0.66f, 0, 0, 0, 0},
	{V(2.060f, -0.560f, 1.420f), V(0.056f, 0.036f, 0.046f),  0.200f,  0.300f, 0.080f,  4504, 0.90f, 2, 0, 0.76f, 0, 0, 0, 0},
	{V(0.640f, -0.640f, 1.240f), V(0.066f, 0.042f, 0.054f), -0.500f,  0.100f, 0.100f,  4505, 0.90f, 1, 0, 0.62f, 0, 0, 0, 0},
	{V(3.420f, -0.340f, 0.900f), V(0.080f, 0.050f, 0.066f),  0.100f,  0.050f, -0.080f, 4506, 0.90f, 2, 0, 0.58f, 0, 0, 0, 0},
};
static const int NB = sizeof(BLOCK) / sizeof(BLOCK[0]);
static float dig(v3) { return 0.0f; }
// 雨水划的细沟：从豁口里头往下，越往下越宽，两道并成一道
static float rill(float x, float z) {
	float d = 0.0f; const float s = step01(0.55f, 0.85f, z) * step01(1.75f, 1.45f, z);
	for (int k = 0; k < 4; k++) {
		const float top[4] = {1.62f, 2.02f, 2.30f, 2.64f}, low[4] = {1.80f, 1.80f, 2.56f, 2.56f}, xr = mix(top[k], low[k], step01(0.60f, 1.30f, z)) + 0.055f * gn(V(z * 3.3f, k * 3.1f, 0.5f), 4531) + 0.018f * gn(V(z * 10.0f, k * 3.1f, 0.5f), 4532), w = 0.020f + 0.030f * sat((z - 0.5f) / 1.0f);
		d = std::fmax(d, (0.020f + 0.014f * rnd1(k, 4533)) * step01(1.6f, 0.5f, std::fabs(x - xr) / w));
	}
	return d * s;
}
static float slope_(float x, float z) {                                     // 坡面多高：上陡下缓，坡脚摊开
	const float s = sat((z + 0.07f * gn(V(x * 1.7f, 0.5f, 0.5f), 4522) - 0.40f) / 1.16f);
	return -0.062f - 0.600f * (1.0f - std::pow(1.0f - s, 1.45f)) + 0.030f * gn(V(x * 2.4f, 0.5f, z * 2.4f), 4523) + 0.016f * gn(V(x * 6.0f, 0.5f, z * 6.0f), 4524) - rill(x, z);
}
static float cut(v3 p) {
	if (p.x < 0.8f || p.x > 3.3f || p.z < 0.25f) return 9.0f;
	const float z = p.z, w = 0.045f * gn(p * V(2.6f, 2.0f, 2.6f), 4525) + 0.018f * facets(p, 0.12f, 4526), h = p.y - slope_(p.x, z);
	const float bow = 0.55f * sqr((p.x - 2.06f) / 0.95f);                      // 口子往里弯：当中退得最深
	const float side = std::fmax(1.24f - 0.10f * z - p.x - 0.42f * h, p.x - 2.86f - 0.12f * z - 0.34f * h) + w + 0.028f * step01(-0.150f, -0.095f, p.y);
	return smax(smax(-h * 0.88f, side * 0.92f, 0.045f), (0.30f + 0.36f * std::fmin(bow, 1.0f) - z) * 0.75f + 0.6f * w - 0.10f * std::fmax(-0.06f - p.y, 0.0f), 0.035f);
}
// 坐下来的几坨带草皮的土：往前栽着，顶上那一片歪向镜头、歪向右边，正好接着光（往后仰的话，镜头平着看只剩一堵黑）
struct sod_ { v3 at, half; float yaw, pitch, roll; };
static const sod_ SOD[] = {
	{{1.600f, -0.245f, 0.740f}, {0.225f, 0.075f, 0.125f},  0.26f,  0.42f, -0.20f},
	{{2.480f, -0.350f, 0.880f}, {0.160f, 0.066f, 0.110f}, -0.30f,  0.34f, -0.34f},
	{{2.020f, -0.560f, 1.270f}, {0.125f, 0.056f, 0.095f},  0.62f,  0.30f, -0.26f},
	{{2.690f, -0.625f, 1.420f}, {0.085f, 0.050f, 0.070f},  1.10f,  0.10f, -0.20f},
	{{1.490f, -0.640f, 1.520f}, {0.070f, 0.046f, 0.060f}, -0.60f,  0.20f, -0.24f},
	{{2.250f, -0.655f, 1.640f}, {0.052f, 0.036f, 0.046f},  0.30f,  0.05f, -0.10f}};
static float sods(v3 p) {
	float d = 0.12f; if (p.x < 1.2f || p.x > 3.0f || p.z < 0.45f) return d;
	for (const sod_& c : SOD) {
		const v3 g = p - c.at; const float R = len(c.half); if (len(g) - R > d) continue;
		const v3 e = into(g, c.yaw, c.pitch, c.roll), u = e + V(gn(p * 6.0f, 4541), 0.6f * gn(p * 6.0f, 4542), gn(p * 6.0f, 4543)) * (0.17f * R);
		const float down = 0.12f * std::fmax(c.half.y - e.y, 0.0f);                                           // 底下比顶上大，边上酥下去
		d = std::fmin(d, smax(smax(std::fabs(u.x) - c.half.x - down, std::fabs(u.z) - c.half.z - down, 0.045f), u.y - c.half.y + 0.14f * sqr(u.x) / c.half.x, 0.022f) + 0.018f * facets(p, 0.085f, 4544) + 0.008f * gn(p * 17.0f, 4545));
	}
	return d;
}
#define MUD_BLACK(p) step01(0.030f, 0.012f, sods(p))
static float fallen_mud(v3 p);
static float extra(v3 p, int* k) { *k = 2; const float d = sods(p); return p.y < -0.32f && p.z > 0.8f && (p.x < 1.1f || p.x > 2.95f) ? std::fmin(d, fallen_mud(p)) : d; }
#define BOTTOM_AT(p) ((p).x < 0.90f || (p).x > 3.20f ? -0.25f - 0.154f * ((p).z + 1.1f) : -0.40f - 0.165f * ((p).z + 1.1f))
#include "way.hpp"
#include "dirt.hpp"
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { const float w = hand(p.x); return w <= 0 ? G.at(p) : mix(G.at(p), G.at(p - V(LEN, RISE, 0)), w); }
static float walk(v3 p);
static float foot_worn(v3 p) { return bell(p.z - 0.05f, 0.24f); }
static float FRESH(v3) { return 0.0f; }
#define FOOT(p) ((p).y + 0.66f)
static const float LOW = 0.05f;
static const inkline INK[] = {{0, 0, 0, 0, 0, 0}};
static float extra_skin(v3, float d, int) { return d; }
static Paint extra_paint(v3, v3, float, float, float, int) { return {V(0.1f, 0.1f, 0.1f), 0.9f, 0.5f}; }
#include "dirtskin.hpp"
#include "stonework.hpp"
static float walk(v3 p) { return AT.kind == 3 ? -0.5f : p.y - mud_top(p); }
extern "C" void grid_limb(float ox, float oy, float oz, float h, int nx, int ny, int nz, float* out) {
	#pragma omp parallel for schedule(dynamic, 2)
	for (int k = 0; k < nz; k++) for (int j = 0; j < ny; j++) for (int i = 0; i < nx; i++) {
		v3 p = V(ox + i * h, oy + j * h, oz + k * h);
		out[((size_t)k * ny + j) * nx + i] = std::fmax(filled(p), BOTTOM_AT(p) - p.y);
	}
}
