// 一块一块的石头：顶裂了的铺路石板、根里还抓着的墙石。放在 deadwood.hpp 后头用；里头把 h->mat 写成 2，颜色和细处就是那儿的石头。
#pragma once
struct paver { v3 c, u, n; float L, W, H; int seed; float torn; };                                  // 正中、长的方向、朝上的方向、长宽厚、断口在哪头（1 右，-1 左，0 没有断口；±2 照岩层错开）
static float flag(v3 p, const paver& s) {
	v3 e = p - s.c; const float big = 0.5f * (s.L + s.W + s.H); if (dot(e, e) > sqr(1.25f * big)) return len(e) - 1.1f * big;
	const v3 n = norm(s.n - s.u * dot(s.n, s.u)), w = cross(s.u, n); const float x = dot(e, s.u), y = dot(e, n), z = dot(e, w), k = s.seed * 1.7f, fat = sat((s.H - 0.08f) / 0.16f);
	auto side = [&](float along_, float half, float broken, int i) { return half + mix(0.012f, 0.030f, std::max(broken, 0.5f * fat)) * gn(V(along_ * 5.0f, k + y * 6.0f * fat, 2.0f * i), 861) + mix(0.005f, 0.016f, broken) * gn(V(along_ * 19.0f, k + y * 14.0f * fat, 2.0f * i), 862) + broken * (0.45f * y + 0.012f * gn(V(along_ * 11.0f, y * 30.0f, k), 863)); };
	const float R = s.torn > 0 ? 1.0f : 0.0f, Q = s.torn < 0 ? 1.0f : 0.0f, soft = mix(0.010f, 0.014f, fat);
	const bool beds = std::fabs(s.torn) > 1.5f;                                                      // torn 写 ±2：断口照岩层一层一层错开，有台阶，棱是硬的
	auto snap = [&]() {
		const float u = (y + 0.5f * s.H) / 0.036f + 0.30f * gn(V(z * 7.0f, k, 4.0f), 868), b = std::floor(u);
		auto off = [&](float j) { return 0.5f * s.L + 0.052f * (rnd1((int)j + 21, s.seed) - 0.5f) + 0.040f * gn(V(z * 4.6f, j * 3.7f, k), 869) + 0.010f * gn(V(z * 21.0f, j * 3.7f, k), 870); };
		return mix(off(b), off(b + 1.0f), step01(0.84f, 1.0f, u - b));
	};
	float d = beds ? smax(x - (R > 0 ? snap() : side(z, 0.5f * s.L, 0, 0)), -x - (Q > 0 ? snap() : side(z, 0.5f * s.L, 0, 1)), 0.004f) : smax(x - side(z, 0.5f * s.L, R, 0), -x - side(z, 0.5f * s.L, Q, 1), soft); d = smax(d, smax(z - side(x, 0.5f * s.W, 0, 2), -z - side(x, 0.5f * s.W, 0, 3), soft), mix(0.022f, 0.018f, fat));
	{ const float sx = s.torn > 0 ? -1.0f : 1.0f, a = 0.62f + 0.3f * rnd1(1, s.seed); d = smax(d, (sx * x * std::cos(a) + z * std::sin(a)) - (0.5f * s.L * std::cos(a) + 0.5f * s.W * std::sin(a)) * (0.86f + 0.06f * rnd1(5, s.seed)), 0.02f); }      // 磕掉的角
	if (fat > 0) for (int i = 0; i < 9; i++) {                                                       // 厚的是劈出来的：九个歪着的断面，有的只削掉一点棱，有的吃进去一大块
		const float a = 6.283f * (i + rnd1(i + 7, s.seed)) / 9.0f * 2.0f, b = (i % 3 - 1) * (0.35f + 0.6f * rnd1(i + 11, s.seed)); const v3 o = norm(V(std::cos(a) / s.L, b / s.H, std::sin(a) / s.W));
		const float reach = 0.5f * (s.L * std::fabs(o.x) + s.H * std::fabs(o.y) + s.W * std::fabs(o.z)); d = smax(d, (x * o.x + y * o.y + z * o.z) - reach * (0.70f + 0.22f * rnd1(i + 15, s.seed)) - 0.010f * gn(V(x, y, z) * 9.0f + V(k, i, 0), 867), 0.009f);
	}
	const float top = y - 0.5f * s.H - mix(0.006f, 0.020f, fat) * gn(V(x * 5.0f, k, z * 5.0f), 864) - 0.0025f * gn(V(x * 21.0f, k, z * 21.0f), 865), bot = -y - 0.5f * s.H - 0.014f * gn(V(x * 6.0f, k + 3.0f, z * 6.0f), 866);
	d = smax(d, top, mix(0.018f, 0.014f, fat)); d = smax(d, bot, mix(0.006f, 0.012f, fat)); return d * 0.86f;
}
