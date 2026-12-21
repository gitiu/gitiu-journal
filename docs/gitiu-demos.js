(() => {
  const memories = [
    { title: '她在堤岸，等我回头', description: '夜里十点了，天还没黑。整个世界仿佛被拉长了一点，不肯落幕。', date: '2025.08.12', href: '/post/14.html', kind: '文章 · 一段梦境', frequency: '88.1' },
    { title: '星河揉碎，落一场雨', description: '这个夏夜，本该是完美的。晚风带着一丝白日未散尽的余热。', date: '2025.07.11', href: '/post/13.html', kind: '文章 · 夏夜骤雨', frequency: '96.5' },
    { title: '看海', description: '最近很热。随便拍拍，看看海，也看看那些微不足道的日常。', date: '2025.07.06', href: '/post/12.html', kind: '文章 · 夏日海岸', frequency: '108.0' },
    { title: '夕阳与落日', description: '以前时挺喜欢如此美的东西，要自己独享。夕阳无限好只是一个人。', date: '2026.01.05', href: '/post/17.html', kind: '说说 · 黄昏时分' },
    { title: 'Longlong ago', description: '该下车了。', date: '2026.06.14', href: '/post/18.html', kind: '说说 · 一句短波' },
    { title: '可以啊，我现在还不困呢', description: '那我轻轻地说一段话，你就当是风在慢慢吹，灯光在慢慢暗下来。', date: '2025.06.10', href: '/post/11.html', kind: '文章 · 深夜未眠' }
  ];
  const clock = document.querySelector('.local-clock');
  if (clock) {
    const tick = () => { clock.textContent = 'SHANGHAI — ' + new Date().toLocaleTimeString('en-GB', { timeZone: 'Asia/Shanghai', hour12: false }); };
    tick(); setInterval(tick, 1000);
  }
  const tuner = document.querySelector('#tuner');
  if (tuner) {
    tuner.addEventListener('input', () => {
      const index = Number(tuner.value), post = memories[index];
      document.querySelector('#frequency').textContent = post.frequency;
      document.querySelector('#radio-title').textContent = post.title;
      document.querySelector('#radio-description').textContent = post.description;
      document.querySelector('#radio-read').href = post.href;
      document.querySelector('#tuner-needle').style.left = (4 + index * 44) + '%';
      document.querySelector('.dial').style.rotate = (index * 120) + 'deg';
      document.querySelector('.tuning .mono > span').textContent = '0' + (index + 1) + ' / 文字调频';
      tuner.setAttribute('aria-valuetext', post.frequency + '，' + post.title);
    });
    tuner.setAttribute('aria-valuetext', '88.1，她在堤岸，等我回头');
  }
  const stars = [...document.querySelectorAll('[data-star]')];
  function selectStar(index) {
    const post = memories[index];
    stars.forEach(node => { const selected = Number(node.dataset.star) === index; node.classList.toggle('selected', selected); node.setAttribute('aria-pressed', String(selected)); });
    document.querySelector('#memory-number').textContent = 'MEMORY / 00' + (index + 1);
    document.querySelector('#memory-title').textContent = post.title;
    document.querySelector('#memory-description').textContent = post.description;
    document.querySelector('#memory-kind').textContent = post.kind;
    document.querySelector('#memory-date').textContent = post.date;
    document.querySelector('#memory-link').href = post.href;
  }
  stars.forEach(node => node.addEventListener('click', () => selectStar(Number(node.dataset.star))));
  document.querySelectorAll('[data-filter]').forEach(button => button.addEventListener('click', () => {
    const filter = button.dataset.filter;
    document.querySelectorAll('[data-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    stars.forEach(node => { node.hidden = filter !== 'all' && node.dataset.kind !== filter; });
    const visible = stars.filter(node => !node.hidden);
    document.querySelector('#star-count').textContent = String(visible.length).padStart(2, '0');
    document.querySelector('.constellations').style.opacity = filter === 'all' ? '1' : '.22';
    if (!visible.some(node => node.classList.contains('selected'))) selectStar(Number(visible[0].dataset.star));
  }));
  const photos = [
    { file: '754b79137a329a6d7d', alt: '海浪轻轻拍向沙滩，远处是山和蓝天', caption: '风吹过的地方，夏天还在。' },
    { file: '9b45fc22decf890391', alt: '海面上的浮台、帆船和蓝色汽车', caption: '把今天，停在蓝色里。' },
    { file: '3e868a72b3f3acda65', alt: '夏日随拍，矿泉水特写', caption: '平凡的东西，也值得一个特写。' }
  ];
  document.querySelectorAll('[data-photo]').forEach(button => button.addEventListener('click', () => {
    const index = Number(button.dataset.photo), photo = photos[index];
    document.querySelectorAll('[data-photo]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    const main = document.querySelector('#film-main');
    main.src = '/assets/img-cache/v1/' + photo.file + '-800.webp'; main.alt = photo.alt;
    document.querySelector('#frame-number').textContent = 'FRAME 0' + (index + 1);
    document.querySelector('#photo-caption').textContent = photo.caption;
  }));
  document.querySelectorAll('[data-look]').forEach(button => button.addEventListener('click', () => {
    document.body.classList.toggle('vintage', button.dataset.look === 'vintage');
    document.querySelectorAll('[data-look]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
  }));
})();
