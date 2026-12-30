shader_type spatial;
render_mode cull_back, unshaded, shadows_disabled;
// 一处漏往下滴的水：攒大、掉下去、砸开几颗。网格是一颗水珠加六颗溅起来的，都是单位圆球；UV.x = 第几颗（0 是掉的那颗），UV.y = 溅起来的朝哪边、多高。
// 位置全由 drop.gd 一格一格告诉它：since 是松手多久了（负的 = 还挂着）。原点在松手的那一点。

uniform float since = -9.0;
uniform float hang = 0.0;                // 挂着的那颗长到几成
uniform float down = 2.0;                // 往下多少米碰着东西
uniform float splash = 1.0;              // 溅多大，0 = 不溅
uniform float seed = 0.0;                // 每一滴换一个，溅的样子才不重样
uniform float fat = 0.0042;              // 水珠半径（米）
uniform vec3 pull = vec3(0.0, -9.8, 0.0);// 往下坠，露天的还让风带着走
uniform float light_ = 0.34;             // 水珠里映着的天多亮
uniform float skyline = 1000.0;          // 多高往上身后是亮天：衬着天的水是暗的，衬着暗处的水是亮的

varying float show;
varying float tall;

void vertex() {
	vec3 far = (VIEW_MATRIX * MODEL_MATRIX * vec4(0.0, -down * 0.5, 0.0, 1.0)).xyz;
	float dot_ = 2.0 * abs(far.z / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y));      // 画面上一个点在那儿有多大：再小也占一点，不然平时镜头里等于没有
	int k = int(UV.x + 0.5);
	float land = sqrt(2.0 * down / -pull.y);
	vec3 q = VERTEX;
	vec3 p = vec3(0.0);
	show = 0.0;
	if (k == 0) {
		if (since < 0.0) {
			float r = max(fat, dot_ * 0.85) * hang;
			q.y = q.y > 0.0 ? q.y * 1.7 : q.y;                          // 挂着的是上尖下圆
			p = q * r - vec3(0.0, r * 0.7, 0.0);
			show = hang;
		} else if (since < land) {
			vec3 v = pull * since;
			vec3 way = normalize(v - vec3(0.0, 0.001, 0.0));
			p = pull * since * since * 0.5 + q * max(fat * 0.8, dot_ * 0.95) - way * (q.y * length(v) * 0.0095);      // 掉得越快拉得越长：快门开着六十分之一秒那么长
			show = 1.0;
		}
	} else if (splash > 0.0) {
		float s = since - land;
		float h = fract(sin(float(k) * 78.23 + seed * 12.9) * 43758.5);
		float g = fract(sin(float(k) * 39.35 + seed * 7.1) * 24634.6);
		float a = (float(k) + 0.8 * h) * 1.047;
		float up = (0.75 + 0.95 * g) * splash;
		float out_ = (0.16 + 0.34 * h) * splash;
		vec3 v = vec3(cos(a) * out_, up, sin(a) * out_);
		vec3 at = v * s - vec3(0.0, 4.9 * s * s, 0.0);
		if (s > 0.0 && at.y > 0.0) {
			p = pull * land * land * 0.5 + at + q * max(fat * (0.30 + 0.35 * h), dot_ * 0.62);
			show = 1.0;
		}
	}
	VERTEX = p;
	tall = (MODEL_MATRIX * vec4(p, 1.0)).y;
}

void fragment() {
	if (show < 0.02) {
		discard;
	}
	// 水珠里的天是倒着的：底下亮，上头暗，边上收黑
	float up = (INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y;
	float rim = pow(clamp(dot(NORMAL, VIEW), 0.0, 1.0), 0.7);
	float body = light_ * mix(0.22, 1.0, smoothstep(0.35, -0.60, up)) * mix(0.35, 1.0, rim);
	ALBEDO = vec3(body * mix(1.0, 0.22, smoothstep(-0.12, 0.10, tall - skyline)));
}
