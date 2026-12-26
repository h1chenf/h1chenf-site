// 白天的石头、银、蜡：四面来的光算在点上，太阳另算（花窗的影子按每个像素查一张图），细纹、棱、反光现画。
// 点上带的：COLOR 四面来的光（开方存）+ 敞不敞亮；CUSTOM0 光从哪边来 + 深浅；CUSTOM1 不算花窗晒得到几成太阳、蜡里透出来多少、火照暖多少、棱。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "day.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // RG 凹凸、B 深浅、A 棱
uniform vec3 body = vec3(0.6);
uniform vec3 deep_col = vec3(1.0); // 照不到光的缝里往什么颜色偏
uniform vec3 through_col = vec3(1.0, 0.86, 0.70); // 光从蜡里透出来是什么颜色
uniform vec3 fire_col = vec3(1.0, 0.66, 0.34);
uniform float tile = 1.6;
uniform float bump = 0.5;
uniform vec4 fibre = vec4(0.0, 1.0, 0.0, 1.0); // 细纹顺着哪个方向拉长、拉长几倍
uniform float tone_on = 0.35; // 细纹的深浅用几成
uniform float range = 3.0;
uniform float gain = 1.0;
uniform float metal = 0.0; // 几成是照见四周的亮面，几成是自己的颜色
uniform float coat = 0.0; // 外头那层亮油：斜着看才亮
uniform float blur = 3.0; // 照见的东西糊几档
uniform float wear = 0.3; // 棱上发亮、缝里发暗
uniform float cookie_on = 1.0; // 花窗自己不查那张图：点上已经算好了
uniform float flute = 0.0; // 一束细柱：柱有多圆、缝有多深（UV.x 是横着第几米）
uniform float strand = 0.075; // 一根细柱多宽
uniform vec4 sheen = vec4(0.0); // 那片最亮的天在哪边、在光滑的面上留多亮的一道
uniform float gloss = 40.0;
uniform float cuttable = 0.0;
uniform vec4 cut = vec4(0.0);
uniform vec2 cut_dir = vec2(0.0, -1.0);
uniform float cut_deep = 0.9;
uniform float cut_back = 5.0;
uniform vec4 seam = vec4(0.0); // 台阶是一块块石条拼的：一条多长、缝半宽几米、一级多高
uniform vec4 paving = vec4(0.0); // 台面铺成一块块：绕着哪一点（x、z）、一排多宽、一块多长
uniform float paving_from = 0.0; // 第一排从离那一点几米起
uniform float water = -1000.0;
varying vec3 world;
varying vec3 facing;
varying vec4 lit;
varying vec4 from;
varying vec4 sort;

void vertex() {
	world = VERTEX;
	facing = NORMAL;
	lit = vec4(COLOR.rgb * COLOR.rgb * range, COLOR.a);
	from = unpack(CUSTOM0.x) * 2.0 - vec4(1.0, 1.0, 1.0, 0.0);
	sort = unpack(CUSTOM1.x);
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	if (eye.y < water && world.y < water) {
		discard;
	}
	if (cuttable > 0.0 && cut.w > 0.0 && world.y > cut.y - cut_deep) {
		float near = cut_back - dot(world.xz - cut.xz, cut_dir);
		if (near > 0.0 && fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) < cut.w * cuttable * min(near * 3.0, 1.0)) {
			discard;
		}
	}
	vec3 n = normalize(facing);
	vec3 v = normalize(eye - world);
	vec2 a;
	vec3 at = world - fibre.xyz * (dot(world, fibre.xyz) * (1.0 - 1.0 / fibre.w));
	vec3 s = dress(tex, at, n, tile, 0.0, a) * bump;
	float slot = 0.0;
	if (flute > 0.0 && UV.x > -0.0005) { // 石条、肋都是一束细柱并成的：横着每隔 strand 米一根，柱和柱当中一道缝
		float w = UV.x / strand;
		float on = clamp(1.5 - fwidth(w) * 2.4, 0.0, 1.0) * flute;
		float q = fract(w) * 2.0 - 1.0;
		vec3 g = dFdx(world) * dFdx(UV.x) + dFdy(world) * dFdy(UV.x);
		s += normalize(g + 1e-7) * q * (0.55 + 0.75 * q * q) * on;
		slot = pow(abs(q), 7.0) * on;
	}
	vec3 m = normalize(n + s - n * dot(s, n));

	float k = min(length(from.xyz), 1.0);
	vec3 d = from.xyz / max(k, 0.001);
	vec3 light = max(lit.rgb, vec3(0.0)) * gain * ((1.0 - k) + k * clamp(max(dot(m, d) + 0.15, 0.0) / max(dot(n, d) + 0.15, 0.25), 0.0, 1.8));
	float hot = sort.r * max(dot(m, sun_dir), 0.0);
	if (cookie_on > 0.5 && hot > 0.0) {
		hot *= sunny(world);
	}
	float edge = sort.a - 0.5;
	float tone = mix(1.0, 0.45 + 1.1 * a.x, tone_on) * from.a * (1.0 + wear * 1.6 * min(edge, 0.0));
	tone *= 1.0 - 0.55 * slot;
	if (seam.x > 0.0) {
		float row = floor((world.y - 0.02) / seam.z + 0.05);
		float g = (world.z + 0.35 * world.x) / seam.x + 0.37 * row;
		float off = abs(fract(g) - 0.5) * seam.x;
		float wide = max(length(fwidth(world.xz)) * 0.7, 0.001);
		tone *= (0.90 + 0.20 * fract(sin(floor(g + 0.5) * 12.9 + row * 78.2) * 43758.5)) * (1.0 - 0.6 * (1.0 - smoothstep(seam.y, seam.y + wide, 0.5 * seam.x - off)) * min(seam.y * 2.0 / wide, 1.0));
	}
	if (paving.z > 0.0) {
		vec2 q = world.xz - paving.xy;
		float r = (length(q) - paving_from) / paving.z;
		float row = floor(r);
		float mid = (row + 0.5) * paving.z + paving_from;
		float num = max(floor(6.2831853 * mid / paving.w + 0.5), 1.0);
		float g = (atan(q.y, q.x) / 6.2831853 + 0.5) * num + 0.37 * row;
		float off = min(min(fract(r), 1.0 - fract(r)) * paving.z, min(fract(g), 1.0 - fract(g)) * 6.2831853 * mid / num);
		float wide = max(length(fwidth(world.xz)) * 0.7, 0.001);
		tone *= (0.93 + 0.14 * fract(sin(mod(floor(g), num) * 12.9 + row * 78.2) * 43758.5)) * (1.0 - 0.6 * (1.0 - smoothstep(0.007, 0.007 + wide, off)) * min(0.014 / wide, 1.0));
	}
	vec3 base = body * tone * (1.0 + wear * 0.6 * smoothstep(0.05, 0.35, edge));
	float dark = 1.0 - clamp(dot(light, vec3(0.3333)) * 1.7, 0.0, 1.0);
	base *= mix(vec3(1.0), deep_col, dark);
	vec3 c = base * (light + sun_col * hot);
	c += through_col * sort.g * sort.g * (0.6 + 0.4 * a.x);
	c += fire_col * sort.b * sort.b * body;

	vec3 mx = dFdx(m), my = dFdy(m);
	float busy = min(dot(mx, mx) + dot(my, my), 1.0);
	float up = clamp(dot(m, v), 0.0, 1.0);
	float edge5 = pow(1.0 - up, 5.0) / (1.0 + 4.0 * busy);
	vec3 r = reflect(-v, m);
	vec3 seen = reflected(r, blur + 2.0 * busy) * (0.15 + 0.85 * lit.a) ;
	c = mix(c, seen * (0.45 + 0.55 * body) * tone, metal * (0.55 + 0.45 * up)) + seen * coat * (0.04 + 0.60 * edge5);
	vec3 h = normalize(sun_dir + v);
	c += sheen.w * lit.a * pow(max(dot(m, normalize(sheen.xyz + v)), 0.0), gloss / (1.0 + 6.0 * busy)) * tone * vec3(1.0, 0.98, 0.96);
	c += sun_col * hot * (metal + coat) * pow(max(dot(m, h), 0.0), 90.0) * 2.2;
	ALBEDO = finish(ease(airy(c, world, eye) * dim), OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
