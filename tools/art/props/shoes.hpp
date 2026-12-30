// 旧鞋：短靴、长靴、矮帮鞋、只剩鞋底的。放在 case.hpp、posts.hpp 后头包。一只鞋自己的坐标（占脚长几成）：x 往鞋尖，y 往上，鞋底在 0，z 横着。
// 料号：OWN 里 60 到 69 是皮，每只鞋占两个号（帮、底）。q.t 顺着脚长（脚跟 0），q.a 往上，q.b 横着。
#pragma once
// 左脚的鞋底，从上往下看、鞋尖朝右：脚弓在右手边（z 正）。数都是占脚长的几成
static outline foot_print() {
	const float P[][2] = {{0.000f, 0.000f}, {0.012f, 0.062f}, {0.060f, 0.106f}, {0.140f, 0.122f}, {0.230f, 0.112f}, {0.330f, 0.088f}, {0.430f, 0.078f}, {0.530f, 0.092f}, {0.620f, 0.128f}, {0.710f, 0.156f}, {0.800f, 0.160f}, {0.885f, 0.140f}, {0.955f, 0.098f}, {0.995f, 0.038f}, {0.990f, -0.020f}, {0.945f, -0.082f}, {0.870f, -0.128f}, {0.780f, -0.158f}, {0.680f, -0.164f}, {0.570f, -0.148f}, {0.450f, -0.126f}, {0.330f, -0.116f}, {0.210f, -0.120f}, {0.110f, -0.114f}, {0.040f, -0.082f}, {0.006f, -0.036f}};
	std::vector<v3> k; for (auto& q : P) k.push_back(V(q[0], q[1], 0)); outline o; o.q = lay(k, 0, 0, 1, 0, true, 2).q; o.q.pop_back(); return o;
}
static const outline FOOT = foot_print();
struct shoe {
	v3 o; float yaw, roll;               // 挂着的那一点在世界里的哪儿；怎么转（roll 正 = 鞋尖往下栽）
	v3 grip;                             // 拎着鞋的哪儿（占脚长几成）
	float L, top, slope, fat;            // 脚长、帮多高、帮口前头比后头高几成、多胖
	float gape, sag; int id;             // 鞋底张嘴多大、靴筒瘪下去几成
	bool sole_only; float tongue;        // 只剩鞋底；鞋舌伸出来多长
};
static inline v3 in_shoe(v3 p, const shoe& s) { v3 q = roty(p - s.o, s.yaw); float c = std::cos(s.roll), n = std::sin(s.roll); q = V(c * q.x - n * q.y, n * q.x + c * q.y, q.z); return q * (1.0f / s.L) + s.grip; }
static inline v3 of_shoe(v3 u, const shoe& s) { v3 q = (u - s.grip) * s.L; float c = std::cos(s.roll), n = std::sin(s.roll); q = V(c * q.x + n * q.y, -n * q.x + c * q.y, q.z); return roty(q, -s.yaw) + s.o; }
static float upper(v3 u, const shoe& s, float in) {                                              // 鞋帮外头那层皮，in 往里缩多少
	const float F = s.fat; v3 g = V(u.x, u.y, u.z / F); const float T = s.top;
	float d = seg(g, V(0.170f, 0.200f, 0), V(0.300f, 0.235f, 0), 0.165f - in, 0.175f - in);
	d = smin(d, seg(g, V(0.300f, 0.235f, 0), V(0.620f, 0.150f, 0), 0.175f - in, 0.125f - in), 0.06f);
	d = smin(d, seg(g, V(0.620f, 0.150f, 0), V(0.885f, 0.114f, 0), 0.125f - in, 0.100f - in), 0.05f);
	const float A = std::fmin(T, 0.48f); d = smin(d, seg(g, V(0.195f, 0.240f, 0), V(0.205f, A, 0), 0.170f - in, 0.176f - in), 0.08f);
	if (T > 0.48f) { const float M = std::fmin(T, 0.86f); d = smin(d, seg(g, V(0.205f, 0.48f, 0), V(0.200f, M + 0.04f, 0), 0.176f - in, 0.200f - in), 0.05f); if (T > 0.86f) d = smin(d, seg(g, V(0.200f, 0.86f, 0), V(0.215f, T + 0.06f, 0), 0.200f - in, 0.222f - in), 0.05f); }
	return d * F;
}
static void shoe_on(v3 p, const shoe& s, hit& h) {
	{ v3 c = of_shoe(V(0.45f, s.top * 0.5f, 0), s); float R = s.L * (0.62f + 0.55f * s.top); if (len(p - c) > R + 0.05f) { h.d = std::fmin(h.d, len(p - c) - R); return; } }
	v3 u = in_shoe(p, s), q = u * s.L;
	if (!s.sole_only) {   // 鞋帮：一层皮，筒口敞着，前头开一道缝，脚踝那儿一圈一圈的褶
		float ank = bell(u.y - 0.44f, 0.13f) * step01(0.9f, 0.3f, u.x), high = sat((u.y - 0.50f) / 0.6f);
		v3 w = u + V(0.014f * gn(u * 6.0f + V(s.id, 0, 0), 871) + 0.012f * ank * std::sin(u.y * 58.0f + 6.0f * u.x) + s.sag * 0.10f * std::sin(u.y * 7.5f + s.id) * high, 0, 0.030f * gn(V(u.x * 5.0f, u.y * 6.0f, s.id), 872) + 0.008f * ank * std::sin(u.y * 58.0f + 2.0f));
		w.z *= 1.0f + s.sag * high * 1.2f;
		float o = upper(w, s, 0.0f), in = upper(w, s, 0.020f), d = smax(o, -in, 0.004f), top = u.y - s.top - s.slope * (u.x - 0.20f) - 0.030f * gn(V(u.x * 7.0f, s.id, u.z * 9.0f), 873) - 0.012f * gn(V(u.x * 24.0f, s.id, u.z * 24.0f), 876);
		d = smax(d, top, 0.006f); d = smax(d, 0.050f - u.y, 0.006f);
		if (s.top > 0.45f) { float op = sat((u.y - 0.36f) / 0.4f), slit = std::fmax(std::fabs(u.z + 0.008f * gn(V(u.y * 9.0f, 1.5f, s.id), 874)) - 0.012f - 0.050f * op, std::fmax(0.36f - u.y, 0.22f - u.x)); d = smax(d, -slit, 0.004f); }
		hit k; k.mat = OWN; k.id = s.id; k.t = q.x; k.a = q.y; k.b = q.z; k.d = d * s.L * 0.70f; k.L = s.L; put(h, k);
		if (s.tongue > 0) {          // 鞋舌：从缝里伸出来，往前翻
			float t = (u.y - 0.34f) / s.tongue, xc = 0.385f + 0.05f * t + 0.22f * t * t * t; hit k2; k2.mat = OWN; k2.id = s.id; k2.t = q.x; k2.a = q.y; k2.b = q.z; k2.L = s.L;
			k2.d = smax(smax(std::fabs(u.x - xc) * 0.75f - 0.012f, std::fabs(u.z) - 0.075f * (0.75f + 0.45f * sat(t)), 0.008f), std::fmax(-t, t - 1.0f) * s.tongue, 0.02f) * s.L * 0.7f; put(h, k2);
		}
	} else {   // 只剩鞋底，帮子撕得就剩一圈毛边
		float w = FOOT.at(u.x, u.z), rag = 0.045f + 0.075f * std::fmax(gn(V(u.x * 6.0f, s.id, u.z * 6.0f), 877), 0.0f) + 0.10f * step01(0.16f, 0.05f, u.x); hit k; k.mat = OWN; k.id = s.id; k.t = q.x; k.a = q.y; k.b = q.z; k.L = s.L;
		k.d = smax(std::fabs(w + 0.012f) - 0.010f, std::fmax(u.y - rag - 0.04f, 0.02f - u.y), 0.006f) * s.L * 0.8f; put(h, k);
	}
	{   // 鞋底：前半截往下耷拉，跟鞋帮分开了；脚跟多垫一层，外后角磨斜了
		float drop = s.gape * sqr(sat((u.x - 0.46f) / 0.54f)), y = u.y + drop - 0.040f, w = FOOT.at(u.x, u.z); hit k; k.mat = OWN; k.id = s.id + 1; k.t = q.x; k.a = y * s.L; k.b = q.z; k.L = s.L;
		float d = smax(std::fabs(y) - 0.0170f, w - 0.010f, 0.007f), he = smax(w - 0.004f, u.x - 0.262f, 0.007f), wear = 0.020f * step01(0.16f, -0.02f, u.x);      // 平底，脚跟只多垫一层：高跟的靴子太近代
		d = smin(d, smax(std::fabs(y + 0.030f - wear * 0.5f) - 0.015f + wear * 0.5f, he, 0.007f), 0.003f); k.d = d * s.L * 0.80f; put(h, k);
	}
}
static float shoe_in(v3 p, const hit& q) { return case_in(p, q); }
static void shoe_tone(v3 p, v3 n, const hit& q, float wet, float flow, float cave, float edge, v3& a, float& rough, float& damp) { case_tone(p, n, q, wet, flow, cave, edge, a, rough, damp); }
