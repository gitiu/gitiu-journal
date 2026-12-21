async page => {
  const origin = new URL(page.url()).origin;
  const response = await page.request.get(origin + '/gitiu-post-meta.json');
  if (!response.ok()) throw Error('Could not read the post index');
  const posts = Object.values(await response.json()).filter(post => post.postTitle && post.postUrl);
  const titleMatches = query => posts.filter(post =>
    post.postTitle.toLocaleLowerCase().includes(query.toLocaleLowerCase()));
  const unique = posts.filter(post => titleMatches(post.postTitle).length === 1);
  if (unique.length < 2) throw Error('The archive audit needs two uniquely searchable titles');
  const [clickPost, enterPost] = unique;
  let noMatch = 'journal-audit-no-match';
  while (titleMatches(noMatch).length) noMatch += '-unused';
  const label = posts.some(post => post.labels.includes('文章')) ? '文章' : posts[0].labels[0];
  const labeled = posts.filter(post => post.labels.includes(label));

  async function checkRows(expected) {
    const actual = await page.locator('.lists:visible .SideNav-item').evaluateAll(links =>
      links.map(link => [link.pathname, link.querySelector('.listTitle').textContent]));
    const expectedRows = expected.map(post =>
      [new URL(post.postUrl, origin + '/').pathname, post.postTitle]);
    if (JSON.stringify(actual.sort()) !== JSON.stringify(expectedRows.sort())) {
      throw Error('Archive entries did not match the post index');
    }
  }

  function checkQuery(expected) {
    if (new URL(page.url()).searchParams.get('q') !== expected) {
      throw Error('Search submission did not update the URL');
    }
  }

  await page.goto(origin + '/tag.html');
  await page.locator('.gitiu-archive-year').first().waitFor();
  const search = page.getByRole('searchbox', {name: '搜索文章标题'});
  const submit = page.getByRole('button', {name: '搜索', exact: true});
  const results = [];
  for (const width of [320,390,768,1440]) {
    await page.setViewportSize({width,height:900});
    await search.fill(clickPost.postTitle);
    await submit.click();
    checkQuery(clickPost.postTitle);
    await checkRows([clickPost]);
    await search.fill(enterPost.postTitle);
    await search.press('Enter');
    checkQuery(enterPost.postTitle);
    await checkRows([enterPost]);
    await search.fill(noMatch);
    await submit.click();
    checkQuery(noMatch);
    await checkRows([]);
    if (!await page.locator('.notFind').isVisible()) throw Error('Empty state did not appear');

    const category = page.getByRole('button', {name: `${label} ${labeled.length}`, exact: true});
    await category.click();
    checkQuery(null);
    if (await category.getAttribute('aria-pressed') !== 'true') throw Error('Filter not selected');
    await checkRows(labeled);
    const all = page.getByRole('button', {name: `全部 ${posts.length}`, exact: true});
    await all.click();
    if (await all.getAttribute('aria-pressed') !== 'true') throw Error('All filter not selected');
    await checkRows(posts);
    const overflow=await page.evaluate(()=>Math.max(0,document.documentElement.scrollWidth-document.documentElement.clientWidth));
    if(overflow > 1) throw Error('Overflow '+width);
    await page.screenshot({path:`output/playwright/archive-${width}.png`,fullPage:true});
    results.push({width,click:true,enter:true,empty:true,filter:true,overflow});
  }
  await page.evaluate(()=>document.documentElement.dataset.colorMode='dark');
  await page.screenshot({path:'output/playwright/archive-dark.png',fullPage:true});
  return results;
}
