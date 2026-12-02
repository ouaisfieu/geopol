"""Graphiques SVG générés à la construction (aucune dépendance JavaScript).
Règles : barres fines (≤ 20 px), extrémité arrondie côté donnée, base carrée,
grille en filet, une seule échelle, étiquettes sélectives, texte en encre,
tableau de données toujours disponible."""
import html

W = 720
WN = 360  # variante étroite pour les petits écrans


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(v, dec=1, unit=''):
    s = f'{v:,.{dec}f}'.replace(',', ' ').replace('.', ',')
    return s + unit


def bar_path(x0, x1, y, h, r=4):
    """Barre horizontale, base carrée en x0, extrémité arrondie en x1 (gère le négatif)."""
    if abs(x1 - x0) < 0.5:
        return ''
    r = min(r, abs(x1 - x0), h / 2)
    if x1 >= x0:
        return (f'M{x0:.1f},{y:.1f}H{x1 - r:.1f}Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f}'
                f'V{y + h - r:.1f}Q{x1:.1f},{y + h:.1f} {x1 - r:.1f},{y + h:.1f}H{x0:.1f}Z')
    return (f'M{x0:.1f},{y:.1f}H{x1 + r:.1f}Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f}'
            f'V{y + h - r:.1f}Q{x1:.1f},{y + h:.1f} {x1 + r:.1f},{y + h:.1f}H{x0:.1f}Z')


def col_path(x, y0, y1, w, r=4):
    r = min(r, abs(y0 - y1), w / 2)
    return (f'M{x:.1f},{y0:.1f}V{y1 + r:.1f}Q{x:.1f},{y1:.1f} {x + r:.1f},{y1:.1f}H{x + w - r:.1f}'
            f'Q{x + w:.1f},{y1:.1f} {x + w:.1f},{y1 + r:.1f}V{y0:.1f}Z')


def nice_ticks(lo, hi, n=4):
    import math
    span = hi - lo
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min([1, 2, 2.5, 5, 10], key=lambda s: abs(s * mag - raw)) * mag
    start = math.floor(lo / step) * step
    ticks, t = [], start
    while t <= hi + 1e-9:
        if t >= lo - 1e-9:
            ticks.append(round(t, 6))
        t += step
    return ticks


COLORS = {'': 'var(--ink)', 'route': 'var(--route)', 'fire': 'var(--fire)', 'amber': 'var(--amber)', 'muted': 'var(--ink-3)', 'ok': 'var(--ok)'}


def table(head, rows):
    th = ''.join(f'<th>{esc(h)}</th>' for h in head)
    trs = ''.join('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in r) + '</tr>' for r in rows)
    return f'<details class="small"><summary>Voir les données en tableau</summary><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></details>'


def hbar_svg(c, W, narrow):
    rows = c['rows']
    dec = c.get('dec', 0)
    unit = c.get('unit', '')
    lab_w = 0 if narrow else c.get('label_w', 190)
    bh, gap = 16, 14
    lab_h = 18 if narrow else 0
    vals = [r[1] for r in rows]
    lo = min(0, min(vals))
    hi = c.get('max', max(vals))
    x0, x1 = ((48 if lo < 0 else 2) if narrow else lab_w + 10), W - (64 if narrow else 70)
    sx = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    top = 26
    H = top + len(rows) * (bh + gap + lab_h) + 6
    cls_svg = 'c-narrow' if narrow else 'c-wide'
    out = [f'<svg class="{cls_svg}" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(c["title"])}">']
    for t in nice_ticks(lo, hi, 3 if narrow else 4):
        x = sx(t)
        out.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 8}" y2="{H - 4}" stroke="var(--rule)" stroke-width="1"/>'
                   f'<text x="{x:.1f}" y="{top - 13}" text-anchor="middle" font-size="11" fill="var(--ink-3)">{fmt(t, 0 if t == int(t) else 1)}</text>')
    zero = sx(0)
    for i, r in enumerate(rows):
        label, v = r[0], r[1]
        cls = r[2] if len(r) > 2 else ''
        note = r[3] if len(r) > 3 else ''
        y = top + i * (bh + gap + lab_h) + gap / 2 + lab_h
        col = COLORS.get(cls, cls or 'var(--ink)')
        if narrow:
            lab = f'<text x="{x0}" y="{y - 5:.1f}" font-size="13" fill="var(--ink)" font-weight="{600 if cls else 500}">{esc(label)}</text>'
        else:
            lab = f'<text x="{lab_w}" y="{y + bh - 3.5:.1f}" text-anchor="end" font-size="13" fill="var(--ink)" font-weight="{600 if cls else 500}">{esc(label)}</text>'
        out.append(f'<g><title>{esc(label)} : {fmt(v, dec, unit)}{(" — " + esc(note)) if note else ""}</title>'
                   f'{lab}<path d="{bar_path(zero, sx(v), y, bh)}" fill="{col}"/>')
        tx = sx(v) + (6 if v >= 0 else -6)
        anchor = 'start' if v >= 0 else 'end'
        shown_note = (" " + esc(note)) if note and not narrow else ""
        out.append(f'<text x="{tx:.1f}" y="{y + bh - 3.5:.1f}" text-anchor="{anchor}" font-size="12.5" font-weight="650" fill="var(--ink)">{fmt(v, dec, unit)}{shown_note}</text></g>')
    if lo < 0 and not narrow:
        out.append(f'<line x1="{zero:.1f}" x2="{zero:.1f}" y1="{top - 8}" y2="{H - 4}" stroke="var(--ink)" stroke-width="1"/>')
    elif lo < 0:
        for i in range(len(rows)):
            y = top + i * (bh + gap + lab_h) + gap / 2 + lab_h
            out.append(f'<line x1="{zero:.1f}" x2="{zero:.1f}" y1="{y - 3:.1f}" y2="{y + bh + 3:.1f}" stroke="var(--ink)" stroke-width="1"/>')
    out.append('</svg>')
    return ''.join(out)


def hbar(c):
    dec, unit = c.get('dec', 0), c.get('unit', '')
    rows = c['rows']
    tab = table(['', c.get('col', 'Valeur')], [(r[0], fmt(r[1], dec, unit) + ((' ' + r[3]) if len(r) > 3 else '')) for r in rows])
    return figure(c, hbar_svg(c, W, False) + hbar_svg(c, WN, True), tab)


def stacked_svg(c, W, narrow):
    rows, segs = c['rows'], c['segments']
    lab_w = 0 if narrow else c.get('label_w', 150)
    bh, gap = 20, 30
    lab_h = 16 if narrow else 0
    tot = c.get('max') or max(sum(r[1]) for r in rows)
    x0, x1 = (0 if narrow else lab_w + 10), W - (2 if narrow else 20)
    sx = lambda v: (v / tot) * (x1 - x0)
    top = 10
    H = top + len(rows) * (bh + gap + lab_h) + 4
    out = [f'<svg class="{"c-narrow" if narrow else "c-wide"}" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(c["title"])}">']
    for i, (label, vals) in enumerate(rows):
        y = top + i * (bh + gap + lab_h) + 18 + lab_h
        if narrow:
            out.append(f'<text x="0" y="{y - 6}" font-size="13" font-weight="600" fill="var(--ink)">{esc(label)}</text>')
        else:
            out.append(f'<text x="{lab_w}" y="{y + bh - 5}" text-anchor="end" font-size="13" font-weight="600" fill="var(--ink)">{esc(label)}</text>')
        x = x0
        hidden = False
        for j, v in enumerate(vals):
            w = sx(v)
            col = COLORS.get(segs[j][1], segs[j][1])
            last = j == len(vals) - 1
            d = bar_path(x, x + w - (0 if last else 2), y, bh, 4 if last else 0) if last else f'M{x:.1f},{y}h{max(0, w - 2):.1f}v{bh}h{-max(0, w - 2):.1f}Z'
            out.append(f'<g><title>{esc(label)}, {esc(segs[j][0])} : {fmt(v, c.get("dec", 0), c.get("unit", ""))}</title><path d="{d}" fill="{col}"/></g>')
            txt = fmt(v, c.get("dec", 0), c.get("unit", ""))
            if w > max(30, len(txt) * 7.5 + 8):
                tc = 'var(--paper)' if segs[j][1] in ('', 'route', 'fire', 'ink', 'muted') else 'var(--ink)'
                out.append(f'<text x="{x + w / 2 - 1:.1f}" y="{y + bh - 5.5}" text-anchor="middle" font-size="12" font-weight="650" fill="{tc}">{txt}</text>')
            elif v:
                hidden = True
            x += w
        if hidden and x + 8 < W - 50:
            tot_txt = fmt(sum(vals), c.get("dec", 0), c.get("unit", ""))
            out.append(f'<text x="{x + 6:.1f}" y="{y + bh - 5.5}" font-size="12" font-weight="650" fill="var(--ink)">{tot_txt}{" au total" if len(vals) > 1 else ""}</text>')
        if c.get('mark'):
            mx = x0 + sx(c['mark'][0])
            out.append(f'<line x1="{mx:.1f}" x2="{mx:.1f}" y1="{y - 5}" y2="{y + bh + 5}" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="3 2"/>')
            if i == 0:
                out.append(f'<text x="{mx + 4:.1f}" y="{y - 7}" font-size="11.5" fill="var(--ink-2)">{esc(c["mark"][1])}</text>')
    out.append('</svg>')
    return ''.join(out)


def stacked(c):
    rows, segs = c['rows'], c['segments']
    legend = '<ul class="legend" style="margin:.3rem 0 .2rem">' + ''.join(
        f'<li><span class="sw" style="background:{COLORS.get(s[1], s[1])};border-color:{COLORS.get(s[1], s[1])}"></span>{esc(s[0])}</li>' for s in segs) + '</ul>'
    tab = table([''] + [s[0] for s in segs], [[r[0]] + [fmt(v, c.get('dec', 0), c.get('unit', '')) for v in r[1]] for r in rows])
    return figure(c, legend + stacked_svg(c, W, False) + stacked_svg(c, WN, True), tab)


def columns_svg(c, W, narrow):
    rows = c['rows']
    dec = c.get('dec', 0)
    unit = c.get('unit', '')
    labels = [r[0].split(' ') if narrow else [r[0]] for r in rows]
    if narrow:  # regroupe les mots en lignes de 12 caractères au plus
        wrapped = []
        for ws in labels:
            lines, cur = [], ''
            for w_ in ws:
                if cur and len(cur) + 1 + len(w_) > 12:
                    lines.append(cur); cur = w_
                else:
                    cur = (cur + ' ' + w_).strip()
            lines.append(cur); wrapped.append(lines)
        labels = wrapped
    nl = max(len(l) for l in labels)
    H = 240 if narrow else 260
    top, bot = 26, 20 + 14 * nl
    H += 14 * (nl - 1)
    lo = c.get('min', 0)
    hi = c.get('max', max(r[1] for r in rows))
    n = len(rows)
    left = 40 if narrow else 60
    band = (W - left) / n
    cw = min(40 if narrow else 44, band * .5)
    sy = lambda v: H - bot - (v - lo) / (hi - lo) * (H - bot - top)
    out = [f'<svg class="{"c-narrow" if narrow else "c-wide"}" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{esc(c["title"])}">']
    for t in nice_ticks(lo, hi):
        y = sy(t)
        out.append(f'<line x1="{left - 16}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--rule)" stroke-width="1"/>'
                   f'<text x="{left - 22}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="var(--ink-3)">{fmt(t, 0)}</text>')
    for i, r in enumerate(rows):
        label, v = r[0], r[1]
        cls = r[2] if len(r) > 2 else ''
        x = left + i * band + (band - cw) / 2
        col = COLORS.get(cls, cls or 'var(--ink)')
        cx = x + cw / 2
        tl = ''.join(f'<tspan x="{cx:.1f}" dy="{0 if k == 0 else 14}">{esc(line)}</tspan>' for k, line in enumerate(labels[i]))
        out.append(f'<g><title>{esc(label)} : {fmt(v, dec, unit)}</title><path d="{col_path(x, sy(lo), sy(v), cw)}" fill="{col}"/>'
                   f'<text x="{cx:.1f}" y="{sy(v) - 7:.1f}" text-anchor="middle" font-size="12.5" font-weight="650" fill="var(--ink)">{fmt(v, dec, unit)}</text>'
                   f'<text x="{cx:.1f}" y="{H - bot + 20}" text-anchor="middle" font-size="12" fill="var(--ink-2)">{tl}</text></g>')
    if c.get('line'):
        y = sy(c['line'][0])
        out.append(f'<line x1="{left - 16}" x2="{W}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--fire)" stroke-width="1.5" stroke-dasharray="5 3"/>'
                   f'<text x="{W - 4}" y="{y - 6:.1f}" text-anchor="end" font-size="11.5" fill="var(--ink-2)">{esc(c["line"][1])}</text>')
    out.append('</svg>')
    return ''.join(out)


def columns(c):
    dec, unit = c.get('dec', 0), c.get('unit', '')
    tab = table(['', c.get('col', 'Valeur')], [(r[0], fmt(r[1], dec, unit)) for r in c['rows']])
    return figure(c, columns_svg(c, W, False) + columns_svg(c, WN, True), tab)


def figure(c, svg, tab):
    sub = f' {c["sub"]}' if c.get('sub') else ''
    return (f'<figure class="chart"><figcaption><b>{esc(c["title"])}</b>{esc(sub)}</figcaption>{svg}'
            f'<figcaption><span class="src">{esc(c["src"])}</span></figcaption>{tab}</figure>')


CHARTS = {
    'milex': dict(kind='hbar', title='Les huit premiers budgets militaires du monde en 2025',
                  sub='En milliards de dollars courants.', unit='', dec=0, col='Md$',
                  rows=[('États-Unis', 954), ('Chine', 336, 'muted', '(estimation)'), ('Russie', 190, 'muted', '(estimation)'), ('Allemagne', 114),
                        ('Inde', 92.1), ('Royaume-Uni', 89), ('Ukraine', 84.1, 'fire', '(40 % du PIB)'), ('Arabie saoudite', 83.2)],
                  src='Source : SIPRI, Trends in World Military Expenditure 2025 (avril 2026). Total mondial : 2 887 Md$.'),
    'nukes': dict(kind='stacked', title='Ogives nucléaires dans les stocks militaires, janvier 2026',
                  sub='Ogives déployées et ogives en réserve.', label_w=120,
                  segments=[('Déployées', ''), ('En réserve', 'muted')],
                  rows=[('Russie', [1796, 2604]), ('États-Unis', [1770, 1930]), ('Chine', [34, 586]), ('France', [280, 10]),
                        ('Royaume-Uni', [120, 105]), ('Inde', [12, 178]), ('Pakistan', [0, 170]), ('Israël', [0, 90]), ('Corée du Nord', [0, 60])],
                  src='Source : SIPRI Yearbook 2026, chapitre 8. Estimations ; Israël et Corée du Nord très incertains.'),
    'chokepoints': dict(kind='hbar', title='Pétrole transitant par les grands détroits, 1er semestre 2025',
                        sub='Millions de barils par jour, avant la guerre de 2026. En rouge : passages perturbés en 2026.', dec=1, col='Mb/j',
                        rows=[('Malacca', 23.2), ('Ormuz', 20.9, 'fire'), ('Cap de Bonne-Espérance', 9.1), ('Suez et SUMED', 4.9, 'fire'),
                              ('Détroits danois', 4.9), ('Bab el-Mandeb', 4.2, 'fire'), ('Détroits turcs', 3.7), ('Canal de Panama', 2.3)],
                        src='Source : EIA (février 2026), données Vortexa. Total maritime : 79,8 Mb/j.'),
    'hormuz': dict(kind='hbar', title="Flux pétroliers par Ormuz : avant la guerre et le 11 novembre 2026",
                   sub='Millions de barils par jour.', dec=2, col='Mb/j', label_w=230,
                   rows=[('Avant la guerre', 17.1), ('11 novembre 2026, total', 8.26, 'fire'), ('dont transbordements en mer', 2.60, 'amber')],
                   src='Source : données Kpler relayées par hormuz.now (11 novembre 2026). Le trafic AIS, lui, plafonne à environ 9 % du niveau d’avant-guerre.'),
    'imf': dict(kind='hbar', title='Croissance du PIB prévue pour 2026', sub='En %, prévisions du FMI d’octobre 2026.', dec=1, unit=' %', col='%',
                rows=[('Taïwan', 10.7), ('Inde', 7.0), ('Chine', 4.5), ('Corée du Sud', 3.3), ('Monde', 3.1, 'route'), ('États-Unis', 2.3),
                      ('Allemagne', 1.3), ('Zone euro', 1.1), ('France', 0.4), ('Moyen-Orient et Asie centrale', -0.3, 'fire')], label_w=230,
                src='Source : FMI, Perspectives de l’économie mondiale, 13 octobre 2026. Allemagne et France : chiffres non revérifiés par la contre-expertise.'),
    'frontex': dict(kind='hbar', title='Franchissements irréguliers détectés aux frontières de l’UE', sub='Variation en % sur un an, janvier à octobre 2026 (Manche : janvier à juillet).',
                    dec=0, unit=' %', col='Variation', label_w=230, max=30,
                    rows=[('Total UE', -29, 'route'), ('Méditerranée centrale', -55), ('Manche (vers le Royaume-Uni)', -46), ('Afrique de l’Ouest (Canaries)', -13),
                          ('Méditerranée occidentale', 21, 'fire')],
                    src='Source : Frontex, données préliminaires (13 novembre 2026). En octobre seul, la route des Canaries a quadruplé sur un an.'),
    'vdem': dict(kind='stacked', title='Répartition de la population mondiale par régime politique', sub='En % de la population, fin 2025.', label_w=90, max=100, unit=' %',
                 segments=[('Démocratie libérale', 'route'), ('Démocratie électorale', 'color-mix(in srgb, var(--route) 45%, var(--paper))'),
                           ('Autocratie électorale', 'color-mix(in srgb, var(--fire) 45%, var(--paper))'), ('Autocratie fermée', 'fire')],
                 rows=[('Monde', [7, 19, 46, 28])],
                 src='Source : V-Dem, Democracy Report 2026. Démocraties : 26 % ; autocraties : 74 %.'),
    'senat': dict(kind='stacked', title='Le basculement du Congrès américain', sub='Sièges, avant et après les élections du 3 novembre 2026.', label_w=150,
                  segments=[('Démocrates et apparentés', 'route'), ('Républicains', 'fire'), ('Non attribués ou vacants', 'muted')],
                  rows=[('Sénat, avant', [47, 53, 0]), ('Sénat, après', [56, 44, 0]), ('Chambre, avant', [214, 219, 2]), ('Chambre, après', [259, 173, 3])],
                  src='Sources : NBC News, Ballotpedia. Chambre : 3 sièges encore ouverts fin novembre (seconds tours en Louisiane le 12 décembre, recomptage au Minnesota). Avant le scrutin, un élu indépendant siégeant avec les républicains est compté avec eux.'),
    'dette-be': dict(kind='columns', title='Dette publique belge', sub='En % du PIB.', dec=1, unit=' %', min=90, max=120,
                     rows=[('2024', 104.7), ('2025', 107.4), ('2026 (prév.)', 109.8, 'muted'), ('2029 (politique inchangée)', 116.6, 'fire')],
                     src='Sources : Bureau fédéral du Plan, Banque nationale de Belgique, Commission européenne (corpus de septembre 2026).'),
    'emploi-be': dict(kind='hbar', title='Taux d’emploi des 20-64 ans par région', sub='En %, 2e trimestre 2026. Objectif fédéral : 80 % en 2029.', dec=1, unit=' %', max=85, label_w=170,
                      rows=[('Flandre', 77.3), ('Belgique', 72.8, 'route'), ('Wallonie', 67.6), ('Bruxelles', 64.7)],
                      src='Source : Statbel.'),
    'defense-ue': dict(kind='columns', title='Dépenses de défense des États de l’UE', sub='En milliards d’euros.', dec=0, min=0, max=500,
                       rows=[('2021', 218), ('2025', 381), ('2026 (projection)', 454, 'muted')],
                       src='Sources : Service de recherche du Parlement européen (2025), Agence européenne de défense (projection 2026).'),
    'aide': dict(kind='hbar', title='L’aide promise et l’aide reçue', sub='En milliards de dollars.', dec=2, label_w=250,
                 rows=[('HCR 2026 : demandé', 8.5), ('HCR 2026 : reçu', 2.9, 'fire'), ('Fonds pertes et préjudices : promis', 0.82), ('Fonds pertes et préjudices : reçu', 0.49, 'fire')],
                 src='Sources : HCR (novembre 2026) ; secrétariat du fonds pertes et préjudices au 31 juillet 2026.'),
    'brics-vote': dict(kind='hbar', title='Droits de vote à la Banque mondiale', sub='En % du total.', dec=2, unit=' %', label_w=180, max=45,
                       rows=[('G7', 39.76), ('BRICS (11 membres)', 20.0, 'route')],
                       src='Source : synthèse du corpus (cours, module 5), d’après la Banque mondiale.'),
}


def render(cid):
    c = CHARTS[cid]
    return {'hbar': hbar, 'stacked': stacked, 'columns': columns}[c['kind']](c)
