// 会转、会升降的东西（裙子、弦轮）：光不能存死在点上。那一处四面来的光拟合成 9 个数一组，朝哪边就照到多少；高、中、低三处各一组。
uniform float turns = 0.0; // 1：用这一份
uniform vec3 sh[27];
uniform vec3 sh_at = vec3(0.0, 1.0, 2.0); // 低、中、高三处各离地几米

vec3 nine(int k, vec3 n) {
	return sh[k] + sh[k + 1] * n.x + sh[k + 2] * n.y + sh[k + 3] * n.z + sh[k + 4] * n.x * n.y + sh[k + 5] * n.y * n.z + sh[k + 6] * n.x * n.z + sh[k + 7] * (3.0 * n.y * n.y - 1.0) + sh[k + 8] * (n.x * n.x - n.z * n.z);
}

vec3 around(vec3 n, float y) {
	vec3 low = nine(0, n), mid = nine(9, n), high = nine(18, n);
	return max(y < sh_at.y ? mix(low, mid, clamp((y - sh_at.x) / (sh_at.y - sh_at.x), 0.0, 1.0)) : mix(mid, high, clamp((y - sh_at.y) / (sh_at.z - sh_at.y), 0.0, 1.0)), vec3(0.0));
}
