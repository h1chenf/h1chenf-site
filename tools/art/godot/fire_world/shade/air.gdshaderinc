// 四处共用：远处淡进天边的颜色、贴地的薄雾、去色带。天和雾色都是按画面位置取的图，镜头横着走、往前走都不动。
uniform sampler2D haze_tex : filter_linear, repeat_disable;
uniform vec4 frame = vec4(1.0, 0.0, 1.0, 0.0);      // 画面位置 → 图上位置：x*缩放+偏移，y*缩放+偏移
uniform float hy = 0.5;                             // 天边在图上多高（0 上 1 下）
uniform vec4 air = vec4(30.0, 120.0, 0.95, 1.0);    // 雾：几米开始、多厚、最多盖掉几成、多亮
uniform vec4 low = vec4(0.0, 1.0, 14.0, 6.0);       // 贴地薄雾：最多几成、多高、离镜头几米开始、再走几米到最浓
uniform vec3 low_col = vec3(0.05);
uniform float dim = 1.0;

vec2 on_sky(vec2 suv) { return suv * frame.xz + frame.yw; }
vec3 haze_at(vec2 suv) { vec2 q = on_sky(suv); return pow(textureLod(haze_tex, vec2(q.x, min(q.y, hy - 0.012)), 0.0).rgb, vec3(2.2)) * air.w; }
vec3 airy(vec3 c, vec2 suv, float d, float h) {
	c = mix(c, haze_at(suv), air.z * (1.0 - exp(-max(d - air.x, 0.0) / air.y)));
	return mix(c, low_col, low.x * exp(-max(h, 0.0) / low.y) * smoothstep(low.z, low.z + low.w, d));
}
// 这个渲染器里，不受光的材质写进 ALBEDO 的就是屏幕上的颜色（不替你换算线性），而且 40/255 以下会被压黑。
// 所以：图采出来先 lin() 变线性再算，最后用 show() 变回去、垫一点点碎点去色带、把被压黑的补回来。
vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
vec3 to_screen(vec3 s) { return s + 0.0265 * exp(-pow(max(s, 0.0) / 0.11, vec3(1.2))); }
float speck(vec2 fc) { return fract(52.9829189 * fract(dot(fc, vec2(0.06711056, 0.00583715)))) - 0.5; }
vec3 show(vec3 c, vec2 fc) { return to_screen(pow(max(c, 0.0) * dim, vec3(1.0 / 2.2)) + speck(fc) / 255.0); }
float dice(vec2 q) { return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5453); }
float wave(vec2 q) {        // 平滑的随机起伏，0..1
	vec2 i = floor(q), f = fract(q);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(dice(i), dice(i + vec2(1, 0)), f.x), mix(dice(i + vec2(0, 1)), dice(i + vec2(1, 1)), f.x), f.y);
}
