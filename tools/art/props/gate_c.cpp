// 出城门洞右边退进雾里的三层山：前脸在 z -4.9、-9、-18，右沿一层比一层往右（村里 x -31.9、-27.9、-22.5，再右边是枯井和头一座空房，不许压过去）。
// 跟前头那座是同一片石灰岩，石层一样往右下斜二十二度；每一层只有右沿那条折线和几道大棱要紧，隔着雾看。原点在村里 x -30.5、路面、路中线。
#include "core.hpp"
#define AT 13.0f
#define FLOOR_Y -1.4f
static const box BOX = {{-8.6f, -1.5f, -22.4f}, {8.8f, 16.4f, -4.2f}};
#include "cliff.hpp"
#include "scan.hpp"

static inline v3 W(v3 p) { return V(p.x + AT, p.y, p.z); }
static const float SD = 0.3746f, CD = 0.9272f;
static const v3 LAY = norm(V(SD, CD, 0.06f));
static float bed(v3 p) { const v3 w = W(p); return SD * w.x + CD * w.y + 0.10f * gn(w * 0.4f, 71) + 0.03f * gn(w * 1.7f, 72); }
// 右沿：陡面接窄台，一折一折往上收（白墙房子那条的黑影子里量的）
static const float E2[][2] = {{4.4f, -3.0f}, {11.4f, -3.0f}, {11.4f, 0.0f}, {11.25f, 1.2f}, {11.0f, 2.2f}, {11.2f, 4.2f}, {10.1f, 6.4f}, {10.3f, 8.6f}, {9.4f, 10.8f}, {9.6f, 13.5f}, {8.9f, 16.0f}, {8.7f, 19.0f}, {4.4f, 19.0f}};
static const float E3[][2] = {{5.2f, -3.0f}, {15.2f, -3.0f}, {15.0f, 0.0f}, {14.6f, 1.0f}, {13.8f, 2.6f}, {13.3f, 5.0f}, {12.2f, 7.0f}, {11.8f, 9.4f}, {10.9f, 11.0f}, {10.8f, 13.5f}, {9.9f, 15.4f}, {5.2f, 16.0f}};
static const float E4[][2] = {{6.4f, -3.0f}, {20.4f, -3.0f}, {20.2f, 0.0f}, {19.7f, 1.4f}, {18.8f, 3.0f}, {17.9f, 4.8f}, {16.6f, 5.6f}, {15.0f, 8.0f}, {13.4f, 8.6f}, {12.6f, 13.5f}, {10.2f, 14.6f}, {6.4f, 15.0f}};
struct fold_ { const float (*e)[2]; int n; float z, back, size; int seed; };            // 右沿、前脸在哪、多厚、断口多大
static const fold_ R_[] = { {E2, 13, -4.9f, 2.6f, 0.80f, 11}, {E3, 12, -9.0f, 3.2f, 1.0f, 31}, {E4, 12, -18.0f, 4.0f, 1.5f, 51} };
static float base(v3 p) {
	const v3 o = W(p), w = warped(o, 5.0f, 0.10f, 1); const float s = SD * w.x + CD * w.y + 40.0f; float d = 9;
	for (const fold_& r : R_) {
		if (w.z > r.z + 2.0f) { d = std::fmin(d, w.z - r.z - 1.2f); continue; }
		const float k = r.size, torn = step01(-0.05f, 0.25f, gn(V(w.x * 0.1f, s * 0.35f, (float)r.seed), 19));
		const float a = k * (0.80f * (notches(s, 2.3f * k, r.seed) - 0.5f) + mix(0.20f, 0.52f, torn) * (notches(s + 0.3f * gn(V(w.x * 0.2f, s * 0.6f, 1.0f), 17), 0.72f * k, r.seed + 1) - 0.5f) + 0.12f * torn * (notches(s, 0.30f * k, r.seed + 2) - 0.5f));                    // 一折一折断的，不许滑成一条弯线
		// 前脸：几道竖着的大棱往右后歪，朝右的半边窄；一层一层进出
		const float u = w.x + 0.32f * w.y, rib = notches(u + 40.0f, 2.7f * k, r.seed + 3), lay = notches(s, 1.5f * k, r.seed + 4);
		const float front = w.z - r.z - k * (1.10f * (rib - 0.62f) + 0.42f * (lay - 0.5f));
		d = std::fmin(d, smax(smax(poly_d(w.x + a, w.y - 0.3f * a, r.e, r.n), front, 0.05f), r.z - r.back - w.z, 0.05f));
	}
	return d * 0.85f;
}
static float fresh(v3 p) { return 0.0f; }
static float zone(v3 p) { const v3 w = W(p); return 0.15f + 0.85f * step01(0.0f, 0.25f, gn(V(w.x * 0.3f, w.y * 0.05f, w.z * 0.2f), 87)); }
#define LULL(p) V(0.18f, 0.18f, 1.0f)
#include "crag.hpp"
static const crag& MAIN() { static const crag c("coastal_cliff_02", 7.0f, V(16.0f, 5.0f, 0), V(14.0f, 5.0f, 0), V(17.0f, 4.6f, 0), 6.0f, 14.0f, 2.2f, 0.60f, 0.34f); return c; }
extern "C" void prepare() {
	SHUT = 0.27f; EDGE = 0.0f; SLIM = 0.34f;
	hew(BOX, {0.10f, 0.043f, 2.4f, 45, 0.0032f, 0.27f, 4.0f}, base, [](v3 p, v3 n) { return (n.y > -0.25f ? 1.0f : 0.0f) * zone(p); });
}
// ==== 往下只管细处和颜色，改了不用重新淋雨 ====
static float body(v3 p) { return G.at(p); }
static const coat& FINE() { static const coat c("rock_face_03", 0.8f, 1.0f, 75.0f, 0.5f, 0.4f, 0.8f, 0.3f); return c; }
static const float TONE = 0.80f;
static float lip(v3 p) { return 99.0f; }
static float wetfoot(v3 p) { return 0.0f; }
static float tint(v3 p) {                                    // 隔着雾：朝右的半边画浅、朝左的画深，层理压几道深线
	const v3 n = MID.up(p, 0.25f); const float s = bed(p) + 40.0f, f = s / 1.5f - std::floor(s / 1.5f);
	return (1.0f + 0.70f * step01(0.10f, 0.65f, n.x) - 0.40f * step01(0.10f, 0.65f, -n.x)) * (1.0f - 0.45f * step01(0.12f, 0.02f, std::fabs(f - 0.88f))) * mix(0.55f, 1.0f, step01(-0.5f, 0.3f, jut(G, p, 0.6f)));
}
#define SHADE(p) tint(p)
#include "hide.hpp"
#include "kernels.hpp"
#include "peek.hpp"
