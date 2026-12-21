async page => {
  // Domains from the current 友情链接 table in backup/友链.md.
  const expected = ['bugxia.com', 'www.zjh336.cn', 'www.yuoo.cn', 'mikublog.com'];
  const origin = new URL(page.url()).origin;
  const externalRequests = new Set();
  const recordRequest = request => {
    const url = new URL(request.url());
    if (['http:', 'https:'].includes(url.protocol) && url.origin !== origin) {
      externalRequests.add(url.origin);
    }
  };
  page.on('request', recordRequest);
  try {
    await page.goto(origin + '/link.html');
    await page.locator('.friend-card').first().waitFor();
    const hosts = await page.locator('.friend-card').evaluateAll(links => links.map(a => a.hostname));
    if (JSON.stringify(hosts) !== JSON.stringify(expected)) throw Error('Wrong friends: '+hosts);
    const results = [];
    for (const width of [320,390,768,1024,1440,2560]) {
      await page.setViewportSize({width,height:900});
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      const sample = await page.evaluate(() => ({
        width: innerWidth,
        overflow: Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth),
        icons: [...document.querySelectorAll('.friend-emblem > svg')].filter(el => getComputedStyle(el).visibility !== 'hidden').length,
        gap: document.querySelector('#footer').getBoundingClientRect().top-document.querySelector('#content').getBoundingClientRect().bottom
      }));
      if (sample.overflow || sample.icons !== expected.length || sample.gap > 28) throw Error(JSON.stringify(sample));
      results.push(sample);
      if ([390,1440].includes(width)) await page.screenshot({path:`output/playwright/friends-${width}.png`,fullPage:true});
    }
    await page.locator('.friend-application summary').click();
    if (!await page.locator('.friend-rules').isVisible()) throw Error('Application hidden');
    if (!await page.locator('.friend-rules').textContent().then(t => t.includes('建站半年以上'))) throw Error('Lost rules');
    await page.setViewportSize({width:390,height:844});
    if (await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth)) throw Error('Expanded overflow');
    await page.locator('.friend-application summary').click();
    await page.evaluate(()=>document.documentElement.dataset.colorMode='dark');
    await page.screenshot({path:'output/playwright/friends-dark-390.png',fullPage:true});
    if (externalRequests.size) {
      throw Error('Friend page requested external resources: ' + [...externalRequests].join(', '));
    }
    return results;
  } finally {
    page.off('request', recordRequest);
  }
}
