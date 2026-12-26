// 几个着色器共用的。颜色先换成差不多线性的再混，最后换回屏幕上的数：Compatibility 渲染器不带调色时写多少就是多少。
vec3 lin(vec3 c) {
	return c * c;
}

vec3 scr(vec3 c) {
	return sqrt(clamp(c, vec3(0.0), vec3(1.0)));
}

// 从最烫到快灭：白金、金、橙、红、暗红。写的是屏幕上看到的数
vec3 heat(float t) {
	const vec3 c[6] = vec3[6](vec3(1.0, 0.965, 0.863), vec3(1.0, 0.875, 0.557), vec3(1.0, 0.690, 0.235), vec3(0.949, 0.478, 0.141), vec3(0.812, 0.290, 0.110), vec3(0.549, 0.141, 0.075));
	float x = clamp(t, 0.0, 0.999) * 5.0;
	int i = int(x);
	return lin(mix(c[i], c[i + 1], x - float(i)));
}
