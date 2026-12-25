# graphify-benchmark

Does [Graphify](https://github.com/Graphify-Labs/graphify), which turns a repository into a graph of its symbols, help a coding agent to find its way in code? This is an offline audit and a small comparison with plain text search and reading.

**Verdict: useful for one narrow job, not as the default first step.** Everything is in [REPORT.md](REPORT.md).

| Six questions about two repositories | Text search and reading | Graphify |
| --- | --- | --- |
| Steps | 18 | 33 |
| Context read | 70,067 bytes | 71,020 bytes |
| Command time | 0.4 s | 11.5 s |
| Items missed | 0 | 1 |

- **It helped** with method names that repeat across types, and with tracing an exception to where it is raised and handled.
- **It missed** calls through a package variable, HTML templates, and call edges after an incremental refresh. `graphify update --force` repairs the last one.
- **Privacy:** `extract --code-only` with the base install sent nothing. `cluster-only` and `label` without an API key send symbol names and parts of docstrings to `claude` if it is installed; `GRAPHIFY_BACKEND=none` stops that.

## Tested versions

| Project | Language | Size without tests | Commit |
| --- | --- | --- | --- |
| Graphify 0.9.133 | | | `93060102f4` |
| [sqlite-utils](https://github.com/simonw/sqlite-utils) | Python | 13,000 lines | `ede1f8ff4d` |
| [miniflux](https://github.com/miniflux/v2) | Go | 47,000 lines | `95c80627c8` |

## Read this before you quote a number

One run per question and method, by one AI coding agent that used both methods in the same session. The numbers cannot be compared with [lsp-benchmark](https://github.com/RoTorEx/lsp-benchmark), which measures whole tickets with other tools.

## Repeat it

Needs macOS, `uv`, `rg` and Python 3. The audit runs in a sandbox without network and contacts no model provider; `make setup` downloads the pinned repositories.

```sh
make setup graphs index refresh llm-audit
make check
```

Questions are in [tasks/questions.json](tasks/questions.json), the commands of every trial in [tasks/trials](tasks/trials), raw numbers in [results.json](results.json).

MIT licensed. Short excerpts from the tested projects in `audit/evidence` and `tasks` stay under their own licenses.
