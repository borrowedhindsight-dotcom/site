"""Build borrowedhindsight.org as the home of the Borrowed Hindsight channels (Deepak, 4 Dec 2026).

The site no longer publishes articles. It has: Home (who we are + latest Reels), Watch (every Reel, linking to Instagram),
Sources (the sources behind each Reel), About, Contact, Editorial standards, Privacy, Terms and a 404 page.
Old story URLs (/stories/<slug>/ and the old list/category/tool pages) become small redirect pages, so links people
saved or that AI assistants still show keep working: a story with a Reel goes to its entry on /sources/, others go home.
The old generator (stories, calculators, planners) is kept in archive/ for reuse on NoticeBrief.in.

Data: reels.json (newest first; add each new Reel by hand: id, date, title, instagram, thumb, sources or source_text).
stories.json is still written nightly by bh-publisher's site sync; it is only read here to know which old URLs to forward.
"""
import json, html, shutil, pathlib, datetime as dt, re

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / '_site'
SITE = 'https://www.borrowedhindsight.org'
INSTAGRAM = 'https://www.instagram.com/borrowed.hindsight/'
YOUTUBE = 'https://www.youtube.com/@borrowedhindsight'
FACEBOOK = 'https://www.facebook.com/borrowedhindsight'
CONTACT_EMAIL = 'hello@borrowedhindsight.org'
GA_ID = 'G-V6QHHCTWJT'
BYLINE = 'Manisha Aggarwal'
E = html.escape
VERSION = dt.datetime.now().strftime('%Y%m%d%H%M')
TODAY = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).date().isoformat()

ALL_REELS = json.load(open(ROOT / 'reels.json'))
REELS = [r for r in ALL_REELS if r.get('live', True)]   # "live": false = deleted from Instagram/YouTube; hidden, its old links go home
STORIES = json.load(open(ROOT / 'stories.json')) if (ROOT / 'stories.json').exists() else []

ORG = {'@type': 'Organization', '@id': f'{SITE}/#org', 'name': 'Borrowed Hindsight', 'url': SITE + '/',
       'logo': f'{SITE}/assets/apple-touch-icon.png', 'sameAs': [INSTAGRAM, YOUTUBE, FACEBOOK],
       'founder': {'@type': 'Person', 'name': BYLINE},
       'contactPoint': {'@type': 'ContactPoint', 'contactType': 'editorial', 'email': CONTACT_EMAIL}}

# Visits Deepak cares about: which channel button people press (GA4 event "channel_click").
GA = (f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>'
      f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');"
      "document.addEventListener('click',function(e){var a=e.target.closest('a[data-ch]');if(a)gtag('event','channel_click',{channel:a.dataset.ch,where:a.dataset.where||''});});</script>")

ICONS = {
    'instagram': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.3" cy="6.7" r="1.2" fill="currentColor"/></svg>',
    'youtube': '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="4" fill="none" stroke="currentColor" stroke-width="2"/><path d="M10 9l5 3-5 3z" fill="currentColor"/></svg>',
    'facebook': '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 8h3V4h-3a4 4 0 0 0-4 4v3H7v4h3v6h4v-6h3l1-4h-4V8z" fill="currentColor"/></svg>',
}
CHANNELS = [('instagram', 'Instagram', INSTAGRAM, '@borrowed.hindsight'), ('youtube', 'YouTube', YOUTUBE, 'Shorts'), ('facebook', 'Facebook', FACEBOOK, 'Reels')]


CATS = {'series': 'Borrowed Hindsight #NN', 'zero-to-empire': 'Zero to empire', 'small-start-big-result': 'Small start, big result', 'rejected-then-won': 'Rejected, then won',
        'late-starter': 'Late starters', 'comeback': 'Comebacks', 'human-limits': 'Human limits', 'big-decisions': 'Big decisions',
        'choices': 'Puzzles & choices'}
BTN = {'instagram': 'ig', 'youtube': 'yt', 'facebook': 'fb'}


def channel_buttons(where, compact=False):
    return '<div class="btns">' + ''.join(
        f'<a class="btn {BTN[k]}" href="{u}" rel="me noopener" data-ch="{k}" data-where="{where}">{ICONS[k]}{n}</a>'
        for k, n, u, s in CHANNELS) + '</div>'


def page(title, desc, body, path='/', ld=None, noindex=False, cur=''):
    if len(desc) > 158: desc = desc[:155].rsplit(' ', 1)[0] + '…'
    ld_html = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (ld or []))
    robots = 'noindex,follow' if noindex else 'index,follow,max-image-preview:large'
    def nl(href, label, cls=''):
        c = f' class="{cls}"' if cls else ''
        return f'<a{c} href="{href}"' + (' aria-current="page"' if cur == href else '') + f'>{label}</a>'
    nav = ('<nav class="nav" aria-label="Main">' + nl('/watch/', 'Watch') + nl('/sources/', 'Sources', 'opt') + nl('/about/', 'About', 'opt')
           + f'<a class="follow" href="{INSTAGRAM}" rel="me noopener" data-ch="instagram" data-where="header">Follow</a></nav>')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<link rel="canonical" href="{SITE}{path}"><link rel="icon" href="/assets/favicon.png"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<meta name="google-site-verification" content="Z8IjOXiZKp3AtpkbKtGYkweQgaNV6yic2UDtFgTTYyk"><meta name="robots" content="{robots}"><meta name="theme-color" content="#0F0A24">
<meta property="og:type" content="website"><meta property="og:site_name" content="Borrowed Hindsight"><meta property="og:locale" content="en_IN">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:image" content="{SITE}/assets/og.png"><meta property="og:url" content="{SITE}{path}">
<meta name="twitter:card" content="summary_large_image">{ld_html}
<link rel="preload" href="/assets/webfonts/bricolage-grotesque-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/hub.css?v={VERSION}">{GA}</head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="top"><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.svg" alt="" width="34" height="34"><span>Borrowed Hindsight</span></a>{nav}</div></header>
<div id="main">{body}</div>
<footer><div class="wrap"><div class="fgrid">
<div><a class="brand" href="/"><img src="/assets/logo.svg" alt="" width="34" height="34"><span>Borrowed Hindsight</span></a>
<p>True stories of people who started small or failed first, in 45-second animated Reels. One lesson to borrow from each.</p></div>
<div><h3>Watch</h3><ul><li><a href="/watch/">All Reels</a></li><li><a href="/sources/">Sources</a></li></ul></div>
<div><h3>Follow</h3><ul><li><a href="{INSTAGRAM}" rel="me noopener" data-ch="instagram" data-where="footer">Instagram</a></li><li><a href="{YOUTUBE}" rel="me noopener" data-ch="youtube" data-where="footer">YouTube</a></li><li><a href="{FACEBOOK}" rel="me noopener" data-ch="facebook" data-where="footer">Facebook</a></li></ul></div>
<div><h3>About</h3><ul><li><a href="/about/">About us</a></li><li><a href="/editorial-standards/">Editorial standards</a></li><li><a href="/contact/">Contact</a></li><li><a href="/privacy/">Privacy</a></li><li><a href="/terms/">Terms</a></li></ul></div></div>
<p class="fine">© {dt.date.today().year} Borrowed Hindsight. Animated with our own cartoon characters, never real likenesses, and narrated with an AI voice. Every fact is checked against its sources. General education, not financial advice.</p></div></footer>
{FILTER_JS if 'id="grid"' in body else ''}</body></html>'''


FILTER_JS = '''<script>(function(){var g=document.getElementById('grid'),q=document.getElementById('q'),bs=[].slice.call(document.querySelectorAll('.filters button')),cat='all',
cards=[].slice.call(g.children),em=document.querySelector('.empty');function run(){var t=(q.value||'').toLowerCase(),n=0;cards.forEach(function(c){
var ok=(cat==='all'||c.dataset.cat===cat)&&(!t||c.textContent.toLowerCase().indexOf(t)>-1);c.hidden=!ok;if(ok)n++;});em.style.display=n?'none':'block';}
bs.forEach(function(b){b.addEventListener('click',function(){bs.forEach(function(x){x.setAttribute('aria-pressed','false')});b.setAttribute('aria-pressed','true');cat=b.dataset.cat;run();});});
q.addEventListener('input',run);})();</script>'''


def write(rel, content):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


def redirect(rel, target):
    """A forwarding page for an old URL (GitHub Pages cannot send real 301s). Not indexed; canonical points to the target."""
    t = target if target.startswith('http') else SITE + target
    write(rel, f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved | Borrowed Hindsight</title>'
               f'<link rel="canonical" href="{t}"><meta name="robots" content="noindex,follow"><meta http-equiv="refresh" content="0; url={target}"></head>'
               f'<body><p>This page has moved: <a href="{target}">{E(t)}</a></p></body></html>')


def poster(r, where='watch', chip=True):
    lang = ' lang="hi"' if r.get('lang') == 'hi' else ''
    c = f'<span class="chip">{E(CATS.get(r.get("cat"), ""))}</span>' if chip and CATS.get(r.get('cat')) else ''
    return (f'<a class="poster" href="{E(r["instagram"])}" rel="noopener" data-ch="instagram" data-where="{where}" data-cat="{E(r.get("cat", ""))}">'
            f'<img src="{E(r["thumb"])}" alt="" loading="lazy" width="540" height="960"><span class="play" aria-hidden="true"></span>'
            + (f'<span class="meta">{c}<h3 class="sr"{lang}>{E(r["title"])}</h3></span></a>' if r.get('cat') == 'series'   # the cover already carries its text
               else f'<span class="meta">{c}<h3{lang}>{E(r["title"])}</h3></span></a>'))


def fmt(iso):
    d = dt.date.fromisoformat(iso)
    return f'{d.day} {d.strftime("%b %Y")}'


def first_sentence(t):
    m = re.match(r'(.+?[.!?])(\s|$)', t)
    return m.group(1) if m else t


def build():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / 'assets', OUT / 'assets', ignore=shutil.ignore_patterns('covers', 'social'))
    (OUT / 'CNAME').write_text((ROOT / 'CNAME').read_text())
    (OUT / '.nojekyll').write_text('')

    # ---------- home ----------
    wall = [r for r in REELS if r.get('thumb')]
    cols = ''.join('<div class="col">' + ''.join(f'<img src="{E(r["thumb"])}" alt="" width="540" height="960" loading="lazy">' for r in (wall[i::3] * 2)[:12]) + '</div>' for i in range(3))
    seen, lessons = set(), []
    for r in REELS:
        if r.get('lesson') and r['lesson'] not in seen:
            seen.add(r['lesson']); lessons.append(r)
    lessons = lessons[:6]
    lcards = ''.join(f'<a class="lesson" href="/sources/#{E(r["id"])}"><span class="tag">borrowed hindsight</span>'
                     f'<q><span>{E(first_sentence(r["lesson"]))}</span></q><small>From: {E(r.get("story") or r["title"])}</small></a>' for r in lessons)
    n_hi = sum(1 for r in REELS if r.get('lang') == 'hi')
    n_src = sum(len(r.get('sources') or []) for r in REELS)
    home = f'''<main><section class="hero"><div class="wrap"><div>
<span class="eyebrow"><i></i>New Reels every week</span>
<h1>Real people. Real setbacks. <span class="hl">One lesson to borrow.</span></h1>
<p class="lead">True stories of people who started small, got rejected or failed first, told in 45-second animated Reels.</p>
{channel_buttons('home')}
<span class="note">every fact checked, every source listed ✓</span></div>
<div class="wall" aria-hidden="true">{cols}</div></div></section>
<section class="stats"><div class="wrap">
<div class="stat"><b>{len(REELS)}</b><span>Reels on our channels</span></div>
<div class="stat"><b>45 sec</b><span>is all each one takes</span></div>
<div class="stat"><b>{n_src}+</b><span>sources checked and listed</span></div>
<div class="stat"><b>{'English + हिंदी' if n_hi else 'English'}</b><span>and Hinglish</span></div></div></section>
<section class="sec"><div class="wrap"><div class="shead"><div><h2>Latest Reels</h2><p>Tap a story to watch it on Instagram.</p></div><a href="/watch/">See all →</a></div>
<div class="rail">{''.join(poster(r, 'home') for r in REELS[:12])}</div></div></section>
<section class="sec"><div class="wrap"><div class="shead"><div><h2>Lessons worth borrowing</h2><p>The one line each story leaves you with.</p></div><a href="/sources/">All lessons →</a></div>
<div class="lessons">{lcards}</div></div></section>
<section class="sec"><div class="wrap"><div class="series"><div><span class="eyebrow"><i></i>The series</span>
<h2>Borrowed Hindsight #NN</h2><p>A business story told as a mystery. A move that looked strange, or even loss-making, and won anyway. We keep the company's name hidden until the end, then hand you the lesson.</p>
<a class="btn sun" href="{INSTAGRAM}" rel="me noopener" data-ch="instagram" data-where="series">Watch the series</a></div>
<div class="paper" aria-hidden="true"><span class="lbl">BORROWED HINDSIGHT #01</span><p>Sabse sasta detergent <mark>₹13/kg</mark> ka tha. Usne <mark>₹3/kg</mark> mein becha… phir bhi India ka No. 1.</p><span class="stamp">KAISE?</span></div></div></div></section>
<section class="sec"><div class="wrap"><div class="shead"><div><h2>How every Reel is made</h2></div></div><div class="steps">
<div class="step"><b>One true story</b><span>From business, sport, science or everyday life, with a lesson anyone can use.</span></div>
<div class="step"><b>Every fact checked</b><span>Each number, date and quote in at least two independent sources.</span></div>
<div class="step"><b>Our own cartoons</b><span>Animated characters, never real likenesses, narrated in English or Hinglish.</span></div>
<div class="step"><b>Sources shown</b><span>Listed for every Reel on our <a href="/sources/">Sources page</a>.</span></div></div>
<div class="cta"><h2>Borrow a lesson every week.</h2><p>Follow us on the app you already use. New Reels go out in the late morning, India time.</p>{channel_buttons('cta')}</div></div></section></main>'''
    write('index.html', page('Borrowed Hindsight: true stories in 45-second Reels',
                             'True, sourced stories of people who started small or failed first, told in short animated Reels on Instagram, YouTube and Facebook. One lesson to borrow from each.',
                             home, '/', cur='/', ld=[{'@context': 'https://schema.org', **ORG}, {'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Borrowed Hindsight', 'url': SITE + '/'}]))

    # ---------- watch ----------
    used = [c for c in CATS if any(r.get('cat') == c for r in REELS)]
    chips = '<button type="button" data-cat="all" aria-pressed="true">All</button>' + ''.join(f'<button type="button" data-cat="{c}" aria-pressed="false">{E(CATS[c])}</button>' for c in used)
    watch = (f'<main class="wrap"><header class="phead"><h1>Watch every Reel</h1><p>{len(REELS)} true stories, newest first. Tap one to watch it on Instagram.</p>{channel_buttons("watch")}</header>'
             f'<div class="filters" role="group" aria-label="Filter Reels">{chips}<input id="q" type="search" placeholder="Search a name or company" aria-label="Search Reels"></div>'
             f'<p class="empty">No Reel matches that yet.</p><div class="grid" id="grid">{"".join(poster(r, "watch") for r in REELS)}</div></main>')
    write('watch/index.html', page('All Borrowed Hindsight Reels', 'Every Borrowed Hindsight Reel, newest first: true stories of setbacks and small starts, each with one lesson to borrow.', watch, '/watch/', cur='/watch/'))

    # ---------- sources ----------
    rows = ''
    for r in REELS:
        if not (r.get('sources') or r.get('source_text')): continue
        lang = ' lang="hi"' if r.get('lang') == 'hi' else ''
        items = ''.join(f'<li><a href="{E(u)}" rel="noopener">{E(t)}</a></li>' for t, u in r.get('sources') or [])
        if r.get('source_text'): items += f'<li{lang}>{E(r["source_text"])}</li>'
        lesson = f'<p class="lsn">{E(r["lesson"])}</p>' if r.get('lesson') else ''
        if r.get('source_note'): items += f'<li><b>Note:</b> {E(r["source_note"])}</li>'
        watch_links = ' · '.join(f'<a href="{E(r[k])}" rel="noopener" data-ch="{k}" data-where="sources">{n}</a>'
                                 for k, n in (('instagram', 'Instagram'), ('youtube', 'YouTube'), ('facebook', 'Facebook')) if r.get(k))
        rows += (f'<section class="src" id="{E(r["id"])}"><a href="{E(r["instagram"])}" rel="noopener" data-ch="instagram" data-where="sources"><img src="{E(r["thumb"])}" alt="" loading="lazy" width="84" height="150"></a>'
                 f'<div><h2{lang}>{E(r.get("story") or r["title"])}</h2><p class="when"><time datetime="{r["date"]}">{fmt(r["date"])}</time> · Watch on {watch_links}</p>'
                 f'{lesson}<ul>{items}</ul></div></section>')
    sources = ('<main class="read"><h1>Sources</h1><p class="lead">The sources behind each Reel, newest first. We check every number, date and quote in at least two independent sources, '
               f'and say so when good sources disagree. Spotted a mistake? Email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>{rows}</main>')
    write('sources/index.html', page('Sources for every Reel | Borrowed Hindsight', 'The sources we used for each Borrowed Hindsight Reel, with links, and where sources disagree.', sources, '/sources/', cur='/sources/'))

    # ---------- about / contact / editorial ----------
    about = f'''<h1>About Borrowed Hindsight</h1>
<p class="lead">We make short animated Reels about real people who started small, got rejected or failed first, and what we can borrow from how they kept going.</p>
<h2>Why we do it</h2><p>Hindsight usually comes too late to help the person who earns it. Borrowed hindsight is the idea that we can learn it early, from other people's true stories. Each Reel ends with one practical lesson you can use.</p>
<h2>Where to watch</h2><p>We post on Instagram, YouTube and Facebook. New Reels go out every week, in the late morning India time. The series <b>Borrowed Hindsight #NN</b> tells a business story as a mystery: a strange or loss-making move, how it still won, and the lesson.</p>{channel_buttons('about')}
<h2>How we make them</h2><ul><li>Every number, date and quote is checked in at least two independent sources, listed on our <a href="/sources/">Sources page</a>.</li>
<li>The characters are our own cartoons, never real likenesses or photos of real people. We don't use company logos.</li>
<li>The narration uses an AI voice. People choose every story and check every fact before it goes out.</li></ul>
<h2>Who we are</h2><p>Borrowed Hindsight is run by {BYLINE}, an accounting professional in New Delhi, India. Write to us at <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>'''
    write('about/index.html', page('About Borrowed Hindsight', 'Who makes Borrowed Hindsight, why, where to watch our Reels and how every story is checked.',
                                   f'<main class="read">{about}</main>', '/about/', ld=[{'@context': 'https://schema.org', '@type': 'AboutPage', 'url': SITE + '/about/', 'about': ORG}]))
    contact = f'''<h1>Contact</h1><p class="lead">Email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>. We read every message.</p>
<ul><li><b>Suggest a story:</b> a true story of someone who started small or failed first, with a source if you have one.</li>
<li><b>Report a mistake:</b> tell us the Reel and what's wrong; we check and correct it on the <a href="/sources/">Sources page</a>.</li>
<li><b>Privacy requests:</b> see our <a href="/privacy/">privacy policy</a>.</li></ul>'''
    write('contact/index.html', page('Contact Borrowed Hindsight', 'How to reach Borrowed Hindsight: story suggestions, corrections and privacy requests.',
                                     f'<main class="read">{contact}</main>', '/contact/'))
    ed = f'''<h1>Editorial standards</h1><p class="lead">Every story is true, every number is checked, and every source is shown.</p>
<h2>What we make</h2><p>Short animated Reels about real people and companies that started small or faced setbacks, each ending with one practical lesson. No political or religious content, nothing that mocks people or groups, no tragedy for entertainment, and no personal financial, investment, legal or career advice.</p>
<h2>How we check facts</h2><ul><li>Primary and reputable sources: official and company records, major newspapers and magazines, books and official statistics.</li>
<li>Every number, date and claim in at least two independent sources. When good sources disagree, we say so in the caption and on the Sources page.</li>
<li>We only quote people when a reputable source published the quote. We never invent dialogue.</li></ul>
<h2>How we use AI</h2><p>AI tools help us research, animate and narrate. People choose every story and check every fact before publishing. Our characters are our own cartoons; we never create fake images of real people.</p>
<h2 id="corrections">Corrections</h2><p>If we get something wrong, we fix it and note it on the <a href="/sources/">Sources page</a>. Report an error to <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>'''
    write('editorial-standards/index.html', page('Editorial standards | Borrowed Hindsight', 'How Borrowed Hindsight checks facts, uses AI and corrects mistakes.',
                                                 f'<main class="read">{ed}</main>', '/editorial-standards/'))
    site_data = ('<p>We do not ask visitors for personal information and show no ads. <b>Analytics.</b> We use Google Analytics to count visits and see which channel links people use. '
                 'It uses cookies and collects data such as pages viewed, approximate location, device and browser; we see only aggregate reports. '
                 'You can opt out with the <a href="https://tools.google.com/dlpage/gaoptout">Google Analytics opt-out add-on</a>.</p>')
    for name, title in (('privacy', 'Privacy policy'), ('terms', 'Terms of use')):
        body = (ROOT / f'{name}.html').read_text().replace('<!--SITE-DATA-->', site_data)
        write(f'{name}/index.html', page(f'{title} | Borrowed Hindsight', f'{title} for borrowedhindsight.org and the Borrowed Hindsight channels.',
                                         f'<main class="read">{body}</main>', f'/{name}/'))
    write('404.html', page('Page not found | Borrowed Hindsight', 'Page not found',
                           f'<main class="wrap"><header class="phead"><h1>That page has moved on.</h1><p>Our stories now live as short Reels. Start with the latest ones.</p>'
                           f'<div class="btns"><a class="btn sun" href="/watch/">Watch the Reels</a><a class="btn ghost" href="/">Home</a></div></header>'
                           f'<div class="grid">{"".join(poster(r, "404") for r in REELS[:6])}</div></main>', noindex=True))

    # ---------- old URLs keep working ----------
    by_slug = {}
    for r in REELS:
        if r.get('slug_old'): by_slug[r['slug_old']] = r
    for s in STORIES:
        r = by_slug.get(s['slug'])
        redirect(f'stories/{s["slug"]}/index.html', f'/sources/#{r["id"]}' if r else '/')
    for old in ('stories', 'search', 'tools', 'author/manisha-aggarwal', 'tools/rupee-inflation-calculator', 'tools/cagr-calculator', 'tools/goal-sip-planner',
                'tools/child-education-planner', 'tools/retirement-planner', 'tools/child-marriage-planner', 'tools/home-down-payment-planner',
                'category/zero-to-empire', 'category/small-start-big-result', 'category/rejected-then-won', 'category/late-starter', 'category/comeback',
                'category/human-limits', 'category/big-decisions', 'category/lists'):
        redirect(f'{old}/index.html', '/watch/' if old.startswith(('stories', 'category')) else '/')
    for n in range(2, 6):
        redirect(f'stories/page/{n}/index.html', '/watch/')

    # ---------- machine-readable ----------
    urls = [('/', TODAY), ('/watch/', REELS[0]['date'] if REELS else TODAY), ('/sources/', REELS[0]['date'] if REELS else TODAY),
            ('/about/', None), ('/contact/', None), ('/editorial-standards/', None), ('/privacy/', None), ('/terms/', None)]
    write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + ''.join(f'<url><loc>{SITE}{u}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>' for u, d in urls) + '</urlset>\n')
    write('robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    llms = ['# Borrowed Hindsight', '', '> True, sourced stories of people who started small or failed first, told as 45-second animated Reels on Instagram, YouTube and Facebook. Each ends with one lesson to borrow.', '',
            f'- [Watch all Reels]({SITE}/watch/)', f'- [Sources for every Reel]({SITE}/sources/)', f'- [About]({SITE}/about/)', f'- [Editorial standards]({SITE}/editorial-standards/)', '',
            '## Recent Reels', ''] + [f'- {r["title"]} ({r["date"]}): {r["instagram"]}' for r in REELS[:20]]
    write('llms.txt', '\n'.join(llms) + '\n')
    print(f'built {len(REELS)} reels, {len(STORIES)} old story URLs forwarded')


if __name__ == '__main__':
    build()
