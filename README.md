# h1chenf.com

《烛城》（Taper）设定集网站，部署在 Cloudflare Workers（静态资源），域名 h1chenf.com。

- `docs/`：设定文档快照（来源：claude.ai「烛城」项目里的 01–07 分区文档）
- `build/build.py`、`build/template.html`：把 docs 生成网页
- `public/index.html`：生成好的网页，Cloudflare 只部署这个文件夹

更新流程：改 docs → `python3 build/build.py docs public/index.html build/template.html` → 提交推送 → Cloudflare 自动部署。

部署：Cloudflare Workers「h1chenf」已连接本仓库 main 分支，推送即自动部署。
