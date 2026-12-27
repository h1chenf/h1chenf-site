shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// 主角、敌人：黑的影子。灯跟前朝灯的那一侧沾一点暖，天光从上头来一点点，都淡，黑还是黑；不描边，不带光圈。
uniform vec3 tint = vec3(0.035, 0.037, 0.043);
uniform vec3 sky = vec3(0.0);        // 朝上的面沾多少天光
uniform vec4 lamp = vec4(-5.8, 1.62, -1.0, 0.0);       // 门口那盏灯在哪、照多亮
uniform vec3 warm = vec3(1.0, 0.66, 0.36);
varying vec3 at;
varying vec3 n;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	n = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 l = lamp.xyz - at;
	float d = dot(l, l);
	vec3 m = normalize(n);
	float k = lamp.w * clamp(dot(m, normalize(l)) * 0.8 + 0.2, 0.0, 1.0) / (1.0 + d);
	ALBEDO = tint + sky * smoothstep(0.2, 1.0, m.y) + warm * k;
}
