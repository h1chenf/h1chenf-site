shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_back, fog_disabled;
// 盖在一件东西上头的一层暖（next_pass）：贴着灯的东西不吃房间里那盏灯（底下那层写 no_fire = 1），吃这一层。
// 房间里那盏灯是一个点，离得近的地方会亮到一片白；这里把它当成一团有大小的光，近处也收得住。凹凸照贴图来。
//   灯框自己（cage = 1）：只有朝着罩子的面、侧面擦亮一点；朝外正对人的面照旧是黑的
//   灯杆、挂灯的枝子（cage = 0）：照离灯多远、朝不朝着灯算

uniform sampler2D albedo_tex : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap;
uniform sampler2D arm_tex : hint_default_white, filter_linear_mipmap_anisotropic;
uniform vec3 fire = vec3(0.0, -1.448, 0.0);          // 火苗当中在这件东西自己坐标里的哪儿
uniform float cage : hint_range(0.0, 1.0) = 0.0;
uniform vec3 body = vec3(0.090, -0.085, 0.120);      // 罩子多大半径、从火苗往下到哪儿、往上到哪儿
uniform float soft = 0.25;                           // 那团光多大（米）：越大，近处越不冒白
uniform float on : hint_range(0.0, 1.0) = 0.0;
uniform vec3 warm : source_color = vec3(1.0, 0.66, 0.30);
uniform float power = 1.0;

varying vec3 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec3 tn = vec3(texture(normal_tex, UV).rg * 2.0 - 1.0, 0.0);
	tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.0));                          // 引擎导入凹凸图只留红绿两路，第三路自己算回来
	vec3 n = normalize(TANGENT * tn.x + BINORMAL * tn.y + NORMAL * tn.z);
	mat4 look = VIEW_MATRIX * MODEL_MATRIX;
	vec3 arm = texture(arm_tex, UV).rgb;
	float a = dot(texture(albedo_tex, UV).rgb, vec3(0.2126, 0.7152, 0.0722));
	vec3 src = mix(fire, vec3(fire.x, clamp(at.y, fire.y + body.y, fire.y + body.z), fire.z), cage);
	vec3 to = (look * vec4(src, 1.0)).xyz - VERTEX;
	float d = max(length(to), 0.001);
	vec3 l = to / d;
	float ndl = clamp(mix(dot(n, l), 0.22 + 0.78 * dot(n, l), cage), 0.0, 1.0);
	float fall = mix(1.0 / (d * d + soft * soft), 30.0 * smoothstep(0.17, 0.07, d) * smoothstep(body.z + 0.12, body.z, at.y - fire.y) * smoothstep(body.y - 0.012, body.y + 0.010, at.y - fire.y), cage);
	float gloss = clamp(1.0 - arm.g + 0.35 * arm.b, 0.0, 1.0);
	float shine = pow(clamp(dot(n, normalize(l + VIEW)), 0.0, 1.0), mix(12.0, 70.0, gloss)) * gloss * 0.10;                  // 湿木头上那一点点反光
	ALBEDO = warm * (a + shine) * ndl * fall * power * on * mix(1.0, arm.r, 0.8);
}
