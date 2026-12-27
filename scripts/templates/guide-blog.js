(() => {
  const search = document.getElementById('guide-search');
  const filters = [...document.querySelectorAll('[data-filter]')];
  const articles = [...document.querySelectorAll('[data-topic]')];
  const status = document.getElementById('result-count');
  const actions = document.getElementById('comparison-actions');
  const showAllBtn = document.getElementById('show-all-comparisons');
  const COMPARISON_PREVIEW = 6;
  let topic = 'all';
  let expanded = !showAllBtn;
  function update() {
    const query = search.value.trim().toLocaleLowerCase();
    const isDefaultView = topic === 'all' && !query && !expanded;
    let count = 0;
    let matchingCount = 0;
    let comparisonsShown = 0;
    let comparisonsHidden = 0;
    articles.forEach(article => {
      const matches = (topic === 'all' || article.dataset.topic === topic) && query.split(/\s+/).every(token => article.dataset.search.toLocaleLowerCase().includes(token));
      if (!matches) {
        article.hidden = true;
        return;
      }
      matchingCount++;
      if (isDefaultView && article.dataset.topic === 'Card comparisons') {
        if (comparisonsShown >= COMPARISON_PREVIEW) {
          article.hidden = true;
          comparisonsHidden++;
          return;
        }
        comparisonsShown++;
      }
      article.hidden = false;
      count++;
    });
    filters.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.filter === topic)));
    if (actions) actions.hidden = !(isDefaultView && comparisonsHidden > 0);
    status.textContent = isDefaultView && comparisonsHidden > 0
      ? `Showing ${count} of ${matchingCount} articles (guides + top ${COMPARISON_PREVIEW} comparisons)`
      : `${matchingCount} ${matchingCount === 1 ? 'article' : 'articles'} ${query || topic !== 'all' ? 'found' : 'to explore'}`;
    document.getElementById('no-results').hidden = matchingCount !== 0;
  }
  search.addEventListener('input', update);
  filters.forEach(button => button.addEventListener('click', () => { topic = button.dataset.filter; update(); }));
  if (showAllBtn) showAllBtn.addEventListener('click', () => { expanded = true; update(); });
  document.getElementById('reset-search').addEventListener('click', () => { search.value = ''; topic = 'all'; update(); search.focus(); });
  update();
})();
