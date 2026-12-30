// 照着表撕开的断口：绕着树干一条一条的木片，各有各的高矮、尖偏在哪一侧；越往里越先烂掉、断得越矮，条和条之间裂开一道缝。
// 每个断口自己一张表，所以没有两个一样。用法：rend R{{…}, 底, 籽}; #define REND(t, s, a, b, r, d, end) (t == 哪一股 ? tear_off(R, s, a, b, r, d, end) : d)
#pragma once
struct slat { float az, half, top, tip; };                         // 朝哪边（度）、半边占几度、撕到走了多远的地方（米）、尖偏在哪一侧
struct rend { std::vector<slat> s; float base; int seed; float in0 = 0.40f, in1 = 0.80f; };      // base 从多远起才有茬；in0、in1 木片里头那面在几成深（底下、顶上）
static float brink(const rend& R, float a, float b, float r, float y, float& in) {      // 这一点上撕到多远；in = 离两条的交界多远（度）
	float th = std::atan2(b, a) * 57.29578f + 5.0f * gn(V(y * 2.6f, R.seed * 1.3f, a * 3.0f), 907) + 2.0f * gn(V(y * 9.0f, R.seed * 2.3f, b * 5.0f), 908), l = std::sqrt(a * a + b * b) / r;
	float best = 9, second = 9, x = 0; int k = 0;
	for (int i = 0; i < (int)R.s.size(); i++) { float e = std::remainder(th - R.s[i].az, 360.0f), q = std::fabs(e) / R.s[i].half; if (q < best) { second = best; best = q; k = i; x = e / R.s[i].half; } else second = std::fmin(second, q); }
	in = (second - best) * R.s[k].half * 0.5f;
	float c = std::cos(th * 0.01745329f) * 4.6f, s = std::sin(th * 0.01745329f) * 4.6f;
	cell e = worley(V(c, l * 4.0f + R.seed, s), 902, 0.95f), f = worley(V(c * 2.6f, l * 8.0f + R.seed, s * 2.6f), 903, 0.95f);
	float tall = std::max(R.s[k].top - R.base, 0.02f), off = std::fabs(x - R.s[k].tip) / (1.0f + std::fabs(R.s[k].tip)), size = sat(r / 0.28f);
	float top = R.s[k].top - tall * (0.42f * off * off + 0.16f * off) - (0.08f * size + 0.14f * tall) * rnd(e.id) - 0.19f * size * e.f1 - 0.09f * size * rnd(f.id) - 0.10f * size * f.f1;
	float thick = mix(R.in0, R.in1, sat((y - R.base) / std::max(tall, 0.1f)));      // 木片越往上越薄；里头先烂下去
	return top - 1.5f * tall * sat((thick - l) * 3.0f) - 0.10f * size * sat(1.0f - l * 1.6f);
}
static float tear_off(const rend& R, float s, float a, float b, float r, float d, float& end) {
	if (s < R.base - 0.30f || d > 0.4f) return d;
	float in, top = brink(R, a, b, r, s, in), gap = 0.10f * r * step01(4.5f, 0.0f, in) * step01(top - 0.75f, top - 0.10f, s);
	end = std::fmax(top - s, 0.0f) * 0.9f + 0.02f;
	return smax(d + gap, (s - top) * 0.15f, 0.002f);
}
