shader_type spatial;
render_mode cull_back, shadows_disabled;
// 水田的水面。水自己几乎是黑的，看见的全是倒影：有“倒影”那张图（mirror.gd 从水底下反着画的）就贴它，没有就靠引擎的屏幕反射。
// 雨点打出的圈、风吹的细纹都只是把倒影拉歪一点。

uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D waves : filter_linear_mipmap, repeat_enable, hint_normal;
uniform mat4 mirror_vp;
uniform float use_mirror : hint_range(0.0, 1.0) = 0.0;      // 1 = 贴倒影图，0 = 屏幕反射
uniform float wave : hint_range(0.0, 1.0) = 0.30;           // 细纹多大
uniform float ripple : hint_range(0.0, 2.0) = 0.8;          // 雨圈多强
uniform vec3 body : source_color = vec3(0.06, 0.06, 0.06);  // 水自己的颜色（泥水）
uniform float gain : hint_range(0.0, 2.0) = 1.0;            // 倒影整体多亮

varying vec3 w_pos;

vec3 hash3(vec2 p) {
	vec3 q = vec3(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)), dot(p, vec2(419.2, 371.9)));
	return fract(sin(q) * 43758.5453);
}

// 雨点打出的圈：一格一个，往外走、越走越淡，每一轮换个地方。镜头贴着水看，圈在画面里压得很扁，所以画得比真的大一号，不然只剩一条线。
// 返回水面往哪边歪；lip = 圈沿上翻起来的那一线
vec2 rings(vec2 p, float t, out float lip) {
	vec2 acc = vec2(0.0);
	lip = 0.0;
	for (int layer = 0; layer < 4; layer++) {
		float k = float(layer);
		float cell = 0.95 + 0.43 * k;                                     // 四层格子，大小岔开，看不出是格子
		vec2 q = p / cell + k * 17.3;
		vec2 id = floor(q);
		vec3 h = hash3(id + k * 31.0);
		float beat = t * (0.85 + 0.45 * h.z) + h.x * 9.0;
		float life = fract(beat);
		vec3 g = hash3(id + floor(beat) * 7.7 + k * 5.0);
		vec2 d = (fract(q) - 0.5 - (g.xy - 0.5) * 0.36) * cell;            // 离落点多远，米
		float r = length(d);
		float far = pow(life, 0.75) * (0.34 + 0.12 * k) * (0.7 + 0.6 * g.z);           // 圈走到多远
		float fade = pow(1.0 - life, 1.3) * smoothstep(0.0, 0.06, life);
		float w = (r - far) / 0.040;
		float w2 = (r - far * 0.55) / 0.032;                               // 里头还跟着一圈小的
		acc += d / max(r, 0.0001) * (-w * exp(-w * w * 0.5) - 0.6 * w2 * exp(-w2 * w2 * 0.5)) * fade;
		lip += exp(-w * w) * fade;
	}
	return acc;
}

void vertex() {
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 a = texture(waves, w_pos.xz * vec2(0.10, 0.26) + vec2(TIME * 0.011, TIME * 0.005)).xy - 0.5;
	vec2 b = texture(waves, w_pos.xz * vec2(0.34, 0.71) - vec2(TIME * 0.014, TIME * 0.019)).xy - 0.5;
	float lip;
	vec2 ring = rings(w_pos.xz, TIME, lip) * ripple;
	vec2 slope = (a + b * 0.6) * wave * 0.10 + ring * 0.030;
	vec3 up = normalize(vec3(slope.x, 1.0, slope.y));
	NORMAL = normalize((VIEW_MATRIX * vec4(up, 0.0)).xyz);
	ALBEDO = body;
	ROUGHNESS = 0.02;
	SPECULAR = 0.36;
	if (use_mirror > 0.5) {
		vec4 c = mirror_vp * vec4(w_pos, 1.0);
		vec2 uv = c.xy / c.w * 0.5 + 0.5;
		uv.y = 1.0 - uv.y;
		uv += vec2(slope.x * 0.5, slope.y * 2.2);                      // 离水面越高的东西歪得越多，这里取个中间的数
		vec3 seen = textureLod(mirror, clamp(uv, vec2(0.002), vec2(0.998)), 0.0).rgb;
		float f = 0.02 + 0.98 * pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 5.0);
		// 圈朝我们这边的坡映着低处的亮雾，背过去的坡映着高处的黑云：一亮一暗，圈才看得出来
		float turn = clamp(1.0 + ring.y * 1.1, 0.25, 2.6);
		EMISSION = seen * f * gain * turn + seen * f * gain * lip * ripple * 0.55 + vec3(lip * ripple * 0.006);
		SPECULAR = 0.0;                                               // 倒影已经贴上了，别再叠一层屏幕反射
		ROUGHNESS = 1.0;
	}
}
