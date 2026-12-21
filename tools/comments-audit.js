// Playwright run-code. Verify local Issue snapshots and the ordinary GitHub link.
async page => {
  const origin = new URL(page.url()).origin;
  const repo = 'gitiu/gitiu-journal';
  const index = await page.request.get(origin + '/gitiu-post-meta.json');
  if (!index.ok()) throw Error('Cannot load the post index');
  const {P8} = await index.json();
  if (!P8?.postUrl) throw Error('Missing Issue #8 in the post index');
  const cases = [
    {path:'/link.html', issue:3, count:0},
    {path:new URL(P8.postUrl, origin).pathname, issue:8, count:1}
  ];

  async function checkLink(tab, issue) {
    const link = tab.locator('.discussion a');
    if (!await link.isVisible() ||
        await link.getAttribute('href') !== `https://github.com/${repo}/issues/${issue}`) {
      throw Error(`Missing direct link to Issue #${issue}`);
    }
  }

  const external = [];
  const browser = page.context().browser();
  for (const javaScriptEnabled of [true, false]) {
    const context = await browser.newContext({javaScriptEnabled, serviceWorkers:'block'});
    try {
      await context.route('**/*', route => {
        const url = new URL(route.request().url());
        if (url.origin === origin) return route.continue();
        external.push(url.origin);
        return route.abort();
      });
      const tab = await context.newPage();
      for (const {path, issue, count} of cases) {
        await tab.goto(origin + path);
        await checkLink(tab, issue);
        if (!javaScriptEnabled) continue;

        const button = tab.locator('#cmButton');
        const list = tab.locator('#comments');
        const entries = list.locator('blockquote');
        const status = tab.locator('#comment-status');
        const label = await button.textContent();
        if (await button.getAttribute('data-repo') !== repo ||
            await button.getAttribute('data-issue') !== String(issue) ||
            await button.getAttribute('aria-controls') !== 'comments' ||
            await button.getAttribute('aria-expanded') !== 'false' ||
            !await list.isHidden() || await entries.count() !== count ||
            await status.textContent()) throw Error(`Bad initial state for #${issue}`);

        await button.click();
        if (await button.getAttribute('aria-expanded') !== 'true' ||
            await list.getAttribute('hidden') !== null ||
            await list.locator('iframe, script').count()) throw Error(`Bad expansion for #${issue}`);
        if (count) {
          if (!await entries.first().isVisible() || !(await entries.first().innerText()).trim()) {
            throw Error(`Missing comment on #${issue}`);
          }
        } else if (!(await status.innerText()).includes('暂无留言')) {
          throw Error(`Missing empty state on #${issue}`);
        }
        await checkLink(tab, issue);

        await button.press('Enter');
        if (!await list.isHidden() || await button.getAttribute('aria-expanded') !== 'false' ||
            await button.textContent() !== label || await status.textContent()) {
          throw Error(`Bad collapse for #${issue}`);
        }
      }
    } finally {
      await context.close();
    }
  }
  if (external.length) throw Error('Unexpected external requests: ' + external.join(', '));
}
