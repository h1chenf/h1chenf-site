shader_type canvas_item;
render_mode unshaded;
// 胶片后期，铺在三维画面上、界面底下。只做冲印那一步：反差的弯、颗粒、暗角。
// 不在这里挑颜色：画面里的颜色只从火来，材质和灯已经管住了，这里不加也不减。

uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform float curve : hint_range(0.0, 1.0) = 0.35;       // 反差的弯：暗的更沉，亮的更亮，两头收得软
uniform float black : hint_range(0.0, 0.08) = 0.012;     // 最黑的地方也留一点底，像片基
// 颗粒照过场动画那一档（CG 导演 12-30 给飞宇看过的“细颗粒”）调的，两边一样，切过场时画面不跳：
// 灰的不带颜色，中间灰的地方最重，纯黑纯白只剩三成半，一秒换 15 回。
uniform float grain : hint_range(0.0, 0.1) = 0.015;      // 颗粒多重：中间灰那儿明暗抖多少（标准差，明暗按 0 到 1 算）
uniform float grain_size : hint_range(1.0, 6.0) = 2.75;  // 一粒几个像素（按 1080p），边是软的
uniform float grain_rate = 15.0;                         // 一秒换几回
uniform float vignette : hint_range(0.0, 1.0) = 0.32;    // 四角压暗多少
uniform float weave : hint_range(0.0, 0.05) = 0.0;       // 整张画面忽明忽暗，默认关

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float speck(vec2 cell, float tick) {
	return hash(vec3(cell, tick)) + hash(vec3(cell + 71.7, tick + 3.0)) - 1.0;
}

void fragment() {
	vec3 c = texture(screen, SCREEN_UV).rgb;
	float y = dot(c, vec3(0.2126, 0.7152, 0.0722));
	// 只有火有颜色：红比蓝多的才是火照到的，冷的、雾存下来那一点点偏黄变灰。门槛放得低：灯晕化开的外圈只多一成，抹掉灯就小了一圈
	float warm = (c.r - c.b) / max(max(c.r, c.g), 0.004);
	c = mix(vec3(y), c, smoothstep(0.012, 0.050, warm));
	// 反差：按明暗算一条 S 弯，颜色跟着明暗等比例走，色相不动
	float s = y * y * (3.0 - 2.0 * y);
	float y2 = mix(y, s, curve);
	c *= y2 / max(y, 0.0001);
	// 颗粒：一格一个随机数，格和格之间抹匀，所以每一粒边是软的
	vec2 res = 1.0 / SCREEN_PIXEL_SIZE;
	vec2 at = SCREEN_UV * res / (grain_size * res.y / 1080.0);
	vec2 cell = floor(at);
	vec2 f = fract(at);
	float tick = floor(TIME * grain_rate);
	float g = mix(mix(speck(cell, tick), speck(cell + vec2(1.0, 0.0), tick), f.x), mix(speck(cell + vec2(0.0, 1.0), tick), speck(cell + vec2(1.0, 1.0), tick), f.x), f.y) * 3.674;      // 乘完标准差是 1
	c += g * grain * (0.35 + 2.6 * y2 * (1.0 - y2));
	// 暗角
	vec2 q = SCREEN_UV * 2.0 - 1.0;
	q.x *= 0.82;
	c *= 1.0 - vignette * smoothstep(0.55, 1.45, length(q));
	if (weave > 0.0) {
		c *= 1.0 + (hash(vec3(7.0, 3.0, tick)) - 0.5) * weave;
	}
	COLOR = vec4(max(c, vec3(0.0)) * (1.0 - black) + black, 1.0);
}
