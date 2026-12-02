#!/usr/bin/env python3
"""Générateur du site Géopol.

Usage : python3 _src/build.py
Lit les pages de _src/content/ (front-matter JSON + HTML), les données de
_src/data/, et écrit le site statique à la racine du dépôt.
"""
import html
import json
import re
import shutil
import unicodedata
from pathlib import Path

import charts

SRC = Path(__file__).resolve().parent
OUT = SRC.parent
CONTENT = SRC / 'content'
DATA = SRC / 'data'

SITE = {
    'name': 'Géopol',
    'tagline': 'Atlas critique du monde',
    'base': 'https://ouaisfieu.github.io/geopol/',
    'etat': '1er décembre 2026',
    'maj': '2 décembre 2026',
    'iso': '2026-12-02',
    'author': 'Claude (Anthropic)',
    'license': 'CC BY-SA 4.0',
}

NAV = [
    ('monde/', 'Le monde', 'monde'),
    ('forces/', 'Forces de fond', 'forces'),
    ('belgique/', 'Belgique', 'belgique'),
    ('apprendre/', 'Apprendre', 'apprendre'),
    ('atlas/', 'Atlas', 'atlas'),
    ('agenda/', 'Agenda', 'agenda'),
    ('verification/', 'Vérifier', 'verification'),
]

SEQUENCES = [
    ['monde', 'monde/moyen-orient', 'monde/europe-ukraine', 'monde/etats-unis', 'monde/indo-pacifique', 'monde/afrique', 'monde/ameriques'],
    ['forces', 'forces/energie-detroits', 'forces/nucleaire-armement', 'forces/economie-commerce', 'forces/technologie', 'forces/climat-sante-migrations', 'forces/democratie-elections'],
    ['belgique', 'belgique/politique'],
    ['apprendre', 'apprendre/definitions', 'apprendre/theories', 'apprendre/acteurs', 'apprendre/methode', 'apprendre/cas', 'apprendre/biais', 'apprendre/sources'],
]

SECTION_LABEL = {'monde': 'Le monde', 'forces': 'Forces de fond', 'belgique': 'Belgique', 'apprendre': 'Apprendre',
                 'atlas': 'Atlas', 'agenda': 'Agenda', 'verification': 'Vérifier', 'outils': 'Outils', 'site': 'Le site'}
SECTION_HOME = {'monde': 'monde', 'forces': 'forces', 'belgique': 'belgique', 'apprendre': 'apprendre'}

STATUS = {
    'ok': ('st-ok', '✓ Confirmé'),
    'nu': ('st-nu', '≈ Nuancé'),
    'ko': ('st-ko', '✕ Corrigé'),
    'nv': ('st-nv', '? Non vérifié'),
    'new': ('st-new', '◆ Mis à jour le 2 déc.'),
}


def esc(s):
    return html.escape(str(s), quote=True)


def slugify(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    s = re.sub(r'[^a-zA-Z0-9]+', '-', s).strip('-').lower()
    return s[:60] or 'section'


def badge(k):
    cls, label = STATUS[k]
    return f'<span class="st {cls}">{label}</span>'


def parse(path):
    raw = path.read_text(encoding='utf-8')
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n(.*)$', raw, re.S)
    if not m:
        raise ValueError(f'front-matter manquant : {path}')
    meta = json.loads(m.group(1))
    meta['body'] = m.group(2)
    rel = path.relative_to(CONTENT).with_suffix('')
    slug = str(rel).replace('\\', '/')
    if slug == 'index':
        slug = ''
    meta['slug'] = slug
    return meta


def url_of(slug):
    return '' if slug == '' else slug + '/'


def rel_root(slug):
    depth = 0 if slug == '' else slug.count('/') + 1
    return '../' * depth or './'


# ---------------------------------------------------------------- planches
def plate_html(p, pid):
    cfg = p['cfg']
    legend = ''.join(f'<li><span class="sw {esc(c)}"></span>{esc(t)}</li>' for c, t in p.get('legend', []))
    cls = p.get('cls', '')
    items = []
    for pt in (cfg.get('points') or []) + (cfg.get('chokes') or []):
        if pt.get('note'):
            items.append(f'<li><b>{esc(pt["name"])}</b> : {esc(pt["note"])}</li>')
    for a3, n in (cfg.get('notes') or {}).items():
        items.append(f'<li><b>{esc(COUNTRY_FR.get(a3, a3))}</b> : {esc(n)}</li>')
    textver = ''
    if items:
        textver = f'<details class="map-text small"><summary>Lire la carte en texte</summary><ul>{"".join(items)}</ul></details>'
    src = f'<span class="src">{esc(p["src"])}</span>' if p.get('src') else ''
    alt = esc(p.get('alt', p.get('title', 'Carte')))
    data = json.dumps(dict(cfg, alt=p.get('alt', p.get('title', ''))), ensure_ascii=False).replace('</', '<\\/')
    return (f'<figure class="plate" data-plate id="{pid}">'
            f'<div class="plate-inner"><div class="plate-map {esc(cls)}" aria-label="{alt}">'
            f'<noscript><p class="noscript-note">Activez JavaScript pour afficher la carte.</p></noscript></div></div>'
            f'<figcaption class="plate-cap"><span class="t">{esc(p.get("title", ""))}</span>'
            f'<ul class="legend">{legend}</ul>{src}</figcaption>'
            f'<script type="application/json">{data}</script></figure>{textver}')


# ---------------------------------------------------------------- gabarits
LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="13.5" fill="none" stroke="currentColor" stroke-width="2"/>'
        '<ellipse cx="16" cy="16" rx="6" ry="13.5" fill="none" stroke="currentColor" stroke-width="1.4"/>'
        '<path d="M2.6 12h26.8M2.6 20h26.8" stroke="currentColor" stroke-width="1.4"/>'
        '<path d="M16 2.5v27" stroke="currentColor" stroke-width="1.4"/><circle cx="20.6" cy="10.4" r="2.6" fill="var(--fire)"/></svg>')
ICON_THEME = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>'
ICON_MENU = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" stroke-width="2"/></svg>'


def head(meta, root):
    title = meta.get('seo_title') or (meta['title'] + (' | ' + SITE['name'] if meta['slug'] else ''))
    if meta['slug'] == '':
        title = f"{SITE['name']}, atlas critique du monde au {SITE['etat']}"
    desc = meta.get('description', '')
    canon = SITE['base'] + url_of(meta['slug'])
    scripts = meta.get('scripts', [])
    js = [f'<script src="{root}assets/js/site.js" defer></script>']
    if 'maps' in scripts:
        js = [f'<script src="{root}assets/vendor/d3.min.js" defer></script>',
              f'<script src="{root}assets/vendor/d3-geo-projection.min.js" defer></script>',
              f'<script src="{root}assets/vendor/topojson-client.min.js" defer></script>'] + js + [f'<script src="{root}assets/js/maps.js" defer></script>']
    if 'tools' in scripts:
        js.append(f'<script src="{root}assets/js/tools.js" defer></script>')
    ld = jsonld(meta)
    return f'''<!doctype html>
<html lang="fr" data-root="{root}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="{'website' if meta['slug'] == '' else 'article'}">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:locale" content="fr_BE">
<meta property="og:title" content="{esc(meta['title'])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE['base']}assets/img/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#E2EAE8" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0D1B23" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{root}assets/img/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{root}assets/fonts/archivo-latin-standard-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{root}assets/fonts/source-serif-4-latin-standard-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/css/site.css">
<script>try{{var t=localStorage.getItem('geopol-theme');if(t)document.documentElement.setAttribute('data-theme',t);else if(matchMedia('(prefers-color-scheme: dark)').matches)document.documentElement.setAttribute('data-theme','dark')}}catch(e){{}}</script>
{chr(10).join(js)}
<script type="application/ld+json">{ld}</script>
</head>'''


def jsonld(meta):
    base = SITE['base']
    url = base + url_of(meta['slug'])
    graph = [{'@type': 'WebSite', '@id': base + '#site', 'name': SITE['name'], 'url': base, 'inLanguage': 'fr',
              'description': 'Atlas critique de la géopolitique mondiale au ' + SITE['etat'] + ', avec un regard belge.',
              'potentialAction': {'@type': 'SearchAction', 'target': base + 'recherche/?q={q}', 'query-input': 'required name=q'}}]
    if meta['slug']:
        graph.append({'@type': 'Article' if meta.get('layout', 'article') == 'article' else 'WebPage', 'headline': meta['title'], 'description': meta.get('description', ''),
                      'url': url, 'inLanguage': 'fr', 'datePublished': SITE['iso'], 'dateModified': SITE['iso'],
                      'author': {'@type': 'Person', 'name': SITE['author']}, 'isPartOf': {'@id': base + '#site'},
                      'license': 'https://creativecommons.org/licenses/by-sa/4.0/'})
        items = [{'@type': 'ListItem', 'position': 1, 'name': SITE['name'], 'item': base}]
        for i, (lab, href) in enumerate(crumbs(meta), start=2):
            items.append({'@type': 'ListItem', 'position': i, 'name': lab, 'item': base + href})
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': items})
    return json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('</', '<\\/')


def crumbs(meta):
    out = []
    sec = meta.get('section')
    slug = meta['slug']
    if sec in SECTION_HOME and slug != SECTION_HOME[sec]:
        out.append((SECTION_LABEL[sec], SECTION_HOME[sec] + '/'))
    out.append((meta.get('short', meta['title']), url_of(slug)))
    return out


def header(meta, root):
    sec = meta.get('section')
    links = []
    for href, label, key in NAV:
        cur = ' aria-current="page"' if url_of(meta['slug']) == href else (' class="is-section"' if sec == key else '')
        links.append(f'<a href="{root}{href}"{cur}>{label}</a>')
    return f'''<body>
<a class="skip" href="#contenu">Aller au contenu</a>
<header class="site-head"><div class="wrap">
<a class="brand" href="{root}" aria-label="Géopol, accueil">{LOGO}<b>Géopol</b></a>
<nav class="nav" id="nav" aria-label="Navigation principale">{''.join(links)}</nav>
<div class="head-tools">
<form class="search-mini" id="search-mini" action="{root}recherche/" role="search"><label class="sr-only" for="q-mini">Rechercher dans le site</label><input id="q-mini" name="q" type="search" placeholder="Rechercher" autocomplete="off"></form>
<button class="icon-btn" id="theme-btn" type="button" aria-label="Changer de thème">{ICON_THEME}</button>
<button class="icon-btn menu-btn" id="menu-btn" type="button" aria-expanded="false" aria-controls="nav" aria-label="Menu">{ICON_MENU}</button>
</div></div></header>'''


def footer(root):
    return f'''<footer class="site-foot"><div class="wrap">
<div class="foot-grid">
<section><h2>Le monde</h2><ul>
<li><a href="{root}monde/moyen-orient/">Moyen-Orient et Ormuz</a></li><li><a href="{root}monde/europe-ukraine/">Europe et Ukraine</a></li>
<li><a href="{root}monde/etats-unis/">États-Unis</a></li><li><a href="{root}monde/indo-pacifique/">Indo-Pacifique</a></li>
<li><a href="{root}monde/afrique/">Afrique</a></li><li><a href="{root}monde/ameriques/">Amériques</a></li></ul></section>
<section><h2>Forces de fond</h2><ul>
<li><a href="{root}forces/energie-detroits/">Énergie et détroits</a></li><li><a href="{root}forces/nucleaire-armement/">Nucléaire et réarmement</a></li>
<li><a href="{root}forces/economie-commerce/">Économie et commerce</a></li><li><a href="{root}forces/technologie/">Technologie et IA</a></li>
<li><a href="{root}forces/climat-sante-migrations/">Climat, santé, migrations</a></li><li><a href="{root}forces/democratie-elections/">Démocratie et élections</a></li></ul></section>
<section><h2>Outils</h2><ul>
<li><a href="{root}atlas/">Atlas à calques</a></li><li><a href="{root}chiffres/">Chiffres clés</a></li><li><a href="{root}agenda/">Agenda des échéances</a></li>
<li><a href="{root}chronologie/">Chronologie 2026</a></li><li><a href="{root}scenarios/">Scénarios 2027</a></li><li><a href="{root}quiz/">Quiz</a></li><li><a href="{root}glossaire/">Glossaire</a></li></ul></section>
<section><h2>Le site</h2><ul>
<li><a href="{root}belgique/">La Belgique dans le monde</a></li><li><a href="{root}apprendre/">Cours d'introduction</a></li>
<li><a href="{root}verification/">Ce qui est vérifié</a></li><li><a href="{root}sources/">Sources</a></li>
<li><a href="{root}a-propos/">À propos et méthode</a></li><li><a href="{root}plan-du-site/">Plan du site</a></li></ul></section>
</div>
<p class="foot-note">État du monde arrêté au {SITE['etat']}, mis à jour le {SITE['maj']}. Textes rédigés par {SITE['author']} à partir d'un dossier de recherche et de sources publiques, sous licence <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.fr">{SITE['license']}</a>. Fonds de carte Natural Earth via world-atlas. Les chiffres provisoires sont signalés comme tels.</p>
</div></footer>
</body></html>'''


def cartouche(meta, toc):
    parts = []
    if meta.get('figs'):
        figs = ''.join(
            f'<div class="fig"><span class="v">{esc(f["v"])}</span><span class="l">{f["l"]}</span>{badge(f["st"]) if f.get("st") else ""}</div>'
            for f in meta['figs'])
        parts.append(f'<section><h2>Repères</h2><div class="figs">{figs}</div></section>')
    if toc:
        items = ''.join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc)
        parts.append(f'<section class="toc-block"><h2>Dans cette page</h2><ol class="toc">{items}</ol></section>')
    return f'<aside class="cartouche" aria-label="Repères et sommaire">{"".join(parts)}</aside>'


def pager(meta, pages, root):
    slug = meta['slug']
    for seq in SEQUENCES:
        if slug in seq:
            i = seq.index(slug)
            prev = seq[i - 1] if i > 0 else None
            nxt = seq[i + 1] if i < len(seq) - 1 else None
            out = '<nav class="pager" aria-label="Pages voisines">'
            if prev:
                out += f'<a class="prev" href="{root}{url_of(prev)}"><span>Précédent</span><b>{esc(pages[prev].get("short", pages[prev]["title"]))}</b></a>'
            if nxt:
                out += f'<a class="next" href="{root}{url_of(nxt)}"><span>Suivant</span><b>{esc(pages[nxt].get("short", pages[nxt]["title"]))}</b></a>'
            return out + '</nav>'
    return ''


def process_body(meta, root):
    body = meta['body']
    body = body.replace('{root}', root)
    body = re.sub(r'\[\[(ok|nu|ko|nv|new)\]\]', lambda m: badge(m.group(1)), body)
    plates = meta.get('plates', {})
    body = re.sub(r'<!--plate:([\w-]+)-->', lambda m: plate_html(plates[m.group(1)], 'plate-' + m.group(1)), body)
    body = re.sub(r'<!--chart:([\w-]+)-->', lambda m: charts.render(m.group(1)), body)
    body = re.sub(r'<!--include:([\w-]+)-->', lambda m: INCLUDES[m.group(1)](root), body)
    toc = []
    used = set()

    def h2(m):
        attrs, text = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        plain = re.sub(r'<[^>]+>', '', text)
        hid = idm.group(1) if idm else slugify(plain)
        while hid in used:
            hid += '-2'
        used.add(hid)
        toc.append((hid, plain))
        if idm:
            return m.group(0)
        return f'<h2 id="{hid}"{attrs}>{text}</h2>'
    body = re.sub(r'<h2([^>]*)>(.*?)</h2>', h2, body, flags=re.S)
    return body, toc


def page_head_html(meta, root):
    crumb = ''
    if meta['slug']:
        cs = crumbs(meta)
        lis = f'<li><a href="{root}">Accueil</a></li>' + ''.join(
            (f'<li><a href="{root}{h}">{esc(l)}</a></li>' if i < len(cs) - 1 else f'<li aria-current="page">{esc(l)}</li>')
            for i, (l, h) in enumerate(cs))
        crumb = f'<nav class="crumbs" aria-label="Fil d\'Ariane"><ol>{lis}</ol></nav>'
    dek = f'<p class="chapo">{meta["dek"]}</p>' if meta.get('dek') else ''
    stamp = meta.get('stamp', f'État au {SITE["etat"]}, mis à jour le {SITE["maj"]}')
    return f'{crumb}<header class="page-head"><h1>{meta["title"]}</h1>{dek}<span class="stamp">{stamp}</span></header>'


# ---------------------------------------------------------------- typographie française
_SPLIT = re.compile(r'(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', re.S | re.I)
NBSP, NNBSP = '\u00a0', '\u202f'


def typo(html_s):
    """Espaces insécables : avant : ; ! ? % », après «, et dans les grands nombres."""
    out = []
    for i, part in enumerate(_SPLIT.split(html_s)):
        if i % 2 == 1 or not part.strip():
            out.append(part)
            continue
        t = part
        t = re.sub(r' ([;!?])', NNBSP + r'\1', t)
        t = re.sub(r' (:)(?=\s|$|<)', NBSP + r'\1', t)
        t = re.sub(r' :', NBSP + ':', t)
        t = re.sub(r' (%|»)', NBSP + r'\1', t)
        t = re.sub(r'« ', '«' + NBSP, t)
        t = re.sub(r'(?<=\d) (?=\d{3}(?!\d))', NNBSP, t)
        t = re.sub(r'(?<=\d) (?=(Md|M|k)?(€|\$|km|GW|Mb|t\b|h\b|%))', NBSP, t)
        out.append(t)
    return ''.join(out)


def render(meta, pages):
    root = rel_root(meta['slug'])
    body, toc = process_body(meta, root)
    layout = meta.get('layout', 'article')
    top = ''
    if meta.get('plate'):
        top = plate_html(meta['plate'], 'plate-main')
    srcs = ''
    if meta.get('sources'):
        lis = ''.join(f'<li><a href="{esc(u)}" rel="noopener">{esc(t)}</a></li>' for t, u in meta['sources'])
        srcs = f'<h2 id="sources-de-la-page">Sources principales</h2><ul class="sources">{lis}</ul>'
        toc.append(('sources-de-la-page', 'Sources principales'))
    if layout == 'home':
        main = f'<main id="contenu">{body}</main>'
    elif layout == 'wide':
        main = (f'<main id="contenu" class="wrap">{page_head_html(meta, root)}{top}'
                f'<div class="wide-body">{body}{srcs}{pager(meta, pages, root)}</div></main>')
    else:
        main = (f'<main id="contenu" class="wrap">{page_head_html(meta, root)}{top}'
                f'<div class="layout">{cartouche(meta, toc)}<div class="prose">{body}{srcs}{pager(meta, pages, root)}</div></div></main>')
    return head(meta, root) + '\n' + header(meta, root) + '\n' + typo(main) + '\n' + footer(root)


# ---------------------------------------------------------------- inclusions (pages outils)
def inc_deadlines(root, limit=None, home=False):
    data = json.loads((DATA / 'agenda.json').read_text(encoding='utf-8'))
    rows = []
    for d in data[:limit] if limit else data:
        link = f' <a href="{root}{d["link"]}">Contexte</a>' if d.get('link') and not home else ''
        rows.append(f'<li><span class="date">{esc(d["label"])}</span><span class="what"><b>{esc(d["title"])}</b><span>{esc(d["why"])}{link}</span></span>'
                    f'<span class="cd" data-countdown="{d["date"]}"></span></li>')
    return f'<ol class="deadlines">{"".join(rows)}</ol>'


def inc_timeline(root):
    data = json.loads((DATA / 'chronologie.json').read_text(encoding='utf-8'))
    months = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
    out, cur = [], None
    for e in data:
        y, m, d = e['date'].split('-')
        if m != cur:
            cur = m
            out.append(f'<li class="month" data-month="{m}">{months[int(m) - 1].capitalize()} {y}</li>')
        link = f' <a href="{root}{e["link"]}">Lire</a>' if e.get('link') else ''
        out.append(f'<li data-t="{e["t"]}"><span class="d">{int(d)} {months[int(m) - 1][:4]}{"." if len(months[int(m) - 1]) > 4 else ""}</span><span class="k"></span>'
                   f'<span class="e"><b>{esc(e["title"])}</b><span>{esc(e["text"])}{link}</span></span></li>')
    return f'<ol class="timeline" id="timeline">{"".join(out)}</ol>'


def inc_factcheck(root):
    data = json.loads((DATA / 'verification.json').read_text(encoding='utf-8'))
    rows = []
    for i, c in enumerate(data, 1):
        rows.append(f'<tr class="fc-row" data-st="{c["st"]}"><td>{i}</td><td><span class="claim">{esc(c["claim"])}</span></td>'
                    f'<td>{badge(c["st"])}</td><td class="note">{esc(c["note"])}</td></tr>')
    return ('<div class="table-scroll"><table id="fc-table"><thead><tr><th>#</th><th>Affirmation</th><th>Statut</th><th>Ce qu\'il faut retenir</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def inc_glossary(root):
    data = json.loads((DATA / 'glossaire.json').read_text(encoding='utf-8'))
    data.sort(key=lambda g: slugify(g['t']))
    letters = sorted({slugify(g['t'])[0].upper() for g in data})
    alpha = ''.join(f'<a href="#lettre-{l.lower()}">{l}</a>' for l in letters)
    out, cur = [], None
    for g in data:
        l = slugify(g['t'])[0].upper()
        anchor = ''
        if l != cur:
            cur = l
            anchor = f' data-letter="{l}"'
            out.append(f'<dt id="lettre-{l.lower()}" class="gl-letter" aria-hidden="true" style="font-size:1.6rem;color:var(--ink-3)">{l}</dt><dd aria-hidden="true"></dd>')
        link = f' <a href="{root}{g["l"]}">Voir</a>' if g.get('l') else ''
        out.append(f'<dt id="{slugify(g["t"])}"{anchor}>{esc(g["t"])}</dt><dd>{g["d"]}{link}</dd>')
    return f'<nav class="alpha" aria-label="Lettres">{alpha}</nav><dl class="gloss" id="gloss">{"".join(out)}</dl>'


def inc_quiz(root):
    data = json.loads((DATA / 'quiz.json').read_text(encoding='utf-8'))
    out = []
    for i, q in enumerate(data):
        opts = ''.join(f'<label><input type="radio" name="q{i}" value="{j}"><span>{esc(o)}</span></label>' for j, o in enumerate(q['o']))
        link = f' <a href="{root}{q["l"]}">Approfondir</a>' if q.get('l') else ''
        out.append(f'<div class="quiz-q" data-a="{q["a"]}"><fieldset><legend>{i + 1}. {esc(q["q"])}</legend>{opts}</fieldset>'
                   f'<p class="fb">{esc(q["e"])}{link}</p></div>')
    return f'<form id="quiz">{"".join(out)}<p><button class="btn" type="submit">Corriger mes réponses</button> <button class="btn ghost" type="reset">Recommencer</button></p><p class="score" id="quiz-score" role="status" aria-live="polite"></p></form>'


def inc_scenarios(root):
    data = json.loads((DATA / 'scenarios.json').read_text(encoding='utf-8'))
    arts = []
    for s in data['scenarios']:
        checks = ''.join(f'<li><label><input type="checkbox" data-s="{s["k"]}" data-w="{i["w"]}"><span>{esc(i["t"])}</span></label></li>' for i in s['indicators'])
        arts.append(f'<article class="{s["k"]}" data-base="{s["p"]}"><h3>{esc(s["name"])}</h3><p class="pr"><span data-p="{s["k"]}">{s["p"]}</span> %</p>'
                    f'<div class="bar" aria-hidden="true"><i style="width:{s["p"]}%" data-bar="{s["k"]}"></i></div>'
                    f'<p>{esc(s["text"])}</p><h4>Signaux qui le rendraient plus probable</h4><ul class="checks">{checks}</ul></article>')
    return f'<div class="scen" id="scen">{"".join(arts)}</div>'


def inc_sitemap(root):
    out = []
    for sec, label in [('', 'Accueil'), ('monde', 'Le monde'), ('forces', 'Forces de fond'), ('belgique', 'Belgique'), ('apprendre', 'Apprendre'), ('outils', 'Outils'), ('site', 'Le site')]:
        items = [p for p in ALL_PAGES.values() if not p.get('noindex') and ((p.get('section') or '') == sec or (sec == '' and p['slug'] == ''))]
        if sec == '':
            items = [ALL_PAGES['']]
        lis = ''.join(f'<li><a href="{root}{url_of(p["slug"])}">{esc(p.get("short", p["title"]))}</a></li>' for p in sorted(items, key=lambda p: ORDER.get(p['slug'], 99)))
        if lis:
            out.append(f'<h2>{label}</h2><ul>{lis}</ul>')
    return ''.join(out)


def inc_ledger(root):
    data = json.loads((DATA / 'verification.json').read_text(encoding='utf-8'))
    c = {k: sum(1 for d in data if d['st'] == k) for k in ('ok', 'nu', 'ko', 'nv', 'new')}
    return (f'<div class="ledger"><div><span class="n">{c["ok"]}</span><span class="k">{badge("ok")}</span></div>'
            f'<div><span class="n">{c["nu"]}</span><span class="k">{badge("nu")}</span></div>'
            f'<div><span class="n">{c["ko"]}</span><span class="k">{badge("ko")}</span></div>'
            f'<div><span class="n">{c["nv"]}</span><span class="k">{badge("nv")}</span></div>'
            f'<div><span class="n">{c["new"]}</span><span class="k">{badge("new")}</span></div></div>')


INCLUDES = {
    'deadlines': lambda root: inc_deadlines(root),
    'deadlines-home': lambda root: inc_deadlines(root, 7, home=True),
    'timeline': inc_timeline,
    'factcheck': inc_factcheck,
    'glossary': inc_glossary,
    'quiz': inc_quiz,
    'scenarios': inc_scenarios,
    'sitemap': inc_sitemap,
    'ledger': inc_ledger,
}

ALL_PAGES = {}
ORDER = {}
COUNTRY_FR = {}


# ---------------------------------------------------------------- données pays
FR_OVERRIDES = {
    'BOL': 'Bolivie', 'IRN': 'Iran', 'RUS': 'Russie', 'KOR': 'Corée du Sud', 'PRK': 'Corée du Nord', 'TWN': 'Taïwan',
    'SYR': 'Syrie', 'VEN': 'Venezuela', 'TZA': 'Tanzanie', 'MDA': 'Moldavie', 'VNM': 'Viêt Nam', 'LAO': 'Laos',
    'PSE': 'Palestine', 'COD': 'RD Congo', 'COG': 'Congo', 'GBR': 'Royaume-Uni', 'USA': 'États-Unis',
    'MKD': 'Macédoine du Nord', 'CZE': 'Tchéquie', 'FSM': 'Micronésie', 'BRN': 'Brunei', 'CIV': "Côte d'Ivoire",
    'SWZ': 'Eswatini', 'NLD': 'Pays-Bas', 'BHS': 'Bahamas', 'GMB': 'Gambie', 'DOM': 'République dominicaine',
    'CAF': 'Centrafrique', 'ARE': 'Émirats arabes unis', 'FLK': 'Malouines', 'ATF': 'Terres australes françaises',
    'TLS': 'Timor oriental', 'BIH': 'Bosnie-Herzégovine', 'HMD': 'Îles Heard-et-MacDonald', 'VAT': 'Vatican',
    'KNA': 'Saint-Christophe-et-Niévès', 'VCT': 'Saint-Vincent-et-les-Grenadines', 'MAF': 'Saint-Martin',
}


def countries_json():
    import gettext
    import pycountry
    fr = gettext.translation('iso3166-1', pycountry.LOCALES_DIR, languages=['fr'])
    out = {}
    for c in pycountry.countries:
        name = FR_OVERRIDES.get(c.alpha_3) or fr.gettext(getattr(c, 'common_name', None) or c.name)
        out[c.numeric] = {'a3': c.alpha_3, 'fr': name}
        COUNTRY_FR[c.alpha_3] = name
    COUNTRY_FR.update({'XKX': 'Kosovo', 'PSE': 'Palestine'})
    (OUT / 'assets/data/countries.json').write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')


# ---------------------------------------------------------------- index de recherche, sitemap
def text_of(html_s):
    t = re.sub(r'<script.*?</script>', ' ', html_s, flags=re.S)
    t = re.sub(r'<(details|figure)[^>]*>.*?</\1>', ' ', t, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = html.unescape(t)
    return re.sub(r'\s+', ' ', t).strip()


def write_index(pages):
    idx = []
    for p in pages.values():
        if p.get('noindex'):
            continue
        body, _ = process_body(dict(p), './')
        heads = [re.sub(r'<[^>]+>', '', h) for h in re.findall(r'<h[23][^>]*>(.*?)</h[23]>', body, re.S)]
        idx.append({'u': url_of(p['slug']), 't': p['title'] if p['slug'] else 'Accueil', 's': SECTION_LABEL.get(p.get('section'), ''),
                    'd': p.get('description', ''), 'h': heads[:30], 'x': text_of(body)[:9000]})
    for g in json.loads((DATA / 'glossaire.json').read_text(encoding='utf-8')):
        idx.append({'u': 'glossaire/#' + slugify(g['t']), 't': g['t'], 's': 'Glossaire', 'd': text_of(g['d']), 'h': [], 'x': ''})
    (OUT / 'assets/data/search.json').write_text(json.dumps(idx, ensure_ascii=False), encoding='utf-8')


def write_meta_files(pages):
    urls = ''.join(f'<url><loc>{SITE["base"]}{url_of(s)}</loc><lastmod>{SITE["iso"]}</lastmod></url>' for s in pages if not pages[s].get('noindex'))
    (OUT / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', encoding='utf-8')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE["base"]}sitemap.xml\n', encoding='utf-8')
    (OUT / '.nojekyll').write_text('', encoding='utf-8')


def main():
    countries_json()
    files = sorted(CONTENT.rglob('*.html'))
    pages = {}
    for f in files:
        m = parse(f)
        pages[m['slug']] = m
    ALL_PAGES.update(pages)
    for i, seq in enumerate(SEQUENCES):
        for j, s in enumerate(seq):
            ORDER[s] = i * 20 + j
    for slug, meta in pages.items():
        out = OUT / url_of(slug) / 'index.html' if slug else OUT / 'index.html'
        if slug == '404':
            out = OUT / '404.html'
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(meta, pages), encoding='utf-8')
    # 404 : chemins absolus pour fonctionner à toute profondeur
    p404 = OUT / '404.html'
    if p404.exists():
        s = p404.read_text(encoding='utf-8').replace('data-root="../"', 'data-root="/geopol/"').replace('href="../', 'href="/geopol/').replace('src="../', 'src="/geopol/')
        p404.write_text(s, encoding='utf-8')
        shutil.rmtree(OUT / '404', ignore_errors=True)
    write_index(pages)
    write_meta_files(pages)
    print(f'{len(pages)} pages générées.')


if __name__ == '__main__':
    main()
