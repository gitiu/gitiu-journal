const commentButton = document.querySelector('#cmButton');
const commentList = document.querySelector('#comments');
const commentStatus = document.querySelector('#comment-status');
if (commentButton && commentList && commentStatus) {
  const label = commentButton.textContent;
  const hasComments = Boolean(commentList.querySelector('blockquote'));
  commentButton.setAttribute('aria-controls', commentList.id);
  commentButton.setAttribute('aria-expanded', String(!commentList.hidden));

  commentButton.addEventListener('click', () => {
    const expand = commentList.hidden;
    commentList.hidden = !expand;
    commentButton.setAttribute('aria-expanded', String(expand));
    commentButton.textContent = expand ? '收起留言' : label;
    commentStatus.textContent = expand && !hasComments ? '暂无留言，可以去 GitHub 留言。' : '';
  });
}
