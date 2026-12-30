shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, shadows_disabled, specular_disabled, ambient_light_disabled;
// 雨丝和溅起来的水点。自己不发亮：只有灯和逆光照到的才看得见，黑的地方雨是看不见的，真雨就是这样。
// 每一根是一片顺着落下方向拉长的小面，永远拿宽的那面对着镜头。

uniform float seen : hint_range(0.0, 4.0) = 0.5;     // 整体看得见几成
uniform float blur_per_m = 0.10;                     // 离打斗的面每远一米，糊开多少（假的景深，近处的雨丝又粗又淡）
uniform float fine = 1.0;                            // 画面放大几倍画的（look.gd 的高档）：“两个像素宽”说的是屏幕上的像素
varying float fade;
varying float soft;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	vec3 along = normalize(MODEL_MATRIX[1].xyz);
	float len = length(MODEL_MATRIX[1].xyz);
	float wid = length(MODEL_MATRIX[0].xyz);
	vec3 eye = (INV_VIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 side = normalize(cross(along, eye - origin));
	float off = abs(origin.z) * blur_per_m;
	soft = 1.0 + off;
	// 雨丝比一个像素还细，照实画会断成虚线：最少画两个像素宽，宽了几倍就淡几倍，看上去一样细但是连着的
	float pixel = 2.0 * -(VIEW_MATRIX * vec4(origin, 1.0)).z / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float want = abs(VERTEX.x) * 2.0 * wid * soft;
	float back = smoothstep(2.0, 9.0, -origin.z);         // 亭子后头、天上那些：主美要细三成、淡四成，不然右上角一片白道子
	float real = max(want * mix(1.0, 0.7, back), pixel * fine * mix(2.0, 2.8, back));
	vec3 wp = origin + side * sign(VERTEX.x) * real * 0.5 + along * VERTEX.y * len;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(wp, 1.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(eye - origin), 0.0)).xyz);
	float front = smoothstep(1.6, 2.4, origin.z);         // 亭子和人前头那些再淡四分之一：白道子不能比人还显眼（主美定的）
	fade = COLOR.a * want / max(want, pixel * fine * mix(2.0, 2.8, back)) * mix(1.0, 0.55, back) * mix(1.0, 0.75, front);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float across = 1.0 - smoothstep(0.0, 1.0, abs(p.x));
	float ends = smoothstep(1.0, 0.55, abs(p.y));
	ALBEDO = vec3(1.0);
	ALPHA = across * ends * fade / soft;
}

void light() {
	// 雨滴把光往前折：光在雨丝后头（逆光）最亮，从镜头这边打过去的几乎看不见
	float fwd = clamp(-dot(LIGHT, VIEW) * 0.5 + 0.5, 0.0, 1.0);
	float phase = 0.10 + 1.9 * fwd * fwd * fwd;
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * phase * seen * 0.3183;
}
