# h1chenf.com

《烛城》（Taper）设定集网站，部署在 Cloudflare Workers（静态资源），域名 h1chenf.com。

- `docs/`：设定文档快照（01–07 分区设定 + `08-美术统一感规范.md` 跨 AI 强制美术规范）
- `CLAUDE.md` / `AGENTS.md`：供 AI 协作者自动加载的规范入口
- `build/build.py`、`build/template.html`：把 docs 生成网页（支持表格、代码块与勾选框）
- `public/index.html`：生成好的网页，Cloudflare 只部署这个文件夹

更新流程：改 `docs/` 或 `build/` 并推送到 `main` → GitHub Actions 自动执行 `python3 build/build.py docs public/index.html build/template.html` 并提交 `public/index.html` → Cloudflare Workers「h1chenf」自动部署。
