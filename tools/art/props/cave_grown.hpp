// 滴水长出来的石头（石笋、石柱）的皮：石头的皮（cave_rock.hpp）之外，身上一圈圈细细的水纹、一绺一绺竖着的深浅、盘子面上淋得发白、断口上的年轮。
// 接在 cave_rock.hpp 后头包。用它的 .cpp 先写 grown(p, &on)；有断口的写 #define SNAPPED 和 snapped(p)（0 到 1，1 就是断口上）；
// 有躺倒了的写 #define LAID 和 upright(p, n)：答这一点没倒的时候在哪，朝向也转回去（纹是立着的时候长的，跟着一块倒）
#pragma once
#ifndef SNAPPED
static inline float snapped(v3 p) { return 0.0f; }
#endif
#ifndef LAID
static inline v3 upright(v3 p, v3& n) { return p; }
#endif
static float skin(v3 p) {
	float d = rock_face(p);
	if (d > 0.03f || d < -0.03f) return d;
	on_mite a{0, 0, 9, 1, 0, 0, 0};
	const float e = grown(p, &a);
	if (e > 0.02f || !a.i) return d;
	const float k = step01(0.020f, 0.008f, e), sn = snapped(p);
	v3 none = V(0, 1, 0); p = upright(p, none);
	float hole, line, ring = mite_rings(a.r, a.R, a.ang, a.i, &hole, &line);
	const float ca = std::cos(a.ang), sa = std::sin(a.ang), side = step01(0.80f, 0.95f, a.r / a.R);
	return d + k * (sn * (-0.0008f * ring + 0.0016f * line + 0.007f * hole + 0.0050f * chips(p * V(1.0f, 1.3f, 1.0f), 0.050f, 757))
		- (1.0f - sn) * side * (0.0013f * gn(V(ca * 2.0f, p.y * 62.0f + 2.0f * gn(p * 7.0f, 759), sa * 2.0f + a.i), 751) * step01(-0.10f, 0.35f, gn(p * V(2.2f, 5.0f, 2.2f), 760)) + 0.0022f * gn(V(ca * 5.0f + a.i, p.y * 4.0f, sa * 5.0f), 752))
		- (1.0f - sn) * 0.0035f * std::fmax(0.0f, 1.0f - worley(p * V(34.0f, 26.0f, 34.0f), 753).f1 * 1.5f) * step01(-0.05f, 0.30f, gn(p * V(3.0f, 4.5f, 3.0f), 754)));                // 溅起来的水点子结成的小疙瘩，一片有一片没有
}
static Paint paint(v3 p, v3 n, float flow, float ao, float cave, float edge) {
	Paint c = rock_coat(p, n, flow, ao, cave, edge);
	on_mite a{0, 0, 9, 1, 0, 0, 0};
	const float e = grown(p, &a);
	if (e > 0.03f || !a.i) return c;
	const float k = step01(0.030f, 0.010f, e), ca = std::cos(a.ang), sa = std::sin(a.ang), sn = snapped(p), foot = FOOT(p);
	p = upright(p, n);
	// 水从盘子沿上往下淌：一绺干净发白，两边沾着泥发暗；越靠近脚底越脏
	const float wash = gn(V(ca * 2.1f + a.i, p.y * 0.9f, sa * 2.1f), 755) + 0.55f * gn(V(ca * 6.5f + a.i, p.y * 1.9f, sa * 6.5f), 756), low = step01(0.0f, 0.55f, foot);
	v3 q = c.alb * (1.0f + 0.55f * wash) * mix(0.62f, 1.10f, low);
	q = q * mix(1.0f, 1.45f, step01(0.55f, 0.95f, n.y));                                                // 盘子面上天天淋着，结的是新的一层
	q = q * mix(1.0f, 0.62f, step01(-0.05f, -0.55f, n.y));                                               // 盘子底下淋不着，积着灰
	if (sn > 0.02f) {
		float hole, line, ring = mite_rings(a.r, a.R, a.ang, a.i, &hole, &line);
		q = mix(q, V(0.46f, 0.44f, 0.40f) * (1.0f + 0.30f * ring) * (1.0f - 0.60f * line) * (1.0f - 0.85f * hole) * (1.0f + 0.25f * gn(p * 7.0f, 758)), 0.9f * sn);
		c.rough = mix(c.rough, 0.80f, sn); c.damp *= 1.0f - 0.6f * sn;
	}
	c.alb = mix(c.alb, q, k);
	return c;
}
