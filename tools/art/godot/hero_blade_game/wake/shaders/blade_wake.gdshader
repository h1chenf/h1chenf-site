// 刀痕（12-17 制作人：挥刀不要一道白光，要透明的、让空间轻微波动的效果来表达刀的轨迹）。
// 不画任何颜色。把刀扫过的那片空间当成一片厚薄不匀的透明东西（外缘陡、里面有几道顺着刀路的细脊）：
// 隔着它看，背后的画面被折一下（厚薄变化越急的地方折得越多），脊上略亮、脊两边略暗——都是拿背后的画面本身乘出来的，
// 所以黑的地方还是黑、亮的地方不会变白。刀过去之后那几道脊往外荡开、变平、消失。
// 网格是 blade_wake.gd 照 hero_sprites.json 的 wake 铺的一条带子：UV.x = 顺着刀走的方向 0→1（1 = 刀现在的位置），
// UV.y = 0 内缘（护手那侧）→ 1 外缘（刀尖那侧）；顶点色 RG = 刀在这一点往哪边走，B = 强弱。
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear;
uniform float age = 0.0;                       // 这条带子开始之后过了多少秒（游戏时间：顿帧时跟着停住）
uniform float sweep = 0.04;                    // 刀从带子这头扫到那头用多少秒
uniform float life = 0.34;                     // 扫过之后多少秒内荡完
uniform float amp = 2.0;                       // 最多把背后的画面折开多少个屏幕像素
uniform float drift = 5.0;                     // 那几道脊每秒往外荡几道
uniform float ridges = 3.0;                    // 横向几道脊
uniform float drag = 0.5;                      // 刀刚过时顺着刀路把画面带走多少（amp 的几倍），很快松回去
uniform float sheen = 0.05;                    // 脊上亮、脊边暗的幅度（乘在背后的画面上）；0 = 只折不改明暗
uniform float prof = 0.0;                      // 带子的样子：0 立着抡的弧（外缘厚）1 刺（正中厚）2 贴地荡开（内缘厚）3 横扫（外缘厚，起头在身后所以前半弱、越到刀跟前越清楚）
uniform float face = 1.0;                      // 朝左时网格左右镜像，方向跟着翻
uniform float seed = 0.0;
uniform float gain = 1.0;                      // 这一条整体强多少倍（刺的带子窄，给得高一点）
uniform float unit = 1.0;                      // 像素世界 1px 在屏幕上多大（残亭里约 6）
uniform bool pixel = false;                    // 像素房间：整像素地折、明暗只分三档，不出半透明和渐变

varying vec2 v_dir;
varying float v_w;

void vertex() {
	v_dir = COLOR.rg * 2.0 - 1.0;
	v_w = COLOR.b;
}

// 这一点的“厚度”（0–1）。tau = 刀扫过这里之后过了多久。
float thick(float u, float v, float tau) {
	if (tau <= 0.0) {
		return 0.0;
	}
	// 外缘和那几道脊不走正圆：顺着刀路轻轻起伏，不然像一圈玻璃罩的边
	v += (0.03 * sin(u * 13.0 + seed * 2.0) + 0.018 * sin(u * 31.0 + seed * 7.0)) * smoothstep(0.0, 0.3, u);
	float across;
	float along;
	if (prof < 0.5) {
		across = smoothstep(0.0, 0.75, v) * (1.0 - smoothstep(0.84, 0.98, v));
		along = smoothstep(0.0, 0.3, u) * (1.0 - smoothstep(0.78, 0.99, u));
	} else if (prof < 1.5) {
		across = pow(max(sin(3.14159 * clamp(v, 0.0, 1.0)), 0.0), 1.5);
		along = smoothstep(0.0, 0.4, u) * (1.0 - smoothstep(0.8, 0.99, u));
	} else if (prof < 2.5) {
		across = smoothstep(0.0, 0.2, v) * (1.0 - smoothstep(0.3, 1.0, v));
		along = smoothstep(0.0, 0.25, u) * pow(clamp(1.0 - u, 0.0, 1.0), 1.3);
	} else {
		across = smoothstep(0.0, 0.75, v) * (1.0 - smoothstep(0.84, 0.98, v));
		along = smoothstep(0.15, 0.65, u) * (1.0 - smoothstep(0.93, 1.0, u));
	}
	float k = 6.28318 * ridges;
	float wander = 1.9 * sin(u * 3.1 + seed) + seed * 5.0;
	float rip = 0.5 + 0.5 * sin(k * v - 6.28318 * drift * tau + wander);
	float fine = 0.5 + 0.5 * sin(k * 2.3 * v + 6.28318 * drift * 0.6 * tau + seed * 3.0 + 2.0 * sin(u * 5.0));
	float patchy = 0.72 + 0.28 * sin(u * 8.0 + v * 5.0 + seed * 4.0);       // 一段强一段弱，不是从头到尾一样匀的弧线
	float fade = exp(-tau / (life * 0.42)) * (1.0 - smoothstep(life * 0.6, life, tau));
	return across * along * mix(0.4, 1.0, rip) * mix(0.82, 1.0, fine) * patchy * fade * smoothstep(0.0, 0.012, tau);
}

void fragment() {
	float u = UV.x;
	float v = UV.y;
	float tau = age - u * sweep;
	vec2 off = vec2(0.0);
	float lum = 1.0;
	float w = v_w * gain;
	if (tau > 0.0 && w > 0.003) {
		float k = 6.28318 * ridges;
		float ev = 0.25 / k;
		float eu = 0.012;
		float h0 = thick(u, v, tau);
		float hv1 = thick(u, v + ev, tau);
		float hv0 = thick(u, v - ev, tau);
		float hu1 = thick(u + eu, v, tau - eu * sweep);
		float hu0 = thick(u - eu, v, tau + eu * sweep);
		float gv = clamp((hv1 - hv0) / (2.0 * ev) / k, -0.6, 0.6);     // 横向厚薄变化（按脊的宽度归一）
		float gu = clamp((hu1 - hu0) / (2.0 * eu) / 12.0, -0.5, 0.5);   // 顺着刀路的变化（主要在刀锋刚过的那条线上）
		float cv = (hv1 - 2.0 * h0 + hv0) / (ev * ev) / (k * k);   // 脊上为负、脊边为正
		vec2 t = normalize(vec2(v_dir.x * face, v_dir.y) + vec2(0.0001, 0.0));
		vec2 n = vec2(-t.y, t.x);
		vec2 grad_v = vec2(dFdx(v), dFdy(v));
		if (dot(n, grad_v) < 0.0) {
			n = -n;
		}
		float pull = drag * h0 * exp(-tau / 0.045);
		// 带子窄的地方（横扫的刀从侧面看是薄薄一片）几道脊挤在一起：那里折得轻一些、不描亮暗，不然会挤成几根细白线
		float gap = 1.0 / max(length(grad_v), 0.00001) / unit / ridges;      // 相邻两道脊隔多远（像素世界的像素）
		float roomy = smoothstep(1.5, 5.0, gap);
		off = (-(n * gv * 2.0 + t * gu * 0.7) + t * pull) * amp * w * mix(0.5, 1.0, roomy);
		lum = 1.0 - cv * sheen * 4.0 * w * roomy;
	}
	vec2 px = SCREEN_PIXEL_SIZE;
	vec2 suv = SCREEN_UV - off * px;           // 画面往 off 那边挪 = 到反方向取样
	if (pixel) {
		suv = (floor(SCREEN_UV / px) + 0.5 - round(off)) * px;
		// 亮的那一档给得比暗的低：要的是空气被搅了一下，不是一根亮线
		lum = lum > 1.0 + sheen * 0.5 ? 1.0 + sheen * 0.6 : (lum < 1.0 - sheen * 0.5 ? 1.0 - sheen * 0.8 : 1.0);
	} else {
		lum = clamp(lum, 1.0 - sheen * 1.2, 1.0 + sheen * 0.8);
	}
	vec3 c = texture(screen_tex, suv).rgb * lum;
	// 几条带子叠在一起时（断岳：一道弧 + 贴地两圈），弱的地方让下面那条透出来，不留带子边的硬接缝
	float a = pixel ? ((round(off) == vec2(0.0) && lum == 1.0) ? 0.0 : 1.0)
		: clamp(length(off) / 0.6 + abs(lum - 1.0) / 0.01, 0.0, 1.0);
	COLOR = vec4(c, a);
}
