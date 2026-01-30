function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}
const csrftoken = getCookie('csrftoken');

async function postJSON(url) {
  const res = await fetch(url, {
    method: 'POST',
    headers: {
      'X-CSRFToken': csrftoken,
      'X-Requested-With': 'XMLHttpRequest',
    },
  });
  return await res.json();
}

document.addEventListener('click', async (e) => {
  // Like
  const likeBtn = e.target.closest('.js-like');
  if (likeBtn) {
    try {
      const data = await postJSON(likeBtn.dataset.url);
      const countEl = likeBtn.querySelector('.js-like-count');
      if (countEl && data.like_count !== undefined) countEl.textContent = data.like_count;
      likeBtn.innerHTML = (data.liked ? '❤️ ' : '🤍 ') + '<span class="js-like-count">' + (data.like_count ?? '') + '</span>';
    } catch (err) {
      console.error(err);
      alert('تعذر تنفيذ العملية.');
    }
  }

  // Bookmark
  const bmBtn = e.target.closest('.js-bookmark');
  if (bmBtn) {
    try {
      const data = await postJSON(bmBtn.dataset.url);
      bmBtn.textContent = data.bookmarked ? '🔖' : '📑';
    } catch (err) {
      console.error(err);
      alert('تعذر تنفيذ العملية.');
    }
  }

  // Follow
  const folBtn = e.target.closest('.js-follow');
  if (folBtn) {
    try {
      const data = await postJSON(folBtn.dataset.url);
      folBtn.textContent = data.following ? 'إلغاء متابعة' : 'متابعة';
    } catch (err) {
      console.error(err);
      alert('تعذر تنفيذ العملية.');
    }
  }

  // Copy
  const copyBtn = e.target.closest('.js-copy');
  if (copyBtn) {
    const selector = copyBtn.dataset.copy;
    const el = document.querySelector(selector);
    if (el) {
      await navigator.clipboard.writeText(el.textContent);
      copyBtn.textContent = 'تم النسخ ✅';
      setTimeout(() => copyBtn.textContent = 'نسخ', 1200);
    }
  }
});
