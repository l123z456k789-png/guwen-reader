(() => {
  'use strict';

  const FAVORITES_KEY = 'sujian_favorites_v1';

  const state = {
    works: [],
    favorites: loadFavorites(),
    featuredId: null,
    featuredQuote: '',
    searchQuery: '',
    onlyFavorites: false,
    currentWork: null,
  };

  const els = {
    viewHome: document.getElementById('view-home'),
    viewReader: document.getElementById('view-reader'),
    featuredCard: document.getElementById('featured-card'),
    featuredQuote: document.getElementById('featured-quote'),
    featuredMeta: document.getElementById('featured-meta'),
    btnShuffle: document.getElementById('btn-shuffle'),
    searchInput: document.getElementById('search-input'),
    btnFavFilter: document.getElementById('btn-fav-filter'),
    worksList: document.getElementById('works-list'),
    emptyState: document.getElementById('empty-state'),
    btnBack: document.getElementById('btn-back'),
    btnFavorite: document.getElementById('btn-favorite'),
    articleTitle: document.getElementById('article-title'),
    articleAuthor: document.getElementById('article-author'),
    articleBody: document.getElementById('article-body'),
  };

  function loadFavorites() {
    try {
      const raw = localStorage.getItem(FAVORITES_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return new Set(Array.isArray(parsed) ? parsed : []);
    } catch {
      return new Set();
    }
  }

  function saveFavorites() {
    try {
      localStorage.setItem(FAVORITES_KEY, JSON.stringify(Array.from(state.favorites)));
    } catch {
      // Ignore storage quota errors silently
    }
  }

  function pickRandomFeatured(excludeId = null) {
    if (!state.works.length) return;
    const candidates =
      state.works.length > 1 && excludeId
        ? state.works.filter((w) => w.id !== excludeId)
        : state.works;
    const chosen = candidates[Math.floor(Math.random() * candidates.length)];
    const quotePool =
      Array.isArray(chosen.famous) && chosen.famous.length > 0
        ? chosen.famous
        : [chosen.paragraphs[0] || chosen.title];
    const quote = quotePool[Math.floor(Math.random() * quotePool.length)];
    state.featuredId = chosen.id;
    state.featuredQuote = quote;
    renderFeatured();
  }

  function renderFeatured() {
    const work = state.works.find((w) => w.id === state.featuredId);
    if (!work) return;
    els.featuredQuote.textContent = state.featuredQuote;
    els.featuredMeta.textContent = `《${work.title}》 · ${work.dynasty} · ${work.author}`;
  }

  function getFilteredWorks() {
    const q = state.searchQuery.trim().toLowerCase();
    return state.works.filter((work) => {
      if (state.onlyFavorites && !state.favorites.has(work.id)) {
        return false;
      }
      if (!q) return true;
      const haystack = [
        work.title,
        work.author,
        work.dynasty,
        work.paragraphs.join(''),
      ]
        .join('\n')
        .toLowerCase();
      return haystack.includes(q);
    });
  }

  function renderWorksList() {
    const list = getFilteredWorks();
    els.worksList.textContent = '';

    if (list.length === 0) {
      els.emptyState.hidden = false;
      return;
    }
    els.emptyState.hidden = true;

    const fragment = document.createDocumentFragment();
    list.forEach((work) => {
      const li = document.createElement('li');
      li.className = 'work-item';

      const a = document.createElement('a');
      a.className = 'work-link';
      a.href = `#/work/${encodeURIComponent(work.id)}`;

      const titleWrap = document.createElement('span');
      titleWrap.className = 'work-title-wrap';

      const titleSpan = document.createElement('span');
      titleSpan.className = 'work-title';
      titleSpan.textContent = work.title;
      titleWrap.appendChild(titleSpan);

      if (state.favorites.has(work.id)) {
        const mark = document.createElement('span');
        mark.className = 'work-fav-mark';
        mark.title = '已收藏';
        mark.setAttribute('aria-label', '已收藏');
        titleWrap.appendChild(mark);
      }

      const authorSpan = document.createElement('span');
      authorSpan.className = 'work-author';
      authorSpan.textContent = `${work.dynasty} · ${work.author}`;

      a.appendChild(titleWrap);
      a.appendChild(authorSpan);
      li.appendChild(a);
      fragment.appendChild(li);
    });

    els.worksList.appendChild(fragment);
  }

  function renderHome() {
    document.title = '素笺 · 古诗文品读';
    els.viewReader.hidden = true;
    els.viewHome.hidden = false;
    if (!state.featuredId) {
      pickRandomFeatured();
    } else {
      renderFeatured();
    }
    renderWorksList();
  }

  function renderReader(work) {
    state.currentWork = work;

    document.title = `${work.title} · 素笺`;
    els.viewHome.hidden = true;
    els.viewReader.hidden = false;

    els.articleTitle.textContent = work.title;
    els.articleAuthor.textContent = `${work.dynasty} · ${work.author}`;
    els.articleBody.className = `article-body is-${work.type === 'poem' ? 'poem' : 'prose'}`;

    updateFavoriteButton();
    renderArticleBody();
    window.scrollTo({ top: 0, behavior: 'instant' });
  }

  function updateFavoriteButton() {
    if (!state.currentWork) return;
    const isFav = state.favorites.has(state.currentWork.id);
    els.btnFavorite.classList.toggle('is-active', isFav);
    els.btnFavorite.setAttribute('aria-pressed', String(isFav));
  }

  function renderArticleBody() {
    const work = state.currentWork;
    if (!work) return;

    els.articleBody.textContent = '';
    const fragment = document.createDocumentFragment();
    work.paragraphs.forEach((para) => {
      const p = document.createElement('p');
      p.textContent = para;
      fragment.appendChild(p);
    });
    els.articleBody.appendChild(fragment);
  }

  function handleRoute() {
    const hash = window.location.hash || '#/';
    const match = hash.match(/^#\/work\/([^/?#]+)/);
    if (match) {
      const id = decodeURIComponent(match[1]);
      const work = state.works.find((w) => w.id === id);
      if (work) {
        renderReader(work);
        return;
      }
    }
    renderHome();
  }

  function bindEvents() {
    els.featuredCard.addEventListener('click', () => {
      if (state.featuredId) {
        window.location.hash = `#/work/${encodeURIComponent(state.featuredId)}`;
      }
    });

    els.featuredCard.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        if (state.featuredId) {
          window.location.hash = `#/work/${encodeURIComponent(state.featuredId)}`;
        }
      }
    });

    els.btnShuffle.addEventListener('click', (event) => {
      event.stopPropagation();
      els.featuredCard.classList.add('is-switching');
      window.setTimeout(() => {
        pickRandomFeatured(state.featuredId);
        els.featuredCard.classList.remove('is-switching');
      }, 180);
    });

    els.searchInput.addEventListener('input', (event) => {
      state.searchQuery = event.target.value;
      renderWorksList();
    });

    els.btnFavFilter.addEventListener('click', () => {
      state.onlyFavorites = !state.onlyFavorites;
      els.btnFavFilter.classList.toggle('is-active', state.onlyFavorites);
      els.btnFavFilter.setAttribute('aria-pressed', String(state.onlyFavorites));
      renderWorksList();
    });

    els.btnBack.addEventListener('click', () => {
      window.location.hash = '#/';
    });

    els.btnFavorite.addEventListener('click', () => {
      if (!state.currentWork) return;
      const id = state.currentWork.id;
      if (state.favorites.has(id)) {
        state.favorites.delete(id);
      } else {
        state.favorites.add(id);
      }
      saveFavorites();
      updateFavoriteButton();
    });

    window.addEventListener('hashchange', handleRoute);
  }

  async function init() {
    bindEvents();
    try {
      const response = await fetch('./data/works.json');
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      state.works = Array.isArray(data) ? data : [];
      handleRoute();
    } catch (err) {
      els.viewHome.hidden = false;
      els.emptyState.hidden = false;
      els.emptyState.textContent = '数据加载失败，请通过本地 HTTP 服务或 GitHub Pages 访问。';
      console.error('Failed to load works.json:', err);
    }
  }

  init();
})();
