import re, sys, markdown, pathlib
src = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2]); tpl = pathlib.Path(sys.argv[3]).read_text(encoding="utf-8")
CH = [("01-世界观.md","world","世界观","World"),("02-剧情.md","story","剧情","Story"),("03-角色.md","people","角色","Characters"),
      ("04-美术.md","art","美术","Art"),("05-战斗.md","combat","战斗","Combat"),("06-地图与关卡.md","map","地图与关卡","Map"),("07-音乐与声音.md","sound","音乐与声音","Sound")]
LABEL = {"已定":("done","已定 · DECIDED"),"待讨论":("open","构思中 · IN PROGRESS"),"未涉及，之后要补":("todo","还没想的 · TODO"),"现有原型":("open","现有原型 · PROTOTYPE")}
def fix(md):
    md = re.sub(r"^# .*\n","",md,count=1)
    md = re.sub(r"(?m)^   (- )", r"    \1", md)                       # 3 空格缩进的子列表
    md = re.sub(r"(?m)^(?!\s*(?:[-*]|\d+\.)\s)(.+)\n(?=\s*(?:[-*]|\d+\.)\s)", r"\1\n\n", md)  # 列表前补空行
    md = re.sub(r"~~(.+?)~~", r"<del>\1</del>", md)
    return md
secs=[]; nav=[]
for i,(fn,aid,title,en) in enumerate(CH,1):
    h = markdown.markdown(fix((src/fn).read_text(encoding="utf-8")), extensions=["tables"])
    h = h.replace("<h4>","<h5>").replace("</h4>","</h5>").replace("<h3>","<h4>").replace("</h3>","</h4>")
    def lab(m):
        t=m.group(1).strip()
        key = "待讨论" if t.startswith("待讨论") else ("现有原型" if t.startswith("现有原型") else t)
        c,n = LABEL.get(key,("open",t))
        return f'<h3 class="lab {c}"><span>{n}</span></h3>'
    h = re.sub(r"<h2>(.*?)</h2>", lab, h)
    h = h.replace("<table>",'<div class="scroll"><table>').replace("</table>","</table></div>")
    no=f"{i:02d}"
    secs.append(f'<section class="chap" id="{aid}"><div class="sep" data-words="{en.upper()},{title}"></div>'
                f'<header class="chead"><span class="no">{no}</span><h2>{title}</h2><span class="en">{en}</span></header>'
                f'<div class="doc">{h}</div></section>')
    nav.append(f'<a class="btn" href="#{aid}"><span>{title}</span><kbd>{no}</kbd></a>')
out.write_text(tpl.replace("{{NAV}}","".join(nav)).replace("{{CHAPTERS}}","\n".join(secs)),encoding="utf-8")
print("ok", out.stat().st_size)
