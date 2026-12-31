shader_type spatial;
render_mode cull_disabled;
// 主角带贴图的料子。一身近黑、是干的：天光在他身上只剩一小半，灯照得到的那一侧留一条暖边。
// 刀、右臂的线、缝上去的壳是真东西（real = 1）：照自己的颜色画，比他浅。刀该反光就反光，壳是旧布旧皮，少反天光（dry）。
// 贴图照正常深浅烘，压多黑只看 ink 一个数。挨刀那几样（tint burst roll away）的名字和做法照 body.gdshader。

uniform sampler2D alb_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D nor_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_disable;      // 红 = 缝里暗多少，绿 = 多糙，蓝 = 是不是铁

uniform float ink : hint_range(0.0, 1.0) = 0.10;     // 底色整体乘几
uniform float real : hint_range(0.0, 1.0) = 0.0;     // 1 = 真东西
uniform float sky : hint_range(0.0, 1.0) = 0.35;     // 天光、逆光在他身上剩几成
uniform float shine : hint_range(0.0, 1.0) = 0.06;   // 天光在皮面上反出来的亮剩几成。给多了看着像淋湿了，他是干的
uniform float fire : hint_range(0.0, 4.0) = 1.0;     // 火照上去乘几
uniform float gloss : hint_range(0.0, 4.0) = 2.7;    // 皮面在火里反多亮
uniform float matte : hint_range(0.0, 1.0) = 0.60;   // 他那身皮至少多糙：旧的、吃透了油的哑光皮，不是漆皮。真东西不管这一条
uniform float soft : hint_range(0.0, 1.0) = 0.35;    // 火光在皮上的亮块，边上化开多宽。0 = 一刀切，像漆、像描金
uniform float calm : hint_range(0.0, 1.0) = 0.85;    // 比一个像素还碎的地方（头发丝、线圈）少反几成，不然一走动就一闪一闪
uniform float fuzz : hint_range(0.0, 0.5) = 0.05;    // 擦着边看过去的那一层灰，胳膊跟身子靠它分开
uniform float iron : hint_range(0.0, 1.0) = 0.0;     // 是铁几成（乘贴图的蓝）：铁没有底色，全靠反光
uniform float rough : hint_range(0.0, 1.0) = 1.0;    // 糙度再乘几，没有贴图的零件（刀）靠它
uniform float bump : hint_range(0.0, 2.0) = 1.0;
uniform float inside : hint_range(0.0, 1.0) = 0.45;  // 下摆是单层的：里头那一面剩几成亮
uniform float dry : hint_range(0.0, 1.0) = 0.0;      // 真东西里头干几成。干的少反天光，灯照上去照旧：旧麻布、旧皮的褶子背着天光会一条一条发亮，像淋湿的绸子
uniform float thin : hint_range(0.0, 1.0) = 0.0;     // 1 = 刀。刀背不到一个像素宽，逆光一照，隔几个像素亮一点，像缝了一串白线：斜着的窄面当它朝着镜头画，跟刀面一个颜色

uniform vec3 tint = vec3(0.045, 0.048, 0.060);       // 只当“正在挨刀”的记号
uniform float burst = 0.0;
uniform float roll = 0.0;
uniform float away = 1.0;
uniform float sheen : hint_range(0.0, 1.0) = 0.42;   // 试验房里那个“人身上反光多强”的旋钮，乘在 gloss 上，0.42 = 原样

varying vec3 raw_n;                                  // 没翻过的法线：看见的是外头还是里头，只有它说得准
varying vec3 f0v;
varying float back;
varying float busy;                                  // 这一个像素里朝向变得多快：头发丝、线圈细过一个像素，就很大

float dice(vec3 p) {
	return fract(sin(dot(floor(p), vec3(12.9898, 78.233, 37.719)) + roll) * 43758.5453);
}

void vertex() {
	raw_n = MODELVIEW_NORMAL_MATRIX * NORMAL;
	if (burst != 0.0) {
		vec3 q = VERTEX * 15.0;
		float r = dice(q);
		float tip = clamp(1.0 - length(fract(q) - 0.5) * 1.5, 0.0, 1.0);
		vec3 fling = vec3(away, 0.25 - 0.95 * fract(r * 17.0), 0.0);
		fling = (fling * mat3(MODEL_MATRIX)) / dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz);
		fling = normalize(fling * 0.8 + NORMAL * sign(burst) * vec3(0.6, 0.6, 0.0));
		VERTEX += NORMAL * burst * (0.15 + 0.35 * r) + fling * abs(burst) * smoothstep(0.84, 0.97, r) * tip * tip * 9.0;
	}
}

void fragment() {
	float facing = dot(normalize(raw_n), VIEW);
	back = smoothstep(-0.02, -0.25, facing);
	vec3 n = normalize(raw_n) * (facing < 0.0 ? -1.0 : 1.0);
	// 凹凸自己叠，不交给引擎：叠完的朝向还要拿来量它在一个像素里变得多快
	vec2 nm = texture(nor_tex, UV).xy * 2.0 - 1.0;
	n = normalize(mix(n, TANGENT * nm.x + BINORMAL * nm.y + n * sqrt(max(1.0 - dot(nm, nm), 0.0)), bump * (1.0 - back)));
	n = normalize(mix(n, VIEW, thin * (1.0 - smoothstep(0.35, 0.75, abs(facing)))));
	vec3 dx = dFdx(n), dy = dFdy(n);
	busy = smoothstep(0.4, 1.6, dot(dx, dx) + dot(dy, dy));      // 从更低的数算起的话，平时那个远近衣襟的窄边也会当成头发丝压暗，断成一截一截
	NORMAL = n;
	vec3 arm = texture(arm_tex, UV).rgb;
	float y = dot(texture(alb_tex, UV).rgb, vec3(0.2126, 0.7152, 0.0722));
	float lit = burst == 0.0 ? 1.0 : 0.0;            // 挨刀那几格就是一团黑墨，什么光都不吃
	float graze = pow(1.0 - clamp(abs(facing), 0.0, 1.0), 2.4);
	float fe = iron * arm.b;
	ALBEDO = vec3((y * ink + fuzz * graze * (1.0 - real)) * mix(1.0, inside, back) * lit);
	METALLIC = fe;
	ROUGHNESS = clamp(arm.g * rough, mix(matte, 0.2, real), 1.0);
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.6;
	// 引擎自己拿 SPECULAR 去反天光：他身上几乎不反，真东西照旧
	SPECULAR = mix(0.12, 0.5, real) * lit;
	f0v = vec3(mix(0.04, y * ink, fe) * lit);
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT), 0.0, 1.0);
	float in_ = mix(1.0, inside, back);
	float keep = (LIGHT_IS_DIRECTIONAL ? mix(sky, 1.0, real) : mix(fire, 1.0, real)) * in_;
	float glint = (LIGHT_IS_DIRECTIONAL ? mix(shine, 1.0 - dry, real) : mix(fire, 1.0, real)) * in_;
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * 0.3183099 * keep;
	if (ndl > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float ndh = clamp(dot(NORMAL, h), 0.0, 1.0);
		float ndv = max(dot(NORMAL, VIEW), 0.0001);
		float ldh = clamp(dot(LIGHT, h), 0.0, 1.0);
		float a = max(ROUGHNESS * ROUGHNESS, 0.002);
		float q = ndh * a;
		float k = a / (1.0 - ndh * ndh + q * q);
		float d = k * k * 0.3183099;
		float v = 0.5 / mix(2.0 * ndl * ndv, ndl + ndv, a);
		float m = 1.0 - ldh;
		float f = f0v.x + (1.0 - f0v.x) * m * m * m * m * m * step(0.0001, f0v.x);
		f *= mix(smoothstep(0.0, max(soft, 0.001), ndl), 1.0, real) * (1.0 - calm * busy);
		SPECULAR_LIGHT += min(ndl * d * v, 60.0) * f * LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT * glint * gloss * (sheen / 0.42);
	}
}
