# cryptodork

Generates dork queries (Google / Bing / DuckDuckGo / Brave / Startpage) for
crypto sites that expose **public** login, registration, or "connect wallet"
pages - exchanges, crypto gambling sites, non-custodial wallets, DeFi dApps.

It builds queries from documented search operators and hands you clickable URLs.
It does not crawl, scrape, log in, or probe anything. You open the links in a
normal browser and the search engine does the work under its own ToS.

## Run

```bash
python3 cryptodork.py                       # 1742 queries, too many, use flags
python3 cryptodork.py --list                # show niches / entries / templates

# crypto casinos with login pages, one clean query per pattern
python3 cryptodork.py -c gambling -e login --unique -n 20 --show-urls

# exchanges + gambling, registration pages, open them in the browser
python3 cryptodork.py -c exchange gambling -e register --unique --open

# connect-wallet entry points for wallets/DeFi
python3 cryptodork.py -c defi wallet -e wallet --unique

# restrict to one domain (in-scope recon for a pentest/bounty target)
python3 cryptodork.py --site example.com -e login register --unique

# your own seed phrase
python3 cryptodork.py -q '"sports betting" crypto' -e register -t entry+niche

# export
python3 cryptodork.py -c gambling -e login --unique --format csv -o casino-logins.csv
python3 cryptodork.py -c all -e all --unique --format json -o everything.json
```

## Flags

| Flag | Meaning |
| --- | --- |
| `-c/--categories` | `exchange` `gambling` `wallet` `defi` `any` |
| `-e/--entries` | `login` `register` `wallet` `auth` |
| `-t/--templates` | `entry+niche` `niche+entry` `both-entries` `brandy` |
| `-q/--niche` | custom quoted seed phrase, overrides categories |
| `--site` | prefix `site:domain`; without a scheme |
| `--unique` | collapse `inurl:login "crypto casino"` vs `"crypto casino" inurl:login` |
| `-n/--limit` | cap query count |
| `--no-noise-filter` | keep reddit/youtube/github/medium/etc |
| `--engine` | `google` (default), `bing`, `duckduckgo`, `brave`, `startpage` |
| `--show-urls` | print the encoded search URL per query |
| `--open` | open every URL in the default browser (careful with `-n`) |
| `--format` | `text`, `json`, `csv` |
| `-o/--out` | write to a file |

## Operators used

| Operator | Effect |
| --- | --- |
| `inurl:login`, `inurl:signup`, `inurl:"/account/register"` | URL path shapes for auth pages |
| `intitle:"create account"`, `intitle:"sign in"` | auth phrasing in the page title |
| `inurl:"/app"` + `"connect wallet"` | SPA/DEX surfaces gated behind wallet connect |
| `"provably fair"` | near-universal copy on crypto gambling sites |
| `-site:reddit.com ...` | strips aggregators/blogs that swamp these results |

Google has capped `inurl:`/`intitle:` at one instance per query for years, so
`both-entries` uses an `OR` group instead of stacking them — otherwise the
query silently degrades.

## Notes

- Google's 2024+ ranking aggressively rewrites `inurl:` matches and serves
  paraphrased results. If a query looks squishy, run it on Bing, Brave, or
  Startpage. DuckDuckGo respects operators best but caps at ~30 pages of results.
- The noise filter matters. Without it, half of the hits for `"crypto casino"` are
  Reddit threads and affiliate listicles pretending to be casinos.
- For verification of a candidate site, add `--site domain.tld` and look for
  `/login`, `/register`, `/dashboard`, and a wallet-connect bundle.
- Adding a niche is a one-liner: append a phrase list to `NICHES` and a pattern
  list to `ENTRY_POINTS`.
