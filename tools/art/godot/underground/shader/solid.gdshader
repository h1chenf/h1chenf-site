// 石头、蜡、铁：光已经算在点上（light.py），细纹、棱、湿光在这儿按每个像素现画，凑多近都清楚。
// 点上带的：COLOR 光（开方存）+ 敞不敞亮；CUSTOM0 光从哪边来 + 深浅；CUSTOM1 湿、自己亮、暖。
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, ambient_light_disabled, fog_disabled;
#include "common.gdshaderinc"
#include "turning.gdshaderinc"
uniform sampler2D tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black;
uniform vec3 body = vec3(0.05); // 底色（线性）
uniform vec3 pale = vec3(0.16); // 棱、裂纹发白的地方
uniform vec3 self = vec3(0.0); // 自己发的光，乘点上的“亮”
uniform vec3 deep = vec3(1.0); // 透出来的光走得远了偏什么颜色：壳、蜡越厚越偏暖
uniform float mottle = 0.9; // 透出来的光被细纹打花几成
uniform vec3 warm = vec3(1.0, 0.86, 0.62); // 点上“暖”的地方往这个颜色偏
uniform float tile = 3.2; // 细纹一铺几米
uniform float wide = 13.0; // 大块的深浅一铺几米
uniform sampler2D broad : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_black; // 大块那一层另用一张图（纹_崖）
uniform float broad_on = 0.0;
uniform float vein = 0.55; // 大块那一层上的白筋有多白
uniform vec4 fibre = vec4(0.0, 1.0, 0.0, 1.0); // 细纹顺着哪个方向拉长、拉长几倍：石壁上一道道竖着的筋
uniform float bump = 1.0;
uniform float bump_wide = 0.8;
uniform float shine = 0.35; // 湿光多亮
uniform float gloss = 28.0; // 湿光多聚
uniform float calm = 0.0; // 高光只跟着大的起伏走几成：蜡面是滑的，细纹不该把高光打碎
uniform float patch = 0.0; // 1：只有一片片是湿的
uniform float quiet = 0.0; // 远了细碎的反光收掉多少：不然远处的石壁满是小白点
uniform float env = 0.0; // 湿面上映出远处亮雾多少
uniform vec3 env_dir = vec3(0.0, 0.1, -1.0); // 亮雾在哪边
uniform vec3 env_col = vec3(0.30, 0.345, 0.40);
uniform float nacre = 0.0; // 珠光：青一点、粉一点地换
uniform float soft = 0.0; // 光往背面透过去多少：蜡 0.5，石头 0
uniform float wear = 0.0; // 鼓出来的棱有多白、凹缝有多黑
uniform float even = 0.0; // 深浅抹平几成（白针用）
uniform vec4 sheen = vec4(0.0, 1.0, 0.0, 0.0); // 头上那道主光映在湿面上：从哪边来、多亮
uniform float sheen_calm = 0.0; // 上面这道映光、下面 env 的亮雾，几成只跟大的起伏走：石头上跟着细纹走会碎成一片星星点点
uniform float coat = 0.0; // 湿蜡面上那层水光多亮：顺着根的棱走成一长条一长条，不是满身小亮点
uniform float coat_thin = 0.045; // 那一条多细
uniform float coat_fib = 0.0; // 那一条被横着的皱、顺着的丝打断几成
uniform float coat_blur = 0.0; // 算高光的时候细纹取糊几档，0 是不糊
uniform float coat_crisp = 0.0; // 那一条的边有多利：0 是化开的，1 像窗户映在湿蜡上，断成一小块一小块
uniform vec3 coat_col = vec3(0.96, 0.97, 0.98);
uniform float coat_halo = 0.10; // 亮线两边化开的那一层有多亮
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

// 一扇窗映在湿面上：朝向 t 落在窗里是 1，边上按一个像素里朝向变多快化开
float pane(vec2 t, vec2 at, vec2 half_, float w) {
	vec2 q = smoothstep(half_ + w, max(half_ - w, vec2(0.0)), abs(t - at));
	return q.x * q.y;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	facing = mat3(MODEL_MATRIX) * NORMAL;
	lit = vec4(COLOR.rgb * COLOR.rgb * range, COLOR.a);
	from = unpack(CUSTOM0.x) * 2.0 - vec4(1.0, 1.0, 1.0, 0.0);
	sort = unpack(CUSTOM1.x);
	if (turns > 0.5) {            // 会转的件：点上只存了挤不挤，光按这会儿朝哪边现算
		lit.rgb *= around(normalize(facing), world.y) / range;
		from.xyz = mat3(MODEL_MATRIX) * from.xyz;
	}
}

void fragment() {
	vec3 eye = CAMERA_POSITION_WORLD;
	vec3 shone = max(lit.rgb, vec3(0.0)); // 开了去锯齿，一个像素只蹭到三角面一个角的时候，点上的数会往外推过头，冒出绿的、紫的小点：绿总在红和蓝当中，别处来的都不要
	shone.g = clamp(shone.g, min(shone.r, shone.b), max(shone.r, shone.b));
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
	vec3 at = world - fibre.xyz * (dot(world, fibre.xyz) * (1.0 - 1.0 / fibre.w));
	vec3 s = dress(tex, at, n, tile, 0.0, a) * bump;
	vec3 big = (broad_on > 0.5 ? dress(broad, at, n, wide, 0.37, b) : dress(tex, at, n, wide, 0.37, b)) * bump_wide;
	s += big;
	vec3 slow = coat_blur > 0.0 ? roll(tex, at, n, wide, 0.37, coat_blur + 1.5) * bump_wide : big; // 高光跟着走的大起伏
	vec3 fib = vec3(0.0);
	if (grain > 0.0) {
		vec3 px = dFdx(world), py = dFdy(world);
		vec2 ux = dFdx(UV), uy = dFdy(UV);
		float turn = sign(ux.x * uy.y - uy.x * ux.y);
		vec4 g = texture(along, UV);
		vec2 q = g.rg * 2.0 - 1.0;
		vec3 e1 = normalize(px * uy.y - py * ux.y + 1e-9), e2 = normalize(py * ux.x - px * uy.x + 1e-9);
		s += (e1 * q.x + e2 * q.y) * turn * 2.0 * grain;
		if (coat_fib > 0.0) {
			q = texture(along, UV, coat_blur).rg * 2.0 - 1.0;
			fib = (e1 * q.x + e2 * q.y) * turn * 2.0;
		}
		a = mix(a, g.ba, 0.75);
	}
	vec3 m = normalize(n + s - n * dot(s, n));
	vec3 ms = m; // 算高光用的朝向
	if (calm > 0.0) {
		ms = normalize(mix(m, normalize(n + 0.7 * (slow - n * dot(slow, n))), calm));
	}

	// 光分两份：四面八方来的，和从一边来的；一边来的那份按细纹的朝向给明暗
	float k = min(length(from.xyz), 1.0);
	vec3 d = from.xyz / max(k, 0.001);
	float flat_ = max(dot(n, d) * (1.0 - soft) + soft, 0.18);
	float bent = max(dot(m, d) * (1.0 - soft) + soft, 0.0);
	vec3 light = shone * gain * ((1.0 - k) + k * min(bent / flat_, 2.4));

	float edge_ = sort.a - 0.5; // 棱 +，缝 -
	float tone = mix((0.45 + 1.1 * a.x) * (0.55 + 0.9 * b.x), 1.0, even) * from.a * (1.0 + wear * 1.1 * min(edge_, 0.0) * 1.8);
	vec3 base = mix(body * tone, pale * from.a, clamp(a.y * 0.75 + b.y * vein + wear * smoothstep(0.06, 0.34, edge_) * (0.25 + 0.9 * a.x), 0.0, 1.0));
	base *= mix(vec3(1.0), warm, sort.b);
	if (nacre > 0.0) {
		float hue = 6.283 * (b.x * 2.2 + a.x * 0.5 + 0.7 * dot(m, v));
		base *= 1.0 + nacre * 0.055 * vec3(cos(hue), cos(hue + 2.4), cos(hue + 4.4));
	}
	vec3 c = base * light;

	float up = max(dot(m, v), 0.0);
	c *= mix(1.0, smoothstep(-0.05, 0.85, up), limb);

	// 湿光
	float damp = mix(1.0, smoothstep(0.50, 0.70, b.x + 0.30 * (a.x - 0.5)), patch * 0.92);
	float wet = shine * (0.25 + sort.r) * damp;
	float hush = 1.0 / (1.0 + quiet * length(fwidth(world)));
	wet *= hush;
	vec3 h = normalize(d + v);
	vec3 mx = dFdx(ms), my = dFdy(ms);
	float busy = min(dot(mx, mx) + dot(my, my), 1.0); // 一个像素里朝向变得太快：高光摊开、压低，不然一走动满石头闪白点
	float tight = gloss / (1.0 + 0.6 * gloss * busy);
	float edge = pow(clamp(1.0 - dot(ms, v), 0.0, 1.0), 5.0) / (1.0 + 5.0 * busy);
	c += shone * gain * k * wet * (0.05 + 0.6 * edge) * pow(max(dot(ms, h), 0.0), tight) * (tight * 0.12) * smoothstep(0.2, 0.6, a.x + 0.25);
	vec3 hump = sheen_calm > 0.0 ? roll(tex, at, n, wide, 0.37, 3.0) * bump_wide : vec3(0.0); // 巴掌大的起伏，细的都抹掉
	if (sheen.w > 0.0) {
		vec3 mq = sheen_calm > 0.0 ? normalize(mix(ms, normalize(n + hump - n * dot(hump, n)), sheen_calm)) : ms;
		float q = max(dot(reflect(-v, mq), sheen.xyz), 0.0);
		c += light * sheen.w * hush * (pow(q, gloss) + 0.10 * pow(q, gloss * 0.14)) * (0.35 + 0.65 * lit.a) * (0.5 + sort.r);
	}
	if (coat > 0.0) { // 左上和头顶各有一长条光照着：圆的东西上各映出一道细亮线，跟着棱走
		vec3 cf = slow * (0.55 + 1.2 * sort.g) + fib * coat_fib * (1.0 + 2.0 * sort.g); // 只跟着大的起伏走，细纹不管，不然像刮花的铁皮；火沟里的蜡化得最厉害，亮线扭得更碎
		vec3 q = normalize(n + cf - n * dot(cf, n));
		vec3 qx = dFdx(q), qy = dFdy(q);
		float w = sqrt(coat_thin * coat_thin + 0.5 * min(dot(qx, qx) + dot(qy, qy), 1.0));
		vec3 rx = normalize(cross(vec3(0.0, 1.0, 0.0), v));
		vec2 t = vec2(dot(q, rx), dot(q, cross(v, rx)));
		vec2 e = vec2(t.x + 0.44 - 0.25 * t.y, t.y - 0.62);
		vec2 r = e / w, o = e / (w + 0.16);
		float top = smoothstep(-0.55, 0.1, t.y);
		float line = exp(-r.x * r.x) * top + exp(-r.y * r.y);
		if (coat_crisp > 0.0) { // 光是几扇小窗：皱起来的一圈圈只有朝着窗的那一小段映得出来，亮线就断成一截一截的短道
			line = mix(line, pane(t, vec2(-0.40, 0.26), vec2(0.070, 0.20), w) + pane(t, vec2(-0.04, 0.70), vec2(0.17, 0.060), w) + 0.45 * pane(t, vec2(0.50, 0.36), vec2(0.045, 0.14), w), coat_crisp);
		}
		float halo = exp(-o.x * o.x) * top + exp(-o.y * o.y); // 亮线两边化开的一层
		float patchy = smoothstep(0.50, 0.66, b.x + 0.22 * (a.x - 0.5));
		c += coat_col * coat * (line * (coat_thin / w) * patchy + coat_halo * halo) * (0.08 * lit.a + dot(shone, vec3(0.3, 0.5, 0.2)) * gain) * smoothstep(0.05, 0.4, lit.a);
	}
	if (env > 0.0) { // 湿石头像一面面碎镜子：朝着亮雾的那几面闪一下
		vec3 g = mix(s * 0.35 + big * 0.65, hump, sheen_calm); // 大一点的面才照得出东西，细纹只留三成，不然碎成一片白点
		vec3 m2 = normalize(n + g - n * dot(g, n));
		vec3 r = reflect(-v, m2);
		float f0 = 0.04 + 0.96 * pow(clamp(1.0 - dot(m2, v), 0.0, 1.0), 5.0);
		float band = exp(-pow((r.y - 0.10) / 0.22, 2.0));
		float toward = pow(max(dot(normalize(vec3(r.x, 0.0, r.z) + 1e-5), normalize(vec3(env_dir.x, 0.0, env_dir.z))), 0.0), 3.0);
		float top = smoothstep(0.55, 0.95, dot(r, normalize(vec3(-0.75, 0.62, -0.12))));
		c += env_col * env * damp * lit.a * (0.25 + sort.r) * (f0 * band * toward * 1.6 + top * 0.22) / (1.0 + 3.0 * busy) * smoothstep(0.25, 0.7, a.x + 0.2);
	}
	float out_ = sort.g * (1.0 - 0.5 * mottle + mottle * a.x);
	c += self * out_ * mix(deep, vec3(1.0), smoothstep(0.02, 0.62, out_));
	ALBEDO = finish(airy(c, world, eye) * dim, OUTPUT_IS_SRGB, FRAGCOORD.xy);
}
