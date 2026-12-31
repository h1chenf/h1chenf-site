// 井壁·渗水的一截：当中一层软石头让水横着蚀进去一道，齐胸高，绕着井壁转了大半圈；水从里头渗出来，翻过槽沿，在后墙当中结了一片流石，盖住了底下的凿子印。
// 井是人挖的，这一片是后来几百年里自己长出来的。
#include "core.hpp"
static const box BOX = {{-4.20f, -0.16f, -3.30f}, {4.20f, 5.80f, 1.90f}};
#define OFF 2.0f
#define LIFTS 0.0f, 0.70f, 1.66f, 2.72f, 3.30f, 4.36f, 5.00f
#define BEDS {1.12f, false, 0.14f, -0.16f, 0.0f, 0.34f, 0.16f, 0.20f}, {2.36f, false, 0.36f, 0.14f, -0.26f, 0.20f, -0.20f, 0.0f}, {2.52f, true, 0.00f, 0.40f, 0.0f, -0.10f, 0.30f, 0.0f}, {2.86f, true, -0.24f, 0.66f, 0.0f, -0.30f, 0.52f, 0.0f}, \
	{3.90f, false, 0.24f, -0.28f, 0.34f, 0.32f, 0.22f, -0.28f}, {3.96f, true, 0.02f, 0.10f, 0.0f, 0.00f, 0.24f, 0.0f}, {9.0f, false, 0.32f, 0.26f, -0.18f, 0.14f, -0.08f, 0.12f}
// 让水蚀进去的那一道：上沿利、下沿缓，有深有浅，往左越来越浅
#define WIDE(y, side) (side < 0 ? 0.40f * step01(2.40f, 2.52f, y) * step01(3.02f, 2.88f, y) : 0.46f * step01(2.30f, 2.48f, y) * step01(2.96f, 2.86f, y) + 0.20f * step01(3.96f, 4.06f, y) * step01(5.0f, 4.5f, y))
#include "cave_tier.hpp"
static float slot(float s, float y);
#define HOLES(s, y) slot(s, y)
static float flow_(v3 p, on_mite* at = nullptr);
#define GROWN(p) flow_(p)
#define MORE(p, d) smin(d, flow_(p), 0.022f)
static float runs_to(float s);
#define SEEP(s, y) (0.55f * step01(2.75f, 2.55f, y) * step01(runs_to(s), runs_to(s) + 0.9f, y) * step01(-2.0f, -1.1f, s) * step01(1.7f, 0.8f, s) + 0.25f * step01(2.9f, 2.6f, y))
#define CRACKS {norm(V(0.94f, 0.20f, 0.2f)), 0.62f, 0.06f, 0.8f, 146}
#define OVER_SKIN(p, old) over_skin(p, old)
#define OVER_PAINT(c, p, n, ao, edge) over_paint(c, p, n, ao, edge)
static float over_skin(v3 p, float old);
static void over_paint(struct Paint& c, v3 p, v3 n, float ao, float edge);
#include "well.hpp"
static float slot(float s, float y) {
	const float u = s + 0.3f, mid = 2.70f + 0.05f * gn(V(u * 1.1f, 0.4f, 0.3f), 381) - 0.03f * u, up = 0.15f + 0.05f * gn(V(u * 1.7f, 0.4f, 1.3f), 382), dn = 0.26f + 0.08f * gn(V(u * 1.3f, 0.4f, 2.3f), 383), e = y - mid;
	const float deep = 0.34f * mix(0.25f, 1.0f, step01(-3.2f, -0.4f, s)) * (0.75f + 0.55f * gn(V(u * 1.9f, 0.4f, 3.3f), 384));
	return deep * (e > 0 ? step01(up, up * 0.45f, e) : std::sqrt(sat(1.0f + e / dn))) - 0.030f * bell(e + 0.07f, 0.030f) * step01(-0.1f, 0.2f, gn(V(u * 2.4f, y * 3.0f, 0.3f), 385));          // 槽里夹着一片硬的，没蚀掉
}
// 流石：从横槽里漫出来，翻过槽的下沿往下铺。左边一层短的压在一层长的上头，右边单独淌下来窄窄一绺；短的那层沿是断的，长短不齐，底下垂着尖；长的那两绺没有沿，越往下越薄，往两旁化进墙里
static float runs_to(float s) { return 0.75f - 1.5f * step01(-0.02f, 0.30f, gn(V(s * 2.6f, 0.3f, 4.1f), 987)); }          // 水往下洇到多低：多数到膝盖高就干了，有几道一直淌到台子后头
struct tier_ { float top, rim, r0, r1, s, wide, out; int flutes; float tilt; };      // 顶、沿多高，顶上和沿上多粗，正中在哪，左右、往外各撑几成
static const tier_ T[] = {{2.74f, 1.92f, 0.14f, 0.50f, -0.70f, 1.10f, 1.00f, 11, 0.34f}, {2.30f, 1.12f, 0.18f, 0.76f, -0.26f, 1.20f, 0.72f, 14, -0.22f}, {2.70f, 1.46f, 0.08f, 0.27f, 0.98f, 1.00f, 0.95f, 8, 0.30f}};
static float flow_(v3 p, on_mite* at) {
	if (at) *at = {0, 0, 9, 1, 0, 0, 0};
	if (p.y > 3.0f || p.y < -0.10f) return 0.5f;
	const spot q = inner(p); float d = 0.5f;
	for (int i = 0; i < 3; i++) {
		const tier_& b = T[i];
		// 底下没有一道沿：过了 rim 就一边往两旁铺开、一边薄下去，化进墙里。有一道齐齐的下边，远看就是墙上晾着一条毛巾（主美）
		const bool melts = true; const float hem = b.rim + b.tilt * (q.s - b.s) + 0.20f * gn(V(q.s * 2.4f, i * 2.1f, 0.4f), 984) + 0.06f * gn(V(q.s * 8.0f, i * 2.1f, 0.4f), 985);
		const float run = (hem + (i ? 0.62f : 0.40f) - p.y) / ((i ? 1.18f : 0.74f) + (i ? 0.30f : 0.16f) * gn(V(q.s * 3.1f, i * 1.7f, 1.4f), 986)), low = melts ? sat(run) : 0.0f, thin_out = low * low * (3.0f - 2.0f * low);
		// 薄到底以后再一点一点沉进墙里，有的绺早、有的绺晚：一刀切在一个高度上，墙上就多一道横线
		const float gone = std::fmax(step01(0.90f, 1.35f, run + 0.42f * gn(V(q.s * 2.2f, i * 1.3f, 6.1f), 988) + 0.18f * gn(V(q.s * 7.5f, i * 1.3f, 6.1f), 989)), step01(0.24f, 0.03f, p.y));
		const float wide = b.wide * (1.0f + 0.70f * low * low * (1.6f - 0.6f * low)), out = mix(b.out * (melts ? mix(1.0f, 0.72f, step01(b.top - 0.3f, hem + 0.5f, p.y)) : 1.0f), mix(0.085f, 0.036f, gone) / b.r1, thin_out);
		const float es = (q.s - b.s) / wide, ez = (0.10f - q.d) / out, r = std::sqrt(es * es + ez * ez), k = std::fmin(wide, out) * 0.75f;
		const float far = std::fmax(r - 1.35f * b.r1, b.rim - (melts ? 1.6f : 0.62f) - p.y); if (far > 0.10f) { d = std::fmin(d, far * 0.7f * std::fmin(1.0f, out + 0.3f)); continue; }
		const float a = std::atan2(ez, es), ca = std::cos(a), sa = std::sin(a); const int M = b.flutes, s = 971 + i;
		const float w = a * M / 6.2831853f + 1.20f * gn(V(ca * 2.4f, p.y * 0.8f + i * 3.0f, sa * 2.4f), 975) + 0.28f * gn(V(ca * 5.0f, p.y * 2.8f + i * 3.0f, sa * 5.0f), 976) + rnd1(i, 977);
		float bowl; int j; const float groove = flute(w, M, s, &bowl, &j) * 0.92f * 6.2831853f * b.r1 / M * (1.0f - 0.85f * thin_out), luck = rnd1(j, s + 10);
		// 垂下来的尖：多数只冒个头，几根长的；有的断了，露个平茬
		const bool snapped_ = i == 1 && rnd1(j, s + 11) < 0.30f; const float thin_ = std::pow(std::fmax(1.0f - bowl, 0.0f), i == 1 ? 3.0f : 2.2f);
		const float tooth = i != 1 ? 0.16f * luck : snapped_ ? 0.14f : luck < 0.40f ? 0.04f : luck < 0.65f ? 0.18f : luck < 0.85f ? 0.36f : 0.56f, rib = snapped_ ? std::fmin(1.0f, 2.6f * thin_) : thin_;
		const float end = b.rim + b.tilt * es + 0.24f * gn(V(ca * 2.2f, i * 2.1f, sa * 2.2f), 978) + 0.10f * gn(V(ca * 6.0f, i * 2.1f, sa * 6.0f), 982) - tooth * rib, up = melts ? 0.6f * (1.0f - low) + 0.2f : p.y - end, v = sat((b.top - p.y) / (b.top - b.rim));
		const float bank = 0.026f * strata(p.y + 0.08f * gn(V(ca * 2.0f, 0.2f, sa * 2.0f + i), 980), V(ca * 2.0f, 0, sa * 2.0f), 0.21f, 981 + i, 0.8f);
		const float R = mix(b.r0, b.r1, std::pow(v, 0.62f)) * (1.0f + 0.075f * gn(V(ca * 2.0f, p.y * 1.5f, sa * 2.0f + i), 979)) + bank - groove - (melts ? 0.0f : 0.07f * step01(0.34f, -0.02f, up));
		float e = melts ? (r - R) * k : smax((r - R) * k, -up * 0.72f, 0.014f);
		for (int c = 0; c < 3; c++) {                                                // 沿上崩过几个口
			if (melts || rnd1(c, s + 20) < 0.35f) continue;
			const float h = 0.35f + 2.4f * rnd1(c, s + 21), ny = -mix(0.6f, 1.3f, rnd1(c, s + 23)), l = 1.0f / std::sqrt(1.0f + ny * ny);
			e = smax(e, (es * std::cos(h) + ez * std::sin(h) + ny * (p.y - b.rim - b.tilt * es - 0.24f) - b.r1 * mix(0.86f, 1.02f, rnd1(c, s + 22)) + 0.05f * facets(p, 0.26f, 983)) * l * k, 0.006f);
		}
		if (at && e < d) *at = {60 + i, sat(up), r, R, a, b.s, 0};
		d = smin(d, e, 0.028f);
	}
	return d;
}
// 流石的皮：跟凿过的墙是两样东西。没有凿子印，没有裂缝；水一层一层漫下来，结出一棱一棱横着的浅波，竖沟里头湿、发黑，坎沿上发白
static float on_flow(v3 p, on_mite* a) { const float e = flow_(p, a); return a->i ? step01(0.034f, 0.012f, e) : 0.0f; }
static inline float steps_(v3 p, const on_mite& a) {
	const float ca = std::cos(a.ang), sa = std::sin(a.ang), y = p.y + 0.030f * gn(V(ca * 5.0f + a.i, p.y * 1.6f, sa * 5.0f), 971) + 0.008f * gn(V(ca * 16.0f + a.i, p.y * 6.0f, sa * 16.0f), 972);
	return (0.80f * gn(V(ca * 2.2f, y * 21.0f, sa * 2.2f + a.i), 973) + 0.50f * gn(V(ca * 3.6f, y * 54.0f, sa * 3.6f + a.i), 975)) * step01(-0.22f, 0.22f, gn(V(ca * 3.0f, p.y * 1.7f, sa * 3.0f + a.i), 974));
}
static float over_skin(v3 p, float old) {
	on_mite a; const float k = on_flow(p, &a); if (k < 0.01f) return old;
	v3 m = G.up(p, 0.045f), q = turned(p, m); const float ca = std::cos(a.ang), sa = std::sin(a.ang);
	return mix(old, body(p) - 0.40f * FINE().high(q, m, 0) - 0.0055f * steps_(p, a) - 0.0085f * gn(V(ca * 13.0f, p.y * 0.9f, sa * 13.0f + a.i), 976) - 0.0035f * gn(V(ca * 33.0f, p.y * 2.4f, sa * 33.0f + a.i), 970), k);
}
static void over_paint(Paint& c, v3 p, v3 n, float ao, float edge) {
	on_mite a; const float k = on_flow(p, &a); if (k < 0.01f) return;
	v3 m = G.up(p, 0.045f), q = turned(p, m); const float ca = std::cos(a.ang), sa = std::sin(a.ang);
	const float run = gn(V(ca * 7.0f + a.i, p.y * 0.55f, sa * 7.0f), 977) + 0.6f * gn(V(ca * 19.0f + a.i, p.y * 1.1f, sa * 19.0f), 978), big = gn(V(ca * 1.7f, p.y * 0.9f, sa * 1.7f + a.i), 979);
	const float wet = step01(-0.20f, 0.45f, run + 0.7f * big + 0.35f * (0.6f - ao));                       // 还淌着水的那几绺：黑，亮
	float t = 0.140f * std::pow(FINE().tone(q, m, 0), 0.75f) * (1.0f + 0.35f * big + 0.40f * steps_(p, a)) * mix(0.42f, 1.0f, step01(0.10f, 0.75f, ao)) * (1.0f + 0.55f * edge);
	t *= mix(1.0f, 0.30f, wet) * mix(1.0f, 1.22f, step01(0.25f, 0.75f, n.y)) * mix(1.0f, 0.50f, step01(-0.15f, -0.65f, n.y)) * mix(0.62f, 1.0f, step01(0.0f, 0.30f, a.t * 1.8f));
	c.alb = mix(c.alb, V(1.02f, 1.0f, 0.95f) * clampf(t, 0.02f, 0.75f), k);
	c.rough = mix(c.rough, clampf(mix(0.82f, 0.44f, wet) + 0.3f * FINE().rough(q, m, 0), 0.24f, 1.0f), k);
	c.damp = mix(c.damp, sat(0.25f + 0.75f * wet), k);
}
