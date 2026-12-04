# borrowedhindsight.org

Home of the Borrowed Hindsight channels (Instagram, YouTube, Facebook). Since 4 Dec 2026 the site publishes no articles:
Home, Watch (every Reel), Sources (the sources behind each Reel), About, Contact, Editorial standards, Privacy, Terms.

- `python3 build.py` writes `_site/`; the "Publish website" workflow deploys it to GitHub Pages.
- `reels.json`: one entry per posted Reel, newest first. Add new Reels by hand (id, date, title, instagram, thumb,
  sources or source_text; slug_old if it had a story page). Thumbnails live in `assets/reels/`.
- `stories.json` is still written by bh-publisher's nightly sync; it is only used to forward old /stories/ links.
- `archive/build_stories_and_tools.py`: the old generator (stories, calculators, SIP planners), kept for NoticeBrief.in.
