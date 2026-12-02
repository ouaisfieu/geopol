/* Géopol — outils : recherche, quiz, scénarios, filtres */
(function () {
  'use strict';
  var ROOT = (window.GEOPOL && window.GEOPOL.root) || './';
  function norm(s) { return (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, ' '); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  // ---------- Recherche ----------
  function search() {
    var form = document.getElementById('search-form'); if (!form) return;
    var input = form.querySelector('input'), list = document.getElementById('results'), stat = document.getElementById('search-status');
    var params = new URLSearchParams(location.search); input.value = params.get('q') || '';
    fetch(ROOT + 'assets/data/search.json').then(function (r) { return r.json(); }).then(function (IDX) {
      IDX.forEach(function (d) { d._t = norm(d.t); d._h = norm(d.h.join(' ')); d._d = norm(d.d); d._x = norm(d.x); });
      function run() {
        var q = norm(input.value.trim());
        if (!q) { list.innerHTML = ''; stat.textContent = 'Saisissez un mot : Ormuz, Euroclear, Heartland, Ebola…'; return; }
        var terms = q.split(/\s+/).filter(function (t) { return t.length > 1; });
        var res = IDX.map(function (d) {
          var s = 0;
          terms.forEach(function (t) {
            if (d._t.indexOf(t) >= 0) s += 12; if (d._h.indexOf(t) >= 0) s += 6; if (d._d.indexOf(t) >= 0) s += 4;
            var i = d._x.indexOf(t), n = 0; while (i >= 0 && n < 20) { n++; i = d._x.indexOf(t, i + t.length); } s += n;
            if (d._t.indexOf(t) < 0 && d._h.indexOf(t) < 0 && d._d.indexOf(t) < 0 && n === 0) s -= 100;
          });
          return { d: d, s: s };
        }).filter(function (r) { return r.s > 0; }).sort(function (a, b) { return b.s - a.s; }).slice(0, 30);
        stat.textContent = res.length ? res.length + ' résultat' + (res.length > 1 ? 's' : '') + ' pour « ' + input.value.trim() + ' »' : 'Aucun résultat. Essayez un mot plus court ou sans accent.';
        list.innerHTML = res.map(function (r) {
          var d = r.d, x = d.x || d.d, i = norm(x).indexOf(terms[0]), snip = i >= 0 ? x.slice(Math.max(0, i - 90), i + 170) : x.slice(0, 220);
          snip = esc(snip);
          terms.forEach(function (t) { snip = snip.replace(new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi'), '<mark>$1</mark>'); });
          return '<li><a href="' + ROOT + d.u + '">' + esc(d.t) + '</a> <span class="stamp">' + esc(d.s) + '</span><p>' + (i > 90 ? '… ' : '') + snip + ' …</p></li>';
        }).join('');
      }
      run();
      form.addEventListener('submit', function (e) { e.preventDefault(); history.replaceState(null, '', '?q=' + encodeURIComponent(input.value.trim())); run(); });
      input.addEventListener('input', function () { clearTimeout(input._t); input._t = setTimeout(run, 180); });
    });
  }

  // ---------- Quiz ----------
  function quiz() {
    var f = document.getElementById('quiz'); if (!f) return;
    var score = document.getElementById('quiz-score');
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var qs = f.querySelectorAll('.quiz-q'), ok = 0, answered = 0;
      qs.forEach(function (q) {
        var a = q.getAttribute('data-a'), sel = q.querySelector('input:checked');
        q.classList.add('done');
        q.querySelectorAll('label').forEach(function (l) { l.classList.remove('right', 'wrong'); });
        q.querySelector('input[value="' + a + '"]').parentNode.classList.add('right');
        if (sel) { answered++; if (sel.value === a) ok++; else sel.parentNode.classList.add('wrong'); }
      });
      var n = qs.length;
      score.textContent = ok + ' bonne' + (ok > 1 ? 's' : '') + ' réponse' + (ok > 1 ? 's' : '') + ' sur ' + n + (answered < n ? ' (' + (n - answered) + ' sans réponse)' : '') + '. ' +
        (ok >= n * .8 ? 'Excellent : vous lisez le monde comme un analyste.' : ok >= n * .5 ? 'Bonne base. Les explications ci-dessus complètent le tableau.' : 'Les explications sous chaque question vous mettent sur la piste.');
      score.scrollIntoView({ behavior: 'smooth', block: 'center' });
    });
    f.addEventListener('reset', function () {
      f.querySelectorAll('.quiz-q').forEach(function (q) { q.classList.remove('done'); q.querySelectorAll('label').forEach(function (l) { l.classList.remove('right', 'wrong'); }); });
      score.textContent = '';
    });
  }

  // ---------- Scénarios : les signaux cochés déplacent les probabilités ----------
  function scenarios() {
    var box = document.getElementById('scen'); if (!box) return;
    var arts = box.querySelectorAll('article');
    function update() {
      var w = {};
      arts.forEach(function (a) { var k = a.className; w[k] = parseFloat(a.getAttribute('data-base')); });
      box.querySelectorAll('input:checked').forEach(function (i) { w[i.getAttribute('data-s')] += parseFloat(i.getAttribute('data-w')); });
      var tot = Object.keys(w).reduce(function (s, k) { return s + Math.max(1, w[k]); }, 0);
      var vals = {}, sum = 0, keys = Object.keys(w);
      keys.forEach(function (k) { vals[k] = Math.round(Math.max(1, w[k]) / tot * 100); sum += vals[k]; });
      vals[keys[0]] += 100 - sum;
      keys.forEach(function (k) {
        box.querySelector('[data-p="' + k + '"]').textContent = vals[k];
        box.querySelector('[data-bar="' + k + '"]').style.width = vals[k] + '%';
      });
      var out = document.getElementById('scen-out');
      if (out) { var n = box.querySelectorAll('input:checked').length; out.textContent = n ? n + ' signal' + (n > 1 ? 'aux' : '') + ' coché' + (n > 1 ? 's' : '') + '. Les probabilités ont été recalculées.' : 'Aucun signal coché : probabilités de départ de la contre-expertise.'; }
    }
    box.addEventListener('change', update); update();
    var rb = document.getElementById('scen-reset'); if (rb) rb.addEventListener('click', function () { box.querySelectorAll('input').forEach(function (i) { i.checked = false; }); update(); });
  }

  // ---------- Filtres (vérification, chronologie, glossaire) ----------
  function chips(group, apply) {
    var cs = document.querySelectorAll('[data-filter-group="' + group + '"] .chip');
    cs.forEach(function (c) {
      c.addEventListener('click', function () {
        cs.forEach(function (x) { x.setAttribute('aria-pressed', x === c ? 'true' : 'false'); });
        apply(c.getAttribute('data-v'));
      });
    });
  }
  function filters() {
    chips('fc', function (v) {
      document.querySelectorAll('#fc-table tbody tr').forEach(function (r) { r.hidden = v !== 'all' && r.getAttribute('data-st') !== v; });
    });
    chips('tl', function (v) {
      var tl = document.getElementById('timeline'); if (!tl) return;
      tl.querySelectorAll('li[data-t]').forEach(function (r) { r.hidden = v !== 'all' && r.getAttribute('data-t') !== v; });
      tl.querySelectorAll('li.month').forEach(function (m) {
        var n = m.nextElementSibling, vis = false;
        while (n && !n.classList.contains('month')) { if (!n.hidden) vis = true; n = n.nextElementSibling; }
        m.hidden = !vis;
      });
    });
    var gi = document.getElementById('gloss-filter');
    if (gi) gi.addEventListener('input', function () {
      var q = norm(gi.value.trim());
      document.querySelectorAll('#gloss dt').forEach(function (dt) {
        if (dt.classList.contains('gl-letter')) { dt.hidden = !!q; dt.nextElementSibling.hidden = !!q; return; }
        var dd = dt.nextElementSibling, hit = !q || norm(dt.textContent + ' ' + dd.textContent).indexOf(q) >= 0;
        dt.hidden = !hit; dd.hidden = !hit;
      });
    });
  }

  document.addEventListener('DOMContentLoaded', function () { search(); quiz(); scenarios(); filters(); });
})();
