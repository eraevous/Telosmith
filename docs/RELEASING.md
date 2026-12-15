# Releasing

Only Zach pushes release tags. Checklist for v0.6.0 (adapt the numbers for later releases):

1. Merge the release-readiness PR. Check that `pyproject.toml`, `aec.__version__` and the newest
   CHANGELOG heading name the same version (`tests/test_install.py` checks this). The bump touches
   `src/aec/__init__.py`, so CI's record-touch step needs a commit in the PR with the trailer
   `AEC-Record: none - version bump for the release; no behavior or record change`.
2. Tag **the release PR's exact merge commit, named by its full 40-character SHA**, never `main` as it
   later stands: other PRs may land on `main` between the merge and the tag. Read the SHA from the merged PR
   (`gh api repos/eraevous/Telosmith/pulls/<n> --jq .merge_commit_sha`) and run:

   ```bash
   git fetch origin
   git tag -a v0.6.0 <merge-commit-sha> -m "Telosmith 0.6.0"
   git push origin v0.6.0
   ```

   Check before pushing: `git rev-parse v0.6.0^{commit}` prints that same SHA.
3. Flip the install lines from `@main   # 0.6.0 on main; tag v0.6.0 pending` to `@v0.6.0` in
   `README.md`, `docs/guide/getting-started.md` and `docs/demo.md`, and drop the "pending" notes.
4. Check the CI pin. `aec init` pins the generated CI job to a full commit SHA: the installed commit for git
   installs, `HEAD` for a source checkout (`PYTHONPATH=src` or an editable install), and otherwise the commit
   `git ls-remote` resolves for the version's tag (`v0.6.0`). Until step 2 is done, that last case finds no
   tag and `init` stops with the reason.
5. Move other pins (this repo's docs, relay-kit, adopters' CI) from a commit or `@main` to the tag where
   wanted.

v0.5.0 was never tagged (0.6.0 replaced that step, HO-AEC-20261215-G8WP). Tagging the 0.5.0 commit as history
would be a separate decision.
