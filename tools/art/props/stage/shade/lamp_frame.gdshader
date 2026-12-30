shader_type spatial;
render_mode fog_disabled;
// 灯框、灯绳：跟别的铁和绳子一样的表面，只是不吃雾。灯把自己跟前的雾照得很亮，框要是也糊一层，就看不出是一圈黑托着一块亮。
#include "res://shade/surface.gdshaderinc"
