/* Géopol — scripts communs (thème, menu, sommaire, comptes à rebours) */
(function () {
  'use strict';
  var root = document.documentElement;
  var ROOT = root.getAttribute('data-root') || './';
  window.GEOPOL = { root: ROOT, today: new Date() };

  // Thème clair / sombre (préférence mémorisée si le stockage est disponible)
  function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  var saved = store('geopol-theme');
  if (saved === 'dark' || saved === 'light') root.setAttribute('data-theme', saved);
  else if (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches) root.setAttribute('data-theme', 'dark');
  document.addEventListener('DOMContentLoaded', function () {
    var tb = document.getElementById('theme-btn');
    if (tb) {
      var sync = function () { tb.setAttribute('aria-label', root.getAttribute('data-theme') === 'dark' ? 'Passer en thème clair' : 'Passer en thème sombre'); };
      sync();
      tb.addEventListener('click', function () {
        var t = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        root.setAttribute('data-theme', t); store('geopol-theme', t); sync();
        document.dispatchEvent(new CustomEvent('geopol:theme'));
      });
    }
    // Menu mobile
    var mb = document.getElementById('menu-btn'), nav = document.getElementById('nav');
    if (mb && nav) {
      mb.addEventListener('click', function () {
        var open = nav.classList.toggle('is-open');
        mb.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
    }
    // Sommaire : section courante
    var toc = document.querySelectorAll('.toc a[href^="#"]');
    if (toc.length && 'IntersectionObserver' in window) {
      var map = {};
      toc.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting) {
            toc.forEach(function (a) { a.classList.remove('is-here'); });
            var a = map[e.target.id]; if (a) a.classList.add('is-here');
          }
        });
      }, { rootMargin: '-15% 0px -75% 0px' });
      Object.keys(map).forEach(function (id) { var h = document.getElementById(id); if (h) io.observe(h); });
    }
    // Comptes à rebours
    var cds = document.querySelectorAll('[data-countdown]');
    var now = new Date(); now.setHours(0, 0, 0, 0);
    cds.forEach(function (el) {
      var d = new Date(el.getAttribute('data-countdown') + 'T00:00:00');
      var days = Math.round((d - now) / 86400000);
      var txt, cls = '';
      if (days > 1) { txt = 'dans ' + days + ' jours'; if (days <= 14) cls = 'soon'; }
      else if (days === 1) { txt = 'demain'; cls = 'soon'; }
      else if (days === 0) { txt = "aujourd'hui"; cls = 'soon'; }
      else if (days === -1) { txt = 'hier'; cls = 'past'; }
      else { txt = 'il y a ' + (-days) + ' jours'; cls = 'past'; }
      el.textContent = txt; if (cls) el.classList.add(cls);
    });
    // Recherche rapide dans l'en-tête
    var sm = document.getElementById('search-mini');
    if (sm) sm.addEventListener('submit', function (ev) {
      var q = sm.querySelector('input').value.trim();
      if (!q) { ev.preventDefault(); }
    });
  });
})();
