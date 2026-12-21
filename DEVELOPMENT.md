# 博客开发与发布

页面模板、样式和发布流程在这个仓库维护。你的本地副本是 `gitiu-journal-copy`。私有引擎 [gitiu-blog-engine](https://github.com/gitiu/gitiu-blog-engine) 负责读取公开内容并生成快照，本站从快照生成 `docs/`。构建会重新生成 `docs/`，因此页面改动应提交到模板、样式或静态资源的源文件。

## 页面源文件

| 修改内容 | 入口 |
| --- | --- |
| 全站字体、浅色和深色配色 | [base.css](tools/journal/base.css) |
| 导航、按钮、页脚、页标题 | [journal.css](tools/journal/journal.css)、[heading.css](tools/journal/heading.css) |
| 主题切换与加载时的初始主题 | [home.js](tools/home/home.js)、[theme.html](tools/journal/theme.html)、[render.py](tools/render.py) |
| 首页、分页首页、湖景 | [home.html](tools/journal/templates/home.html)、[home.css](tools/home/home.css)、[lake.svg](tools/home/lake.svg)、[motion.js](tools/home/motion.js) |
| 共用内页结构 | [page.html](tools/journal/templates/page.html)、[pages.py](tools/journal/pages.py) |
| 归档、站内搜索和标签筛选 | [archive.css](tools/journal/archive.css)、[archive.js](tools/journal/archive.js) |
| 说说时间线 | [talk.css](tools/journal/talk.css)、[render.py](tools/render.py) |
| 文章、关于、目录和留言 | [reading.css](tools/journal/reading.css)、[toc.js](tools/journal/toc.js)、[reading.js](tools/journal/reading.js) |
| 友链、交换友链说明 | [friends.css](tools/journal/friends.css)、[pages.py](tools/journal/pages.py) |
| 照片灯箱、响应式图片 | [viewer.css](tools/journal/viewer.css)、[lightbox.js](static/plugins/lightbox.js)、[gitiu-image-optimize.py](tools/gitiu-image-optimize.py) |

字标和站点图标在 [static/logos](static/logos/)。主题实验室、设计预览和三个示例首页在 [static/pages](static/pages/)，示例使用各自的页面及 [gitiu-demos.css](static/gitiu-demos.css)。正式博客使用上表的模板和样式。

## 用本地样例预览

在博客仓库根目录打开 PowerShell。使用 Python 3.11 或更高版本，和线上构建保持一致时可选 Python 3.11。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r tools/requirements.txt
.\.venv\Scripts\python.exe tools/build_site.py preview
```

打开 [本地博客](http://127.0.0.1:4173/)。预览使用离线样例，同样经过站点生成、图片优化和静态检查，无需 GitHub 令牌。编辑源文件后，按 `Ctrl+C` 结束服务，再运行预览命令生成最新页面。

也可以生成指定目录，留给浏览器验收使用。首次运行以下命令时，使用尚不存在的输出目录。

```powershell
.\.venv\Scripts\python.exe tools/build_site.py preview --output output/style-preview
.\.venv\Scripts\python.exe -m http.server 4173 --bind 127.0.0.1 --directory output/style-preview/docs
```

另开 PowerShell，在仓库根目录执行。需要 Node.js。

```powershell
npx --yes --package @playwright/cli playwright-cli -s=journal-preview open http://127.0.0.1:4173 --headed
npx --yes --package @playwright/cli playwright-cli -s=journal-preview run-code --filename=tools/responsive-audit.js --raw
npx --yes --package @playwright/cli playwright-cli -s=journal-preview run-code --filename=tools/archive-audit.js --raw
npx --yes --package @playwright/cli playwright-cli -s=journal-preview run-code --filename=tools/friends-audit.js --raw
npx --yes --package @playwright/cli playwright-cli -s=journal-preview run-code --filename=tools/lightbox-audit.js --raw
npx --yes --package @playwright/cli playwright-cli -s=journal-preview run-code --filename=tools/theme-paint-audit.js --raw
```

默认预览端口为 4173。端口被占用时，可运行 `preview --port 4174` 换一个端口。上述浏览器命令使用 4173。

用手机和桌面宽度复查首页与第二页、归档搜索、友链展开、文章照片，以及浅色、深色和跟随系统。检查归档搜索的有结果和无结果两种状态。修改配色时，也要到文章页确认首次绘制和切页时的背景色。

## 写文章和查看留言

- 在 [博客仓库的 Issues](https://github.com/gitiu/gitiu-journal/issues) 写 Markdown。引擎发布仓库所有者创建、仍开放且带标签的 Issue。独立页使用 `about` 和 `link` 标签，分别生成关于和友链页。
- [config.json](config.json) 管理站点名称、地址和分页数量，其中 `avatarUrl` 是页面分享图的站内路径。[publication.json](publication.json) 按现用 Issue 编号保留旧文章地址和原发表时间。只是改标题或正文时应保留这张映射。
- 留言写在相应的公开 Issue 下，构建时随正文生成到文章页。其他读者新增的留言会随下次构建同步。页面上的留言按钮展开已有内容，“去 GitHub 留言”打开对应的 Issue。

## 发布功能

- 文章、说说、标签、置顶、归档搜索及 RSS 都从 Issue 数据生成。原来的文章地址和日期由 `publication.json` 保留。各篇 Markdown 原文写入 `backup/`。
- 首页、友链、图片灯箱、文章目录、代码复制和主题切换由这个仓库的模板、CSS 和脚本维护。公式在构建时转换成页面内的 MathML。
- 站点样式和交互通过版本库里的源文件管理。文章配置提供标签、路由、日期和元数据。访客统计与通用脚本注入入口已移除。

## 用真实内容构建

在博客仓库根目录，假设私有引擎克隆在旁边的 `gitiu-blog-engine` 目录。第一条命令读取环境中已有的只读 `GITHUB_TOKEN`，用于访问博客仓库的内容。选用尚不存在的快照路径和构建输出路径。

```powershell
.\.venv\Scripts\python.exe ../gitiu-blog-engine/blog_engine.py --repo gitiu/gitiu-journal --project . --output output/journal-snapshot
.\.venv\Scripts\python.exe tools/build_site.py assemble output/journal-snapshot output/journal-site
.\.venv\Scripts\python.exe -m http.server 4173 --bind 127.0.0.1 --directory output/journal-site/docs
```

本地的 `preview` 和线上使用的 `assemble` 共用站点组装和校验。构建结果应先通过 [journal-audit.py](tools/journal-audit.py) 的链接、归档、RSS 等检查，再交给浏览器核对页面和交互。

## 发布和回退

[Check journal preview](https://github.com/gitiu/gitiu-journal/actions/workflows/journal-check.yml) 会为提交到 `main` 的变更和分支 PR 构建离线快照，无需私有仓库令牌。分支预览的这项检查只验证生成结果。

模板、样式、配置等源文件推送到 `main` 后，由 [Publish journal](https://github.com/gitiu/gitiu-journal/actions/workflows/blog-build.yml) 读取固定版本的引擎，生成并检查页面，写回 `docs/` 和备份，再部署 GitHub Pages。发布用的 `docs/` 只包含可公开的页面和资源，引擎源码留在私有仓库。仓库所有者的 Issue 或留言更新可触发构建。也可以在 Actions 里选择 `main`，点击 `Run workflow`。发布后在 [正式博客](https://www.gitiu.com/) 核对对应页面。

样式或模板改动需要回退时，用 `git revert <源文件改动提交号>` 创建回退提交，将回退提交推到 `main`，在 Actions 查看构建结果，必要时手动运行工作流。让构建根据当前 Issues 重新生成页面，文章和留言因此会继续使用最新内容。

## 导出新站启动包

把通过验证的博客源码与引擎源码放在相邻目录。在博客仓库根目录运行下面的命令。

~~~powershell
python tools/export_starter.py --engine ../gitiu-blog-engine --output ../releases/Gitiu-Journal-1.0.0.zip
python tools/check_starter.py ../releases/Gitiu-Journal-1.0.0.zip
~~~

选择一个新的输出文件名。检查命令用全新目录和虚构的 Issues 测试发文、编辑、留言和下架，需要先装好样式构建依赖。导出器仅打包模板、样式、引擎、测试和发布工作流，生成空白站点配置与安装手册。每个使用者填写自己的仓库和 HTTPS 根网址，GitHub Actions 从该仓库读取文章。ZIP 中的 `MAINTENANCE.md` 有从零搭建的步骤。
