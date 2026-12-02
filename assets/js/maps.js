/* Géopol — cartographie (D3 + TopoJSON)
   Conventions sémiologiques (Bertin) :
   - hachures carmin = territoire en guerre ou en conflit armé
   - cercles proportionnels = flux ou stocks (surface ∝ valeur)
   - aplats de valeur = appartenance (alliances, blocs)
   - italique = eau, majuscules espacées = États */
(function () {
  'use strict';
  if (!window.d3 || !window.topojson) return;
  var ROOT = (window.GEOPOL && window.GEOPOL.root) || './';
  var cache = {};
  function load(url) {
    if (!cache[url]) cache[url] = fetch(ROOT + url).then(function (r) { if (!r.ok) throw new Error(url); return r.json(); });
    return cache[url];
  }
  var TOPO = { '110m': 'assets/data/world-110m.json', '50m': 'assets/data/world-50m.json', benelux: 'assets/data/benelux-10m.json' };
  var EXTRA = { 'Kosovo': ['XKX', 'Kosovo'], 'N. Cyprus': ['CYN', 'Chypre du Nord'], 'Somaliland': ['SOL', 'Somaliland'], 'Palestine': ['PSE', 'Palestine'], 'W. Sahara': ['ESH', 'Sahara occidental'], 'Taiwan': ['TWN', 'Taïwan'] };

  function countries(res) {
    return Promise.all([load(TOPO[res || '50m']), load('assets/data/countries.json')]).then(function (v) {
      var t = v[0], names = v[1];
      var fc = topojson.feature(t, t.objects.countries);
      var feats = fc.features.filter(function (f) { return f.id !== '010' && (f.properties.name || '') !== 'Antarctica'; });
      feats.forEach(function (f) {
        var n = names[f.id];
        if (n) { f.a3 = n.a3; f.fr = n.fr; }
        else if (EXTRA[f.properties.name]) { f.a3 = EXTRA[f.properties.name][0]; f.fr = EXTRA[f.properties.name][1]; }
        else { f.a3 = 'X' + (f.properties.name || '').slice(0, 2).toUpperCase(); f.fr = f.properties.name; }
      });
      var mesh = topojson.mesh(t, t.objects.countries, function (a, b) { return a !== b; });
      return { feats: feats, mesh: mesh, byA3: feats.reduce(function (m, f) { m[f.a3] = f; return m; }, {}) };
    });
  }

  function boundary(ext) {
    var w = ext[0][0], s = ext[0][1], e = ext[1][0], n = ext[1][1], pts = [], i;
    for (i = 0; i <= 24; i++) { var x = w + (e - w) * i / 24; pts.push([x, s], [x, n]); }
    for (i = 0; i <= 24; i++) { var y = s + (n - s) * i / 24; pts.push([w, y], [e, y]); }
    return { type: 'MultiPoint', coordinates: pts };
  }

  // --- infobulle ---
  function tip(container) {
    var t = document.createElement('div'); t.className = 'tip'; t.setAttribute('role', 'status');
    container.appendChild(t);
    return {
      show: function (html, ev) {
        t.innerHTML = html; t.classList.add('on');
        var r = container.getBoundingClientRect();
        var x = (ev.clientX || r.left + r.width / 2) - r.left + 14, y = (ev.clientY || r.top + r.height / 2) - r.top + 14;
        var tw = t.offsetWidth, th = t.offsetHeight;
        if (x + tw > r.width - 6) x = Math.max(6, x - tw - 28);
        if (y + th > r.height - 6) y = Math.max(6, y - th - 28);
        t.style.left = x + 'px'; t.style.top = y + 'px';
      },
      hide: function () { t.classList.remove('on'); }
    };
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function patterns(svg, pid) {
    var defs = svg.append('defs');
    [['h1', 4.2, 1.5], ['h2', 7, 0.9]].forEach(function (p) {
      defs.append('pattern').attr('id', pid + p[0]).attr('patternUnits', 'userSpaceOnUse').attr('width', p[1]).attr('height', p[1]).attr('patternTransform', 'rotate(45)')
        .append('line').attr('x1', 0).attr('y1', 0).attr('x2', 0).attr('y2', p[1]).attr('class', 'm-hatch').attr('stroke-width', p[2]);
    });
    return defs;
  }

  // =====================================================================
  //  Planche générique
  // =====================================================================
  function plate(el, cfg) {
    var box = el.querySelector('.plate-map') || el;
    var pid = 'p' + Math.random().toString(36).slice(2, 7);
    return countries(cfg.res || '50m').then(function (W) {
      var tt = tip(box.parentNode);
      function draw() {
        var w = box.clientWidth, h = box.clientHeight;
        if (!w || !h) return;
        d3.select(box).selectAll('svg').remove();
        var svg = d3.select(box).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img').attr('aria-label', cfg.alt || cfg.title || 'Carte');
        patterns(svg, pid);
        var proj;
        var ext = cfg.extent || [[-180, -58], [180, 84]];
        if (cfg.proj === 'aea') {
          var c = cfg.center || [(ext[0][0] + ext[1][0]) / 2, (ext[0][1] + ext[1][1]) / 2];
          proj = d3.geoAzimuthalEqualArea().rotate([-c[0], -c[1]]);
        } else if (cfg.proj === 'merc') proj = d3.geoMercator();
        else proj = d3.geoEqualEarth().rotate([cfg.rotate || 0, 0]);
        proj.fitExtent([[8, 8], [w - 8, h - 8]], boundary(ext));
        var path = d3.geoPath(proj);
        svg.append('rect').attr('width', w).attr('height', h).attr('class', 'm-sphere');
        var gr = d3.geoGraticule().step(cfg.grat || [10, 10]);
        svg.append('path').datum(gr()).attr('class', 'm-grat').attr('d', path);
        var focus = cfg.focus ? new Set(cfg.focus) : null;
        var fill = cfg.fill || {};
        var notes = cfg.notes || {};
        var g = svg.append('g');
        g.selectAll('path').data(W.feats).join('path')
          .attr('class', function (f) { return 'm-land' + (focus && !focus.has(f.a3) ? ' m-dim' : ''); })
          .attr('d', path)
          .style('fill', function (f) { var k = fill[f.a3]; return k === 'a' ? 'var(--route)' : k === 'b' ? 'color-mix(in srgb, var(--route) 40%, var(--land))' : k === 'c' ? 'var(--amber)' : null; })
          .on('pointermove', function (ev, f) { if (notes[f.a3] || cfg.namesTip) { d3.select(this).classed('is-hover', true); tt.show('<b>' + esc(f.fr) + '</b>' + (notes[f.a3] ? esc(notes[f.a3]) : ''), ev); } })
          .on('pointerleave', function () { d3.select(this).classed('is-hover', false); tt.hide(); });
        ['hatch', 'hatch2'].forEach(function (k, i) {
          var ids = cfg[k] || []; if (!ids.length) return;
          var fs = ids.map(function (a) { return W.byA3[a]; }).filter(Boolean);
          var hg = svg.append('g').attr('pointer-events', 'none');
          hg.selectAll('path.h').data(fs).join('path').attr('d', path).attr('fill', 'url(#' + pid + (i ? 'h2' : 'h1') + ')');
          hg.selectAll('path.e').data(fs).join('path').attr('d', path).attr('class', 'm-hatch-edge').attr('stroke-width', i ? .7 : 1.1);
        });
        (cfg.zones || []).forEach(function (z) {
          var ring = z.coords.slice(); if (d3.geoArea({ type: 'Polygon', coordinates: [ring] }) > 2 * Math.PI) ring.reverse();
          svg.append('path').datum({ type: 'Polygon', coordinates: [ring] }).attr('d', path).attr('class', 'm-zone')
            .style('fill', z.color || 'var(--amber)').style('stroke', z.color || 'var(--amber)');
        });
        (cfg.arcs || []).forEach(function (a) {
          var ln = { type: 'LineString', coordinates: [a.from, a.to] };
          svg.append('path').datum(ln).attr('d', path).attr('class', 'm-arc ' + (a.cls || ''))
            .attr('stroke-dasharray', a.dash ? '5 4' : null);
          if (a.label) {
            var mid = d3.geoInterpolate(a.from, a.to)(a.at || 0.5), p = proj(mid);
            if (p) svg.append('text').attr('x', p[0]).attr('y', p[1] - 6).attr('text-anchor', 'middle').attr('class', 'm-city').text(a.label);
          }
        });
        var r = d3.scaleSqrt().domain([0, cfg.chokeMax || 25]).range([0, Math.min(w, h) * (cfg.chokeScale || 0.075)]);
        (cfg.chokes || []).forEach(function (c) {
          var p = proj([c.lon, c.lat]); if (!p) return;
          svg.append('circle').attr('cx', p[0]).attr('cy', p[1]).attr('r', Math.max(4, r(c.v || 1))).attr('class', 'm-choke' + (c.hit ? ' is-hit' : ''))
            .attr('tabindex', 0).attr('aria-label', c.name)
            .on('pointermove focus', function (ev) { tt.show('<b>' + esc(c.name) + '</b>' + esc(c.note || ''), ev); })
            .on('pointerleave blur', tt.hide);
        });
        (cfg.labels || []).forEach(function (l) {
          var p = proj([l.lon, l.lat]); if (!p) return;
          svg.append('text').attr('x', p[0]).attr('y', p[1]).attr('text-anchor', 'middle').attr('class', 'm-label').text(l.text);
        });
        (cfg.water || []).forEach(function (l) {
          var p = proj([l.lon, l.lat]); if (!p) return;
          svg.append('text').attr('x', p[0]).attr('y', p[1]).attr('text-anchor', 'middle').attr('class', 'm-water').text(l.text);
        });
        (cfg.points || []).forEach(function (pt) {
          var p = proj([pt.lon, pt.lat]); if (!p) return;
          var gg = svg.append('g').attr('tabindex', pt.note ? 0 : null).attr('aria-label', pt.name);
          if (pt.kind === 'sq') gg.append('rect').attr('x', p[0] - 4).attr('y', p[1] - 4).attr('width', 8).attr('height', 8).attr('class', 'm-pt');
          else if (pt.kind === 'star') gg.append('path').attr('d', d3.symbol(d3.symbolStar, 90)()).attr('transform', 'translate(' + p + ')').attr('class', 'm-pt').style('fill', 'var(--fire)');
          else gg.append('circle').attr('cx', p[0]).attr('cy', p[1]).attr('r', pt.r || 3.6).attr('class', 'm-pt').style('fill', pt.color || null);
          if (pt.name && !pt.nolabel) gg.append('text').attr('x', p[0] + (pt.dx === undefined ? 7 : pt.dx)).attr('y', p[1] + (pt.dy === undefined ? 4 : pt.dy))
            .attr('text-anchor', pt.anchor || 'start').attr('class', 'm-city').text(pt.name);
          if (pt.note) gg.on('pointermove focus', function (ev) { tt.show('<b>' + esc(pt.name) + '</b>' + esc(pt.note), ev); }).on('pointerleave blur', tt.hide);
        });
        (cfg.bubbles || []).forEach(function (b) {
          var p = proj([b.lon, b.lat]); if (!p) return;
          var rb = d3.scaleSqrt().domain([0, cfg.bubbleMax || 1]).range([0, Math.min(w, h) * (cfg.bubbleScale || 0.12)]);
          svg.append('circle').attr('cx', p[0]).attr('cy', p[1]).attr('r', rb(b.v)).attr('class', 'm-bubble').attr('tabindex', 0)
            .on('pointermove focus', function (ev) { tt.show('<b>' + esc(b.name) + '</b>' + esc(b.note || ''), ev); }).on('pointerleave blur', tt.hide);
        });
      }
      draw();
      var to; if ('ResizeObserver' in window) new ResizeObserver(function () { clearTimeout(to); to = setTimeout(draw, 120); }).observe(box);
      document.addEventListener('geopol:theme', draw);
      return { redraw: draw, set: function (k, v) { cfg[k] = v; draw(); }, cfg: cfg };
    }).catch(function (e) { box.innerHTML = '<p class="noscript-note">La carte n\'a pas pu être chargée (' + esc(e.message) + ').</p>'; });
  }
  window.GeopolPlate = plate;

  // =====================================================================
  //  Carte d'accueil : bascule de projections (Mercator → Equal Earth)
  // =====================================================================
  var NOTES = {
    merc: "Mercator (1569) conserve les angles, idéal pour naviguer au compas, mais gonfle les hautes latitudes : le Groenland y semble aussi vaste que l'Afrique, pourtant quatorze fois plus grande.",
    gp: "Gall-Peters respecte les surfaces mais étire les formes : l'Afrique et l'Amérique du Sud s'allongent. Arno Peters l'a popularisée en 1973 comme une carte plus juste pour le Sud.",
    ee: "Equal Earth (2018) respecte les surfaces tout en gardant des formes lisibles. C'est la projection de référence de cet atlas.",
    globe: "Le globe ne déforme ni les surfaces ni les formes, mais n'en montre qu'une moitié. Faites-le tourner du doigt ou de la souris."
  };
  function hero(el) {
    var box = el.querySelector('.plate-map');
    var cfg = JSON.parse(el.querySelector('script[type="application/json"]').textContent);
    var note = document.getElementById('proj-note');
    var btns = el.parentNode.querySelectorAll('[data-proj]');
    var pid = 'hero';
    var RAW = { merc: d3.geoMercatorRaw, gp: d3.geoCylindricalEqualAreaRaw ? d3.geoCylindricalEqualAreaRaw(Math.PI / 4) : d3.geoEqualEarthRaw, ee: d3.geoEqualEarthRaw };
    var cur = 'merc', curRaw = RAW.merc, timer = null, rot = [-10, -25], mode = 'flat';
    var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    countries('110m').then(function (W) {
      var tt = tip(box.parentNode);
      var w, h, svg, gLand, gHatch1, gHatch2, gGrat, gEdge, gChoke, gBe, sphere;
      var ext = boundary([[-180, -58], [180, 84]]);
      var grat = d3.geoGraticule().extent([[-180, -60], [180, 84]]).step([20, 20])();
      var hatch1 = (cfg.hatch || []).map(function (a) { return W.byA3[a]; }).filter(Boolean);
      var hatch2 = (cfg.hatch2 || []).map(function (a) { return W.byA3[a]; }).filter(Boolean);
      var rS;
      function build() {
        w = box.clientWidth; h = box.clientHeight;
        d3.select(box).selectAll('svg').remove();
        svg = d3.select(box).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img')
          .attr('aria-label', "Carte du monde : zones de guerre et de conflit armé hachurées, détroits stratégiques en cercles proportionnels au trafic pétrolier.");
        patterns(svg, pid);
        svg.append('rect').attr('width', w).attr('height', h).attr('class', 'm-sphere');
        sphere = svg.append('path').attr('class', 'm-grat').style('stroke', 'var(--ink-3)').style('stroke-width', 1);
        gGrat = svg.append('path').attr('class', 'm-grat');
        gLand = svg.append('g').selectAll('path').data(W.feats).join('path').attr('class', 'm-land')
          .on('pointermove', function (ev, f) { d3.select(this).classed('is-hover', true); var n = (cfg.notes || {})[f.a3]; tt.show('<b>' + esc(f.fr) + '</b>' + (n ? esc(n) : ''), ev); })
          .on('pointerleave', function () { d3.select(this).classed('is-hover', false); tt.hide(); });
        gHatch1 = svg.append('g').attr('pointer-events', 'none').selectAll('path').data(hatch1).join('path').attr('fill', 'url(#' + pid + 'h1)');
        gHatch2 = svg.append('g').attr('pointer-events', 'none').selectAll('path').data(hatch2).join('path').attr('fill', 'url(#' + pid + 'h2)');
        gEdge = svg.append('g').attr('pointer-events', 'none').selectAll('path').data(hatch1.concat(hatch2)).join('path').attr('class', 'm-hatch-edge')
          .attr('stroke-width', function (d) { return hatch1.indexOf(d) >= 0 ? 1.1 : .7; });
        rS = d3.scaleSqrt().domain([0, 25]).range([0, Math.min(w, h) * 0.07]);
        gChoke = svg.append('g').selectAll('circle').data(cfg.chokes || []).join('circle')
          .attr('class', function (c) { return 'm-choke' + (c.hit ? ' is-hit' : ''); }).attr('r', function (c) { return Math.max(3.5, rS(c.v || 1)); })
          .attr('tabindex', 0).attr('aria-label', function (c) { return c.name; })
          .on('pointermove focus', function (ev, c) { tt.show('<b>' + esc(c.name) + '</b>' + esc(c.note || ''), ev); })
          .on('pointerleave blur', tt.hide);
        gBe = svg.append('g');
        gBe.append('rect').attr('width', 7).attr('height', 7).attr('class', 'm-pt');
        gBe.append('text').attr('class', 'm-city').attr('x', -4).attr('y', 7).attr('text-anchor', 'end').text('Bruxelles');
        if (mode === 'globe') {
          svg.call(d3.drag().on('drag', function (ev) { rot = [rot[0] + ev.dx * 0.3, Math.max(-70, Math.min(70, rot[1] - ev.dy * 0.3))]; render(); }));
          svg.style('cursor', 'grab');
        }
      }
      function projFor(raw) {
        if (mode === 'globe') return d3.geoOrthographic().rotate(rot).fitExtent([[10, 10], [w - 10, h - 10]], { type: 'Sphere' });
        return d3.geoProjection(raw).fitExtent([[6, 6], [w - 6, h - 6]], ext);
      }
      function render(raw) {
        var proj = projFor(raw || curRaw), path = d3.geoPath(proj);
        sphere.attr('d', mode === 'globe' ? path({ type: 'Sphere' }) : null);
        gGrat.attr('d', path(mode === 'globe' ? d3.geoGraticule10() : grat));
        gLand.attr('d', path); gHatch1.attr('d', path); gHatch2.attr('d', path); gEdge.attr('d', path);
        var center = mode === 'globe' ? [-rot[0], -rot[1]] : null;
        gChoke.each(function (c) {
          var p = proj([c.lon, c.lat]);
          var hidden = !p || (center && d3.geoDistance([c.lon, c.lat], center) > Math.PI / 2);
          d3.select(this).attr('cx', p ? p[0] : -99).attr('cy', p ? p[1] : -99).style('display', hidden ? 'none' : null);
        });
        var b = proj([4.35, 50.85]);
        var bh = !b || (center && d3.geoDistance([4.35, 50.85], center) > Math.PI / 2);
        gBe.attr('transform', b ? 'translate(' + (b[0] - 3.5) + ',' + (b[1] - 3.5) + ')' : null).style('display', bh ? 'none' : null);
      }
      function lerpRaw(a, b, t) { return function (x, y) { var p = a(x, y), q = b(x, y); return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]; }; }
      function morph(to) {
        if (timer) { timer.stop(); timer = null; }
        btns.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-proj') === to ? 'true' : 'false'); });
        if (note) note.textContent = NOTES[to];
        if (to === 'globe' || mode === 'globe') {
          mode = to === 'globe' ? 'globe' : 'flat';
          cur = to; if (to !== 'globe') curRaw = RAW[to];
          build(); render(); return;
        }
        var from = curRaw, target = RAW[to];
        cur = to;
        if (reduce) { curRaw = target; render(); return; }
        var dur = 1600;
        timer = d3.timer(function (el) {
          var t = Math.min(1, el / dur), e = d3.easeCubicInOut(t);
          var r = lerpRaw(from, target, e);
          render(r);
          if (t >= 1) { timer.stop(); timer = null; curRaw = target; }
          else curRaw = r;
        });
      }
      btns.forEach(function (b) { b.addEventListener('click', function () { morph(b.getAttribute('data-proj')); }); });
      build(); render();
      if (note) note.textContent = NOTES.merc;
      btns.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-proj') === 'merc' ? 'true' : 'false'); });
      // Le moment orchestré : la carte se « corrige » d'elle-même
      if (!reduce) setTimeout(function () { if (cur === 'merc') morph('ee'); }, 1400);
      else morph('ee');
      var to2; if ('ResizeObserver' in window) new ResizeObserver(function () { clearTimeout(to2); to2 = setTimeout(function () { build(); render(); }, 150); }).observe(box);
    }).catch(function (e) { box.innerHTML = '<p class="noscript-note">La carte n\'a pas pu être chargée.</p>'; });
  }

  // =====================================================================
  //  Atlas à calques
  // =====================================================================
  function atlas(el) {
    var panel = document.getElementById('atlas-panel');
    var legend = document.getElementById('atlas-legend');
    var caption = document.getElementById('atlas-caption');
    var btns = document.querySelectorAll('[data-layer]');
    Promise.all([load('assets/data/atlas.json'), countries('110m')]).then(function (v) {
      var A = v[0], W = v[1];
      var cfg = { res: '110m', extent: [[-180, -56], [180, 80]], grat: [20, 20] };
      var p;
      function setLayer(k) {
        btns.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-layer') === k ? 'true' : 'false'); });
        var L = A.layers[k];
        ['hatch', 'hatch2', 'fill', 'chokes', 'points', 'bubbles', 'notes', 'arcs'].forEach(function (x) { cfg[x] = null; });
        Object.keys(L.cfg).forEach(function (x) { cfg[x] = L.cfg[x]; });
        cfg.namesTip = true;
        legend.innerHTML = L.legend.map(function (l) { return '<li><span class="sw ' + l[0] + '"></span>' + esc(l[1]) + '</li>'; }).join('');
        caption.innerHTML = '<span class="t">' + esc(L.title) + '</span>';
        var src = document.getElementById('atlas-src'); if (src) src.textContent = L.source;
        var intro = document.getElementById('atlas-intro'); if (intro) intro.textContent = L.intro;
        if (p) p.redraw();
        try { history.replaceState(null, '', '#' + k); } catch (e) { }
      }
      var start = (location.hash || '').slice(1); if (!A.layers[start]) start = 'conflits';
      setLayer(start);
      plate(el, cfg).then(function (pp) {
        p = pp;
        el.querySelector('.plate-map').addEventListener('click', function (ev) {
          var t = ev.target; var f = t && t.__data__;
          if (!f || !f.a3) return;
          var n = A.notes[f.a3];
          panel.innerHTML = '<h2>' + esc(f.fr) + '</h2>' + (n ? '<p>' + esc(n.t) + '</p>' + (n.l ? '<p><a href="' + ROOT + n.l + '">Lire le chapitre</a></p>' : '') : '<p class="muted">Pas de fiche détaillée pour ce pays dans cette édition.</p>');
        });
      });
      btns.forEach(function (b) { b.addEventListener('click', function () { setLayer(b.getAttribute('data-layer')); }); });
    });
  }

  // =====================================================================
  //  Théories : Heartland / Rimland
  // =====================================================================
  function theory(el) {
    var cfg = JSON.parse(el.querySelector('script[type="application/json"]').textContent);
    var btns = el.parentNode.querySelectorAll('[data-theory]');
    var txt = document.getElementById('theory-note');
    var base = { res: '110m', extent: cfg.extent, rotate: cfg.rotate, grat: [20, 20] };
    var p = null;
    function set(k) {
      var T = cfg.views[k];
      btns.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-theory') === k ? 'true' : 'false'); });
      base.zones = T.zones; base.labels = T.labels; base.water = T.water || [];
      if (txt) txt.textContent = T.note;
      if (p) p.redraw();
    }
    set(Object.keys(cfg.views)[0]);
    plate(el, base).then(function (pp) { p = pp; });
    btns.forEach(function (b) { b.addEventListener('click', function () { set(b.getAttribute('data-theory')); }); });
  }

  // =====================================================================
  //  Laboratoire des projections (indicatrices de Tissot)
  // =====================================================================
  function tissot(el) {
    var box = el.querySelector('.plate-map');
    var kind = el.getAttribute('data-tissot');
    countries('110m').then(function (W) {
      function draw() {
        var w = box.clientWidth, h = box.clientHeight; if (!w) return;
        d3.select(box).selectAll('svg').remove();
        var svg = d3.select(box).append('svg').attr('viewBox', '0 0 ' + w + ' ' + h).attr('role', 'img')
          .attr('aria-label', kind === 'merc' ? 'Monde en projection de Mercator avec cercles de Tissot' : 'Monde en projection Equal Earth avec cercles de Tissot');
        var proj = (kind === 'merc' ? d3.geoMercator() : d3.geoEqualEarth()).fitExtent([[6, 6], [w - 6, h - 6]], boundary([[-180, -60], [180, 82]]));
        var path = d3.geoPath(proj);
        svg.append('rect').attr('width', w).attr('height', h).attr('class', 'm-sphere');
        svg.append('path').datum(d3.geoGraticule().extent([[-180, -60], [180, 82]]).step([30, 20])()).attr('class', 'm-grat').attr('d', path);
        svg.append('g').selectAll('path').data(W.feats).join('path').attr('class', 'm-land').attr('d', path)
          .style('fill', function (f) { return f.a3 === 'GRL' ? 'var(--amber)' : f.a3 === 'COD' ? 'var(--route)' : null; });
        var circles = [];
        for (var lon = -150; lon <= 150; lon += 30) for (var lat = -40; lat <= 80; lat += 20) circles.push(d3.geoCircle().center([lon, lat]).radius(4.5)());
        svg.append('g').selectAll('path').data(circles).join('path').attr('d', path).style('fill', 'var(--fire-wash)').style('stroke', 'var(--fire)').style('stroke-width', .8);
      }
      draw();
      var to; if ('ResizeObserver' in window) new ResizeObserver(function () { clearTimeout(to); to = setTimeout(draw, 150); }).observe(box);
      document.addEventListener('geopol:theme', draw);
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-plate]').forEach(function (el) {
      var s = el.querySelector('script[type="application/json"]');
      if (s) plate(el, JSON.parse(s.textContent));
    });
    var h = document.getElementById('hero-plate'); if (h) hero(h);
    var a = document.getElementById('atlas-plate'); if (a) atlas(a);
    var t = document.getElementById('theory-plate'); if (t) theory(t);
    document.querySelectorAll('[data-tissot]').forEach(tissot);
  });
})();
