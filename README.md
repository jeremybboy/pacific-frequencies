# Pacific Frequencies

*A French musician’s exploration of West Coast house.*

Pacific Frequencies is an independent magazine on West Coast house and electronic music by Harold Al Souk / SoukSounds. Its cultural archive is rooted in Los Angeles and California. The [editor’s letter](site/editors-letter.html) introduces the West Coast house project. The research archive connects historical roots, contemporary records, artists, shops, instruments and places through traceable sources.

**[Visit Pacific Frequencies](https://jeremybboy.github.io/pacific-frequencies/)** · [Built homepage](site/index.html) (open from a local checkout). [Contextual interviews and listening data](content/reading-room.json) · [Source directory](data/sources.json). [Project status](PROJECT_STATE.md) · [Verification](docs/verification.md) · [Editorial guidelines](docs/editorial-guidelines.md) · [Media policy](docs/media-policy.md)

![Research leads are reviewed, classified and linked into a canonical archive that generates six editorial sections.](docs/assets/repository-overview.svg)

Research leads become published entries only when a specific source supports the relevant claim. Images, records and video retain publisher attribution and media rights metadata. A static build turns the structured archive into six readable editorial sections; unverified leads remain a separate backlog.

## Quick start

Python 3.10+; no package installation required for the core build.

```sh
python scripts/validate_content.py
python scripts/build_site.py
python -m unittest discover -s tests
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Visit <http://localhost:8000/> or open `site/index.html` directly. The build places listening guides, the research archive, the photo archive and articles beside the homepage. The archive puts interviews, recordings and videos alongside their related artists, shops, venues or sections. Publisher playback and externally hosted media require an internet connection. No login, service credentials or local database are needed.

## Local photo edition (private)

If the owner-supplied `private/field-photos.json` and `private/photos/` assets are available, run `python scripts/build_site.py --with-field-photos` and open `private/preview/index.html` or serve `private/preview/` on loopback port 8001. This standalone edition embeds the selected photographs for offline review. An optional `private/editorial-photos.json` can place supplied photos in the cover, features, and articles. The public build copies the 49 original stills and two supplied references listed in `content/public-photos.json` into the [photo archive](site/photos.html). Keep the entire `private/` directory out of Git and public hosting until the owner approves rights and captions.

## Content map

- `data/entities.json`, `data/relationships.json`, `data/sources.json`, `data/media.json`: canonical evidence records.
- `data/research-backlog.json`: every original intake lead, including unresolved names and extra instrument shops; not a factual directory.
- `content/`: stories, listening and reading routes, and the public photo manifest with captions and tags.
- `frontend/`: responsive styles and progressive enhancement.
- `scripts/`: validation, generation and optional external link diagnostics.
- `site/`: generated deliverable; rebuild instead of manually editing.
- `docs/`: editorial standards, rights guidance, architecture, the original brief and the visual overview.

The six sections are Culture, Music, People, Scenes, Sound Lab and Field Notes. Media, Watch, the Reading Room and sources are cross-cutting collections, not extra editorial pillars. The current collection contains 65 entries, 86 source records, 45 documented relationships, 69 annotated reading-room links, 20 public-source media references and 180 research leads.

## Publication status

The Pages workflow validates pull requests and publishes the reviewed static edition after a push to protected `main`. Supplied photographs require separate, per-image publication approval.

See [contribution](CONTRIBUTING.md), [security](SECURITY.md), [code of conduct](CODE_OF_CONDUCT.md), [rights](docs/media-policy.md) and [agent instructions](AGENTS.md). Third-party materials retain their own rights. No blanket open-content license is assumed.
