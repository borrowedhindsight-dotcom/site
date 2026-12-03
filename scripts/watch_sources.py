"""Twice-daily check of official sources for new tax and business notices (run by .github/workflows/notice-watch.yml).

It never publishes anything. It compares what each source lists now with compliance/seen.json, and writes any new items
to new_items.md (the workflow opens a GitHub issue with it) and adds them to seen.json. A source that can't be read is
listed in the report rather than stopping the run.

  python3 scripts/watch_sources.py            check and update seen.json
  python3 scripts/watch_sources.py --seed     mark everything listed now as seen (first run), no report
"""
import json, re, sys, html, pathlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEEN = ROOT / 'compliance' / 'seen.json'
REPORT = ROOT / 'new_items.md'
UA = {'User-Agent': 'Mozilla/5.0 (compatible; notice-watch/1.0)'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
        return r.read().decode('utf-8', 'replace')


def gst():
    for x in json.loads(get('https://www.gst.gov.in/fomessage/newsupdates'))['data']:
        yield f'gst:{x["id"]}', x['date'], x['title'].strip(), f'https://www.gst.gov.in/newsandupdates/read/{x["id"]}'


def income_tax():
    t = get('https://www.incometax.gov.in/iec/foportal/latest-news')
    t = re.sub(r'(?s)<script.*?</script>|<style.*?</style>', '', t)
    txt = html.unescape(re.sub(r'<[^>]+>', '\n', t))
    lines = [l.strip() for l in txt.split('\n') if l.strip()]
    for i, l in enumerate(lines):
        if re.fullmatch(r'\d{2}-[A-Z][a-z]{2}-\d{4}', l) and i + 1 < len(lines):
            item = lines[i + 1]
            yield 'it:' + re.sub(r'\W+', '', (l + item[:80]).lower()), l, item[:300], 'https://www.incometax.gov.in/iec/foportal/latest-news'


def rbi():
    root = ET.fromstring(get('https://www.rbi.org.in/pressreleases_rss.xml'))
    for it in root.iter('item'):
        link = (it.findtext('link') or '').strip()
        yield f'rbi:{link}', (it.findtext('pubDate') or '').strip()[:16], (it.findtext('title') or '').strip(), link


def cbic():
    # CBIC's tax information portal (notifications and circulars). Its certificate chain has failed in some places;
    # if it does, the report says so and the GST portal advisories above still cover most changes.
    t = get('https://taxinformation.cbic.gov.in/')
    for m in re.finditer(r'href="([^"]+\.pdf)"[^>]*>([^<]{10,200})<', t):
        yield f'cbic:{m.group(1)}', '', html.unescape(m.group(2)).strip(), urllib.parse.urljoin('https://taxinformation.cbic.gov.in/', m.group(1))


SOURCES = [('GST portal news and advisories', gst), ('Income Tax e-filing portal: latest news', income_tax),
           ('RBI press releases', rbi), ('CBIC tax information portal', cbic)]


def main():
    seed = '--seed' in sys.argv
    seen = set(json.loads(SEEN.read_text())) if SEEN.exists() else set()
    new, failed = [], []
    for name, fn in SOURCES:
        try:
            items = list(fn())
            if not items: failed.append((name, 'no items found (page layout may have changed)'))
            for key, date, title, url in items:
                if key not in seen:
                    seen.add(key)
                    if not seed and (name != 'RBI press releases' or re.search(r'(?i)customer|depositor|borrower|loan|msme|small|bank account|upi|kyc|repo', title)):
                        new.append((name, date, title, url))
        except Exception as e:  # keep going: one broken source must not hide the others
            failed.append((name, f'{type(e).__name__}: {str(e)[:150]}'))
    SEEN.write_text(json.dumps(sorted(seen), indent=0) + '\n')
    if seed:
        print(f'seeded {len(seen)} items; failed: {failed}'); return
    if new:
        lines = [f'{len(new)} new item(s) on the official sources. Reply with the ones to draft as "Notice in 1 minute" pages.', '']
        for name in dict.fromkeys(n for n, *_ in new):
            lines += [f'### {name}', ''] + [f'- [ ] {d} · [{t}]({u})' for n, d, t, u in new if n == name] + ['']
        if failed:
            lines += ['### Sources that could not be read this run', ''] + [f'- {n}: {e}' for n, e in failed]
        REPORT.write_text('\n'.join(lines) + '\n')
    print(f'{len(new)} new, {len(failed)} failed')


if __name__ == '__main__':
    main()
