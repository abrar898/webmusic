/* Pulse: app-shell behaviour and the persistent audio player. */
(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };
  var csrf = (document.querySelector('#csrfForm [name=csrfmiddlewaretoken]') || {}).value || '';
  var playerEl = $('player');
  var audio = $('audio');
  var STORE = 'pulse.player.v1';

  // ---------- helpers ----------
  function fmt(s) {
    if (!isFinite(s)) return '0:00';
    s = Math.floor(s);
    return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
  }
  function trackFrom(el) {
    var d = el.dataset;
    return { id: d.id, src: d.src, title: d.title, artist: d.artist, cover: d.cover };
  }
  function pageTracks() {
    var seen = {}, list = [];
    document.querySelectorAll('[data-track]').forEach(function (el) {
      var t = trackFrom(el);
      if (t.src && !seen[t.id]) { seen[t.id] = 1; list.push(t); }
    });
    return list;
  }
  function save() {
    try {
      sessionStorage.setItem(STORE, JSON.stringify({
        queue: state.queue, index: state.index, time: audio.currentTime || 0,
        shuffle: state.shuffle, repeat: state.repeat, volume: audio.volume, muted: audio.muted
      }));
    } catch (e) { /* storage unavailable */ }
  }
  function load() {
    try { return JSON.parse(sessionStorage.getItem(STORE) || 'null'); } catch (e) { return null; }
  }
  function setRangeFill(r) {
    var p = (r.value - r.min) / (r.max - r.min) * 100;
    r.style.setProperty('--p', p + '%');
  }

  // ---------- menus & toasts ----------
  document.querySelectorAll('[data-menu]').forEach(function (m) {
    var btn = m.querySelector('[data-menu-btn]'), panel = m.querySelector('[data-menu-panel]');
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = panel.classList.toggle('hidden') === false;
      btn.setAttribute('aria-expanded', open);
    });
    document.addEventListener('click', function (e) { if (!m.contains(e.target)) { panel.classList.add('hidden'); btn.setAttribute('aria-expanded', 'false'); } });
  });
  setTimeout(function () {
    document.querySelectorAll('.toast').forEach(function (t) {
      t.style.transition = 'opacity .3s'; t.style.opacity = '0';
      setTimeout(function () { t.remove(); }, 300);
    });
  }, 4500);

  if (!playerEl || !audio) return;

  // ---------- player state ----------
  var state = { queue: [], index: -1, shuffle: false, repeat: false };
  var ui = {
    cover: $('pCover'), title: $('pTitle'), artist: $('pArtist'), play: $('pPlay'),
    prev: $('pPrev'), next: $('pNext'), shuffle: $('pShuffle'), repeat: $('pRepeat'),
    seek: $('pSeek'), cur: $('pCur'), dur: $('pDur'), vol: $('pVol'), mute: $('pMute'),
    like: $('pLike'), bar: $('pMobile')
  };
  var authed = playerEl.dataset.auth === '1';

  function current() { return state.queue[state.index]; }

  function render() {
    var t = current();
    if (t) {
      ui.title.textContent = t.title;
      ui.artist.textContent = t.artist;
      if (t.cover) ui.cover.src = t.cover;
      document.title = (audio.paused ? '' : '▶ ') + t.title + ' · ' + t.artist;
      syncLike();
    }
    var playing = !audio.paused;
    ui.play.innerHTML = playing ? '<i class="fa-solid fa-pause"></i>' : '<i class="fa-solid fa-play"></i>';
    ui.play.setAttribute('aria-label', playing ? 'Pause' : 'Play');
    document.body.classList.toggle('is-paused', !playing);
    document.querySelectorAll('.track').forEach(function (row) {
      row.classList.toggle('is-playing', !!t && row.dataset.id === t.id);
    });
    document.querySelectorAll('[data-play-all]').forEach(function (b) {
      var mine = b.dataset.playAll && t && pageTracks().some(function (x) { return x.id === t.id; });
      b.innerHTML = mine && playing ? '<i class="fa-solid fa-pause"></i>' : '<i class="fa-solid fa-play"></i>';
    });
    if (ui.shuffle) ui.shuffle.setAttribute('aria-pressed', state.shuffle);
    if (ui.repeat) ui.repeat.setAttribute('aria-pressed', state.repeat);
  }

  function loadTrack(i, autoplay, startAt) {
    if (i < 0 || i >= state.queue.length) return;
    state.index = i;
    var t = current();
    audio.src = t.src;
    if (startAt) audio.addEventListener('loadedmetadata', function once() { audio.currentTime = startAt; audio.removeEventListener('loadedmetadata', once); });
    if (autoplay) {
      audio.play().catch(function () {});
      fetch('/songs/' + t.id + '/play/', { method: 'POST', headers: { 'X-CSRFToken': csrf } }).catch(function () {});
    }
    render(); save();
  }

  function playQueue(queue, startId) {
    state.queue = queue;
    var i = Math.max(0, queue.findIndex(function (t) { return t.id === startId; }));
    loadTrack(i, true);
  }

  function next(auto) {
    if (!state.queue.length) return;
    if (state.shuffle && state.queue.length > 1) {
      var j; do { j = Math.floor(Math.random() * state.queue.length); } while (j === state.index);
      return loadTrack(j, true);
    }
    if (state.index + 1 < state.queue.length) return loadTrack(state.index + 1, true);
    if (state.repeat || !auto) return loadTrack(0, true);
    render();
  }
  function prev() {
    if (audio.currentTime > 3) { audio.currentTime = 0; return; }
    loadTrack(state.index > 0 ? state.index - 1 : state.queue.length - 1, true);
  }
  function toggle() {
    if (!current()) {
      var q = pageTracks();
      if (q.length) playQueue(q, q[0].id);
      return;
    }
    if (audio.paused) audio.play().catch(function () {}); else audio.pause();
  }

  // ---------- events ----------
  ui.play.addEventListener('click', toggle);
  ui.next.addEventListener('click', function () { next(false); });
  if (ui.prev) ui.prev.addEventListener('click', prev);
  if (ui.shuffle) ui.shuffle.addEventListener('click', function () { state.shuffle = !state.shuffle; render(); save(); });
  if (ui.repeat) ui.repeat.addEventListener('click', function () { state.repeat = !state.repeat; render(); save(); });

  audio.addEventListener('play', render);
  audio.addEventListener('pause', function () { render(); save(); });
  audio.addEventListener('ended', function () { next(true); });
  audio.addEventListener('loadedmetadata', function () { ui.dur.textContent = fmt(audio.duration); });
  var lastSave = 0;
  audio.addEventListener('timeupdate', function () {
    var p = audio.duration ? audio.currentTime / audio.duration : 0;
    ui.cur.textContent = fmt(audio.currentTime);
    if (!ui.seek.dragging) { ui.seek.value = Math.round(p * 1000); setRangeFill(ui.seek); }
    ui.bar.style.width = (p * 100) + '%';
    if (Date.now() - lastSave > 2000) { lastSave = Date.now(); save(); }
  });
  ui.seek.addEventListener('input', function () { ui.seek.dragging = true; setRangeFill(ui.seek); ui.cur.textContent = fmt(ui.seek.value / 1000 * (audio.duration || 0)); });
  ui.seek.addEventListener('change', function () { ui.seek.dragging = false; if (audio.duration) audio.currentTime = ui.seek.value / 1000 * audio.duration; });

  function syncVol() {
    ui.vol.value = audio.muted ? 0 : Math.round(audio.volume * 100); setRangeFill(ui.vol);
    ui.mute.innerHTML = audio.muted || audio.volume === 0 ? '<i class="fa-solid fa-volume-xmark"></i>' : audio.volume < .5 ? '<i class="fa-solid fa-volume-low"></i>' : '<i class="fa-solid fa-volume-high"></i>';
  }
  ui.vol.addEventListener('input', function () { audio.volume = ui.vol.value / 100; audio.muted = false; syncVol(); save(); });
  ui.mute.addEventListener('click', function () { audio.muted = !audio.muted; syncVol(); save(); });

  // Clicking a track row / card plays it with the page as the queue.
  document.addEventListener('click', function (e) {
    if (e.target.closest('a, .no-play, form') && !e.target.closest('[data-play]')) return;
    var trigger = e.target.closest('[data-play], .track');
    if (trigger) {
      var id = trigger.dataset.play || trigger.dataset.id;
      var t = current();
      if (t && t.id === id) { toggle(); return; }
      playQueue(pageTracks(), id);
      return;
    }
    var all = e.target.closest('[data-play-all]');
    if (all) {
      var q = pageTracks();
      var cur = current();
      if (cur && q.some(function (x) { return x.id === cur.id; })) { toggle(); return; }
      if (q.length) playQueue(q, q[0].id);
    }
  });
  document.addEventListener('keydown', function (e) {
    var tag = (e.target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select' || e.target.isContentEditable) return;
    if (e.code === 'Space') { e.preventDefault(); toggle(); }
    else if (e.key === 'ArrowRight' && e.shiftKey) next(false);
    else if (e.key === 'ArrowLeft' && e.shiftKey) prev();
  });

  // ---------- likes ----------
  function setLiked(id, liked) {
    document.querySelectorAll('.like-btn[data-like-id="' + id + '"]').forEach(function (b) {
      b.classList.toggle('is-liked', liked);
      b.setAttribute('aria-pressed', liked);
      b.innerHTML = liked ? '<i class="fa-solid fa-heart"></i>' : '<i class="fa-regular fa-heart"></i>';
    });
    var t = current();
    if (t && t.id === id) { ui.like.dataset.liked = liked ? '1' : ''; syncLike(); }
  }
  function syncLike() {
    var t = current(); if (!t) return;
    var b = document.querySelector('.like-btn[data-like-id="' + t.id + '"]');
    var liked = b ? b.classList.contains('is-liked') : !!ui.like.dataset.liked;
    ui.like.innerHTML = liked ? '<i class="fa-solid fa-heart text-accent-hot"></i>' : '<i class="fa-regular fa-heart"></i>';
    ui.like.setAttribute('aria-label', liked ? 'Remove from liked songs' : 'Add to liked songs');
  }
  function like(id) {
    if (!authed) { location.href = playerEl.dataset.loginUrl + '?next=' + encodeURIComponent(location.pathname); return; }
    var body = new FormData(); body.append('song_id', id);
    fetch(playerEl.dataset.likeUrl, { method: 'POST', headers: { 'X-CSRFToken': csrf }, body: body })
      .then(function (r) { return r.json(); })
      .then(function (d) { if (d.success) setLiked(id, d.liked); });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('.like-btn');
    if (b) { e.preventDefault(); e.stopPropagation(); like(b.dataset.likeId); }
  }, true);
  ui.like.addEventListener('click', function () { var t = current(); if (t) like(t.id); });

  // ---------- restore ----------
  var saved = load();
  if (saved) {
    state.shuffle = !!saved.shuffle; state.repeat = !!saved.repeat;
    if (typeof saved.volume === 'number') audio.volume = saved.volume;
    audio.muted = !!saved.muted;
    if (saved.queue && saved.queue.length && saved.index >= 0) {
      state.queue = saved.queue;
      loadTrack(saved.index, false, saved.time || 0);
    }
  }
  syncVol(); setRangeFill(ui.seek); render();
  window.addEventListener('pagehide', save);
})();
