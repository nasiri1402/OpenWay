const viewer = document.createElement('dialog');
viewer.id = 'viewer';
viewer.setAttribute('aria-labelledby', 'photoTitle');
viewer.innerHTML =
  '<div class="bar"><b id="photoTitle" aria-live="polite"></b><button aria-label="Закрыть фото" autofocus>×</button></div><div class="frame"><img alt=""><button class="previous" aria-label="Предыдущее фото">‹</button><button class="next" aria-label="Следующее фото">›</button></div>';
document.body.append(viewer);
const previousPhoto = viewer.querySelector('.previous'),
  nextPhoto = viewer.querySelector('.next');
let slides = [],
  slideIndex = 0,
  startSwipe = null;
function showSlide(step) {
  slideIndex = (slideIndex + step + slides.length) % slides.length;
  const item = slides[slideIndex];
  byId('photoTitle').textContent = slideIndex + 1 + ' / ' + slides.length + '  ·  ' + item.credit;
  Object.assign(viewer.querySelector('img'), { alt: item.alt, src: item.src });
  previousPhoto.hidden = nextPhoto.hidden = slides.length === 1;
}
viewer.querySelector('.bar button').onclick = () => viewer.close();
previousPhoto.onclick = () => showSlide(-1);
nextPhoto.onclick = () => showSlide(1);
viewer.onclick = (e) => {
  if (e.target === viewer) viewer.close();
};
viewer.onclose = () => {
  viewer.querySelector('img').removeAttribute('src');
  slides = [];
  startSwipe = null;
};
viewer.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    showSlide(e.key === 'ArrowLeft' ? -1 : 1);
  }
});
viewer.addEventListener(
  'touchstart',
  (e) => {
    startSwipe = e.touches.length === 1 ? e.touches[0] : null;
  },
  { passive: true },
);
viewer.addEventListener(
  'touchend',
  (e) => {
    if (!startSwipe) return;
    const dx = e.changedTouches[0].clientX - startSwipe.clientX,
      dy = e.changedTouches[0].clientY - startSwipe.clientY;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.4) showSlide(dx < 0 ? 1 : -1);
    startSwipe = null;
  },
  { passive: true },
);
function showEvidence(p) {
  const photo = photos[p.id];
  const album = photo ? [photo, ...photo.more] : [];
  const openAt = (index) => {
    slides = album;
    slideIndex = index;
    showSlide(0);
    viewer.showModal();
  };
  if (photo) {
    const figure = document.createElement('figure');
    figure.className = 'evidence';
    figure.innerHTML =
      '<button type="button" class="photo" aria-label="Увеличить фото ограждения"><img><svg aria-hidden="true" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="10" cy="10" r="7"/><path d="M15 15l6 6M7 10h6m-3-3v6"/></svg></button><figcaption></figcaption>';
    const img = figure.querySelector('img');
    img.alt = photo.alt;
    img.src = photo.src;
    img.style.cssText = '--zoom:' + photo.w + '%;--x:-' + photo.x + '%;--y:-' + photo.y + '%';
    figure.querySelector('figcaption').textContent = photo.credit;
    figure.querySelector('button').onclick = () => openAt(0);
    detail.querySelector('.line').after(figure);
  }
  const meta = detail.querySelector('h2 + .sub'),
    actions = detail.querySelector('.actions');
  meta.after(detail.querySelector('.tag'), actions);
  const tabs = document.createElement('div'),
    grid = document.createElement('div');
  tabs.className = 'tabs';
  tabs.innerHTML =
    '<button>Обзор</button><button>Фото <span>' +
    album.length +
    '</span></button><button>Данные</button>';
  tabs.children[1].hidden = !photo;
  grid.className = 'gallery';
  grid.setAttribute('role', 'group');
  grid.setAttribute('aria-label', 'Все фотографии места');
  actions.after(tabs, grid);
  function populate() {
    // Превью загружаются при первом переходе на вкладку «Фото».
    if (grid.childElementCount) return;
    let docs = false;
    album.forEach((item, index) => {
      if (item.doc && !docs) {
        docs = true;
        const heading = document.createElement('h3');
        heading.textContent = 'Материалы публикации';
        grid.append(heading);
      }
      const thumb = document.createElement('button');
      thumb.type = 'button';
      thumb.setAttribute(
        'aria-label',
        'Открыть фото ' + (index + 1) + ' из ' + album.length + ' · ' + item.alt,
      );
      const image = new Image();
      image.alt = item.alt;
      image.loading = 'lazy';
      image.decoding = 'async';
      image.src = item.thumb || item.src;
      if (item.doc) thumb.className = 'attachment';
      thumb.append(image);
      thumb.onclick = () => openAt(index);
      grid.append(thumb);
    });
  }
  function section(index, clicked = false) {
    Array.from(tabs.children).forEach((el, i) =>
      el.setAttribute('aria-pressed', String(i === index)),
    );
    detail.querySelectorAll('p').forEach((el) => (el.hidden = index !== 0));
    detail.querySelector('.notes').hidden = index !== 2;
    grid.hidden = index !== 1;
    if (index === 1) populate();
    if (clicked) {
      const y = tabs.getBoundingClientRect().top - detail.getBoundingClientRect().top;
      detail.scrollTop += y - detail.querySelector('.line').offsetHeight;
    }
  }
  Array.from(tabs.children).forEach((btn, i) => (btn.onclick = () => section(i, true)));
  section(0);
}
