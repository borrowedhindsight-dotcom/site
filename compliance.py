"""Compliance desk pages, built by build.py from compliance/.

  compliance/notices/<slug>.json      one "Notice in 1 minute" page each  -> /notices/<slug>/
  compliance/due-dates/<YYYY-MM>.json one month's due dates               -> /due-dates/<month>-<year>/ (+ GST and TDS-only pages)

Every file has "status": "draft" until a person has done the check below and set "status": "checked", "checked_by" and
"checked_on". Drafts are still built, so they can be reviewed on the site, but they carry a yellow banner with the
checklist, are hidden from Google (noindex), have no ads, and are left out of lists, the sitemap and the feed.
When a checked page changes (a date is extended, a rule is amended), set "updated" and "update_note": the page then
shows "Updated on ..." at the top. Never change a checked page silently.
"""
import json, html, datetime as dt, pathlib

E = html.escape
DIR = pathlib.Path(__file__).parent / 'compliance'
CHECKLIST = ['Notice number and date are correct', 'Deadline is correct', 'Who it affects is correct', 'Every source link opens the right official page or PDF']
TYPES = {'gst': 'GST', 'tds': 'TDS / TCS', 'income-tax': 'Income tax', 'pf-esi': 'PF and ESI', 'mca': 'Company law (MCA)'}
DISCLAIMER = ('<p class="cx-fine">General information from official notices, written in plain words. It is not professional advice for your situation: '
              'check the official notice, or ask your accountant, before you act. Spotted a mistake? Email us and we will fix it and say so on the page.</p>')


def load(sub):
    return [json.loads(p.read_text()) for p in sorted((DIR / sub).glob('*.json'))] if (DIR / sub).exists() else []


def live():
    """True once at least one compliance page has passed the human check (turns on the menu link)."""
    return any(x.get('status') == 'checked' for x in load('notices') + load('due-dates'))


def d_long(iso):
    d = dt.date.fromisoformat(iso); return f'{d.day} {d:%B %Y}'


def month_slug(ym):
    d = dt.date.fromisoformat(ym + '-01'); return f'{d:%B}-{d.year}'.lower()


def month_name(ym):
    d = dt.date.fromisoformat(ym + '-01'); return f'{d:%B} {d.year}'


def banner(x):
    """Draft banner (with the reviewer's checklist), or the 'Updated on' line for a checked page."""
    if x.get('status') != 'checked':
        flags = ''.join(f'<li>{E(f)}</li>' for f in x.get('review_flags', []))
        return ('<aside class="cx-draft" role="note"><b>Draft: waiting for the human check.</b> Hidden from Google and from site lists until checked.'
                f'<ul class="cx-check">{"".join(f"<li>{E(c)}</li>" for c in CHECKLIST)}</ul>'
                + (f'<p><b>Flagged while drafting:</b></p><ul>{flags}</ul>' if flags else '') + '</aside>')
    if x.get('updated'):
        return f'<p class="cx-updated"><b>Updated on {d_long(x["updated"])}:</b> {E(x.get("update_note", ""))}</p>'
    return ''


def checked_line(x, author_path, byline):
    if x.get('status') != 'checked':
        return '<p class="cx-checked">Not yet checked by a person.</p>'
    who = x['checked_by']
    name = f'<a href="{author_path}" rel="author">{E(who)}</a>' if who == byline else E(who)
    return f'<p class="cx-checked">Last checked on {d_long(x["checked_on"])} by {name}, accounting professional.</p>'


def author_ld(x, person, byline):
    who = x.get('checked_by')
    if not who or who == byline:
        return person
    return {'@type': 'Person', 'name': who, 'jobTitle': 'Accounting professional'}


def notice_page(n, c):
    path = f'/notices/{n["slug"]}/'
    today = dt.date.fromisoformat(c['TODAY'])
    dl = dt.date.fromisoformat(n['deadline']) if n.get('deadline') else None
    left = ''
    if dl:
        days = (dl - today).days
        left = (f'{days} days to go' if days > 1 else 'Tomorrow' if days == 1 else 'Today' if days == 0 else 'In force now')
    affects = ''.join(f'<tr><th scope="row">{E(who)}</th><td class="cx-yn">{"✅ Yes" if yes else "❌ No"}</td><td>{E(why)}</td></tr>'
                      for who, yes, why in n['affects'])
    t = n.get('table')
    table = ('<h2>Before and after</h2><div class="cx-scroll"><table class="cx-table"><thead><tr>' + ''.join(f'<th scope="col">{E(h)}</th>' for h in t['head'])
             + '</tr></thead><tbody>' + ''.join('<tr>' + f'<th scope="row">{E(r[0])}</th>' + ''.join(f'<td>{E(v)}</td>' for v in r[1:]) + '</tr>' for r in t['rows'])
             + '</tbody></table></div>') if t else ''
    def src(name, u):
        return f'<a href="{E(u)}" rel="noopener">{E(name)}</a>' if u else E(name) + ' <i>(official PDF link to be added)</i>'
    srcs = ''.join(f'<li>{src(name, u)} <span class="cx-muted">· {d_long(d)}</span></li>' for name, u, d in n['sources'])
    faqs = ''.join(f'<h3>{E(q)}</h3><p>{E(a)}</p>' for q, a in n.get('faqs', []))
    h1 = f'{n["title"]}, explained in 1 minute'
    body = (f'<main class="wrap narrow legal cx">{c["crumbs_html"]([("Home", "/"), ("Notices", "/notices/"), (n["short"], path)])}'
            f'{banner(n)}'
            f'<p class="cx-kicker">{E(n["law"])} · {E(n["number"])} · issued {d_long(n["issued"])}</p><h1>{E(h1)}</h1>'
            + (f'<div class="cx-deadline"><span>Deadline</span><b>{E(n.get("deadline_label") or d_long(n["deadline"]))}</b><em>{left}</em></div>' if dl else '')
            + '<h2>What changed, in 3 points</h2><ul class="cx-points">' + ''.join(f'<li>{E(p)}</li>' for p in n['changes']) + '</ul>'
            f'<h2>Does it affect you?</h2><div class="cx-scroll"><table class="cx-table cx-affects"><tbody>{affects}</tbody></table></div>'
            '<h2>What to do</h2><ol class="cx-todo">' + ''.join(f'<li>{E(p)}</li>' for p in n['todo']) + '</ol>'
            f'<h2>Penalty if you miss it</h2><p>{E(n["penalty"])}</p>'
            f'{table}<h2>Official source</h2><ul class="cx-sources">{srcs}</ul>'
            f'{checked_line(n, c["AUTHOR_PATH"], c["BYLINE"])}'
            + (f'<h2>Questions people ask</h2>{faqs}' if faqs else '')
            + '<p class="cx-more"><a href="/due-dates/">See all tax due dates this month →</a></p>' + DISCLAIMER + '</main>')
    checked = n.get('status') == 'checked'
    ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': n['title'][:110], 'description': n['description'],
           'datePublished': n['published'], 'dateModified': n.get('updated') or n.get('checked_on') or n['published'],
           'author': author_ld(n, c['PERSON'], c['BYLINE']), 'publisher': c['ORG'], 'mainEntityOfPage': c['SITE'] + path, 'inLanguage': 'en-IN'},
          c['crumbs']([('Home', '/'), ('Notices', '/notices/'), (n['short'], path)])]
    if n.get('faqs'):
        ld.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in n['faqs']]})
    c['write'](path.strip('/') + '/index.html', c['page'](f'{n["title"]}: explained', n['description'], body, path, ld=ld,
                                                         og_type='article', noindex=not checked, ads=checked))
    return path


def item_html(it, today, draft):
    d = dt.date.fromisoformat(it['date'])
    past = d < today
    bits = [f'<p><b>Who:</b> {E(it["who"])}</p>']
    if it.get('what'): bits.append(f'<p><b>What:</b> {E(it["what"])}</p>')
    if it.get('late'): bits.append(f'<p><b>If you miss it:</b> {E(it["late"])}</p>')
    if it.get('extended'):
        ex = it['extended']
        bits.append(f'<p class="cx-ext"><b>Extended</b> from {d_long(ex["from"])}. <a href="/notices/{ex["notice"]}/">What the notice says →</a></p>')
    if it.get('note'): bits.append(f'<p class="cx-note">{E(it["note"])}</p>')
    if it.get('notice'): bits.append(f'<p><a href="/notices/{it["notice"]}/">Explained in 1 minute →</a></p>')
    if it.get('source'): bits.append(f'<p class="cx-muted">Source: <a href="{E(it["source"][1])}" rel="noopener">{E(it["source"][0])}</a></p>')
    if draft and it.get('flag'): bits.append(f'<p class="cx-flag">Check before publishing: {E(it["flag"])}</p>')
    return (f'<li class="cx-item{" cx-past" if past else ""}" data-type="{it["type"]}"><div class="cx-date"><b>{d.day}</b><span>{d:%b}</span><span>{d:%a}</span></div>'
            f'<div class="cx-body"><p class="cx-tag">{E(TYPES[it["type"]])}{" · passed" if past else ""}</p><h3>{E(it["title"])}</h3>{"".join(bits)}</div></li>')


FILTER_JS = '''<script>(function(){var b=document.querySelectorAll('.cx-filter button'),l=document.querySelectorAll('.cx-item');
b.forEach(function(x){x.addEventListener('click',function(){b.forEach(function(y){y.setAttribute('aria-pressed',y===x)});
l.forEach(function(i){i.hidden=x.dataset.t!=='all'&&i.dataset.type!==x.dataset.t;});});});})();</script>'''


def month_pages(m, c, months):
    today = dt.date.fromisoformat(c['TODAY'])
    draft = m.get('status') != 'checked'
    name = month_name(m['month'])
    out = []
    variants = [('', 'All tax due dates', None), ('gst-', 'GST due dates', 'gst'), ('tds-', 'TDS due dates', 'tds')]
    for prefix, label, only in variants:
        items = [it for it in m['items'] if not only or it['type'] == only]
        if not items: continue
        path = f'/due-dates/{prefix}{month_slug(m["month"])}/'
        title = f'{label} {name}'
        present = [t for t in TYPES if any(it['type'] == t for it in items)]
        filt = ('' if only else '<div class="cx-filter" role="group" aria-label="Show"><button type="button" data-t="all" aria-pressed="true">All</button>'
                + ''.join(f'<button type="button" data-t="{t}" aria-pressed="false">{E(TYPES[t])}</button>' for t in present) + '</div>')
        nxt = ''.join(item_html(it, today, draft) for it in m.get('next', []) if not only or it['type'] == only)
        others = ''.join(f'<a href="/due-dates/{p}{month_slug(m["month"])}/">{E(l)}</a>' for p, l, o in variants if o != only)
        intro = m['intro'] if not only else f'Every {TYPES[only]} filing and payment due in {name}, in date order, with who it applies to and what happens if you miss it.'
        srcs = ''.join(f'<li><a href="{E(u)}" rel="noopener">{E(n)}</a></li>' for n, u in m['sources'])
        body = (f'<main class="wrap narrow legal cx">{c["crumbs_html"]([("Home", "/"), ("Due dates", "/due-dates/"), (title, path)])}{banner(m)}'
                f'<p class="cx-kicker">Due-date calendar · {name}</p><h1>{E(title)}</h1><p class="lead">{E(intro)}</p>'
                f'<p class="cx-also">Also: {others}</p>{filt}<ol class="cx-cal">{"".join(item_html(it, today, draft) for it in items)}</ol>'
                + (f'<h2>Coming up next month</h2><ol class="cx-cal">{nxt}</ol>' if nxt else '')
                + '<h2>Was a date extended?</h2><p>If the government extends any date on this page, we change it here and mark it <b>Extended</b>, with a link to the official notice. '
                  'Until then, treat every date above as final.</p>'
                f'<h2>Official sources</h2><ul class="cx-sources">{srcs}</ul>{checked_line(m, c["AUTHOR_PATH"], c["BYLINE"])}{DISCLAIMER}</main>'
                + ('' if only else FILTER_JS))
        desc = f'{title}: every date in order, who must file or pay, and the penalty for missing it. From official sources, checked by an accountant.'
        ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': title, 'description': desc,
               'datePublished': m.get('checked_on') or c['TODAY'], 'dateModified': m.get('updated') or m.get('checked_on') or c['TODAY'],
               'author': author_ld(m, c['PERSON'], c['BYLINE']), 'publisher': c['ORG'], 'mainEntityOfPage': c['SITE'] + path, 'inLanguage': 'en-IN'},
              c['crumbs']([('Home', '/'), ('Due dates', '/due-dates/'), (title, path)])]
        c['write'](path.strip('/') + '/index.html', c['page'](title, desc, body, path, ld=ld, noindex=draft, ads=not draft))
        out.append(path)
    return out


def build(c):
    """Writes every compliance page. Returns sitemap entries (url, lastmod, priority) and feed entries for checked pages only."""
    sitemap, feed = [], []
    notices = sorted(load('notices'), key=lambda n: (n['published'], n['slug']), reverse=True)
    for n in notices:
        p = notice_page(n, c)
        if n.get('status') == 'checked':
            sitemap.append((p, n.get('updated') or n['checked_on'], '0.8'))
            feed.append((n['title'], p, n.get('updated') or n['checked_on'], n['description']))
    months = sorted(load('due-dates'), key=lambda m: m['month'], reverse=True)
    for m in months:
        for p in month_pages(m, c, months):
            if m.get('status') == 'checked':
                sitemap.append((p, m.get('updated') or m['checked_on'], '0.9'))

    live_n = [n for n in notices if n.get('status') == 'checked']
    rows = ''.join(f'<li class="cx-nrow" data-q="{E((n["title"] + " " + n["number"] + " " + n["law"]).lower())}"><a href="/notices/{n["slug"]}/">{E(n["title"])}</a>'
                   f'<span class="cx-muted">{E(n["law"])} · {E(n["number"])} · {d_long(n["issued"])}</span></li>' for n in live_n)
    search = ('<label class="cx-search"><span>Search notices</span><input type="search" placeholder="Notice number or topic, e.g. 04/2026 or e-invoice" autocomplete="off"></label>'
              '<script>(function(){var i=document.querySelector(".cx-search input"),r=document.querySelectorAll(".cx-nrow");i.addEventListener("input",function(){var q=i.value.trim().toLowerCase();'
              'r.forEach(function(x){x.hidden=q&&x.dataset.q.indexOf(q)<0;});});})();</script>') if live_n else ''
    body = (f'<main class="wrap narrow legal cx">{c["crumbs_html"]([("Home", "/"), ("Notices", "/notices/")])}'
            '<h1>New tax notices, explained in 1 minute</h1><p class="lead">Every new GST, income tax and company-law notice that affects individuals and small businesses: '
            'what changed, whether it affects you, and what to do by when. Each one comes from the official notice and is checked by an accountant.</p>'
            + (f'{search}<ul class="cx-nlist">{rows}</ul>' if live_n else '<p>The first notices are being checked and will appear here soon.</p>')
            + f'<p class="cx-more"><a href="/due-dates/">Tax due dates this month →</a></p>{DISCLAIMER}</main>')
    c['write']('notices/index.html', c['page']('New tax notices explained in 1 minute', 'New GST, income tax and company-law notices in plain words: what changed, who it affects and what to do by when.',
                                               body, '/notices/', ld=[c['crumbs']([('Home', '/'), ('Notices', '/notices/')])], noindex=not live_n, ads=bool(live_n)))
    if live_n: sitemap.append(('/notices/', live_n[0].get('updated') or live_n[0]['checked_on'], '0.8'))

    live_m = [m for m in months if m.get('status') == 'checked']
    mrows = ''.join(f'<li><a href="/due-dates/{month_slug(m["month"])}/">All tax due dates {month_name(m["month"])}</a> · '
                    f'<a href="/due-dates/gst-{month_slug(m["month"])}/">GST</a> · <a href="/due-dates/tds-{month_slug(m["month"])}/">TDS</a></li>' for m in live_m)
    body = (f'<main class="wrap narrow legal cx">{c["crumbs_html"]([("Home", "/"), ("Due dates", "/due-dates/")])}'
            '<h1>Tax due dates in India, month by month</h1><p class="lead">GST, TDS, advance tax, income tax return, PF, ESI and company-law dates, in date order, '
            'with who must file and what happens if you miss it. Extended dates are marked and linked to the official notice.</p>'
            + (f'<ul class="cx-nlist">{mrows}</ul>' if live_m else '<p>The first monthly calendar is being checked and will appear here soon.</p>') + DISCLAIMER + '</main>')
    c['write']('due-dates/index.html', c['page']('Tax due dates in India, month by month', 'GST, TDS, advance tax, ITR, PF and ESI due dates in India for each month, checked against official sources.',
                                                 body, '/due-dates/', ld=[c['crumbs']([('Home', '/'), ('Due dates', '/due-dates/')])], noindex=not live_m, ads=bool(live_m)))
    if live_m: sitemap.append(('/due-dates/', live_m[0].get('updated') or live_m[0]['checked_on'], '0.9'))
    return sitemap, feed
