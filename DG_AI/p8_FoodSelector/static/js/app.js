/* 화면 로직. API 호출은 api.js의 window.api만 사용한다. */
(function () {
  'use strict';

  const $ = (sel) => document.querySelector(sel);
  const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function esc(v) {
    return String(v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  const won = (n) => Number(n).toLocaleString('ko-KR') + '원';

  /* ===== 상태 ===== */
  const state = {
    meta: null,
    tab: 'recommend',
    view: 'filter', // filter | result
    filters: { categories: new Set(), maxPrice: null, spicy: 3, party: 1, recentOn: true, recentDays: 3 },
    seenIds: [],
    result: null,
    picking: false,
    countSeq: 0,
    history: { items: [], total: 0, loaded: false, loading: false },
  };
  let countTimer = null;

  /* ===== 공통 UI ===== */
  function toast(message, { error = false, actionLabel, onAction } = {}) {
    const el = document.createElement('div');
    el.className = 'toast' + (error ? ' error' : '');
    el.setAttribute('role', error ? 'alert' : 'status');
    const span = document.createElement('span');
    span.textContent = message;
    el.appendChild(span);
    if (actionLabel) {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = actionLabel;
      b.addEventListener('click', () => { el.remove(); if (onAction) onAction(); });
      el.appendChild(b);
    }
    $('#toast-wrap').appendChild(el);
    setTimeout(() => el.remove(), actionLabel ? 5000 : 3000);
  }

  function confirmDialog(title, message, okLabel) {
    return new Promise((resolve) => {
      const dlg = $('#confirm-dialog');
      $('#confirm-title').textContent = title;
      $('#confirm-message').textContent = message;
      $('#confirm-ok').textContent = okLabel || '확인';
      const onClose = () => { dlg.removeEventListener('close', onClose); resolve(dlg.returnValue === 'ok'); };
      dlg.addEventListener('close', onClose);
      dlg.returnValue = 'cancel';
      dlg.showModal();
    });
  }

  function stateBlock({ emoji, title, message, buttons = [] }) {
    const wrap = document.createElement('div');
    wrap.className = 'state';
    wrap.innerHTML = `<div class="state-emoji" aria-hidden="true">${esc(emoji)}</div>
      <h2 class="state-title">${esc(title)}</h2>${message ? `<p class="state-msg">${esc(message)}</p>` : ''}`;
    buttons.forEach(({ label, cls, onClick }) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'btn ' + (cls || 'btn-primary');
      b.textContent = label;
      b.addEventListener('click', onClick);
      wrap.appendChild(b);
    });
    return wrap;
  }

  /* 서버 통신 실패 (연결 끊김 / 시간 초과 / 게이트웨이 오류). 다시 시도하면 나아질 수 있는 실패. */
  function isConnectionError(e) {
    return !!e && (e.code === 'NETWORK_ERROR' || e.code === 'TIMEOUT');
  }

  function errorMessage(e) {
    if (e && e.code === 'NETWORK_ERROR') return '인터넷 연결이 불안정해요. 다시 시도해 볼까요?';
    if (e && e.code === 'TIMEOUT') return '응답이 너무 늦어요. 다시 시도해 볼까요?';
    // ApiError의 메시지는 사용자용 한국어. 그 밖의 JS 예외 메시지는 기술 용어라 노출하지 않는다.
    if (e && e.name === 'ApiError' && e.message) return e.message;
    return '잠시 문제가 생겼어요. 다시 시도해 주세요.';
  }

  /** 에러 토스트. 연결 문제면 '다시 시도' 버튼을 함께 보여준다. */
  function toastError(e, retry) {
    if (retry && isConnectionError(e)) {
      toast(errorMessage(e), { error: true, actionLabel: '다시 시도', onAction: retry });
    } else {
      toast(errorMessage(e), { error: true });
    }
  }

  /* ===== 라벨 헬퍼 ===== */
  const catOf = (v) => (state.meta ? state.meta.categories.find((c) => c.value === v) : null);
  const catLabel = (v) => (catOf(v) ? catOf(v).label : v);
  const catEmoji = (v) => (catOf(v) ? catOf(v).emoji : '🍽️');
  const tagLabel = (v) => {
    const t = state.meta && state.meta.tags.find((x) => x.value === v);
    return t ? t.label : v;
  };
  const spicyLabel = (v) => {
    const s = state.meta && state.meta.spicy_levels.find((x) => x.value === v);
    return s ? s.label : String(v);
  };

  /* ===== 탭 ===== */
  function setTab(tab) {
    state.tab = tab;
    document.querySelectorAll('.tab').forEach((t) => t.setAttribute('aria-selected', String(t.dataset.tab === tab)));
    $('#panel-recommend').hidden = tab !== 'recommend';
    $('#panel-history').hidden = tab !== 'history';
    if (tab === 'history') {
      $('#page-title').textContent = '먹은 기록 📒';
      $('#page-sub').textContent = '내가 골랐던 메뉴를 모아봤어요';
      loadHistory(true);
    } else {
      updateRecommendHeader();
    }
    renderCta();
    window.scrollTo({ top: 0 });
  }

  function updateRecommendHeader() {
    $('#page-title').textContent = '오늘 점심 뭐 먹지? 🍱';
    $('#page-sub').textContent = state.view === 'result' ? '오늘은 이거 어때요?' : '조건만 고르면 딱 하나 뽑아드릴게요';
  }

  /* ===== 하단 CTA ===== */
  function renderCta() {
    const bar = $('#cta-bar');
    const app = $('#app');
    bar.innerHTML = '';
    if (state.tab !== 'recommend' || (state.view === 'filter' && !state.meta)) {
      bar.hidden = true;
      app.classList.add('no-cta');
      return;
    }
    bar.hidden = false;
    app.classList.remove('no-cta');
    const mk = (label, cls, fn, disabled) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'btn ' + cls;
      b.textContent = label;
      b.disabled = !!disabled;
      b.addEventListener('click', fn);
      bar.appendChild(b);
      return b;
    };
    if (state.view === 'filter') {
      mk('메뉴 뽑기 🎲', 'btn-primary', () => pick(), state.picking);
    } else if (state.result) {
      mk('다시 뽑기', 'btn-soft', () => pick(), state.picking);
      mk('이걸로 결정!', 'btn-primary', decide, state.picking);
    } else {
      mk('조건 바꾸기', 'btn-primary', backToFilters);
    }
  }

  /* ===== 필터 화면 ===== */
  function renderFilters() {
    const m = state.meta;
    const f = state.filters;
    const root = $('#filter-view');
    root.innerHTML = `
      <div class="section">
        <h2 class="section-title">어떤 음식이 땡겨요? <span class="section-hint">여러 개 선택 가능 · 안 고르면 전체</span></h2>
        <div class="chip-row" id="cat-row" role="group" aria-label="카테고리">
          ${m.categories.map((c) => `<button type="button" class="chip" data-cat="${esc(c.value)}" aria-pressed="false"><span class="chip-emoji" aria-hidden="true">${esc(c.emoji)}</span>${esc(c.label)}</button>`).join('')}
        </div>
      </div>
      <div class="section">
        <h2 class="section-title">1인 예산 <span class="section-hint">${won(m.budget.min_price)} ~ ${won(m.budget.max_price)}</span></h2>
        <div class="chip-row" id="budget-row" role="radiogroup" aria-label="예산">
          ${m.budget.presets.map((p) => `<button type="button" class="chip" role="radio" data-price="${p}" aria-checked="false">${won(p)} 이하</button>`).join('')}
          <button type="button" class="chip" role="radio" data-price="" aria-checked="false">상관없음</button>
        </div>
      </div>
      <div class="section">
        <h2 class="section-title">매운 정도 <span class="section-hint">이 정도까지는 OK</span></h2>
        <div class="segment" id="spicy-row" role="radiogroup" aria-label="맵기">
          ${m.spicy_levels.map((s) => `<button type="button" role="radio" data-spicy="${s.value}" aria-checked="false">${'🌶️'.repeat(s.value) || '🙂'}<br>${esc(s.label)}</button>`).join('')}
        </div>
      </div>
      <div class="section">
        <h2 class="section-title">몇 명이 먹어요?</h2>
        <div class="stepper" role="group" aria-label="인원">
          <button type="button" id="party-minus" aria-label="인원 줄이기">−</button>
          <output id="party-out" aria-live="polite"></output>
          <button type="button" id="party-plus" aria-label="인원 늘리기">+</button>
        </div>
      </div>
      <div class="section">
        <div class="toggle-row">
          <div><h2 class="section-title" style="margin:0">최근에 먹은 메뉴는 빼기</h2></div>
          <button type="button" class="switch" id="recent-switch" role="switch" aria-checked="true" aria-label="최근 먹은 메뉴 제외"></button>
        </div>
        <div class="chip-row wrap" id="days-row" role="radiogroup" aria-label="제외 기간" style="margin-top:8px">
          ${m.recent_exclusion.day_options.map((d) => `<button type="button" class="chip" role="radio" data-days="${d}" aria-checked="false">최근 ${d}일</button>`).join('')}
        </div>
      </div>
      <div class="match-count" id="match-count" role="status" aria-live="polite">메뉴를 세는 중이에요…</div>`;

    $('#cat-row').addEventListener('click', (e) => {
      const b = e.target.closest('[data-cat]');
      if (!b) return;
      const v = b.dataset.cat;
      f.categories.has(v) ? f.categories.delete(v) : f.categories.add(v);
      onFilterChange();
    });
    $('#budget-row').addEventListener('click', (e) => {
      const b = e.target.closest('[data-price]');
      if (!b) return;
      f.maxPrice = b.dataset.price === '' ? null : Number(b.dataset.price);
      onFilterChange();
    });
    $('#spicy-row').addEventListener('click', (e) => {
      const b = e.target.closest('[data-spicy]');
      if (!b) return;
      f.spicy = Number(b.dataset.spicy);
      onFilterChange();
    });
    $('#party-minus').addEventListener('click', () => { f.party = Math.max(m.party_size.min, f.party - 1); onFilterChange(); });
    $('#party-plus').addEventListener('click', () => { f.party = Math.min(m.party_size.max, f.party + 1); onFilterChange(); });
    $('#recent-switch').addEventListener('click', () => { f.recentOn = !f.recentOn; onFilterChange(); });
    $('#days-row').addEventListener('click', (e) => {
      const b = e.target.closest('[data-days]');
      if (!b) return;
      f.recentDays = Number(b.dataset.days);
      f.recentOn = true;
      onFilterChange();
    });
    syncFilters();
  }

  function syncFilters() {
    const f = state.filters;
    const m = state.meta;
    document.querySelectorAll('#cat-row [data-cat]').forEach((b) => b.setAttribute('aria-pressed', String(f.categories.has(b.dataset.cat))));
    document.querySelectorAll('#budget-row [data-price]').forEach((b) => {
      const v = b.dataset.price === '' ? null : Number(b.dataset.price);
      b.setAttribute('aria-checked', String(v === f.maxPrice));
    });
    document.querySelectorAll('#spicy-row [data-spicy]').forEach((b) => b.setAttribute('aria-checked', String(Number(b.dataset.spicy) === f.spicy)));
    $('#party-out').textContent = f.party + '명';
    $('#party-minus').disabled = f.party <= m.party_size.min;
    $('#party-plus').disabled = f.party >= m.party_size.max;
    $('#recent-switch').setAttribute('aria-checked', String(f.recentOn));
    document.querySelectorAll('#days-row [data-days]').forEach((b) => {
      b.setAttribute('aria-checked', String(f.recentOn && Number(b.dataset.days) === f.recentDays));
      b.style.opacity = f.recentOn ? '1' : '.5';
    });
  }

  function onFilterChange() {
    state.seenIds = []; // 조건이 바뀌면 다시 뽑기 제외 목록 초기화
    syncFilters();
    clearTimeout(countTimer);
    countTimer = setTimeout(updateCount, 250);
  }

  async function updateCount() {
    const box = $('#match-count');
    if (!box) return;
    const f = state.filters;
    const seq = ++state.countSeq;
    try {
      const data = await api.getFoods({
        category: [...f.categories],
        max_price: f.maxPrice,
        max_spicy_level: f.spicy,
        party_size: f.party,
      });
      if (seq !== state.countSeq) return;
      box.classList.toggle('zero', data.total === 0);
      box.textContent = data.total === 0 ? '조건에 맞는 메뉴가 없어요 😢 조건을 조금 넓혀볼까요?' : `조건에 맞는 메뉴 ${data.total}개 🍽️`;
    } catch (e) {
      if (seq !== state.countSeq) return;
      box.classList.remove('zero');
      box.textContent = isConnectionError(e) ? '연결이 불안정해서 메뉴 개수를 못 셌어요 ' : '메뉴 개수를 불러오지 못했어요 ';
      const retry = document.createElement('button');
      retry.type = 'button';
      retry.className = 'link-btn';
      retry.textContent = '다시 시도';
      retry.addEventListener('click', updateCount);
      box.appendChild(retry);
    }
  }

  /* ===== 추천 ===== */
  function payload() {
    const f = state.filters;
    return {
      categories: [...f.categories],
      max_price: f.maxPrice,
      max_spicy_level: f.spicy,
      party_size: f.party,
      exclude_recent_days: f.recentOn ? f.recentDays : 0,
      exclude_food_ids: state.seenIds,
    };
  }

  function showView(view) {
    state.view = view;
    $('#filter-view').hidden = view !== 'filter';
    $('#result-view').hidden = view !== 'result';
    updateRecommendHeader();
    renderCta();
  }

  function backToFilters() {
    state.seenIds = [];
    state.result = null;
    showView('filter');
    window.scrollTo({ top: 0 });
  }

  function resultSkeleton() {
    return `<div class="result-card" aria-busy="true" aria-label="메뉴를 고르는 중">
      <div class="skeleton sk-circle"></div><div class="skeleton sk-line" style="width:60%;margin:16px auto"></div>
      <div class="skeleton sk-line" style="width:80%;margin:0 auto"></div></div>
      <p class="result-lead" style="text-align:center">뭐가 나올까요? 🥁</p>`;
  }

  async function pick() {
    if (state.picking) return;
    state.picking = true;
    showView('result');
    state.result = null;
    renderCta();
    const rv = $('#result-view');
    rv.innerHTML = resultSkeleton();
    window.scrollTo({ top: 0 });
    renderCta();
    try {
      const res = await api.recommend(payload());
      if (res.is_pool_reset) state.seenIds = [res.food.id];
      else state.seenIds.push(res.food.id);
      state.result = res;
      state.picking = false;
      renderResult(res);
    } catch (e) {
      state.picking = false;
      renderResultError(e);
    }
    renderCta();
  }

  function renderResultError(e) {
    const rv = $('#result-view');
    rv.innerHTML = '';
    state.result = null;
    if (e.code === 'NO_MATCHING_FOOD') {
      const n = e.details && e.details.candidate_count_without_recent_exclusion;
      const buttons = [];
      if (n >= 1 && state.filters.recentOn) {
        buttons.push({
          label: '최근 제외 끄고 다시 뽑기',
          cls: 'btn-primary',
          onClick: () => { state.filters.recentOn = false; onFilterChange(); pick(); },
        });
      }
      buttons.push({ label: '조건 바꾸기', cls: n >= 1 ? 'btn-ghost' : 'btn-primary', onClick: backToFilters });
      rv.appendChild(stateBlock({
        emoji: '🥲',
        title: '딱 맞는 메뉴가 없어요',
        message: n >= 1 ? `최근 제외를 끄면 ${n}개 있어요. 끄고 다시 뽑아볼까요?` : '조건을 조금만 넓혀볼까요?',
        buttons,
      }));
    } else if (isConnectionError(e) || e.code === 'INTERNAL_ERROR') {
      rv.appendChild(stateBlock({
        emoji: '📡',
        title: e.code === 'TIMEOUT' ? '앗, 응답이 늦어요' : '앗, 연결이 불안정해요',
        message: errorMessage(e),
        buttons: [
          { label: '다시 시도', onClick: () => pick() },
          { label: '조건 바꾸기', cls: 'btn-ghost', onClick: backToFilters },
        ],
      }));
    } else {
      rv.appendChild(stateBlock({
        emoji: '😵',
        title: '문제가 생겼어요',
        message: errorMessage(e),
        buttons: [{ label: '조건 바꾸기', onClick: backToFilters }],
      }));
    }
  }

  function renderResult(res) {
    const food = res.food;
    const rv = $('#result-view');
    const spicy = food.spicy_level > 0 ? `<span class="tag spicy">${'🌶️'.repeat(food.spicy_level)} ${esc(spicyLabel(food.spicy_level))}</span>` : `<span class="tag">🙂 ${esc(spicyLabel(0))}</span>`;
    const tags = food.tags.map((t) => `<span class="tag">#${esc(tagLabel(t))}</span>`).join('');
    const total = state.filters.party > 1 || res.filters.party_size > 1
      ? `<div class="result-total">${res.filters.party_size}명 예상 ${won(res.estimated_total_price)}</div>` : '';
    let notices = '';
    if (res.is_pool_reset) notices += '<div class="notice accent">한 바퀴 다 봤어요! 처음부터 다시 골라요 🔄</div>';
    if (res.excluded_recent_count > 0) notices += `<div class="notice">최근 먹은 메뉴 ${res.excluded_recent_count}개는 뺐어요</div>`;
    rv.innerHTML = `
      <div class="result-card">
        <span class="result-emoji" id="res-emoji" aria-hidden="true">${esc(food.emoji)}</span>
        <p class="result-cat">${esc(catEmoji(food.category))} ${esc(catLabel(food.category))}</p>
        <h2 class="result-name">${esc(food.name)}</h2>
        <p class="result-desc">${esc(food.description)}</p>
        <p class="result-price">${won(food.price)} <span class="result-total">/ 1인</span></p>
        ${total}
        <div class="meta-row">${spicy}${tags}</div>
      </div>
      ${notices}`;
    animateEmoji(food.emoji);
  }

  function animateEmoji(finalEmoji) {
    const el = $('#res-emoji');
    if (!el || reduceMotion()) return;
    const pool = state.meta.categories.map((c) => c.emoji).concat(['🍲', '🍣', '🍕', '🍔', '🍜', '🥘']);
    el.classList.add('spinning');
    let i = 0;
    const timer = setInterval(() => { el.textContent = pool[i++ % pool.length]; }, 90);
    setTimeout(() => {
      clearInterval(timer);
      el.classList.remove('spinning');
      el.textContent = finalEmoji;
      el.classList.add('landed');
    }, 900);
  }

  async function decide() {
    const res = state.result;
    if (!res || state.picking) return;
    state.picking = true;
    renderCta();
    try {
      await api.createHistory(res.food.id, res.filters.party_size);
      state.history.loaded = false;
      state.seenIds = [];
      toast('기록했어요 ✍️', { actionLabel: '기록 보기', onAction: () => setTab('history') });
      state.picking = false;
      state.result = null;
      showView('filter');
      window.scrollTo({ top: 0 });
      updateCount();
    } catch (e) {
      state.picking = false;
      renderCta();
      if (e.code === 'FOOD_NOT_FOUND') {
        toast('이 메뉴를 찾을 수 없어요. 다시 뽑아볼까요?', { error: true });
      } else {
        toastError(e, decide);
      }
    }
  }

  /* ===== 기록 ===== */
  function formatWhen(iso) {
    const d = new Date(iso);
    if (isNaN(d)) return '';
    const now = new Date();
    const startOf = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
    const diff = Math.round((startOf(now) - startOf(d)) / 86400000);
    const hm = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
    if (diff === 0) return '오늘 ' + hm;
    if (diff === 1) return '어제 ' + hm;
    return `${d.getMonth() + 1}월 ${d.getDate()}일`;
  }

  function historySummary(items) {
    const now = new Date();
    const monday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - ((now.getDay() + 6) % 7));
    const week = items.filter((h) => new Date(h.decided_at) >= monday).length;
    const counts = {};
    items.forEach((h) => { counts[h.category] = (counts[h.category] || 0) + 1; });
    const top = Object.entries(counts).sort((a, b) => b[1] - a[1])[0];
    return { week, top: top ? top[0] : null };
  }

  function historySkeleton() {
    return '<div class="skeleton sk-card"></div>'.repeat(4);
  }

  async function loadHistory(reset) {
    const hv = $('#history-view');
    const h = state.history;
    if (h.loading) return;
    if (reset && h.loaded) { renderHistory(); return; } // 캐시 사용 (변경 시 loaded=false)
    h.loading = true;
    if (reset) hv.innerHTML = historySkeleton();
    try {
      const offset = reset ? 0 : h.items.length;
      const data = await api.getHistory(20, offset);
      h.items = reset ? data.items : h.items.concat(data.items);
      h.total = data.total;
      h.loaded = true;
      h.loading = false;
      renderHistory();
    } catch (e) {
      h.loading = false;
      if (!reset && h.items.length > 0) {
        // 더 보기 실패: 이미 보고 있는 목록은 그대로 두고, 더 보기 버튼을 복구한다.
        renderHistory();
        toastError(e, () => loadHistory(false));
        return;
      }
      hv.innerHTML = '';
      hv.appendChild(stateBlock({
        emoji: '📡', title: '기록을 불러오지 못했어요', message: errorMessage(e),
        buttons: [{ label: '다시 시도', onClick: () => loadHistory(true) }],
      }));
    }
  }

  function renderHistory() {
    const hv = $('#history-view');
    const h = state.history;
    hv.innerHTML = '';
    if (h.total === 0) {
      hv.appendChild(stateBlock({
        emoji: '🍽️', title: '아직 기록이 없어요', message: '메뉴를 뽑고 "이걸로 결정!"을 눌러보세요.',
        buttons: [{ label: '메뉴 뽑으러 가기', onClick: () => setTab('recommend') }],
      }));
      return;
    }
    const sum = historySummary(h.items);
    const topText = sum.top ? `${catEmoji(sum.top)} ${catLabel(sum.top)}` : '-';
    const wrap = document.createElement('div');
    wrap.innerHTML = `
      <div class="summary">
        <div class="summary-item"><small>이번 주</small><strong>${sum.week}번 기록했어요</strong></div>
        <div class="summary-item"><small>가장 많이 먹은 종류</small><strong>${esc(topText)}</strong></div>
      </div>
      <div class="history-head"><h2>전체 ${h.total}건</h2>
        <button type="button" class="btn btn-ghost btn-sm" id="clear-all">전체 삭제</button></div>
      <ul class="history-list">
        ${h.items.map((it) => `
          <li class="history-item">
            <span class="history-emoji" aria-hidden="true">${esc(it.emoji)}</span>
            <div class="history-body">
              <div class="history-name">${esc(it.food_name)}</div>
              <div class="history-sub">${esc(catLabel(it.category))} · ${won(it.price)} · ${it.party_size}명</div>
              <div class="history-when">${esc(formatWhen(it.decided_at))}</div>
            </div>
            <button type="button" class="icon-btn" data-del="${esc(it.id)}" aria-label="${esc(it.food_name)} 기록 삭제">🗑️</button>
          </li>`).join('')}
      </ul>
      ${h.items.length < h.total ? '<div class="more-wrap"><button type="button" class="btn btn-ghost btn-block" id="more-btn">더 보기</button></div>' : ''}`;
    hv.appendChild(wrap);

    $('#clear-all').addEventListener('click', clearAll);
    hv.querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', () => deleteOne(b.dataset.del)));
    const more = $('#more-btn');
    if (more) more.addEventListener('click', async () => { more.disabled = true; more.textContent = '불러오는 중…'; await loadHistory(false); });
  }

  async function deleteOne(id) {
    try {
      await api.deleteHistory(id);
      toast('기록을 지웠어요');
    } catch (e) {
      if (e.code === 'HISTORY_NOT_FOUND') toast('이미 지워진 기록이에요');
      else { toastError(e, () => deleteOne(id)); return; }
    }
    state.history.loaded = false;
    loadHistory(true);
  }

  async function clearAll() {
    const ok = await confirmDialog('기록을 모두 지울까요?', '지운 기록은 되돌릴 수 없어요.', '모두 삭제');
    if (!ok) return;
    try {
      const r = await api.clearHistory();
      toast(`기록 ${r.deleted_count}개를 지웠어요`);
      state.history.loaded = false;
      loadHistory(true);
    } catch (e) {
      toastError(e); // 확인 창을 다시 띄우지 않도록 재시도 버튼은 두지 않는다
    }
  }

  /* ===== 초기화 ===== */
  function renderFilterSkeleton() {
    $('#filter-view').innerHTML = `
      <div class="section"><div class="skeleton sk-line" style="width:50%"></div>
        <div class="chip-row" aria-hidden="true">${'<div class="skeleton sk-chip"></div>'.repeat(5)}</div></div>
      <div class="section"><div class="skeleton sk-line" style="width:40%"></div>
        <div class="chip-row" aria-hidden="true">${'<div class="skeleton sk-chip"></div>'.repeat(4)}</div></div>
      <div class="section"><div class="skeleton sk-line" style="height:56px"></div></div>
      <div class="section"><div class="skeleton sk-line" style="height:56px"></div></div>`;
  }

  async function init() {
    document.querySelectorAll('.tab').forEach((t) => t.addEventListener('click', () => setTab(t.dataset.tab)));
    renderFilterSkeleton();
    renderCta();
    await loadMeta();
  }

  async function loadMeta() {
    try {
      const m = await api.getFilters();
      state.meta = m;
      state.filters.spicy = m.default_max_spicy_level;
      state.filters.party = m.party_size.default;
      state.filters.recentDays = m.recent_exclusion.default_days;
      state.filters.recentOn = true;
      renderFilters();
      renderCta();
      updateCount();
    } catch (e) {
      const fv = $('#filter-view');
      fv.innerHTML = '';
      fv.appendChild(stateBlock({
        emoji: '📡', title: '메뉴판을 불러오지 못했어요', message: errorMessage(e),
        buttons: [{ label: '다시 시도', onClick: () => { renderFilterSkeleton(); loadMeta(); } }],
      }));
      renderCta();
    }
  }

  init();
})();
