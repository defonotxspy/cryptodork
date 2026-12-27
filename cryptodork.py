# @official_xspyy on X
#!/usr/bin/env python3
"""
cryptodork -- build Google/Bing/DuckDuckGo dork queries for crypto sites that
expose public login / registration / "connect wallet" pages.

This only *composes search queries* from publicly documented search operators.
It never visits, scrapes, logs into, or probes anything. You click the URLs
yourself in a normal browser.

Intended for legitimate discovery work: market/competitive research, affiliate
program outreach, bug-bounty and pentest scope enumeration, brand monitoring.
Respect each search engine's ToS and robots policy, and only test sites you are
authorized to test.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.parse
from dataclasses import dataclass

# Entry-point patterns: where a site asks you to log in / sign up / connect.
ENTRY_POINTS = {
    "login": [
        "inurl:login",
        "inurl:signin",
        "inurl:sign-in",
        "inurl:log-in",
        'inurl:"/account/login"',
        'inurl:"/user/login"',
        'intitle:"log in"',
        'intitle:"sign in"',
    ],
    "register": [
        "inurl:register",
        "inurl:signup",
        "inurl:sign-up",
        'inurl:"/account/register"',
        'intitle:"create account"',
        'intitle:"sign up"',
    ],
    "wallet": [
        'inurl:"/app" "connect wallet"',
        '"connect wallet" inurl:app',
        'inurl:dashboard "connect wallet"',
        'intitle:"connect wallet"',
    ],
    "auth": [
        "inurl:auth",
        'inurl:"/oauth"',
        'inurl:"/connect"',
        'inurl:"/onboarding"',
    ],
}

# Niches the user cares about, expressed as quoted seed phrases.
NICHES = {
    "exchange": [
        '"crypto exchange"',
        '"buy bitcoin"',
        '"bitcoin exchange"',
        '"cryptocurrency exchange"',
        '"spot trading" crypto',
        '"futures trading" crypto',
    ],
    "gambling": [
        '"crypto casino"',
        '"bitcoin casino"',
        '"crypto gambling"',
        '"provably fair"',
        '"crypto sportsbook"',
        '"bitcoin betting"',
        '"crash game" crypto',
    ],
    "wallet": [
        '"non-custodial wallet"',
        '"defi wallet"',
        '"self-custody" wallet',
        '"web3 wallet"',
        '"seed phrase" wallet',  # legit product copy, not a phishing query
    ],
    "defi": [
        '"connect wallet" defi',
        '"yield farming" dapp',
        '"liquidity pool" dapp',
        '"staking" "connect wallet"',
        '"perpetual dex"',
    ],
    "any": [
        'crypto',
        'bitcoin',
        'blockchain',
    ],
}

# Dork shapes. {niche} = a niche phrase, {entry} = an entry-point pattern.
TEMPLATES = {
    "entry+niche": '{entry} {niche}',
    "niche+entry": '{niche} {entry}',
    "both-entries": '{entry} {niche} (inurl:login OR inurl:register OR inurl:signup)',
    "brandy": '{niche} ("sign in" OR "log in" OR "create account") inurl:app',
}

# Cuts the blog/aggregator noise that otherwise floods these queries.
NOISE_FILTER = (
    "-site:reddit.com -site:youtube.com -site:github.com "
    "-site:medium.com -site:linkedin.com -site:facebook.com "
    "-site:twitter.com -site:x.com"
)

ENGINES = {
    "google": "https://www.google.com/search?q={q}",
    "bing": "https://www.bing.com/search?q={q}",
    "duckduckgo": "https://duckduckgo.com/?q={q}",
    "brave": "https://search.brave.com/search?q={q}",
    "startpage": "https://www.startpage.com/sp/search?query={q}",
}


@dataclass(frozen=True)
class Dork:
    query: str
    category: str
    entry: str
    pattern: str
    niche: str

    def url(self, engine: str) -> str:
        return ENGINES[engine].format(q=urllib.parse.quote_plus(self.query))


# --------------------------------------------------------------------------- #
# Generation
# --------------------------------------------------------------------------- #

def generate(
    categories: list[str],
    entries: list[str],
    templates: list[str],
    niche: str,
    site: str | None,
    noise: bool,
    limit: int | None,
) -> list[Dork]:
    out: list[Dork] = []
    seen: set[str] = set()

    for cat in categories:
        phrases = [niche] if niche else NICHES[cat]
        for phrase in phrases:
            for entry_name in entries:
                for pattern in ENTRY_POINTS[entry_name]:
                    for tname in templates:
                        q = TEMPLATES[tname].format(entry=pattern, niche=phrase)
                        if site:
                            q = f"site:{site} {q}"
                        if noise:
                            q += " " + NOISE_FILTER
                        q = " ".join(q.split())
                        if q in seen:
                            continue
                        seen.add(q)
                        out.append(Dork(q, cat, entry_name, pattern, phrase))
                        if limit and len(out) >= limit:
                            return out
    return out


def fmt_text(dorks: list[Dork], engine: str, show_urls: bool) -> str:
    lines = []
    width = max((len(d.query) for d in dorks), default=0)
    for d in dorks:
        if show_urls:
            lines.append(f"[{d.category}/{d.entry}]\n  {d.query}\n  {d.url(engine)}\n")
        else:
            lines.append(f"{d.query:<{width}}  # {d.category}/{d.entry}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(
        prog="cryptodork",
        description="Generate dork queries for crypto sites with public "
                    "login/registration/connect-wallet pages.",
        epilog="Example: cryptodork -c gambling exchange -e login register "
               "--unique -n 12 --open",
    )
    p.add_argument("-c", "--categories", nargs="+",
                   choices=[*NICHES, "all"], default=["all"],
                   help="niches to target (default: all)")
    p.add_argument("-e", "--entries", nargs="+",
                   choices=[*ENTRY_POINTS, "all"], default=["all"],
                   help="entry-point type (default: all)")
    p.add_argument("-t", "--templates", nargs="+",
                   choices=[*TEMPLATES, "all"], default=["all"],
                   help="dork shapes (default: all)")
    p.add_argument("-q", "--niche", default="",
                   help='custom seed phrase, e.g. -q "\\"crypto casino\\""')
    p.add_argument("--site", default=None,
                   help="restrict to one domain, e.g. --site example.com")
    p.add_argument("--no-noise-filter", action="store_true",
                   help="keep reddit/youtube/github/etc in results")
    p.add_argument("-n", "--limit", type=int, default=None,
                   help="cap number of queries")
    p.add_argument("--unique", action="store_true",
                   help="de-duplicate near-identical queries (entry+niche vs niche+entry)")
    p.add_argument("--engine", default="google", choices=list(ENGINES))
    p.add_argument("--show-urls", action="store_true", help="print clickable URLs")
    p.add_argument("--format", default="text", choices=["text", "json", "csv"])
    p.add_argument("-o", "--out", default=None, help="write to file")
    p.add_argument("--open", dest="open_browser", action="store_true",
                   help="open the URLs in your default browser")
    p.add_argument("--list", action="store_true", help="list niches/entries/templates and exit")
    a = p.parse_args(argv)

    if a.list:
        for name, block in (("niches", NICHES), ("entries", ENTRY_POINTS),
                            ("templates", TEMPLATES)):
            print(f"\n{name}:")
            for k, v in block.items():
                first = v if isinstance(v, str) else v[0]
                print(f"  {k:<12} {first}")
        return 0

    cats = list(NICHES) if "all" in a.categories else a.categories
    entries = list(ENTRY_POINTS) if "all" in a.entries else a.entries
    tmpls = list(TEMPLATES) if "all" in a.templates else a.templates

    if a.niche and len(cats) > 1:
        cats = ["any"]

    dorks = generate(cats, entries, tmpls, a.niche.strip(), a.site,
                     not a.no_noise_filter, a.limit)

    # Near-duplicate collapse: same entry pattern + niche phrase, different order.
    if a.unique:
        key_seen: set[tuple[str, str]] = set()
        kept = []
        for d in dorks:
            k = (d.pattern, d.niche)
            if k in key_seen:
                continue
            key_seen.add(k)
            kept.append(d)
        dorks = kept
        if a.limit:
            dorks = dorks[: a.limit]

    text = (
        fmt_text(dorks, a.engine, a.show_urls) if a.format == "text"
        else json.dumps([{**d.__dict__, "url": d.url(a.engine)} for d in dorks],
                        indent=2) if a.format == "json"
        else (lambda: (
            "query,category,entry,niche,url\n"
            + "\n".join(
                ",".join(_csv(x) for x in (d.query, d.category, d.entry, d.niche,
                                           d.url(a.engine)))
                for d in dorks)
        ))()
    )

    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {len(dorks)} queries -> {a.out}", file=sys.stderr)
    else:
        print(text)

    if a.open_browser:
        import webbrowser
        for d in dorks:
            webbrowser.open(d.url(a.engine))

    print(f"\n{len(dorks)} queries ({a.engine}). Public pages only -- "
          f"no scraping, no login attempts, stay within engine ToS.",
          file=sys.stderr)
    return 0


def _csv(value: str) -> str:
    if any(c in value for c in ',"\n'):
        return '"' + value.replace('"', '""') + '"'
    return value


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
