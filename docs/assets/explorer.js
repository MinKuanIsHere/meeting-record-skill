/* Minimal, read-only vault browser. All document HTML is generated from Markdown. */
(() => {
  'use strict';
  const data = JSON.parse(document.getElementById('vault-data').textContent);
  const tree = document.getElementById('vault-tree-list');
  const article = document.getElementById('markdown-pane');
  const meta = document.getElementById('file-meta');
  const filename = document.getElementById('current-file-title');
  const tabs = document.getElementById('file-tabs');
  const supplemental = document.getElementById('auxiliary-pane');
  const toggle = document.getElementById('toggle-tree');
  const files = new Map(data.files.map(file => [file.path, file]));
  const fileURL = path => `index.html?file=${encodeURIComponent(path)}`;

  function icon(kind) {
    const element = document.createElement('span');
    element.className = 'tree-icon';
    element.setAttribute('aria-hidden', 'true');
    element.textContent = kind === 'index' ? '▤' : kind === 'transcript' ? '≡' : '◔';
    return element;
  }

  function fileLink(file, nested = false, tab = false) {
    const link = document.createElement('a');
    link.href = fileURL(file.path);
    link.dataset.path = file.path;
    link.dataset.kind = file.kind;
    link.setAttribute('role', tab ? 'tab' : 'treeitem');
    if (!tab) {
      link.className = `tree-file-link type-${file.kind}`;
      if (nested) link.classList.add('nested-transcript');
      if (file.folder === '') link.classList.add('level-0');
      link.setAttribute('aria-label', file.path);
      link.append(icon(file.kind));
      const stem = document.createElement('span');
      stem.className = 'tree-stem';
      stem.textContent = file.kind === 'index' && file.folder ? 'README.md（其他）' : file.stem;
      link.append(stem);
      const kind = document.createElement('span');
      kind.className = 'tree-kind';
      kind.textContent = file.kind === 'index' ? 'README' : file.kind;
      link.append(kind);
    } else {
      link.className = 'file-tab' + (file.path === current ? ' active' : '');
      link.textContent = file.kind === 'transcript' ? '對應逐字稿' : '主紀錄';
      link.setAttribute('aria-selected', file.path === current ? 'true' : 'false');
    }
    // clickHandler intercepts only validated internal URLs. Native Ctrl-click lives.
    return link;
  }

  function folderLi(name, linkData) {
    const row = document.createElement('li');
    row.className = 'folder-group';
    const button = document.createElement('button');
    button.className = 'folder-toggle';
    button.type = 'button';
    button.textContent = `▽ ${name}`;
    button.setAttribute('aria-expanded', 'true');
    const group = document.createElement('ul');
    group.className = 'tree-branch';
    group.id = `folder-${Array.from(name).map(ch => ch.codePointAt(0).toString(16)).join('-')}`;
    group.setAttribute('role', 'group');
    button.setAttribute('aria-controls', group.id);
    button.addEventListener('click', () => {
      group.hidden = !group.hidden;
      button.textContent = (group.hidden ? '▷ ' : '▽ ') + name;
      button.setAttribute('aria-expanded', String(!group.hidden));
    });
    for (const file of linkData) {
      const item = document.createElement('li');
      item.className = 'vault-file level-1';
      item.append(fileLink(file));
      if (file.child) {
        const child = document.createElement('li');
        child.className = 'vault-file level-2';
        child.append(fileLink(file.child, true));
        item.append(child);
      }
      group.append(item);
    }
    row.append(button, group);
    return row;
  }

  function buildTree() {
    tree.replaceChildren();
    const root = document.createElement('ul');
    root.className = 'tree-root';
    root.setAttribute('role', 'tree');
    const heading = document.createElement('li');
    heading.className = 'vault-root-label';
    heading.textContent = data.title;
    root.append(heading);
    const groups = new Map();
    for (const file of data.tree) {
      if (!file.folder) {
        const item = document.createElement('li');
        item.className = 'vault-file level-0';
        item.append(fileLink(file));
        root.append(item);
      } else {
        if (!groups.has(file.folder)) groups.set(file.folder, []);
        groups.get(file.folder).push(file);
      }
    }
    for (const [name, entries] of groups) root.append(folderLi(name, entries));
    tree.append(root);
  }

  let current = data.default;

  function nav(event, suppliedLink) {
    if (event.defaultPrevented || event.button !== 0 || event.altKey ||
        event.ctrlKey || event.metaKey || event.shiftKey) return;
    const link = suppliedLink || event.currentTarget;
    const url = new URL(link.getAttribute('href'), location.href);
    const path = url.searchParams.get('file') || data.default;
    // "/dir/" and "/dir/index.html" are the same page (GitHub Pages serves the bare directory URL).
    const page = p => p.replace(/index\.html$/, '');
    if (page(url.pathname) !== page(location.pathname) || !files.has(path)) {
      event.preventDefault();
      const message = document.createElement('p');
      message.className = 'no-file';
      message.textContent = '此路徑不在公開 vault 中。';
      link.after(message);
      setTimeout(() => message.remove(), 2400);
      return;
    }
    event.preventDefault();
    try { history.pushState({file: path}, '', fileURL(path)); } catch (_) {}
    select(path);
  }

  function delegateArticleClicks() {
    for (const link of article.querySelectorAll('a')) {
      if (link.dataset.path || link.classList.contains('wiki')) {
        link.addEventListener('click', event => nav(event, link));
      }
      else {
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
      }
    }
  }

  function updateSelected() {
    for (const link of tree.querySelectorAll('.tree-file-link')) {
      const selected = link.dataset.path === current;
      link.classList.toggle('active', selected);
      if (selected) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
  }

  function updateTabs(file) {
    tabs.replaceChildren();
    if (file.kind === 'minutes' && file.related && files.has(file.related)) {
      tabs.hidden = false;
      tabs.append(fileLink(file, false, true), fileLink(files.get(file.related), false, true));
    } else if (file.kind === 'transcript' && file.related && files.has(file.related)) {
      tabs.hidden = false;
      tabs.append(fileLink(files.get(file.related), false, true), fileLink(file, false, true));
    } else {
      tabs.hidden = true;
    }
  }

  function termList(list, label, value) {
    if (!value) return;
    const box = document.createElement('div');
    const term = document.createElement('dt');
    const definition = document.createElement('dd');
    term.textContent = label;
    definition.textContent = String(value);
    box.append(term, definition);
    list.append(box);
  }

  function datasetLink(url) {
    const link = document.createElement('a');
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = '開啟原始語料頁 ↗';
    return link;
  }

  function drawAux(file) {
    supplemental.replaceChildren();
    const extra = data.extras[file.path] || {};
    if (file.kind === 'index') {
      supplemental.hidden = true;
      return;
    }
    supplemental.hidden = false;
    if (file.sample_meta) {
      const dataset = file.sample_meta;
      const title = document.createElement('h3');
      title.textContent = dataset.dataset;
      const intro = document.createElement('p');
      intro.textContent = '公開樣本補充資料（不是 vault 的額外資料夾）。原始音訊另行依資料頁取得。';
      const list = document.createElement('dl');
      list.className = 'aux-source-meta';
      termList(list, '公開音訊取得位置', dataset.repo_path || dataset.original_audio_url || dataset.dataset_url);
      termList(list, '取樣', dataset.excerpt);
      termList(list, '語料原始標註／使用限制', dataset.speaker_count || '本 ASR 未辨識發言者身分');
      supplemental.append(title, intro, list);
      if (dataset.dataset_url) supplemental.append(datasetLink(dataset.dataset_url));
      if (dataset.source_license) {
        const license = document.createElement('p');
        license.className = 'aux-license';
        license.textContent = dataset.source_license;
        supplemental.append(license);
      }
    }
    if (extra.referenceHTML) {
      const reference = document.createElement('details');
      reference.className = 'reference-panel';
      const summary = document.createElement('summary');
      summary.textContent = extra.referenceTitle;
      const body = document.createElement('div');
      body.className = 'reference-body';
      body.innerHTML = extra.referenceHTML;
      reference.append(summary, body);
      supplemental.append(reference);
    } else if (file.kind === 'transcript') {
      const note = document.createElement('p');
      note.className = 'auxiliary-note';
      note.textContent = file.sample_meta ? '此語料沒有附 TextGrid 參考稿；發言者與錯字仍待人工核對。' : '無逐字稿無法推定發言者或決議。';
      supplemental.append(note);
    }
    if (extra.asrJSON) {
      const disclosure = document.createElement('details');
      disclosure.className = 'json-panel';
      const summary = document.createElement('summary');
      summary.textContent = '原始 ASR JSON（展開查看；公開版隱去本機音訊路徑）';
      const pre = document.createElement('pre');
      const code = document.createElement('code');
      code.textContent = extra.asrJSON;
      pre.append(code);
      disclosure.append(summary, pre);
      supplemental.append(disclosure);
    }
  }

  function select(path) {
    const file = files.get(path);
    if (!file) return;
    current = path;
    title.textContent = file.path;
    document.title = `${file.stem} · Meeting Record`;
    document.getElementById('viewer-state').setAttribute('aria-live', 'polite');
    article.innerHTML = file.html_body;
    meta.innerHTML = file.html_meta;
    meta.hidden = !file.html_meta;
    article.classList.toggle('transcript-view', file.kind === 'transcript');
    const state = document.getElementById('viewer-state');
    state.textContent = file.kind === 'index' ? '索引目錄' : file.kind === 'transcript' ? 'ASR 逐字稿' : 'AI 草稿 / 待人審';
    updateSelected();
    updateTabs(file);
    drawAux(file);
    delegateArticleClicks();
    document.body.dataset.viewer = 'ready';
  }

  const title = filename;
  tree.addEventListener('click', event => {
    const anchor = event.target.closest('a[data-path]');
    if (!anchor) return;
    nav(event, anchor);
    if (window.matchMedia('(max-width: 640px)').matches) {
      document.getElementById('vault-workspace').classList.remove('tree-open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.textContent = '檔案樹';
    }
  });
  tabs.addEventListener('click', event => {
    const anchor = event.target.closest('a[data-path]');
    if (anchor) nav(event, anchor);
  });
  tabs.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    const links = [...tabs.querySelectorAll('a[data-path]')];
    const index = links.indexOf(document.activeElement);
    if (index < 0 || links.length < 2) return;
    event.preventDefault();
    const next = links[(index + (event.key === 'ArrowRight' ? 1 : -1) + links.length) % links.length];
    next.focus();
    next.click();
  });
  delegateArticleClicks();
  toggle.addEventListener('click', () => {
    const area = document.getElementById('vault-workspace');
    const open = area.classList.toggle('tree-open');
    toggle.setAttribute('aria-expanded', String(open));
    toggle.textContent = open ? '關閉檔案樹' : '檔案樹';
  });
  window.addEventListener('popstate', () => {
    const p = new URLSearchParams(location.search).get('file') || data.default;
    select(p);
  });
  buildTree();
  // Dynamic tree replaces pure-HTML links; no-JS retains the original file list.
for (const a of document.querySelectorAll('.back-to-index a')) a.addEventListener('click', nav);
  const requested = new URLSearchParams(location.search).get('file');
  select(files.has(requested) ? requested : data.default);
})();
