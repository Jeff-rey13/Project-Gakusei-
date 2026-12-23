# Contributing

Thanks for helping. This guide covers setup, checks, and how to propose a change.

## Set up

You need Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 24 and `make` (on Windows, run `make` from Git Bash).

```sh
git clone <your fork>
cd <repo>
cp .env.example .env   # fill in values; never commit .env
make install           # Python and Node dependencies
make dev               # API on http://localhost:8000, web on http://localhost:3000
```

## Checks

Run both before opening a pull request. CI runs the same commands.

```sh
make lint    # ruff, mypy, eslint, tsc
make test    # pytest and vitest
```

If you change anything that affects retrieval or answers, also run `make data && make bench` and include the changed `results/*.csv` in your pull request. Never edit result numbers by hand.

## Branches and commits

- Branch from `main`: `feat/short-name`, `fix/short-name`, `docs/short-name`.
- Use [Conventional Commits](https://www.conventionalcommits.org/): imperative, lower case, subject of 72 characters or fewer, for example `fix(chunking): keep page number on last chunk`.
- Keep commits small, one logical change each.

## Proposing a change

1. For anything bigger than a small fix, open an issue first so we can agree on the approach.
2. Open a pull request and fill in the template: what changed, how you tested it.
3. If you made a design choice, add a short paragraph to `docs/DECISIONS.md`.
4. New dependencies must be MIT, BSD or Apache-2.0 compatible. Say so in the pull request if you are unsure.

Please don't include real personal or confidential documents in tests or issues.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
