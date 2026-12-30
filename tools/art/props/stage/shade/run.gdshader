shader_type spatial;
render_mode cull_back, shadows_disabled;
// 引水的麻线外头那一层：麻有毛边，光绕得过来，背着光也不是一根黑线（黑线只留给他手上那根）；水裹着线往下走，隔一截鼓起一颗，鼓的地方亮。
// 套在 zc_leak_cord 外头再画一遍，只画线，橛子和绕着的那几圈不画。top、foot = 线的两头，模型自己的坐标。有光才亮，黑屋里它也是黑的。

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 top = vec3(1.930, 2.480, 0.0);
uniform vec3 foot = vec3(0.020, 0.352, 0.0);
uniform float every = 0.165;             // 隔多远鼓一颗（米），有长有短
uniform float fast = 0.42;               // 一秒走多少米
uniform float fat = 0.0030;              // 鼓起来多高
uniform float lift = 1.75;               // 麻的深浅整体乘几
uniform float round_ : hint_range(0.0, 1.0) = 0.62;      // 光绕过来几成
uniform float still = -1.0;              // 拍照：停在第几秒，负的 = 照常走

varying float far;
varying float bead;                      // 带进 light()：鼓的地方是一颗水，四面的光都收得进来

float dice(float n) {
	return fract(sin(n * 91.7 + 3.1) * 43758.5453);
}

float bulge(float s) {                   // 鼓的那一颗：前头圆，后头拖一截
	float c = (s - fast * (still < 0.0 ? TIME : still)) / every;
	float i = floor(c);
	float x = c - i - (0.30 + 0.50 * dice(i));
	x /= x > 0.0 ? 0.055 : mix(0.09, 0.24, dice(i + 17.0));
	return smoothstep(0.24, 0.62, dice(i + 5.0)) * exp(-x * x);          // 有大有小，有的地方空着
}

void vertex() {
	far = dot(VERTEX - top, normalize(foot - top));
	float dot_ = 2.0 * abs((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).z / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y));      // 画面上一个点在那儿有多大：平时镜头里鼓起来的也得占得住一点
	float b = bulge(far) * max(fat, dot_ * 0.40);
	VERTEX += NORMAL * (0.0006 + dot_ * 0.16 + b) - vec3(0.0, b * 0.5, 0.0);          // 线本身也垫粗一点点，平时镜头里才连得成一根
}

void fragment() {
	if (far < 0.14 || far > distance(top, foot) + 0.02) {
		discard;
	}
	float b = bulge(far);
	vec3 tn = vec3(texture(normal_tex, UV).rg * 2.0 - 1.0, 0.0);
	tn.xy *= 1.0 - 0.8 * b;
	tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.0));
	NORMAL = normalize(TANGENT * tn.x + BINORMAL * tn.y + NORMAL * max(tn.z, 0.05));
	ALBEDO = vec3(dot(texture(albedo_tex, UV).rgb, vec3(0.2126, 0.7152, 0.0722)) * lift);
	ROUGHNESS = mix(0.42, 0.10, b);
	SPECULAR = 0.45;
	bead = b;
}

void light() {
	float s = dot(NORMAL, LIGHT);
	float body = mix(clamp(s, 0.0, 1.0), clamp((s + 1.6) / 2.6, 0.0, 1.0), round_);
	DIFFUSE_LIGHT += mix(body, 1.9, 0.70 * bead) * ATTENUATION * LIGHT_COLOR * 0.3183099;
	if (s > 0.0) {
		vec3 h = normalize(VIEW + LIGHT);
		float a = mix(90.0, 12.0, ROUGHNESS);
		SPECULAR_LIGHT += pow(clamp(dot(NORMAL, h), 0.0, 1.0), a) * s * 0.10 * ATTENUATION * LIGHT_COLOR * SPECULAR_AMOUNT;
	}
}
