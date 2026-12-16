# Changelog

All notable changes to Telosmith (formerly AEC). Versions follow [semantic versioning](https://semver.org/); before
1.0, a minor version may change command output or record fields (see "Stability" in README).

## [Unreleased]

### Fixed (security idle cycle, lane-rules §5)
- `aec hook install|uninstall` no longer loosens or replaces the settings file it edits. It kept writing through a
  fixed temp name (`settings.json.telosmith-tmp`, opened with a plain write, so a link planted there was followed)
  and renamed it over the file with the umask's mode, so a private 0600 `~/.claude/settings.json` (which can hold
  credentials under `env`) came back 0644, and a symlinked one (a dotfile manager's link) was replaced by a copy.
  It now writes a fresh `mkstemp` file, keeps the old file's mode, and edits a symlinked file at its target, as
  `edges.write_replacing` and `speckit._write` already did.

## [0.6.0] - 2026-12-15

Summary of what 0.6.0 adds over 0.5.0 (details in the sections below). When this entry was written, v0.5.0 had no
tag (the latest tag was v0.4.1); 0.6.0 is the release-readiness step chosen instead of tagging 0.5.0 late
(HO-AEC-20261215-G8WP).
- A per-repository `.aec/config.json` with `aec config show|check`, read by `init` and the commands whose records
  path is optional (DEC-256 item 1).
- New commands: `aec snippets show|check`, `aec agents show|write|check`, `aec skills new|check`, `aec manifest
  validate` (DEC-256 items 3, 4, 5 and 7), `aec pin-check`, and the draft user-level hook (`aec hook
  install|uninstall|print|verify|run`, DEC-223 proposed).
- The authority socket as a declared A2A card extension (`aec a2a card --authority-needs|accepts|grants`, checked
  by `aec a2a check`).
- `aec init` pins the generated CI job to a full commit SHA, keeps an existing pin file, and offers an opt-in
  one-line hook (`--hook-style line`).
- Security fixes to output writes and the generated hook; CI on Linux, macOS and Windows.
- Release process: `docs/RELEASING.md` now tags the release PR's exact merge commit, named by its full SHA.

### Changed (CI, HO-AEC-20261123-ER2R, DEC-270 (7))
- CI runs the tests on macOS and Windows (Python 3.12) as well as Linux (3.10-3.13). Each job writes its skipped
  tests, with their reasons, to the job summary, so what a platform doesn't run is stated by CI. The bash demo
  (`examples/without-spec-kit/run.sh`) now runs in CI on Linux and macOS; on Windows it is a named skip.
  
### Fixed (HO-AEC-20261124-HMM6, newcomer friction reported in #114)
- The install test (`tests/test_install.py`) skips with "needs internet: package index … unreachable" when a short
  probe can't reach the index pip would use, instead of failing offline. Under CI (`CI` set) it never skips for the
  network. `tools/preflight.py` prints such skips on their own summary line, so an offline first run reads
  "1 test skipped: needs internet", not a red test.

### Added (AEC-R-manifest-validate-impl@7, DEC-256 item 7 follow-up, first slice)
- `aec manifest validate FILE [--root DIR]` checks a tool manifest against `telosmith.manifest/1.0`
  (`AEC-D-manifest-schema@3`): exact keys in Telosmith-owned objects, every socket key in its empty form, version
  (newer minors refused by name), the card and its authority extension, version agreement, runtime values, list cache
  policy, credential-shaped values and host paths (reported by location, never by value), and with `--root` the skill
  folders (a symlink out of the repository fails). It never runs anything, and no problem or note repeats a
  credential-shaped value. `aec manifest build|check` come next.
- The example manifest drops its `_doc` key (an unknown key under the schema) and its skill description now equals the
  skill's `SKILL.md`, a drift the validator found.

### Added (AEC-R-agent-skills-impl@1, AEC-R-authority-socket-impl@1, DEC-256 item 5, third slice)
- `aec skills new NAME --description D` writes an Agent Skills folder (`SKILL.md`) and never overwrites; `aec skills
  check PATH...` checks skill folders against the Agent Skills specification (name rules and folder match, lengths,
  known fields), reading a documented YAML subset. Example skill: `examples/skills/telosmith-records/`. See
  `docs/integrations/agent-skills.md`.
- The authority socket (DEC-185) as a declared field: `aec a2a card --authority-needs|accepts|grants` (and
  `build_card(authority=...)`) adds an A2A extension to `capabilities.extensions`; `aec a2a check` checks it. The
  declaration is never required, never a grant, and names its protocol as undecided. See
  `docs/integrations/authority-socket.md`.

### Added (AEC-R-agents-md-impl@1, DEC-256 item 4)
- `aec agents show|write|check`: renders the governance part every Telosmith-based repository's AGENTS.md shares
  (read-first order, authority, records and ledgers, hard rules, run and drift, a glossary pointer) from the new
  `agents.*` keys of `.aec/config.json`, between two marker lines. `write` replaces only what lies between the markers
  and refuses a file without them unless `--append`; `check` exits 1 when the block is missing or stale. Symlinked
  targets are refused. See `docs/integrations/agents-md.md`.

### Added (AEC-R-snippets-render-impl@1, DEC-256 item 3)
- `aec snippets show hook|ci [--repo D] [--ref SHA]` prints the hook settings and CI job `aec init` writes, rendered
  from `.aec/config.json` (`init.hook_style`, `init.ci_name`) and the pin in `tools/aec_upstream.json`; offline.
  `aec snippets check` exits 1 when a committed copy under `.aec/snippets/` differs from a fresh render.
- `init.snippet_files` (default `true`, so `aec init` is unchanged): `false` writes no `.aec/snippets/` copies.
  See `docs/integrations/snippets.md`.

### Decided (AEC-D-manifest-schema@3, DEC-256 item 7; accepted by Zach 2026-11-22, no code yet)
- `docs/integrations/manifest.md`: a tool manifest schema, `telosmith.manifest/1.0`, as an envelope holding the MCP
  listings, the A2A Agent Card (or `null`), Agent Skills folders, the authority declaration and runtime facts.
  `runtime` holds `network` and `model_calls` (never, optional, required, unknown); no dependency list.
  Example: `examples/manifest/telosmith.manifest.json`.

### Changed (AEC-R-repo-config-impl@2, DEC-256 item 1, second slice)
- `records` in `.aec/config.json` is now read by the commands whose records path is optional: `aec source show|search`,
  `aec import-purpose` and `aec mcp` (ROOT's own file), and `aec speckit derive|drift` (the file found by discovery).
  An explicit `--records` still wins and the config is then not read. Without the key, every default is unchanged.
  `aec check RECORDS`, `impact`, `code-impact` and `append` still require their RECORDS argument.

### Added (AEC-R-repo-config-impl@1, DEC-256 item 1, first slice)
- `.aec/config.json`, one per repository (`AEC-D-repo-config@2`), read by `aec.config`. Without it nothing changes.
  Schema version 1 holds `records`, `init.ci_name` and `init.hook_style`; unknown keys, wrong types and paths outside
  the repository are errors, all reported at once. Explicit flags win over the file. `aec init` reads ROOT's own file;
  `aec config show` and `aec config check` print and validate it. See `docs/integrations/repo-config.md`.

### Changed (AEC-R-init-full-commit-pin@1)
- `aec init` with hooks pins the generated CI job (and the install lines in its next steps) to a full 40-character
  commit. A release tag or `main` is resolved with `git ls-remote`, an annotated tag to its commit; when no commit
  can be established (offline, no git, an unknown or ambiguous name, a missing object, or any id or tag that git does not confirm is a commit), init writes nothing and exits non-zero with
  the reason. `--no-hooks` needs no network. Before, it could write `@v0.x.y` or `@main`.

### Added (opt-in, AEC-D-braided-dcc@1 propagation D)
- `aec init --hook-style line` writes a one-line project hook: a launcher that calls `aec hook project`, the hook
  body now shipped in the package, so a fix to the body reaches every repository with a Telosmith upgrade instead
  of a settings edit per repository. Same steps and exit codes as the inline hook (side-by-side tests), plus
  messages for "no aec importable" and "aec too old for the line". `inline` stays the default: the line does not
  yet check that the local aec is the version CI pins, one of the gates in `docs/integrations/braided-dcc.md`.

### Added (AEC-R-init-line-pin-bootstrap@1, AEC-R-init-pin-preservation@1)
- `aec init --hook-style line` also writes `tools/aec_upstream.json` with the commit the CI snippet pins, so the
  `aec pin-check` (and the line hook, once its launcher has the pin gate from #92) find the pin they read. An existing file (or a symlink) there is kept, never
  overwritten; a symlinked `tools/` is never written through. The inline default and `--no-hooks` write no pin file.

### Added
- `aec pin-check [ROOT]`: exits 0 only when the installed aec (a pip install from git, PEP 610) equals the
  commit in `tools/aec_upstream.json`, and 1 with the reason otherwise: mismatch, a missing, symlinked or unreadable
  pin file, a pin that is not a full 40-character SHA, or an indeterminate local version (a source checkout or
  editable install never qualifies). Workflow files are not read (owner decision `AEC-D-pin-check-scope@1`). It is
  the check `AEC-R-hook-line-pin-gate@1` asks the one-line hook to enforce; wiring it into the line is a later PR.

### Added (draft, DEC-223 proposed design)
- `aec hook install|uninstall|print|verify` and `aec hook run`: a user-level Claude Code hook that runs the
  installed `aec` from its own environment (`-I`, from `/`, absolute interpreter), only in repos with
  `.aec/records.jsonl`, and refuses to run when `aec` was not loaded from that environment or its files no
  longer match pip's RECORD and the digest pinned at install. Claude Code merges hooks across settings levels,
  so this adds a check and does not disable a checkout's own hooks; see `docs/integrations/user-level-hook.md`.

### Security
- `aec edges -o`, `aec edges --legacy-csv` and `aec snapshot -o` now write a fresh file and rename it onto the
  destination, so a symlink a branch planted at `.aec/edges.jsonl` or `.aec/hook-before.jsonl` is replaced
  instead of written through (before, the project hook from `aec init` could overwrite any file the developer
  owns). Existing hook copies get this by upgrading aec, with no change to their text, but it covers only a
  symlink at the output file itself: with old hook text, a symlinked `.aec` directory still lets a branch
  replace or delete files named `edges.jsonl` or `hook-before.jsonl` in the link's target directory. The hook
  text from `aec init` now refuses to run when `.aec`, `records.jsonl` or either output is a symlink, which
  closes that case and protects it against an older installed aec; refresh the hook text to get it. `aec init`
  no longer creates a file at a dangling symlink's target.
  Same gap as the Codex security finding fixed in the user-level hook on #79.
- The Claude hook from `aec init` now starts Python from `/` (`aec() { ( cd / && python3 -m aec "$@" ); }`)
  and passes the project as absolute paths. Before, it ran `python3 -m aec` after `cd`-ing into the checkout,
  so a branch adding `aec.py`, `runpy.py` or any module Python imports at startup could run as the developer
  (found by Codex security reviews on eraevous/crank-mem-eval#7). Works on every supported Python. If
  refreshing edges fails, the hook now skips the records check instead of using stale edges. Repositories
  that copied the old hook need the new one; `tests/test_hook_safe_path.py` plants shadow modules and checks
  none runs.
- Inside that launcher, PYTHONPATH entries that resolve into the checkout (including through symlinks) are
  dropped before `aec` starts, so an inherited absolute entry can't bring a branch's `aec.py` back; entries
  outside the checkout are kept, and relative entries now resolve from `/`. A relative `RELAYKIT_RECORDS` is
  anchored to the project, as it was when the hook ran there. (Copilot review on #77.)
- Relative PYTHONPATH entries in that launcher are resolved against the project, as they were when the hook
  ran there, and passed to `aec` as absolute paths. Before, they resolved from `/`, so a sibling checkout such as
  `PYTHONPATH=../Telosmith/src` stopped importing and the hook skipped every check (Codex on Fathom#49, Today#7,
  MtG#46). A relative entry that lands inside the checkout (`.`, `src`) is still dropped, and so is any entry
  that is an ancestor of the checkout (which would make a checkout named `aec/` importable as `aec`) or whose
  resolved path contains the path separator (a symlinked `src` pointing at `/x:<checkout>/payload`); Copilot on
  #87. The ancestor case also applied to absolute entries before this change. New hook text, so a new
  fingerprint: repositories pinning the hook need the refreshed snippet.

### Records
- Telosmith's own purpose is now `AEC-P0@3` (Kate's wording, anchored to DEC-116); the requirements that served
  `AEC-P0@1` were re-pinned to it, and AGENTS.md names it. Earlier versions stay in the history.

### Added
- Optional record fields `authored_by` (an actor such as `claude:aec`) and `author_role` (`owner`, `independent`,
  `implementer`), shape-checked by `check`, for testing whether independently written records catch more drift.

### Changed
- `check` output: a finding whose verdict turns on a threshold ends with `[threshold: ...; measured: ...]`
  (observed and prospective tiers, outcome sufficiency, superseded references). The rest of the line is unchanged;
  findings with no threshold look as before.

### Added (development)
- `tools/preflight.py` runs locally what CI gates on (unit tests, record touch, the records check, example and
  adoption checks, ruff when installed) and summarises; AGENTS.md asks agents to pass it before opening or marking a
  pull request ready.
### Documentation
- `docs/enforcement-audit.md`: for each rule in AGENTS.md, the mechanism that enforces it (test, CI step, hook,
  `check`) or a label (partial, procedural, advisory), with five gaps listed for a decision. No rule changes.
- `docs/review-vocabulary.md`: five names reviewers tag findings with (ghost-tool, reflexive-fabrication,
  metaphor-literal-swap, simulated-precision, clean-lie), with no scores, used only on PRs that touch a contract, a
  check or authority.
- `docs/review-vocabulary.md`: a proposed, not yet adopted, expansion into six hallucination families with
  cross-cutting patterns, per-finding context fields, a migration table (the five tags keep their names), flagged
  cases with benign controls, and a prose proposal for evidence at review gates. Scope and cost cap unchanged.
- Rule 7 in `docs/reasoning-vocabulary.md`: authority does not compose; an authority record that cites another gains
  none of its scope. Already true of `check` and `impact`; `tests/test_no_transitive_authority.py` pins it.
- `docs/gates.md`: a register of every state transition and pass/fail point (evaluator, threshold, what it
  protects, reversibility), with four findings it surfaced, among them that a committed record can be changed by a
  plain append without `check` noticing (F1). Nothing in the code changes.

### Added (adoption friction from the DEC-095 pilots, 2026-11-05)
- `aec init --purpose TEXT` writes the purpose `P0@1` with your text instead of the TODO stub (still
  provisional), and `--purpose-anchor PATH#LOCATOR` cites a file in the repository for it: hashed and checked
  when init runs, and nothing is written if it does not resolve.
- `aec init` writes the Claude Code hook and CI snippets only when the repository has Python code (code-impact
  has nothing to report otherwise) and says so; `--hooks` writes them anyway, `--no-hooks` skips them.
- `aec append RECORDS JSON|-` appends one record and computes its anchors: `--anchor` / `--rationale-anchor`
  `[ALIAS=]PATH#LOCATOR` hash the file, check the locator resolves, and add `prefix_bytes` for files declared
  append-only. It refuses (exit 1, nothing written) an `id@version` that exists or a record that adds a `check`
  error; it never edits a line and repairs a missing final newline instead of joining lines.
- `aec anchor [ALIAS=]PATH#LOCATOR [--rationale]` prints a checked anchor as JSON, for records written by hand.
- `aec init --ci-name NAME` names the CI workflow, its job and its file (`.aec/snippets/NAME-ci.yml`, to copy to
  `.github/workflows/NAME.yml`); the default stays `aec`.
- docs/reference/source-anchors.md: in a repository others clone, cite an outside decision (such as a private
  ledger) as text only, not as a hashed anchor.

### Changed (lifecycle gaps from a docs builder's no-Spec-Kit run, 2026-11-04)
- `check` warns `superseded-reference` when the latest version of a record references an older version of
  another record (`C-1@1` depends on `R-1@1` while `R-1@2` exists). A warning, never an error: the old
  version may be meant. `supersedes`, references to a record's own id and superseded referrers are not judged,
  nor are evidence and decisions: they are history by nature, pinned to the version that existed when they
  were observed or made.
- `code-impact` reports such a record as a pointer when the change reaches the newer version
  (`structural: C-1@1 references superseded R-1@1; R-1@2 changed (stale); no status change`; evidence and
  decisions excepted). Before, the
  change reached `R-1@2` and stopped. The summary's pointer count now counts every `structural:` line.
- `code-impact` adds `[note] reach depth 1; N changed symbols at depth 2 not reported (use --reach-depth 2)`
  above the summary when a changed definition is exactly one step beyond the walk from a linked symbol whose
  records are not already classified (edits nothing links to still report nothing); JSON output has a
  `notes` list. The default depth (1) is unchanged, and the note is not a finding (`--exit-code` ignores it).
- A dangling `code:` reference also suggests symbols with the same last name in other modules (a moved
  function): one if unique, up to three if ambiguous (module-level definitions before methods), with a count
  of the rest. Existing near-miss
  suggestions come first and are unchanged.
- `init` run from a Telosmith source checkout (`PYTHONPATH=src` or an editable install; the checkout's
  `pyproject.toml` must name `telosmith`) pins the generated CI job to
  the checkout's `HEAD` commit and prints a note, instead of `@v0.5.0`, which may not exist yet. Git installs
  still pin their recorded commit and other installs still pin the version's tag (#51).

## [0.5.0] - 2026-11-04

Summary of what 0.5.0 adds over 0.4.1 (details in the sections below, from PRs #31 to #51):
- The `telosmith` command (same CLI as `aec`, which stays the primary name in the docs) and the
  `telosmith` distribution name (#39, #40).
- WP1A commands: `snapshot`, `diff`, `reach`, `fan`, `unresolved` (#31).
- `code-impact` covers module links, reports one-hop `reaches changed` pointers (`--reach-depth`), and has
  `--exit-code`; the hook and CI job `init` generates run it (#51).
- Ledger hygiene: `appended` anchor state for append-only files, duplicate-line warning (#48); the relay-kit
  records location setting (#49); record types `ambition` and `experiment` (#37); the `implements`
  deprecation warning and standard-terms vocabulary (#38); extractor resolution of local constructor
  calls (#32); review-integrity fixes (#33).
- Project-internal: review protocol (#34), value map (#36), golden-master harness, ruff, CLI handler split and
  named check rule families (#41 to #44, #46), decisions/owner report experiments (#45, #47).

### Upgrading from 0.4.1
- Regenerate any stored snapshot (for example `.aec/before.jsonl`) after upgrading. A 0.4.1 snapshot
  (extractor tool_version 0.3.0) compared with a 0.5.0 one stops with `method mismatch: legacy/unknown
  method` (checked 2026-11-04). Rebuild the baseline with `aec edges` (or `aec snapshot --rev`) at the
  older commit.

### Changed (release readiness, from a cold-install report on 2026-11-04)
- Version 0.5.0 in `pyproject.toml`, `aec.__version__` and `--version`, so `main` is distinguishable from
  v0.4.1. With no commit known, the CI job `init` generates now pins `@v0.5.0`.
- `check` warns (`evidence-text`) on an evidence record with no or blank `text`: before, it passed and
  reports printed an empty line such as `[needs_review] E-1@1: `. A warning, not an error. Only the latest version
  of an id is judged (appending a version with text clears it), unless a latest record still points at the
  textless version.
- `init` writes "Telosmith records" (not "AEC records") as the header of `records.jsonl`, and its README
  stub and Spec Kit hint use the new name. Record ids, types and the `.aec/` folder are unchanged.
- README, getting-started and the demo install `@main` marked "tag v0.5.0 pending" until the tag exists
  (`docs/RELEASING.md` lists the flip); README's stability section describes 0.5.0.
- `docs/demo.md`: a short end-to-end demo on a toy project, with real output.


### Changed (code-impact coverage and delivery, HO-RK-20261104-DN2X)
- A link to a module (`code:pkg.mod`, what `import-purpose` writes) is now revised when any definition or
  statement in that module changes, as a class link is when a method changes. Before, a module link was only
  retracted when the module was deleted, so it passed `check` but never reported an edit. A package link does
  not cover its submodules.
- `code-impact` reports changed definitions one resolved call or reference away from a linked symbol (a helper,
  a constant) as `structural: ... reaches changed ...` pointers. They assign no status: what a link means is
  unchanged. `--reach-depth N` widens them, `0` turns them off; pointers to records the report already flags
  are dropped.
- `code-impact --exit-code` exits 1 when anything is affected or reported (for hooks).
- The hook and CI job `aec init` generates now run `code-impact`: the hook against `HEAD` after each edit,
  reporting to the agent (exit 2) only when something linked moved; the CI job against the merge-base, into
  the job summary, never failing the job. Telosmith's own CI runs the same step on pull requests.
- Evaluation: `docs/evaluations/code-impact-qual-001.md`, a cheap coverage/delivery qualification, not a value win.
- Fix round (DEC-038 reviews of PR #51). **Delivery to other repositories needs a release >= 0.5 or a commit
  pin:** v0.4.1, the last tag, has no `aec snapshot`, no `code-impact --exit-code` and none of the above.
  `aec init` now pins the generated CI job to the commit it was installed from when it can tell, else to its
  release tag when >= v0.5.0, else to `@main` under a `WARNING: UNPINNED` comment (never v0.4.1). The hook reports
  to the user (exit 1) when the installed `aec` lacks `--exit-code`, and keeps HEAD's snapshot in
  `.aec/hook-before.jsonl` (git-ignored) instead of overwriting the user's `.aec/before.jsonl`. Pointer lines,
  the summary line (`N conclusions with no status change`, no longer "unaffected") and the hook's message call
  pointers candidates for attention that change no status. A negative `--reach-depth` is an error.
### Added (spec 006, ledger hygiene; authorized by Zach 2026-11-04, C-09 and C-21)
- Anchors into append-only files. An anchor may carry `prefix_bytes` (the file length when anchored):
  its `sha256` then covers only those leading bytes. `.aec/sources.json` may declare `append_only` files
  per root; whole-file anchors into them also match a newline-ended prefix. A new anchor state,
  `appended`, means the file grew and begins with exactly the anchored bytes; it is printed distinctly
  by `check` and `source show` and is not a finding. Whole-file digests stay the default: an undeclared
  grown file is still `mismatch`. Telosmith's own records declare relay-kit-private's
  `governance/decisions.jsonl`, and their anchor warnings drop from 13 to the 3 real mismatches.
- `check` reads a byte-identical duplicate record line (left by merging two branches that appended the
  same record) as one record, with a `duplicate-line` warning naming both lines, instead of failing with
  `unique`. Any difference between the lines is still the `unique` error. No command rewrites records;
  `docs/reference/records-hygiene.md` gives the manual clean-up, which is the owner's call.
- Fix round (DEC-038 reviews of PR #48): duplicate lines are compared as written, so a copy differing
  only in surrounding whitespace or CRLF is the `unique` error, not the warning; an anchor whose
  `prefix_bytes` ends mid-line is `mismatch` once the file grows (appended bytes would extend that line);
  the `appended` note says a later entry may supersede the anchored one; `append_only` is per root alias.
### Added (relay-kit records location, HO-RK-20261103-5J0W)
- Where Telosmith finds the owner's relay-kit records is a setting. `records_root` in `.aec/sources.json`
  names the alias (default `records`); `$RELAYKIT_RECORDS`, the variable relay-kit's tools read, overrides
  that root's path over the configured one. Unset, absent or unusable locations leave its anchors
  `unavailable`, as before. This repository keeps Zach's sibling `../relay-kit-private` as its default.
- `docs/integrations/relay-kit.md`: install relay-kit pinned to commit `a7fa03a` (0.1.0; `@v0.1.0` once
  the tag exists) and configure the records location. `docs/architecture.md` describes the decision
  record as the owner's relay-kit records, with relay-kit-private as Zach's instance.

### Changed (name)
- **AEC is now Telosmith** (Zach, 2026-11-02; DEC-036). The distribution is `telosmith`: `aec` and `each`
  are taken on PyPI by unrelated packages, and "AEC" was never expanded and reads as architecture,
  engineering and construction. The `telosmith` command is added. The `aec` command, the Python
  package `aec` and the `.aec/` folder keep working as before.
- The CI job `init` generates installs by URL alone (no `aec @`), so it works across the rename.
- The README and contributor docs use the new name. Their examples keep `aec` until a release ships
  `telosmith`.

### Changed (naming)
- `check` warns on the relation `implements` (deprecated): it duplicated `implemented_by` in reverse,
  and `impact` never propagated through it. Use `implemented_by` on the requirement.
- `docs/reasoning-vocabulary.md` maps each AEC term to the established one (requirements traceability,
  ADRs, configuration management, event sourcing, change impact analysis), and says where AEC differs.
- `aec edges --help` calls its output the dependency graph, as `snapshot` does.
### Added (vocabulary, DEC-033)
- Record types `ambition` (a direction the project or a derived project may take, kept visible so
  commitments don't foreclose it; not a commitment) and `experiment` (trying a few things; results can
  be promoted, the experiment needn't be supported). Neither is reported by `impact`. AEC's own records
  gain its first two ambitions.

### Added (WP1A, commit-addressed snapshots)

- Commit/working-tree snapshots with extractor tool_version 0.4.0 and method identity.
- Symmetric merge-base/head structural diffs, guarded stored comparisons and CI artifact.
- Projection-specific reach/fan and unresolved-call retrieval by five reason kinds, with visibility.
- File/directory boundaries and conservative class/public-surface indicators.

### Changed
- The extractor (tool_version 0.4.1) resolves `x.m()` when `x` is a function local whose only
  possible value is `C(...)` for a class defined in the analysed tree, like `self.m()`. Any local that
  could hold something else stays unresolved. Found by probe-001 (its most consequential caller was
  missed this way); measured in `docs/evaluations/resolver-001.md`: 25 of Data-Guide's 874 unresolved
  calls resolve, all correct by hand check; five edge cases found by GitHub Copilot's review are excluded. Snapshots from extractor 0.4.0 and 0.4.1 are not comparable.

### Fixed (from GitHub Copilot's repository review, 2026-11-01)
- `check` no longer coerces a non-integer `version` (`1.9` loaded as version 1, a different
  `id@version`). Such a record is an error and isn't loaded.
- `check` requires `frozen_sha256` on a prospective claim to be a SHA-256 digest, not any non-empty value.
- The extractor reports `foo.py` as shadowed when a package `foo/` exists. Before, one file's calls
  disappeared without a trace.
- `aec edges` stops if a file changes between its two passes, instead of mixing two versions in one
  snapshot. Both passes now parse the exact bytes that were hashed.

## [0.4.1] - 2026-11-01

### Changed
- `aec init` writes `.aec/.gitignore` so the generated snapshot (`edges.jsonl`, and a `before.jsonl`
  baseline) is not committed. Committed snapshots made every pair of code-touching pull requests
  conflict. An existing `.aec/.gitignore` is never overwritten.
- AEC's own repository no longer tracks `.aec/edges.jsonl`; CI and the Claude hook regenerate it.
- README: how to build a baseline snapshot from a git worktree.
- The CI job `aec init` generates now pins `@v0.4.1`.
- AEC's own CI reports `aec code-impact` for each pull request (base to head, report only), so code
  that moves ahead of its records is visible in the PR. Found by the dogfood-001 audit.
- AEC's own records catch up with the day's changes: claims and evidence for `init` (AEC-R7) and
  `check` (AEC-R8), AEC-R10 re-anchored after the WP1A clarifications, and DEC-023 to DEC-025.
- Documentation reorganised for readers outside the project. The README is now an entry point
  (install, quickstart, what results mean, evidence and limitations). Technical depth moved to
  `docs/guide/`, `docs/reference/`, `docs/integrations/`, `docs/governance.md` and `docs/history/`.
  There is an evaluations index (`docs/evaluations/README.md`) and a second fresh-reader walkthrough.
- SECURITY.md no longer refers to private vulnerability reporting, which isn't enabled.
  CODE_OF_CONDUCT.md's own rules now govern. CONTRIBUTING.md clarifies who may tick the CLA box.

## [0.4.0] - 2026-11-01

First public release. `edges`, `impact` and `code-impact` compute the same results as before; `check` gains one warning (`relation-shape`) and near-miss hints.

### Added
- `aec` console command after `pip install`, and `aec --version`.
- One line of `--help` text for every subcommand.
- `CHANGELOG.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, issue templates, and a full `CONTRIBUTING.md`.
- `docs/release-readiness.md`: what "a release we can be proud of" means for AEC, as checks.
- `docs/evaluations/probe-001.md` and `probe-001-results.md`: the first outcome measurement, a pre-registered WP2-probe pilot (18 trials). Result: no signal, and briefings raised token cost on 2 of 3 tasks. All materials are published under `docs/evaluations/probe-001/`.
- CI runs the test suite on Python 3.10, 3.11, 3.12 and 3.13.
- A test that the package version, `aec.__version__` and this changelog agree.
- `check` suggests close matches for an unknown `code:` reference, including a missing source-root prefix such as `src.`.
- `docs/evaluations/walkthrough-001.md`: a clean-install, first-use walkthrough, and the README fixes it led to.
- `check` warns (`relation-shape`) when a relation name such as `implemented_by` is used as a top-level
  field. Such fields were silently unchecked; found while writing the README quickstart.

### Changed
- README now opens with the problem, a quickstart and what AEC is not; governance detail moved lower.
- `pyproject.toml` has a `[build-system]` table, project metadata and URLs.

## [0.3.x] - 2026-10-29 to 2026-10-31 (not tagged)

- Source anchors and offline retrieval: `aec source show` and `aec source search` (WP-S, spec 004, PR #17).
- AEC reconciled with itself: structured purpose import, source-linked reconstructed decisions, doc-truth checks (WP0, spec 003, PR #14).
- Extractor resolves imports under `src/` layouts; snapshots record their `source_roots` (found on the Data-Guide trial).
- Spec for commit-addressed snapshots (WP1A, spec 005, PR #18); not yet implemented.

## [0.2.0] - 2026-10-26 to 2026-10-28 (not tagged)

- Adoptable AEC: `aec init` and `aec import-purpose` (spec 002, PR #10).
- AEC as an installable Spec Kit extension (PR #9).
- AST edge snapshots as the structural bedrock, and `aec code-impact` (spec 001, PR #8).
- MIT licence and contributor licence agreement (PR #11).

## [0.1.0] - 2026-10-26 (not tagged)

- AEC v0: reasoning vocabulary, cross-record `check`, and change-impact analysis (`impact`).

## Before AEC: Codex++ (2025)

- Repository conventions (`.purpose.md`, `.intent.md`, `AGENTS.md`) and the 2025 AST dependency
  extractor (`src/core/`, not shipped). Archived rules: `docs/history/codex-plus-plus-AGENTS.md`.
