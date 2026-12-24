# Graphify evaluation

**Verdict: conditional adopt, for one narrow use. Otherwise stay on `rg` and source reading.**

- Use the local graph (`extract --code-only`, base install, `GRAPHIFY_BACKEND=none`) for symbol lookups with `callers`, `callees`, `chain` and `explain`. It suits statically typed code of roughly 50k lines or more, especially where method names repeat across types.
- Do not adopt it as the default first step for every code question. Over six tasks it returned the same number of bytes as direct reading, took more steps, and missed one item that direct reading found.
- Do not rely on incremental refresh. It loses call edges without a warning. Run `graphify update --force`, which takes about as long as a cold build.

| | Pin |
|---|---|
| Graphify 0.9.133 | https://github.com/Graphify-Labs/graphify at `93060102f482ff4c757344187fe51b0192bdc3ad` |
| Target 1: sqlite-utils, Python CLI, 13k non-test lines | https://github.com/simonw/sqlite-utils at `ede1f8ff4d8b0c3de3559bebe92ee57c2d2bc564` |
| Target 2: miniflux, Go service, 47k non-test lines (95k with tests) | https://github.com/miniflux/v2 at `95c80627c8223e526bdfac4b00aea5a86f2342d4` |

## Outbound privacy and security

Method: source reading, then runs with a scrubbed environment, a throwaway `HOME`, an OS sandbox that denies network, and a Python audit hook that logs every connection attempt. LLM payloads were captured with a mock server on 127.0.0.1 and a fake `claude` binary. No real provider was contacted.

| Mode | What leaves the machine | Evidence |
|---|---|---|
| `extract --code-only`, base install | **Nothing.** 0 socket events in 6 cold runs with network denied. Only local `git` is started. | Measured |
| The same command with the `openai`, `gemini` or `kimi` extra | A tokenizer download from `openaipublic.blob.core.windows.net`, attempted at import even with `--code-only`. No repository content. Works offline. | Measured with `openai`; `graphify/graphify/llm.py:66` |
| `extract` on a repository with docs, API key set | **Full text of docs, PDFs and images**, with file paths. The provider is chosen from whichever key is set. On sqlite-utils: 14 doc files, 511 KB in 3 requests. Source code files are not sent. Text shaped like a credential is redacted. | Docs measured; PDFs, images and redaction from source: `graphify/graphify/llm.py:697`, `graphify/graphify/llm.py:3778` |
| `extract` on a repository with docs, no key | Nothing. It stops with an error and suggests `--code-only`. | Measured |
| `cluster-only` or `label`, **no API key, `claude` on PATH** | **Symbol names and docstring fragments** (up to 12 per community) go to `claude -p`. The first request was 25 KB. It prints a notice and does not ask. | Measured; `graphify/graphify/llm.py:4166` |
| `cluster-only` with `GRAPHIFY_BACKEND=none` or `--no-label` | Nothing. 0 bytes reached the fake `claude`. | Measured |
| `/graphify` skill inside an assistant | Docs and images go through the assistant's own model. | Upstream README, not run |
| `add`, `clone`, `prs`, `export neo4j/falkordb --push`, `--postgres` | Network use you ask for by running the command. | Source only |
| Opening `graph.html` | The browser loads vis-network from unpkg.com, with an integrity hash. | `graphify/graphify/exporters/html.py:931` |

- **The first build is private, but the next step it recommends may not be.** `extract` ends by telling the user to run `cluster-only`, which is the command with the `claude -p` fallback. Set `GRAPHIFY_BACKEND=none` globally.
- No telemetry code was found.
- The README says queries are logged to `~/.cache` by default. The code logs only when asked to: `graphify/graphify/querylog.py:20`.
- After an upgrade, any CLI call rewrites previously installed Graphify skill files in the home directory (`graphify/graphify/__main__.py:266`). `GRAPHIFY_NO_AUTO_REFRESH=1` stops this.

**Files read:** source by extension (`graphify/graphify/detect.py:48`), skipping `.gitignore`d files and names that look sensitive. `--code-only` also skips `.md`, `.rst`, `.txt`, `.html`, PDFs and images. That left out 14 files in sqlite-utils and 83 in miniflux, including all HTML templates.

**Files written:** `graphify-out/` in the target, or under `--out`.

## Setup, disk, indexing and refresh

Install: `uv pip install` from the pinned commit. 31 packages, 118 MB environment (51 packages and 152 MB with `openai`).

| `extract . --code-only` | sqlite-utils | miniflux |
|---|---|---|
| Files indexed | 85 | 579 |
| Nodes / edges | 2,313 / 6,071 | 4,963 / 25,967 |
| Cold build, 3 runs | 6.4, 3.3, 3.4 s | 4.7, 4.5, 4.3 s |
| Peak memory, all processes | 513 MB | 1,102 MB |
| `graph.json` / whole output | 2.5 MB / 7 MB | 8.9 MB / 25 MB |

**Refresh on a disposable miniflux branch.** Each refreshed graph is compared with a cold build of the same tree. An unchanged tree gave zero differences, so the losses below are not random variation. Edge counts were identical in three runs. The times below come from the last run, while other work was loading the machine; two earlier runs took 3.1 to 5.4 s for the changed steps, but their logs were overwritten. Treat these times as upper bounds.

| Step (cumulative) | `extract` time | Edges lost | `update` time | Edges lost |
|---|---|---|---|---|
| No change | 3.0 s | 0 | 1.5 s | 0 |
| Rename a method (2 files), add 1 module | 3.8 s | 97 | 3.9 s | 210 |
| Delete 2 modules | 6.9 s | 526 | 7.5 s | 1,401 |
| Restore the original tree exactly | 3.5 s | 526 | 6.0 s | **1,445 of 26,274** |
| `update --force` | | | 4.3 s | **0** |

- **Ghost symbols: none.** Renamed and deleted functions left the graph correctly. The 55 leftover nodes are package and type placeholders.
- **Lost edges: yes, with no warning.** 327 of the 1,445 are call edges. The same loss appears when the sequence is run as a user would, inside the repository (`audit/evidence/stale-query.txt`). With the source tree back to its original state, `chain discoverSubscriptionsHandler WithTimeout` answers "no call path", although the call is direct (`miniflux/internal/api/subscription_handlers.go:38`). `callers WithTimeout` drops that caller and two more: `miniflux/internal/googlereader/handler.go:348` and `miniflux/internal/ui/subscription_submit.go:60`. Its `rg` fallback still prints those call lines, among 17 unverified text matches. `chain` has no fallback.
- Cold builds in the same run took 5.8 to 8.2 s, so incremental refresh saves only a few seconds at this size.

## Head-to-head on six tasks

Both methods could read source to verify. "Graph only" is the recall from graph edges alone, before Graphify's built-in `rg` fallback and before reading source.

| Task | Steps D / G | Context bytes D / G | Command time D / G | Missed D / G | False leads D / G | Graph only |
|---|---|---|---|---|---|---|
| T1Q1 `upsert` to SQL | 5 / 8 | 21,995 / 20,189 | 0.09 / 1.23 s | 0 / 0 | 0 / 4 | 50% |
| T1Q2 `PrimaryKeyRequired` path | 3 / 5 | 6,534 / 6,146 | 0.04 / 1.42 s | 0 / 0 | 0 / 0 | 100% |
| T1Q3 `rows_from_file` impact | 2 / 5 | 10,646 / 9,726 | 0.04 / 1.38 s | 0 / 0 | 3 / 0 | 100% |
| T2Q1 feed refresh endpoint | 4 / 8 | 10,746 / 19,963 | 0.10 / 3.90 s | 0 / 0 | 0 / 0 | 92% |
| T2Q2 error-limit setting | 3 / 6 | 12,514 / 9,848 | 0.10 / 3.17 s | 0 / **1** | 0 / 0 | **18%** |
| T2Q3 `UserByID` impact, 70 files | 1 / 1 | 7,632 / 5,148 | 0.03 / 0.38 s | 0 / 0 | 3 / 1 | 97% |
| **Total** | **18 / 33** | **70,067 / 71,020** (17.5k / 17.8k tokens) | **0.4 / 11.5 s** | **0 / 1** | **6 / 5** | |

D = direct source, G = Graphify. Tokens are bytes / 4. No final answer contained a wrong item, because source reading removed the false leads.

- **Command choice decides the cost.** Leaving out steps that turned out to be unnecessary, Graphify needs 41 KB and direct reading 68 KB. That is a best case picked with hindsight. `query`, the command upstream leads with, was the worst step both times: about 5 KB each, showing 58 of 1,642 and 53 of 702 nodes.
- **Instruction overhead is not in the table.** The `/graphify` skill file adds 52 KB (about 13k tokens) when invoked. The always-on block adds 1.7 KB.

### Where Graphify helped

- **T1Q2.** One `explain PrimaryKeyRequired` call (1.2 KB) returned the definition, all four raise sites and the `except` clause at `sqlite-utils/sqlite_utils/cli.py:1184`.
- **T2Q3.** The name `UserByID` exists on both the storage layer and the API client (`miniflux/client/client.go:159`). Graph edges found 68 of the 70 files with no false hits, and also named each calling function. Plain `rg 'UserByID\('` returned 3 wrong files, though `rg 'store\.UserByID\('` matches the compiler's list exactly.

### Where Graphify missed edges

- **Wrong path, stated with confidence (T1Q1).** `chain upsert Database.execute` returned `_rows_from_code → rows → query → attach → execute`. The step at `sqlite-utils/sqlite_utils/cli.py:3692` calls a local variable named `rows`; Graphify linked it to the unrelated `rows` command. The real path goes through the nested function call at `sqlite-utils/sqlite_utils/cli.py:1367` and `db.table(table).insert_all(` at `sqlite-utils/sqlite_utils/cli.py:1181`. Neither is in the graph.
- **Calls through a package variable (T2Q2).** miniflux reads settings as `config.Opts.X()` on 223 production lines, for example `miniflux/internal/storage/feed.go:122`. The graph has **no** call edge for any of them. Every consumer in this task came from the `rg` fallback.
- **Templates (T2Q2).** The badge at `miniflux/internal/template/templates/common/layout.html:81` was missed, because HTML is not in a code-only graph.

## Recommendation

| Situation | Use |
|---|---|
| Typed code, about 50k+ lines, many lookups in one session, ambiguous method names | Graphify `callers`, `callees`, `chain`, `explain`, then verify in source |
| Tracing an exception or type to its raise and handling sites | Graphify `explain` |
| Repository under about 20k lines | `rg` |
| Distinctive names, settings, environment variables, SQL, routes, templates, docs | `rg` |
| Python with fluent or untyped receivers and nested functions | `rg`; treat `chain` as a hint only |
| Final list of files for a signature change | The compiler or type checker, then `rg` |
| Active branch work with frequent switches | `rg`, or `graphify update --force` before each use |

The size thresholds are judgment from two repositories, not measured cut-offs. If adopted: base install without LLM extras, `GRAPHIFY_BACKEND=none`, `--code-only`, `rg` on PATH, no git hook (not tested, but it also re-extracts only the changed files), and no rule that forces the graph first.

## Limits

- One run per task and method. The operator was one AI coding agent that ran both methods in the same session. Order alternated, but knowledge carried over from the first method to the second.
- Times are command time only, not thinking time, and the machine was shared with other work. Byte counts, edge counts and recall do not depend on load. Each Graphify call includes about 0.1 s of sandbox and Python startup.
- In T2Q2 one Graphify step queried the type `NavMetadata` instead of the method `GetNavMetadata`. The correct name would have led closer to the missed badge, but not to the template.
- T2Q3 ground truth comes from the Go compiler. The other five were verified by reading source.
- Not tested: quality of LLM-enriched graphs, MCP server, languages other than Python and Go, repositories above 100k lines.

Reproduce: `make setup graphs index refresh llm-audit`, then `make check`. Raw numbers are in `results.json`, commands in `tasks/trials/`.
