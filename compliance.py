"""Compliance desk pages, built by build.py from compliance/.

  compliance/notices/<slug>.json      one "Notice in 1 minute" page each  -> /notices/<slug>/
  compliance/due-dates/<YYYY-MM>.json one month's due dates               -> /due-dates/<month>-<year>/ (+ GST and TDS-only pages,
                                                                             and a calendar file to add every date to a phone calendar)

Every file has "status": "draft" until a person has done the check below and set "status": "checked", "checked_by" and
"checked_on". Drafts are still built, so they can be reviewed on the site, but they carry a yellow banner with the
checklist, are hidden from Google (noindex), have no ads, and are left out of lists, the sitemap and the feed.
When a checked page changes (a date is extended, a rule is amended), set "updated" and "update_note": the page then
shows "Updated on ..." at the top. Never change a checked page silently.

Design (Dec 2026 redesign): readers arrive with one of three questions, so each page answers them in this order:
"what is due next?", "does this apply to me?" and "what exactly do I do?". The calendar leads with a countdown to the
next deadline, a month grid and an "I am a..." filter; the notice page leads with a summary, a deadline countdown and
yes/no tiles, then a step checklist. Everything still works without JavaScript; scripts only add filters and live
countdowns.
"""
import json, html, datetime as dt, pathlib, urllib.parse

E = html.escape
DIR = pathlib.Path(__file__).parent / 'compliance'
CHECKLIST = ['Notice number and date are correct', 'Deadline is correct', 'Who it affects is correct', 'Every source link opens the right official page or PDF']
TYPES = {'gst': 'GST', 'tds': 'TDS / TCS', 'income-tax': 'Income tax', 'pf-esi': 'PF and ESI', 'mca': 'Company law'}
AUD = {'salaried': 'Salaried', 'business': 'GST business', 'employer': 'Employer', 'company': 'Company'}
DISCLAIMER = ('<p class="cx-fine">General information from official notices, written in plain words. It is not professional advice for your situation: '
              'check the official notice, or ask your accountant, before you act. Spotted a mistake? Email us and we will fix it and say so on the page.</p>')


def svg(d, cls='ic'):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>'


I_CAL = svg('<rect x="3" y="4.5" width="18" height="17" rx="2.5"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/>')
I_CLOCK = svg('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>')
I_CHECK = svg('<path d="m5 12.5 4.5 4.5L19 7.5"/>')
I_X = svg('<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>')
I_WARN = svg('<path d="M12 3.5 2.5 20h19L12 3.5Z"/><path d="M12 10v4.5M12 17.5v.01"/>')
I_DOC = svg('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>')
I_SHIELD = svg('<path d="M12 3 4.5 6v5.5c0 4.6 3.2 8.4 7.5 9.5 4.3-1.1 7.5-4.9 7.5-9.5V6L12 3Z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>')
I_ARROW = svg('<path d="M5 12h14M13 6l6 6-6 6"/>')
I_SEARCH = svg('<circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.6-4.6"/>')
I_EXT = svg('<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>')
I_DOWN = svg('<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>')
I_INFO = svg('<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.01"/>')
I_PERSON = {'salaried': svg('<circle cx="12" cy="8" r="3.5"/><path d="M5 20c.8-3.6 3.6-5.5 7-5.5s6.2 1.9 7 5.5"/>'),
            'business': svg('<path d="M4 9.5 5.5 4h13L20 9.5M4 9.5h16v10.5H4zM4 9.5c0 1.7 1.3 3 3 3s3-1.3 3-3m0 0c0 1.7 1 3 2 3s2-1.3 2-3m0 0c0 1.7 1.3 3 3 3s3-1.3 3-3M10 20v-4.5h4V20"/>'),
            'business-small': svg('<path d="M5 10h14v10H5zM4 10l2-5h12l2 5M10 20v-4h4v4"/>'),
            'company': svg('<path d="M4 21V5l8-2v18M12 8h8v13M7 8h2M7 12h2M7 16h2M15 12h2M15 16h2M2.5 21h19"/>'),
            'accountant': svg('<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11h2M12 11h2M16 11v6M8 14h2M12 14h2M8 17h2M12 17h2"/>'),
            'employer': svg('<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3.5 19.5c.6-3 2.8-4.8 5.5-4.8s4.9 1.8 5.5 4.8M15 14.8c2.6-.3 4.8 1.3 5.5 4.2"/>')}


def load(sub):
    return [json.loads(p.read_text()) for p in sorted((DIR / sub).glob('*.json'))] if (DIR / sub).exists() else []


def live():
    """True once at least one compliance page has passed the human check (turns on the menu link)."""
    return any(x.get('status') == 'checked' for x in load('notices') + load('due-dates'))


def d_long(iso):
    d = dt.date.fromisoformat(iso); return f'{d.day} {d:%B %Y}'


def d_short(iso):
    d = dt.date.fromisoformat(iso); return f'{d:%a} {d.day} {d:%b}'


def month_slug(ym):
    d = dt.date.fromisoformat(ym + '-01'); return f'{d:%B}-{d.year}'.lower()


def month_name(ym):
    d = dt.date.fromisoformat(ym + '-01'); return f'{d:%B} {d.year}'


def rel(days):
    """Server-side wording for a countdown; the page's script refreshes it with the reader's own date."""
    return ('Passed' if days < 0 else 'Today' if days == 0 else 'Tomorrow' if days == 1 else f'In {days} days')


def banner(x):
    """Draft banner (with the reviewer's checklist), or the 'Updated on' line for a checked page."""
    if x.get('status') != 'checked':
        flags = ''.join(f'<li>{E(f)}</li>' for f in x.get('review_flags', []))
        nf = len(x.get('review_flags', [])) + sum(1 for it in x.get('items', []) if it.get('flag'))
        return ('<details class="cx-draft"><summary><span><b>Draft</b> · waiting for the human check · hidden from Google</span>'
                + (f' · <span class="cx-nflags">{nf} flagged</span>' if nf else '') + '<span class="cx-open">Review checklist</span></summary>'
                f'<ul class="cx-check">{"".join(f"<li>{E(c)}</li>" for c in CHECKLIST)}</ul>'
                + (f'<p><b>Flagged while drafting:</b></p><ul>{flags}</ul>' if flags else '') + '</details>')
    if x.get('updated'):
        return f'<p class="cx-updated">{I_INFO}<span><b>Updated on {d_long(x["updated"])}:</b> {E(x.get("update_note", ""))}</span></p>'
    return ''


def trust(x, author_path, byline):
    if x.get('status') != 'checked':
        return f'<div class="cx-trust cx-trust-no">{I_SHIELD}<div><b>Not yet checked by a person</b><span>This draft is waiting for review.</span></div></div>'
    who = x['checked_by']
    name = f'<a href="{author_path}" rel="author">{E(who)}</a>' if who == byline else E(who)
    return (f'<div class="cx-trust">{I_SHIELD}<div><b>Checked against the official notice</b>'
            f'<span>Last checked on {d_long(x["checked_on"])} by {name}, accounting professional.</span></div></div>')


def author_ld(x, person, byline):
    who = x.get('checked_by')
    if not who or who == byline:
        return person
    return {'@type': 'Person', 'name': who, 'jobTitle': 'Accounting professional'}


def gcal(it, details, url):
    d = dt.date.fromisoformat(it['date']); e = d + dt.timedelta(days=1)
    q = {'action': 'TEMPLATE', 'text': f'Due: {it["title"]}', 'dates': f'{d:%Y%m%d}/{e:%Y%m%d}', 'details': f'{details}\n\n{url}'}
    return 'https://calendar.google.com/calendar/render?' + urllib.parse.urlencode(q)


def ics(items, site, page_url):
    """An .ics file with every date as an all-day event and a reminder two days before, for phone calendars."""
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    def esc(s): return s.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,').replace('\n', '\\n')
    out = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Borrowed Hindsight//Tax due dates//EN', 'CALSCALE:GREGORIAN', 'X-WR-CALNAME:Tax due dates']
    for i, it in enumerate(items):
        d = dt.date.fromisoformat(it['date'])
        out += ['BEGIN:VEVENT', f'UID:{it["date"]}-{i}@{site.split("//")[1]}', f'DTSTAMP:{stamp}', f'DTSTART;VALUE=DATE:{d:%Y%m%d}',
                f'DTEND;VALUE=DATE:{d + dt.timedelta(days=1):%Y%m%d}', f'SUMMARY:{esc("Due: " + it["title"])}',
                f'DESCRIPTION:{esc(it["who"] + " " + page_url)}', f'URL:{page_url}',
                'BEGIN:VALARM', 'ACTION:DISPLAY', f'DESCRIPTION:{esc(it["title"])}', 'TRIGGER:-P2D', 'END:VALARM', 'END:VEVENT']
    return '\r\n'.join(out + ['END:VCALENDAR']) + '\r\n'


SHARE_JS = '''document.querySelectorAll('[data-share]').forEach(function(b){b.addEventListener('click',function(){var u=location.href.split('#')[0];
if(navigator.share){navigator.share({title:document.title,url:u}).catch(function(){});return;}
if(navigator.clipboard){navigator.clipboard.writeText(u);b.querySelector('span').textContent='Link copied';}});});'''


# ---------------------------------------------------------------- notice page
NOTICE_JS = '''<script>(function(){
var d=document.querySelector('[data-deadline]');if(d){var t=new Date();t.setHours(0,0,0,0);var x=new Date(d.dataset.deadline+'T00:00:00');
var n=Math.round((x-t)/864e5);d.querySelectorAll('[data-left]').forEach(function(e){e.textContent=n<0?'In force':n===0?'Today':n===1?'1 day':n+' days';});
d.querySelectorAll('[data-left-label]').forEach(function(e){e.textContent=n<0?'Already applies':'to go';});}
var key='cx-todo:'+location.pathname,saved={};try{saved=JSON.parse(localStorage.getItem(key)||'{}');}catch(e){}
var boxes=[].slice.call(document.querySelectorAll('.cx-steps input')),out=document.querySelector('[data-done]');
function upd(){var c=boxes.filter(function(b){return b.checked;}).length;if(out)out.textContent=c+' of '+boxes.length+' done';
document.querySelector('.cx-bar i')&&(document.querySelector('.cx-bar i').style.width=(c/boxes.length*100)+'%');}
boxes.forEach(function(b,i){b.checked=!!saved[i];b.addEventListener('change',function(){saved[i]=b.checked;try{localStorage.setItem(key,JSON.stringify(saved));}catch(e){}upd();});});upd();
''' + SHARE_JS + '''})();</script>'''


def notice_page(n, c):
    path = f'/notices/{n["slug"]}/'
    today = dt.date.fromisoformat(c['TODAY'])
    checked = n.get('status') == 'checked'
    dl = dt.date.fromisoformat(n['deadline']) if n.get('deadline') else None
    days = (dl - today).days if dl else None
    yes = [r for r in n['affects'] if r[1]]

    left_n = 'In force' if days is not None and days < 0 else '1 day' if days == 1 else f'{days} days'
    dcard = (f'<div class="cx-nextup cx-dcard" data-deadline="{n["deadline"]}"><p class="cx-nl">Deadline</p>'
             f'<p class="cx-nn"><b data-left>{left_n}</b> <span data-left-label>{"Already applies" if days < 0 else "to go"}</span></p>'
             f'<p class="cx-nd">{I_CAL}{E(n.get("deadline_label") or d_long(n["deadline"]))}</p>'
             + (f'<a class="cx-btn" href="{E(gcal({"date": n["deadline"], "title": n["short"]}, n["description"], c["SITE"] + path))}" rel="noopener">{I_CAL}Add to Google Calendar</a>' if days >= 0 else '')
             + '</div>') if dl else ''
    glance = ('<aside class="cx-glance" aria-label="At a glance"><p class="cx-ptitle">At a glance</p><dl class="cx-facts">'
              f'<div><dt>Law</dt><dd>{E(n["law"])}</dd></div><div><dt>Notice</dt><dd>{E(n["number"])}</dd></div>'
              f'<div><dt>Issued</dt><dd>{d_long(n["issued"])}</dd></div>'
              + (f'<div><dt>Deadline</dt><dd>{E(n.get("deadline_label") or d_long(n["deadline"]))}</dd></div>' if dl else '')
              + f'<div><dt>Applies to</dt><dd class="cx-chips">{"".join(f"<span>{E(r[0])}</span>" for r in yes)}</dd></div></dl>'
              f'<a class="cx-btn cx-btn-ghost" href="#source">{I_DOC}Official source</a>'
              f'<button type="button" class="cx-btn cx-btn-ghost" data-share>{I_EXT}<span>Share this page</span></button></aside>')

    changes = ''.join(f'<li><span class="cx-num">{i + 1}</span><p>{E(p)}</p></li>' for i, p in enumerate(n['changes']))
    tiles = ''.join(f'<li class="cx-tile {"is-yes" if r[1] else "is-no"}"><span class="cx-tile-ic">{I_PERSON.get(r[3] if len(r) > 3 else "", I_PERSON["salaried"])}</span>'
                    f'<div><p class="cx-tile-h">{E(r[0])}</p><p class="cx-tile-v">{I_CHECK if r[1] else I_X}{"Affected" if r[1] else "Not affected"}</p>'
                    f'<p class="cx-tile-why">{E(r[2])}</p></div></li>' for r in n['affects'])
    steps = ''.join(f'<li><label><input type="checkbox"><span class="cx-stepn">{i + 1}</span><span class="cx-stept">{E(p)}</span></label></li>'
                    for i, p in enumerate(n['todo']))
    t = n.get('table')
    compare = ''
    if t:
        before, after = t['head'][1], t['head'][2]
        compare = ('<section class="cx-sec" id="before-after"><h2>Before and after</h2><div class="cx-compare">'
                   + ''.join(f'<div class="cx-crow"><p class="cx-clabel">{E(r[0])}</p><div class="cx-cpair">'
                             f'<div class="cx-before"><span>{E(before)}</span><b>{E(r[1])}</b></div><span class="cx-carrow">{I_ARROW}</span>'
                             f'<div class="cx-after"><span>{E(after)}</span><b>{E(r[2])}</b></div></div></div>' for r in t['rows'])
                   + '</div></section>')
    srcs = ''.join(
        (f'<li><a class="cx-src" href="{E(u)}" rel="noopener">' if u else '<li><div class="cx-src cx-src-pending">')
        + f'{I_DOC}<span class="cx-src-t"><b>{E(name)}</b><small>{d_long(d)} · {"Official website" if u else "Official PDF link to be added"}</small></span>'
        + (f'{I_EXT}</a></li>' if u else '</div></li>') for name, u, d in n['sources'])
    faqs = ''.join(f'<details class="cx-faq"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in n.get('faqs', []))
    toc = [('what-changed', 'What changed'), ('affects', 'Does it affect you?'), ('what-to-do', 'What to do'), ('penalty', 'Penalty')] + \
          ([('before-after', 'Before and after')] if t else []) + [('source', 'Official source')] + ([('faq', 'Questions')] if faqs else [])

    toc_html = ''.join(f'<a href="#{a}">{E(b)}</a>' for a, b in toc)
    body = (f'<main class="cx cx-notice"><div class="wrap">{c["crumbs_html"]([("Home", "/"), ("Notices", "/notices/"), (n["short"], path)])}{banner(n)}</div>'
            f'<header class="cx-hero"><div class="wrap cx-hero-grid"><div><p class="cx-badges"><span class="cx-b cx-b-{E(n["law"].lower())}">{E(n["law"])}</span>'
            f'<span class="cx-b cx-b-plain">{E(n["number"])}</span><span class="cx-b cx-b-plain">Issued {d_long(n["issued"])}</span></p>'
            f'<h1>{E(n["title"])}</h1><p class="cx-1min">{I_CLOCK}Explained in 1 minute</p>'
            f'<p class="cx-tldr"><b>In short:</b> {E(n.get("tldr") or n["description"])}</p></div>{dcard}</div></header>'
            f'<div class="wrap cx-layout"><div class="cx-main">'
            f'<nav class="cx-toc" aria-label="On this page">{toc_html}</nav>'
            f'<section class="cx-sec" id="what-changed"><h2>What changed</h2><ol class="cx-changes">{changes}</ol></section>'
            f'<section class="cx-sec" id="affects"><h2>Does it affect you?</h2><ul class="cx-tiles">{tiles}</ul></section>'
            f'<section class="cx-sec" id="what-to-do"><div class="cx-sech"><h2>What to do</h2><span class="cx-done" data-done>0 of {len(n["todo"])} done</span></div>'
            f'<div class="cx-bar"><i></i></div><ol class="cx-steps">{steps}</ol><p class="cx-hint">Tick steps as you go. Your ticks stay on this device only.</p></section>'
            f'<section class="cx-sec" id="penalty"><h2>Penalty if you miss it</h2><div class="cx-alert">{I_WARN}<p>{E(n["penalty"])}</p></div></section>'
            f'{compare}<section class="cx-sec" id="source"><h2>Official source</h2><ul class="cx-srcs">{srcs}</ul>{trust(n, c["AUTHOR_PATH"], c["BYLINE"])}</section>'
            + (f'<section class="cx-sec" id="faq"><h2>Questions people ask</h2>{faqs}</section>' if faqs else '')
            + f'<a class="cx-next" href="/due-dates/">{I_CAL}<span><b>All tax due dates this month</b><small>GST, TDS, advance tax, ITR, PF and ESI, in one calendar</small></span>{I_ARROW}</a>'
            f'{DISCLAIMER}</div>{glance}</div></main>{NOTICE_JS}')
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


# ---------------------------------------------------------------- due-date calendar
CAL_JS = '''<script>(function(){
var t=new Date();t.setHours(0,0,0,0);
function days(iso){return Math.round((new Date(iso+'T00:00:00')-t)/864e5);}
function word(n){return n<0?'Passed':n===0?'Due today':n===1?'Tomorrow':'In '+n+' days';}
document.querySelectorAll('[data-date]').forEach(function(g){var n=days(g.dataset.date);g.classList.toggle('is-past',n<0);g.classList.toggle('is-soon',n>=0&&n<=3);
  var w=g.querySelector('[data-rel]');if(w)w.textContent=word(n);});
document.querySelectorAll('.cx-grid [data-day]').forEach(function(c){c.classList.toggle('is-today',days(c.dataset.day)===0);c.classList.toggle('is-past',days(c.dataset.day)<0);});
var nx=document.querySelector('[data-next]');if(nx){var gs=[].slice.call(document.querySelectorAll('.cx-day[data-date]')).filter(function(g){return days(g.dataset.date)>=0;});
  if(gs.length){var g=gs[0],n=days(g.dataset.date);nx.querySelector('[data-next-n]').textContent=n===0?'Today':n===1?'1 day':n+' days';
   nx.querySelector('[data-next-l]').textContent=n<=1?'':'to go';nx.querySelector('[data-next-d]').textContent=g.dataset.label;
   nx.querySelector('[data-next-t]').innerHTML=[].map.call(g.querySelectorAll('.cx-item h3'),function(h){return '<li>'+h.textContent+'</li>';}).join('');
   nx.querySelector('[data-next-a]').href='#'+g.id;}else{nx.hidden=true;}}
var who='all',type='all',q='';try{who=localStorage.getItem('cx-who')||'all';}catch(e){}
var empty=document.querySelector('.cx-empty');
function apply(){var shown=0;
  document.querySelectorAll('.cx-item').forEach(function(i){var ok=(who==='all'||i.dataset.for.split(' ').indexOf(who)>=0)&&(type==='all'||i.dataset.type===type)&&(!q||i.dataset.q.indexOf(q)>=0);i.hidden=!ok;if(ok&&!i.closest('.cx-days-next'))shown++;});
  document.querySelectorAll('.cx-day').forEach(function(d){d.hidden=!d.querySelector('.cx-item:not([hidden])');});
  document.querySelectorAll('.cx-grid [data-day]').forEach(function(c){var d=document.getElementById('d-'+c.dataset.day);c.classList.toggle('is-dim',!d||d.hidden);});
  if(empty)empty.hidden=shown>0;
  document.querySelectorAll('[data-who]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.who===who);});
  document.querySelectorAll('[data-type]').forEach(function(b){if(b.tagName==='BUTTON')b.setAttribute('aria-pressed',b.dataset.type===type);});
  var c=document.querySelector('[data-count]');if(c)c.textContent=shown+(shown===1?' deadline':' deadlines');}
document.querySelectorAll('button[data-who]').forEach(function(b){b.addEventListener('click',function(){who=b.dataset.who;try{localStorage.setItem('cx-who',who);}catch(e){}apply();});});
document.querySelectorAll('button[data-type]').forEach(function(b){b.addEventListener('click',function(){type=b.dataset.type;apply();});});
var s=document.querySelector('.cx-find input');if(s)s.addEventListener('input',function(){q=s.value.trim().toLowerCase();apply();});
var r=document.querySelector('[data-reset]');if(r)r.addEventListener('click',function(){who='all';type='all';q='';if(s)s.value='';apply();});
apply();
''' + SHARE_JS + '''})();</script>'''


def item_html(it, today, draft, page_url):
    bits = []
    if it.get('note'): bits.append(f'<p class="cx-note">{I_INFO}<span>{E(it["note"])}</span></p>')
    if it.get('extended'):
        ex = it['extended']
        bits.append(f'<p class="cx-ext"><b>Extended</b> from {d_long(ex["from"])}. <a href="/notices/{ex["notice"]}/">What the notice says</a></p>')
    if draft and it.get('flag'): bits.append(f'<p class="cx-flag">{I_WARN}<span><b>Check before publishing:</b> {E(it["flag"])}</span></p>')
    more = [f'<div><dt>Who</dt><dd>{E(it["who"])}</dd></div>']
    if it.get('what'): more.append(f'<div><dt>What to do</dt><dd>{E(it["what"])}</dd></div>')
    if it.get('source'): more.append(f'<div><dt>Source</dt><dd><a href="{E(it["source"][1])}" rel="noopener">{E(it["source"][0])}</a></dd></div>')
    links = [f'<a href="{E(gcal(it, it.get("what") or it["who"], page_url))}" rel="noopener">{I_CAL}Add to Google Calendar</a>']
    if it.get('notice'): links.insert(0, f'<a href="/notices/{it["notice"]}/">{I_DOC}Explained in 1 minute</a>')
    q = ' '.join([it['title'], it.get('form', ''), TYPES[it['type']], it['who']]).lower()
    chips = ''.join(f'<span>{E(AUD[a])}</span>' for a in it.get('for', []))
    kind = '' if (it.get('form') or TYPES[it['type']]) == TYPES[it['type']] else f'<span class="cx-kind">{E(TYPES[it["type"]])}</span>'
    return (f'<li class="cx-item cx-t-{it["type"]}" data-type="{it["type"]}" data-for="{" ".join(it.get("for", []))}" data-q="{E(q)}">'
            f'<div class="cx-item-top"><span class="cx-form">{E(it.get("form") or TYPES[it["type"]])}</span>{kind}</div>'
            f'<h3>{E(it["title"])}</h3>'
            f'<p class="cx-for">For: <span class="cx-chips">{chips}</span></p>'
            + (f'<p class="cx-miss">{I_WARN}<span><b>If you miss it:</b> {E(it["late"])}</span></p>' if it.get('late') else '')
            + ''.join(bits)
            + f'<details class="cx-more"><summary>Who exactly, and what to do</summary><dl>{"".join(more)}</dl></details>'
            f'<p class="cx-links">{"".join(links)}</p></li>')


def day_groups(items, today, draft, page_url):
    groups = {}
    for it in items: groups.setdefault(it['date'], []).append(it)
    out = ''
    for iso, its in groups.items():
        d = dt.date.fromisoformat(iso); n = (d - today).days
        cls = ' is-past' if n < 0 else ' is-soon' if n <= 3 else ''
        out += (f'<li class="cx-day{cls}" id="d-{iso}" data-date="{iso}" data-label="{d:%A} {d.day} {d:%B}">'
                f'<div class="cx-dhead"><div class="cx-dbadge"><b>{d.day}</b><span>{d:%b}</span></div>'
                f'<div><p class="cx-dname">{d:%A}</p><p class="cx-rel" data-rel>{"Due today" if n == 0 else rel(n)}</p></div></div>'
                f'<ul class="cx-items">{"".join(item_html(it, today, draft, page_url) for it in its)}</ul></li>')
    return out


def month_grid(ym, items, today):
    first = dt.date.fromisoformat(ym + '-01')
    nxt = (first.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    by = {}
    for it in items: by.setdefault(it['date'], []).append(it['type'])
    cells = ['<span class="cx-gpad"></span>'] * first.weekday()
    d = first
    while d < nxt:
        iso = d.isoformat(); ts = by.get(iso)
        cls = ' is-past' if d < today else ''
        cls += ' is-today' if d == today else ''
        if ts:
            dots = ''.join(f'<i class="cx-t-{t}"></i>' for t in dict.fromkeys(ts))
            cells.append(f'<a class="cx-gday has{cls}" href="#d-{iso}" data-day="{iso}" aria-label="{d.day} {d:%B}: {len(ts)} due"><b>{d.day}</b><span>{dots}</span></a>')
        else:
            cells.append(f'<span class="cx-gday{cls}" data-day="{iso}"><b>{d.day}</b></span>')
        d += dt.timedelta(days=1)
    head = ''.join(f'<span class="cx-gh">{x}</span>' for x in 'MTWTFSS')
    return f'<div class="cx-grid" aria-label="{month_name(ym)} at a glance">{head}{"".join(cells)}</div>'


def month_pages(m, c):
    today = dt.date.fromisoformat(c['TODAY'])
    draft = m.get('status') != 'checked'
    name = month_name(m['month'])
    out = []
    ics_path = f'/due-dates/{month_slug(m["month"])}.ics'
    variants = [('', 'All tax due dates', None), ('gst-', 'GST due dates', 'gst'), ('tds-', 'TDS due dates', 'tds')]
    for prefix, label, only in variants:
        items = [it for it in m['items'] if not only or it['type'] == only]
        if not items: continue
        path = f'/due-dates/{prefix}{month_slug(m["month"])}/'
        url = c['SITE'] + path
        title = f'{label} {name}'
        upcoming = [it for it in items if dt.date.fromisoformat(it['date']) >= today]
        nx = upcoming[0]['date'] if upcoming else None
        nx_items = [it for it in upcoming if it['date'] == nx]
        nd = dt.date.fromisoformat(nx) if nx else None
        nn = (nd - today).days if nd else 0
        nx_list = ''.join('<li>' + E(it['title']) + '</li>' for it in nx_items)
        next_card = (f'<div class="cx-nextup" data-next><p class="cx-nl">Next deadline</p>'
                     f'<p class="cx-nn"><b data-next-n>{"Today" if nn == 0 else "1 day" if nn == 1 else f"{nn} days"}</b> <span data-next-l>{"" if nn <= 1 else "to go"}</span></p>'
                     f'<p class="cx-nd" data-next-d>{nd:%A} {nd.day} {nd:%B}</p><ul data-next-t>{nx_list}</ul>'
                     f'<a data-next-a href="#d-{nx}">See details {I_ARROW}</a></div>') if nx else ''
        counts = {t: sum(1 for it in items if it['type'] == t) for t in TYPES}
        stats = ''.join(f'<li><b>{v}</b><span>{E(TYPES[t])}</span></li>' for t, v in counts.items() if v)
        present = [t for t in TYPES if counts[t]]
        who_present = [a for a in AUD if any(a in it.get('for', []) for it in items)]
        who_btns = ('<div class="cx-who" role="group" aria-label="I am"><p class="cx-flabel">I am</p><div class="cx-seg">'
                    '<button type="button" data-who="all" aria-pressed="true">Everyone</button>'
                    + ''.join(f'<button type="button" data-who="{a}" aria-pressed="false">{I_PERSON[a]}{E(AUD[a])}</button>' for a in who_present) + '</div></div>')
        type_btns = ('' if only else '<div class="cx-types" role="group" aria-label="Tax type"><p class="cx-flabel">Tax type</p><div class="cx-pills">'
                     '<button type="button" data-type="all" aria-pressed="true">All</button>'
                     + ''.join(f'<button type="button" data-type="{t}" aria-pressed="false"><i class="cx-dot cx-t-{t}"></i>{E(TYPES[t])}</button>' for t in present) + '</div></div>')
        legend = ''.join(f'<span><i class="cx-dot cx-t-{t}"></i>{E(TYPES[t])}</span>' for t in present)
        cur = ' aria-current="page"'
        others = ''.join(f'<a href="/due-dates/{p}{month_slug(m["month"])}/"{cur if o == only else ""}>{E(l.replace(" due dates", ""))}</a>'
                         for p, l, o in variants)
        nxt_items = [it for it in m.get('next', []) if not only or it['type'] == only]
        intro = m['intro'] if not only else f'Every {TYPES[only]} filing and payment due in {name}, in date order, with who it applies to and what happens if you miss it.'
        srcs = ''.join(f'<li><a class="cx-src" href="{E(u)}" rel="noopener">{I_DOC}<span class="cx-src-t"><b>{E(n)}</b><small>Official website</small></span>{I_EXT}</a></li>'
                       for n, u in m['sources'])
        body = (f'<main class="cx cx-cal"><div class="wrap">{c["crumbs_html"]([("Home", "/"), ("Due dates", "/due-dates/"), (title, path)])}{banner(m)}</div>'
                f'<header class="cx-hero"><div class="wrap cx-hero-grid"><div><p class="cx-badges"><span class="cx-b cx-b-plain">{I_CAL}Due-date calendar</span>'
                f'<span class="cx-b cx-b-plain">Updated {d_long(m.get("updated") or m.get("checked_on") or c["TODAY"])}</span></p>'
                f'<h1>{E(title)}</h1><p class="cx-lead">{E(intro)}</p><ul class="cx-stats"><li><b>{len(items)}</b><span>deadlines</span></li>{stats}</ul>'
                f'<nav class="cx-views" aria-label="Calendar views">{others}</nav></div>{next_card}</div></header>'
                f'<div class="wrap cx-layout cx-layout-cal"><aside class="cx-side">'
                f'<div class="cx-panel"><p class="cx-ptitle">{name}</p>{month_grid(m["month"], items, today)}<p class="cx-legend">{legend}</p></div>'
                f'<div class="cx-panel"><p class="cx-ptitle">Never miss a date</p><p class="cx-small">Add every date to your phone calendar, with a reminder 2 days before.</p>'
                f'<a class="cx-btn" href="{ics_path}" download>{I_DOWN}Download calendar file</a>'
                f'<button type="button" class="cx-btn cx-btn-ghost" data-share>{I_EXT}<span>Share this calendar</span></button></div></aside>'
                f'<div class="cx-main"><div class="cx-filters">{who_btns}{type_btns}'
                f'<label class="cx-find">{I_SEARCH}<span class="cx-sr">Search</span><input type="search" placeholder="Search a form or tax, e.g. GSTR-3B, TDS, ITR" autocomplete="off"></label>'
                f'<p class="cx-showing">Showing <b data-count>{len(items)} deadlines</b> in {name}</p></div>'
                f'<ol class="cx-days">{day_groups(items, today, draft, url)}</ol>'
                f'<div class="cx-empty" hidden><p>Nothing due for this choice in {name}.</p><button type="button" class="cx-btn cx-btn-ghost" data-reset>Show all dates</button></div>'
                + (f'<section class="cx-sec"><h2>Coming up next month</h2><ol class="cx-days cx-days-next">{day_groups(nxt_items, today, draft, url)}</ol></section>' if nxt_items else '')
                + f'<section class="cx-sec"><h2>Was a date extended?</h2><div class="cx-callout">{I_INFO}<p>If the government extends any date on this page, we change it here, mark it <b>Extended</b> and link the official notice. '
                  'Until then, treat every date above as final.</p></div></section>'
                f'<section class="cx-sec"><h2>Official sources</h2><ul class="cx-srcs">{srcs}</ul>{trust(m, c["AUTHOR_PATH"], c["BYLINE"])}</section>{DISCLAIMER}</div></div></main>'
                + CAL_JS)
        desc = f'{title}: every date in order, who must file or pay, and the penalty for missing it. From official sources, checked by an accountant.'
        ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': title, 'description': desc,
               'datePublished': m.get('checked_on') or c['TODAY'], 'dateModified': m.get('updated') or m.get('checked_on') or c['TODAY'],
               'author': author_ld(m, c['PERSON'], c['BYLINE']), 'publisher': c['ORG'], 'mainEntityOfPage': url, 'inLanguage': 'en-IN'},
              c['crumbs']([('Home', '/'), ('Due dates', '/due-dates/'), (title, path)])]
        c['write'](path.strip('/') + '/index.html', c['page'](title, desc, body, path, ld=ld, noindex=draft, ads=not draft))
        out.append(path)
    c['write'](ics_path.strip('/'), ics(m['items'], c['SITE'], f'{c["SITE"]}/due-dates/{month_slug(m["month"])}/'))
    return out


# ---------------------------------------------------------------- hubs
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
        for p in month_pages(m, c):
            if m.get('status') == 'checked':
                sitemap.append((p, m.get('updated') or m['checked_on'], '0.9'))

    live_n = [n for n in notices if n.get('status') == 'checked']
    cards = ''.join(f'<li class="cx-ncard" data-q="{E((n["title"] + " " + n["number"] + " " + n["law"]).lower())}"><a href="/notices/{n["slug"]}/">'
                    f'<p class="cx-badges"><span class="cx-b cx-b-{E(n["law"].lower())}">{E(n["law"])}</span><span class="cx-b cx-b-plain">{E(n["number"])}</span></p>'
                    f'<h2>{E(n["title"])}</h2><p>{E(n["description"])}</p>'
                    f'<p class="cx-ncard-f">{I_CAL}{E(n.get("deadline_label") or "Issued " + d_long(n["issued"]))}<span>Read in 1 minute {I_ARROW}</span></p></a></li>' for n in live_n)
    search = (f'<label class="cx-find">{I_SEARCH}<span class="cx-sr">Search notices</span><input type="search" placeholder="Notice number or topic, e.g. 04/2026 or e-invoice" autocomplete="off"></label>'
              '<script>(function(){var i=document.querySelector(".cx-find input"),r=document.querySelectorAll(".cx-ncard");i.addEventListener("input",function(){var q=i.value.trim().toLowerCase();'
              'r.forEach(function(x){x.hidden=q&&x.dataset.q.indexOf(q)<0;});});})();</script>') if live_n else ''
    body = (f'<main class="cx"><div class="wrap">{c["crumbs_html"]([("Home", "/"), ("Notices", "/notices/")])}</div>'
            '<header class="cx-hero"><div class="wrap"><h1>New tax notices, explained in 1 minute</h1><p class="cx-lead">Every new GST, income tax and company-law notice that affects individuals and small businesses: '
            'what changed, whether it affects you, and what to do by when. Each one comes from the official notice and is checked by an accountant.</p></div></header>'
            '<div class="wrap cx-hub">' + (f'{search}<ul class="cx-ncards">{cards}</ul>' if live_n else '<p class="cx-callout">The first notices are being checked and will appear here soon.</p>')
            + f'<a class="cx-next" href="/due-dates/">{I_CAL}<span><b>Tax due dates this month</b><small>GST, TDS, advance tax, ITR, PF and ESI</small></span>{I_ARROW}</a>{DISCLAIMER}</div></main>')
    c['write']('notices/index.html', c['page']('New tax notices explained in 1 minute', 'New GST, income tax and company-law notices in plain words: what changed, who it affects and what to do by when.',
                                               body, '/notices/', ld=[c['crumbs']([('Home', '/'), ('Notices', '/notices/')])], noindex=not live_n, ads=bool(live_n)))
    if live_n: sitemap.append(('/notices/', live_n[0].get('updated') or live_n[0]['checked_on'], '0.8'))

    live_m = [m for m in months if m.get('status') == 'checked']
    mcards = ''.join(f'<li class="cx-ncard"><a href="/due-dates/{month_slug(m["month"])}/"><p class="cx-badges"><span class="cx-b cx-b-plain">{I_CAL}{len(m["items"])} deadlines</span></p>'
                     f'<h2>All tax due dates {month_name(m["month"])}</h2><p>{E(m["intro"])}</p><p class="cx-ncard-f">'
                     f'<span>Open calendar {I_ARROW}</span></p></a><p class="cx-views"><a href="/due-dates/gst-{month_slug(m["month"])}/">GST only</a>'
                     f'<a href="/due-dates/tds-{month_slug(m["month"])}/">TDS only</a></p></li>' for m in live_m)
    body = (f'<main class="cx"><div class="wrap">{c["crumbs_html"]([("Home", "/"), ("Due dates", "/due-dates/")])}</div>'
            '<header class="cx-hero"><div class="wrap"><h1>Tax due dates in India, month by month</h1><p class="cx-lead">GST, TDS, advance tax, income tax return, PF, ESI and company-law dates, in date order, '
            'with who must file and what happens if you miss it. Extended dates are marked and linked to the official notice.</p></div></header>'
            '<div class="wrap cx-hub">' + (f'<ul class="cx-ncards">{mcards}</ul>' if live_m else '<p class="cx-callout">The first monthly calendar is being checked and will appear here soon.</p>')
            + DISCLAIMER + '</div></main>')
    c['write']('due-dates/index.html', c['page']('Tax due dates in India, month by month', 'GST, TDS, advance tax, ITR, PF and ESI due dates in India for each month, checked against official sources.',
                                                 body, '/due-dates/', ld=[c['crumbs']([('Home', '/'), ('Due dates', '/due-dates/')])], noindex=not live_m, ads=bool(live_m)))
    if live_m: sitemap.append(('/due-dates/', live_m[0].get('updated') or live_m[0]['checked_on'], '0.9'))
    return sitemap, feed
