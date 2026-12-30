// 灯照在它自己这件东西上的光：每个像素往火苗那一团看几眼，挡没挡住；再往四周看一圈，别处亮了弹回来的也算一回。glow.py 用，由 goods_end.hpp 包在最后。
#pragma once
static float fire_at(v3 o, v3 n, const float* f, int lamps, int take, float soft, uint32_t seed) {      // 一点从火苗那儿直接吃到多少
	float e = 0;
	for (int j = 0; j < take; j++) {
		const float* q = f + 3 * ((j * lamps / take + (int)(seed % (uint32_t)lamps)) % lamps); v3 l = V(q[0], q[1], q[2]) - o; float d = len(l); v3 u = l * (1.0f / std::fmax(d, 1e-4f)); float c = dot(n, u);
		if (c <= 0) continue;
		if (march(o, u, 0.002f, d - 0.006f, body, 0.0010f) < 0) e += c / (d * d + soft * soft);
	}
	return e / take;
}
// p 像素在哪、g 面朝哪（低面的）、m 细处朝哪（凹凸贴图的）、f 火苗里撒的几个点、rho 弹回来几成、reach 看多远、ground 地面多高（低于 -8 就是没有地）。out 每个像素两个数：直接照到的、弹回来的
extern "C" void fire_light(int n, const float* p, const float* g, const float* m, const float* f, int lamps, float soft, int rays, float rho, float reach, float ground, float* out) {
	#pragma omp parallel for schedule(dynamic, 128)
	for (int i = 0; i < n; i++) {
		v3 a = V(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]), b = norm(V(g[i * 3], g[i * 3 + 1], g[i * 3 + 2])), c = norm(V(m[i * 3], m[i * 3 + 1], m[i * 3 + 2])), o = a + b * (0.0025f + clampf(-body(a), 0.0f, 0.006f)); uint32_t seed = mixh(i * 7 + 3); float sum = 0;
		out[i * 2] = fire_at(o, c, f, lamps, lamps, soft, 0);
		v3 t = norm(std::fabs(b.y) < 0.9f ? cross(b, V(0, 1, 0)) : cross(b, V(1, 0, 0))), s = cross(b, t);
		for (int k = 0; k < rays; k++) {
			float u = (k + rnd(mixh(seed + k * 31))) / rays, w = 6.2831853f * std::fmod(k * 0.61803399f + rnd(seed), 1.0f), r = std::sqrt(u); v3 d = t * (r * std::cos(w)) + s * (r * std::sin(w)) + b * std::sqrt(std::max(0.0f, 1 - u)), q, h; float x = march(o, d, 0.003f, reach, body, 0.0012f);
			if (x > 0) { q = o + d * x; h = slope(body, q, 0.002f); if (dot(h, d) > 0) continue; } else if (ground > -8.0f && d.y < -0.02f && (x = (ground - o.y) / d.y) > 0 && x < 2.5f) { q = o + d * x; h = V(0, 1, 0); } else continue;
			sum += rho * fire_at(q + h * 0.003f, h, f, lamps, 2, soft, mixh(seed + k * 77));
		}
		out[i * 2 + 1] = sum / rays;
	}
}
