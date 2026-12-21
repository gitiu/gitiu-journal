# 在 GitHub 上维护博客

用电脑上的 GitHub 网页登录 `gitiu`，就能发文、改样式、查看发布结果。平时维护无需把代码下载到电脑。

- [gitiu-journal](https://github.com/gitiu/gitiu-journal) 是公开的博客仓库。文章、留言、样式和发布都在这里。
- [gitiu-blog-engine](https://github.com/gitiu/gitiu-blog-engine) 是私有的生成引擎。日常发文或改样式只需打开博客仓库。
- [正式博客](https://www.gitiu.com/) 用来确认读者看到的效果。[工程开发手册](DEVELOPMENT.md) 记录样式位置和构建命令。

## 发文章或说说

1. 用 `gitiu` 登录后打开[写文章](https://github.com/gitiu/gitiu-journal/issues/new?labels=%E6%96%87%E7%AB%A0)或[发说说](https://github.com/gitiu/gitiu-journal/issues/new?labels=%E8%AF%B4%E8%AF%B4)。填标题，用 Markdown 写正文。这个仓库的 Issue 是公开的。
2. 在右侧 **Labels** 选择 **文章** 或 **说说**。如果提交时没看到标签，提交后也可以在 Issue 右侧补上。生成器读取由 `gitiu` 创建、带标签且仍开放的 Issue。
3. 打开 [Publish journal](https://github.com/gitiu/gitiu-journal/actions/workflows/blog-build.yml) 看最新一轮，等部署成功后再去博客刷新。 [GitHub 的发 Issue 说明](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue)

改文章时直接编辑原 Issue 的标题或正文，已有网址会继续使用。想下架普通文章，可以点 **Close issue**，部署成功后它会从站点移除。想恢复就重新打开原 Issue。改简介和友情链接时分别编辑[关于](https://github.com/gitiu/gitiu-journal/issues/2)和[友链](https://github.com/gitiu/gitiu-journal/issues/3)，保留这两条 Issue 开放。

页面里的留言按钮展开已发布的留言，点击 **去 GitHub 留言** 可以在对应的 Issue 下回复。其他读者的新留言会在下一次构建时同步。如果需要立即同步，按下文手动发布。

如果以后想改仓库首页的维护快捷入口，编辑 [tools/repository-links.md](tools/repository-links.md)。构建会把这些链接加到仓库首页。

## 在网页上改样式

| 想改哪里 | 文件 |
| --- | --- |
| 首页布局和湖景区域 | [home.css](https://github.com/gitiu/gitiu-journal/blob/main/tools/home/home.css) |
| 全站配色、字体、深色模式 | [base.css](https://github.com/gitiu/gitiu-journal/blob/main/tools/journal/base.css) |
| 导航、按钮、页脚 | [journal.css](https://github.com/gitiu/gitiu-journal/blob/main/tools/journal/journal.css) |
| 正文字距、图片和代码块 | [reading.css](https://github.com/gitiu/gitiu-journal/blob/main/tools/journal/reading.css) |
| 页面结构 | [首页模板](https://github.com/gitiu/gitiu-journal/blob/main/tools/journal/templates/home.html)、[共用内页模板](https://github.com/gitiu/gitiu-journal/blob/main/tools/journal/templates/page.html) |

1. 点击文件右上角的铅笔 **Edit this file**。改完点 **Commit changes…**，选择新建分支，再按提示发起一个合并请求（PR），目标分支选 `main`。
2. 在 PR 的 **Files changed** 检查改动，等 **Check journal preview** 通过。这个工作流用样例内容验证站点能生成，会在 PR 里显示检查结果。
3. 确认后合并 PR，等 **Publish journal** 发布，再打开正式博客看效果。日后再改同一页，从源文件继续改，生成目录 `docs/` 会由发布流程更新。 [GitHub 网页编辑说明](https://docs.github.com/en/repositories/working-with-files/managing-files/editing-files)

## 手动发布、排查失败和回退

- **手动发布**。在 **Actions → Publish journal** 右侧点 **Run workflow**，选择 `main` 并运行。 [发布入口](https://github.com/gitiu/gitiu-journal/actions/workflows/blog-build.yml) · [GitHub 手动运行说明](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
- **检查报错**。点进失败的那次运行，展开红色步骤看错误。文章没出现时，先核对 Issue 的作者、开放状态和标签。样式刚合并时，检查发布记录中的部署步骤。修好后再跑一次 **Publish journal**。
- **撤回样式改动**。打开当时合并的 PR，点页面底部的 **Revert**，再合并创建的回退 PR。若网页无法自动回退，可从文件的 **History** 查到旧版本，把对应源文件内容改回，再走新分支和 PR。回退发布后刷新博客确认。 [GitHub 撤回 PR 说明](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/reverting-a-pull-request)
- **令牌到期**。平常发文不用碰令牌。如果确认发布报错是读取私有引擎的令牌到期，在 GitHub 的细粒度令牌设置创建替代令牌。仓库范围只选 `gitiu-blog-engine`，需要的内容权限为 **Contents: Read-only**。在公开博客仓库的 Actions secrets 更新 `BLOG_ENGINE_TOKEN`，再手动发布。 [令牌设置说明](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) · [博客仓库的 Actions secrets](https://github.com/gitiu/gitiu-journal/settings/secrets/actions)

## 可选的网页预览

想在合并前打开页面看视觉效果，可以用 GitHub Codespaces。它在浏览器里开一个云端开发环境，取决于账号是否有可用配额，超额可能产生费用。从博客仓库切到改样式的分支，在 **Code → Codespaces** 创建该分支的环境。 [创建说明](https://docs.github.com/en/codespaces/developing-in-a-codespace/creating-a-codespace-for-a-repository) · [用量与计费](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces)

在 Codespaces 的终端，用 Python 3.11 运行预览。

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r tools/requirements.txt
.venv/bin/python tools/build_site.py preview
```

在 **Ports** 面板打开转发的 `4173` 端口。找不到时手动添加 `4173`，可见性选 **Private**。用完停止 Codespace。这是样例页面，正式博客仍由 **Publish journal** 更新。 [GitHub 端口转发说明](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace)

## 从零搭建另一份博客

到 [Gitiu Journal 1.0.0 发行页](https://github.com/gitiu/gitiu-blog-engine/releases/tag/v1.0.0) 下载 `Gitiu-Journal-1.0.0.zip`，解压后打开里面的 `MAINTENANCE.md`。发行页在私有引擎仓库里，用有权限的账号登录即可下载。要给其他人搭站，可以把 ZIP 分享给对方。

这份启动包带引擎、模板、样式和发布工作流。新站使用自己的仓库及根域名，从空白 Issue 开始。
