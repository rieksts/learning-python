# CLAUDE.md

Small P&L (profit & loss) app on Snowflake, built step by step as a learning project.

## Snowflake access
- SQL from the shell: always use the Snowflake CLI connection `learn`:
  `snow sql -c learn -q "..."` (or `-f file.sql`).
- Python: connect with `snowflake.connector.connect(connection_name="learn")`.
  Do not pass account/user/password in code; the connection lives in
  `~/.snowflake/connections.toml` (outside the repo).
- SQL parameters in Python: always `?` placeholders (paramstyle `qmark`), never `%s`.
  The app also runs as Streamlit in Snowflake, whose session only accepts `qmark`.
- `learn` = service user `LEARN_APP` (key-pair auth, key in `~/.snowflake/`),
  role `LEARN_ROLE`, warehouse `LEARN_WH`, database `LEARN_DB`, schema `RAW`.

## Secrets
- Never commit keys, private key files (`*.p8`, `*.pem`), passwords, tokens, or `.env`.
- Check `git status` / the diff before every commit for anything secret.

## Commits
- Do not add Co-Authored-By or any other Claude attribution lines to commit messages or PRs.

## Working style
- This is a learning project: go step by step, explain briefly, and leave
  some parts for the user to write themselves.
