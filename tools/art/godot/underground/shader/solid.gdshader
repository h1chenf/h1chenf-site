// 石头、蜡、铁：光已经算在点上（light.py），细纹、棱、湿光在这儿按每个像素现画，凑多近都清楚。
// 点上带的：COLOR 光（开方存）+ 敞不敞亮；CUSTOM0 光从哪边来 + 深浅；CUSTOM1 湿、自己亮、暖。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black;
uniform vec3 body = vec3(0.05); // 底色（线性）
uniform vec3 pale = vec3(0.16); // 棱、裂纹发白的地方
uniform vec3 self = vec3(0.0); // 自己发的光，乘点上的“亮”
uniform vec3 warm = vec3(1.0, 0.86, 0.62); // 点上“暖”的地方往这个颜色偏
uniform float tile = 3.2; // 细纹一铺几米
uniform float wide = 13.0; // 大块的深浅一铺几米
uniform float bump = 1.0;
uniform float bump_wide = 0.8;
uniform float shine = 0.35; // 湿光多亮
uniform float gloss = 28.0; // 湿光多聚
uniform float soft = 0.0; // 光往背面透过去多少：蜡 0.5，石头 0
uniform float wear = 0.0; // 鼓出来的棱有多白、凹缝有多黑
uniform float even = 0.0; // 深浅抹平几成（白针用）
uniform vec4 sheen = vec4(0.0, 1.0, 0.0, 0.0); // 头上那道主光映在湿面上：从哪边来、多亮
uniform float coat = 0.0; // 湿蜡面上那层水光多亮：顺着根的棱走成一长条一长条，不是满身小亮点
uniform float coat_thin = 0.045; // 那一条多细
uniform vec3 coat_col = vec3(0.96, 0.97, 0.98);
uniform float limb = 0.0; // 斜着看过去的边暗下去几成：蜡是半透的，边上薄
uniform float range = 6.0;
uniform float gain = 1.0;
uniform sampler2D along : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // 顺着根长的纤维（纹_根），用点上带的 UV 贴
uniform float grain = 0.0; // 纤维多深，0 是不用
uniform float cuttable = 0.0; // 1：挡在镜头和人当中的时候剖开
uniform vec4 cut = vec4(0.0); // 人站在哪、剖开几成
uniform vec2 cut_dir = vec2(0.0, -1.0); // 镜头朝哪（俯视）
uniform float cut_deep = 0.9; // 连脚底下多深一起剖掉
uniform float cut_back = 5.0; // 剖到人身后几米；负的：离人还有几米就不剖了
uniform float cut_gate = 0.0; // 路边的拱门剖开几成
uniform float gate = 0.0; // 1：听 cut_gate 的，不听 cut 的
uniform float water = -1000.0; // 水面多高：画倒影的时候，水底下的不画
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
	float open = mix(cut.w, cut_gate, gate) * cuttable;
	if (open > 0.0 && world.y > cut.y - cut_deep) {
		float near = cut_back - dot(world.xz - cut.xz, cut_dir);
		if (near > 0.0 && fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) < open * min(near * 3.0, 1.0) * 1.02) {
			discard;
		}
	}
	vec3 n = normalize(facing);
	vec3 v = normalize(eye - world);
	vec2 a, b;
	vec3 s = dress(tex, world, n, tile, 0.0, a) * bump;
	vec3 big = dress(tex, world, n, wide, 0.37, b) * bump_wide;
	s += big;
	if (grain > 0.0) {
		vec3 px = dFdx(world), py = dFdy(world);
		vec2 ux = dFdx(UV), uy = dFdy(UV);
		float turn = sign(ux.x * uy.y - uy.x * ux.y);
		vec4 g = texture(along, UV);
		vec2 q = g.rg * 2.0 - 1.0;
		s += (normalize(px * uy.y - py * ux.y + 1e-9) * q.x + normalize(py * ux.x - px * uy.x + 1e-9) * q.y) * turn * 2.0 * grain;
		a = mix(a, g.ba, 0.75);
	}
	vec3 m = normalize(n + s - n * dot(s, n));

	// 光分两份：四面八方来的，和从一边来的；一边来的那份按细纹的朝向给明暗
	float k = min(length(from.xyz), 1.0);
	vec3 d = from.xyz / max(k, 0.001);
	float flat_ = max(dot(n, d) * (1.0 - soft) + soft, 0.18);
	float bent = max(dot(m, d) * (1.0 - soft) + soft, 0.0);
	vec3 light = lit.rgb * gain * ((1.0 - k) + k * min(bent / flat_, 2.4));

	float edge_ = sort.a - 0.5; // 棱 +，缝 -
	float tone = mix((0.45 + 1.1 * a.x) * (0.55 + 0.9 * b.x), 1.0, even) * from.a * (1.0 + wear * 1.1 * min(edge_, 0.0) * 1.8);
	vec3 base = mix(body * tone, pale * from.a, clamp(a.y * 0.75 + b.y * 0.55 + wear * smoothstep(0.06, 0.34, edge_) * (0.25 + 0.9 * a.x), 0.0, 1.0));
	base *= mix(vec3(1.0), warm, sort.b);
	vec3 c = base * light;

	float up = max(dot(m, v), 0.0);
	c *= mix(1.0, smoothstep(-0.05, 0.85, up), limb);

	// 湿光
	float wet = shine * (0.25 + sort.r);
	vec3 h = normalize(d + v);
	vec3 mx = dFdx(m), my = dFdy(m);
	float busy = min(dot(mx, mx) + dot(my, my), 1.0); // 一个像素里朝向变得太快：高光摊开、压低，不然一走动满石头闪白点
	float tight = gloss / (1.0 + 0.6 * gloss * busy);
	float edge = pow(clamp(1.0 - dot(m, v), 0.0, 1.0), 5.0) / (1.0 + 5.0 * busy);
	c += lit.rgb * gain * k * wet * (0.05 + 0.6 * edge) * pow(max(dot(m, h), 0.0), tight) * (tight * 0.12) * smoothstep(0.2, 0.6, a.x + 0.25);
	if (sheen.w > 0.0) {
		float q = max(dot(reflect(-v, m), sheen.xyz), 0.0);
		c += light * sheen.w * (pow(q, gloss) + 0.10 * pow(q, gloss * 0.14)) * (0.35 + 0.65 * lit.a) * (0.5 + sort.r);
	}
	if (coat > 0.0) { // 左上和头顶各有一长条光照着：圆的东西上各映出一道细亮线，跟着棱走
		vec3 q = normalize(n + (big - n * dot(big, n)) * 0.55); // 只跟着大的起伏走，细纹不管，不然像刮花的铁皮
		vec3 qx = dFdx(q), qy = dFdy(q);
		float w = sqrt(coat_thin * coat_thin + 0.5 * min(dot(qx, qx) + dot(qy, qy), 1.0));
		vec3 rx = normalize(cross(vec3(0.0, 1.0, 0.0), v));
		vec2 t = vec2(dot(q, rx), dot(q, cross(v, rx)));
		vec2 e = vec2(t.x + 0.44 - 0.25 * t.y, t.y - 0.62);
		vec2 r = e / w, o = e / (w + 0.16);
		float top = smoothstep(-0.55, 0.1, t.y);
		float line = exp(-r.x * r.x) * top + exp(-r.y * r.y);
		float halo = exp(-o.x * o.x) * top + exp(-o.y * o.y); // 亮线两边化开的一层
		float patchy = smoothstep(0.50, 0.66, b.x + 0.22 * (a.x - 0.5));
		c += coat_col * coat * (line * (coat_thin / w) * patchy + 0.10 * halo) * (0.08 * lit.a + dot(lit.rgb, vec3(0.3, 0.5, 0.2)) * gain) * smoothstep(0.05, 0.4, lit.a);
	}
	c += self * sort.g * (0.55 + 0.9 * a.x);
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
