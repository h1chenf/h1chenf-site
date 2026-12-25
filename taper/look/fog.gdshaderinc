// Compatibility 渲染器不带调色时，着色器里写多少屏幕上就是多少，不用换成线性的。
// 灰模的样子：黑剪影，越往后越化进雾里。颜色取自 docs/08 第 7.3 节的基准色板（写的是屏幕上看到的数）。
const vec3 INK = vec3(0.045, 0.048, 0.060);          // 裸影主体
const vec3 GROUND = vec3(0.095, 0.105, 0.120);       // 地面本体
const vec3 GROUND_EDGE = vec3(0.46, 0.49, 0.52);     // 地面顶边的湿光，看得出脚踩在哪
const vec3 MIST = vec3(0.38, 0.42, 0.46);            // 雨雾

// 雾自己上下也不一样：低处厚一点、亮一点，顶上压暗
vec3 mist(vec2 screen_uv) {
	float up = clamp(1.0 - screen_uv.y, 0.0, 1.0);
	return MIST * mix(1.16, 0.88, smoothstep(0.15, 1.0, up));
}

// z 是世界里的前后：0 是打斗的面，负的在后面
vec3 into_mist(vec3 c, float z, vec2 screen_uv) {
	float f = 1.0 - exp(min(z + 0.6, 0.0) * 0.075);
	// 撒一点看不见的细点，不然雾里一层层的色带很明显
	float grain = fract(52.9829189 * fract(dot(floor(screen_uv * vec2(1920.0, 1080.0)), vec2(0.06711056, 0.00583715)))) - 0.5;
	return mix(c, mist(screen_uv), f) + grain / 200.0;
}
