// 靠梯子的几面崖共用的：上头是走的台面，右头是靠梯子的那一面。原点在梯子脚下：y = 0 是底下的地，z = 0 是人走的那条线，靠梯子的面从 x = 0 上下往左全是石头。
// 台面高 HIGH 米：沿口往里一米三是光石头，跟路面一样平；再往里低 0.6 米，路压在上头（跟别的崖一样）。左头折成一道缝，接别的崖（别的崖放在 y = HIGH）。
// 用它的 .cpp 先写 HIGH、BARE（光石头从 x 多少开始），再包这份。
#pragma once
#ifdef RIM                                                    // 台面后沿（路后头）没崩干净、剩下来的一溜矮石头：RIM(x) 那儿最多冒多高。天际线就不是一条尺子划的线了
static float rim(v3 p) {
	const float s = p.x + 40.0f + 0.30f * p.z, a = notches(s, 1.10f, 161), b = notches(s + 0.2f, 0.42f, 162), f = p.x * 0.9f;
	return RIM(p.x) * sat(1.25f * a - 0.15f + 0.30f * (b - 0.5f)) * step01(-1.72f, -1.86f, p.z + 0.12f * (notches(s, 0.70f, 163) - 0.5f)) * (1.0f + 0.16f * gn(V(f, 0, p.z), 164)) - 0.10f * step01(-2.0f, -2.7f, p.z) * RIM(p.x);
}
#else
static float rim(v3 p) { return 0; }
#endif
static float roof(v3 p) {                                    // 台面：前沿一截一截崩掉，高高低低；光石头那一段只许差两三厘米
	const float step = step01(-0.10f, 0.10f, p.x - BARE + 0.30f * (notches(p.z + 9.0f, 0.62f, 45) - 0.5f)), h = HIGH - mix(0.60f, 0.03f, step) + rim(p);
	const float gone = 0.36f * sat(1.5f * notches(p.x + 20.0f + 0.12f * gn(p * 1.3f, 12), 0.92f, 47) - 0.55f) * mix(1.0f, 0.55f, step);
	return p.y - h - 0.018f * gn(p * V(1.6f, 0, 1.6f), 9) + 0.10f * step01(1.62f, 2.4f, p.z) + gone * step01(1.62f, 1.76f, p.z + 0.05f * gn(p * 2.3f, 13));
}
// 脚边挤起来的一点泥：人站的地方（x > -0.2）是平的，边上低到地底下，不留一条切出来的边
static float foot(v3 p, float front) {
	const float r = std::fmax(p.z - front, 0.0f) * 1.2f + std::fmax(p.x - 0.35f, 0.0f) + 0.14f * gn(p * V(0.9f, 0, 0.9f), 183);
	return (p.y - 0.10f * step01(0.2f, -0.6f, p.x) - 0.09f * gn(p * V(0.7f, 0, 0.9f), 181) * step01(0.3f, -0.8f, p.x) - 0.03f * gn(p * V(2.4f, 0, 2.4f), 182) + 0.90f * step01(0.10f, 0.80f, r)) * 0.93f;
}
