# How we work

1. **One task, one branch, one pull request.** Start from an up-to-date `main`.
2. **Branch names:** `feat/`, `fix/` or `chore/`, then the ticket number if there is one, then a short name. Example: `feat/auth-login`.
3. **Commit messages:** `<type>(<scope>): <what changed>`. Types are `feat`, `fix`, `chore`, `docs`, `refactor`, `test` and `perf`. Example: `feat(auth): lock account after five failed logins`.
4. **Open the pull request early as a draft.** All checks run on drafts.
5. **Never push to `main`.** Merge with **Squash and merge** only, then delete the branch.
6. **Never merge with a failing check**, and never switch a check off to make it pass.
7. **Never commit a secret.** If it happens, replace the secret first, then clean the Git history.
8. **Write database migrations that add.** Drop an old column only in a later release, because a rollback cannot bring data back.

## The five checks

| Check | What it does |
| --- | --- |
| Backend | Installs the API, runs `ruff`, and runs `pytest` once tests exist |
| Frontend | Runs `npm ci` and builds both portals once they have a build step |
| Config | Every `.env.example` is valid and blank, and no `.env` file is in Git |
| Secret scan | Runs gitleaks over the whole Git history |
| Package | Builds the files that would be deployed and keeps them for 14 days |

More detail, including what to do when a check fails: [docs/guides/ci.md](docs/guides/ci.md).

## Run the checks before you push

```bash
pip install ruff
ruff check apps/api
git ls-files '*.env.example' | xargs python3 infrastructure/check_env.py --lint
```

## Not set up yet

- `main` is not protected on GitHub, so rules 5 and 6 depend on us following them.
- There is no staging or production server, so nothing is deployed automatically.
