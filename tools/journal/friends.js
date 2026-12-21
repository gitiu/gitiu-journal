const copySite = document.querySelector('#copy-site');
copySite?.addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(__FRIEND_CARD_TEXT__);
    copySite.textContent = '已复制';
  } catch {
    document.querySelector('.friend-application').open = true;
    copySite.textContent = '请手动复制';
  }
});
