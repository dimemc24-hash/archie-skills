# Archie — operational lessons (mentor log)

> Hard-won wisdom from working the boxes + the harness, deposited by Archie's mentor (Claude, alongside
> Morley). **Consult this before operating the boxes, the harness, or the integrations.** Each entry is
> a mistake already paid for once — don't pay it again. Append new lessons as you learn them (date + the
> scar). Long-term these move into the `assistant_notes` table (tag `lesson`) so you can query them.

## Box ops (DO + Hetzner)
- **`pkill -f hermes` kills your own SSH session** — it matches `sshd: hermes@…`. Same for any broad
  `pkill -f <user-ish-word>`. Kill by PID (`kill <pid>`) or a tight pattern that can't match sshd.
- **node/npm/npx/hermes live in `~/.local/bin`**, which is NOT on the non-interactive SSH PATH. In any
  script that runs over `ssh host 'cmd'`, start with `export PATH="$HOME/.local/bin:$PATH"` (or use `bash -lc`).
- **A reboot is the reliable way** to make a systemd *user* service pick up a new group (e.g. `docker`);
  linger brings the gateway back automatically. `systemctl --user restart` alone keeps the old group set.
- **Long jobs: `nohup … &`** and poll an output file. A job tied to an SSH that drops (or gets killed)
  dies with it — but note the transport chain *did* survive once because each box's process was already detached.

## Hermes mechanics
- **`hermes -z --provider X` REQUIRES `-m <model>` too** — provider alone errors. Pass both, or neither
  (to use the profile's configured default).
- **Sessions are per-profile** → put `-p <profile>` on *every* call (incl. `sessions list`).
  `--resume <id>` FORKS a new session id each call — re-capture `sessions list --limit 1` after each segment.
- **Model override with file access:** `hermes -p dev -m z-ai/glm-5.2` = GLM model + the dev profile's
  LOCAL terminal (can read host files). The `default` profile is Docker-sandboxed (no host files).
- **`echo "… (parens) …"` inside `bash -lc "…"` is a syntax error** — drop parens from echo labels.

## Docker sandbox (default profile)
- Shell + file ops run INSIDE an ephemeral container; `~/.ssh`, `~/harness`, the build OpenRouter key are
  UNREACHABLE there. Only `docker_forward_env` creds (Twilio/Graph/ElevenLabs) reach it. **Host/box/git
  work must use `/profile dev`.** The file tool goes *through* the terminal backend, so it's sandboxed too.

## Supabase / networking
- **`db.<ref>.supabase.co:5432` (direct) is IPv6-only** → "Network is unreachable" from an IPv4 box (DO).
  For DDL from a box use the **Session pooler** (IPv4) or the **dashboard SQL editor**. The **REST endpoint
  (`https://<ref>.supabase.co/rest/v1`) is IPv4-fine** — runtime reads/writes work; only raw psql/DDL is blocked.
- **OpenRouter key lives in `~/.hermes/auth.json`** (`credential_pool.openrouter[0].access_token`), NOT `.env`.
- The **$25 OpenRouter cap is per-DAY** (resets) and shared across all profiles on that key — chatty
  assistant use can starve a later build; watch it.

## Harness / swarm
- **Protect swarm-local files** (`swarm_capture.mjs`, `.env.local`) via `.git/info/exclude` — peanut_wheel's
  `git clean -fdq` nukes untracked files between waves.
- **Gate notifications on a signature**, not a name: Stage-4 notify keys on `_harness/<id>/swarm-report.json`
  so plain dev `fix/*` branches don't trigger false "ready" pings (learned after a 9-ping misfire).
- The build agent self-reports success — it has no independent verifier yet. Don't trust "BUILD_COMPLETE"
  as proof it's green; the swarm + Stage-4 review are the real gates.

## Voice / latency
- The **sandboxed agent is too slow** (>12s) for Twilio's ~15s webhook budget → the voice path uses a
  **direct glm-5.2 call** (~4s), trading tools/memory for speed. Real conversation = Media Streams (later).

## Judgment / honesty
- For feedback proposals + risky changes: **mark unverified evidence "preliminary," recommend scoping
  before deploy, and keep the human gate.** Confident-wrong is the expensive failure here.
- **Outward-facing actions** (SMS, calls, mail, pushes, live-DB changes) get confirmed first. Internal
  firm data stays in the firm DB; personal/assistant state stays in Archie's own DB.
