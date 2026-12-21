# 从零搭建 Gitiu Journal

启动包里已经有引擎、模板、样式和 GitHub Actions。每个博客用自己的 GitHub 仓库保存文章、留言、配置和生成结果。

## 第一次上线

1. 创建一个空的个人 GitHub 仓库，默认分支使用 `main`。如果用 GitHub 提供的根站点地址，仓库名用 `你的用户名.github.io`。使用自己的域名时，可以选其他仓库名，并在 GitHub Pages 设置里连接该域名。
2. 把 ZIP 解压后的文件放到仓库根目录，包括隐藏的 `.github/`，提交到 `main`。可以用 GitHub Desktop 克隆仓库后复制文件，再提交和推送。`config.json` 和 `.github/` 应直接位于仓库根目录。
3. 编辑 [config.json](config.json)。将 `repository` 改成实际的 `用户名/仓库名`，将 `homeUrl` 改成 HTTPS 根地址。再填写 `title`、`subTitle`，有需要可以设置 `startSite`（月/日/年）。本版页面资源使用根地址，`用户名.github.io/项目名` 这类带路径的网址暂不支持。
4. 在 **Settings → Pages** 中，把发布来源选为 **GitHub Actions**。引擎已包含在 `engine/`，发布使用仓库自动提供的 `GITHUB_TOKEN`。
5. 在 **Issues → Labels** 创建 `about`、`link`、`文章` 和 `说说` 四个标签。用仓库所有者账号建立三条开放的 Issue，分别给关于页、友链页和第一篇文章加 `about`、`link` 和 `文章`。每种独立页各一条。初次搭站内容不齐时，构建会提示缺少内容。
6. 在 **Actions → Publish journal** 点 **Run workflow**，选择 `main`。等构建、发布和部署都通过，再打开 `homeUrl`。自定义域名要先完成 DNS 和 GitHub Pages 的域名设置。

[设置 GitHub Pages 发布来源](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [连接自定义域名](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site) · [手动运行 GitHub Actions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

## 日常发文

用仓库所有者账号在 **Issues** 新建 Issue，填标题、正文和 `文章` 或 `说说` 标签。编辑原 Issue 可以修改文章，关闭可以从博客下架，重新打开可以恢复。关于和友链继续编辑各自的原 Issue。

文章和留言存放在 GitHub 的 Issues。发布时生成 Markdown 备份、RSS 和归档。`publication.json` 初始为空，迁移旧站且需要保留原地址时再填写。

## 修改样式

全站颜色和字体在 [base.css](tools/journal/base.css)，首页在 [home.css](tools/home/home.css)，正文在 [reading.css](tools/journal/reading.css)。页面结构在 [home.html](tools/journal/templates/home.html) 和 [page.html](tools/journal/templates/page.html)。在仓库网页打开文件，点铅笔编辑。建议先开 PR，等 **Check journal preview** 通过，再合入 `main`。正式生成的 `docs/` 会随发布更新。

在电脑或云端开发环境中，安装 Python 3.11，用锁定依赖运行样例预览。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r tools/requirements.txt
.\.venv\Scripts\python.exe tools/build_site.py preview
~~~

预览地址为 [http://127.0.0.1:4173/](http://127.0.0.1:4173/)。Linux 或 macOS 使用 `.venv/bin/python`。预览使用虚构示例和同一套模板，无需令牌。

## 更新引擎和回退

引擎源码在 [engine/](engine/) 内，发行版本记录在 [engine/pyproject.toml](engine/pyproject.toml)。升级时保留已有的配置、Issues 和 `publication.json`。建议在分支上应用新版引擎或模板，检查预览和发布结果。要回退，可以撤回相应的源码改动，再从当前 Issues 重新构建。
