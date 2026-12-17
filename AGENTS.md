# Jarvis

Jarvis packages a Hermes assistant and its Webapp with Docker Compose. This repo owns the container configuration and startup logic. The base image supplies Hermes and its runtime at `/opt/hermes`; the checkout is mounted at `/workspaces/jarvis`.

## Setup and build

- Use the root `docker-compose.yml` for project `jarvis`, service `assistant`. Its build context is `.` and its `Dockerfile` defaults to `ghcr.io/wesleycamargo/docker-images/ai-base-image:latest` via `HERMES_DEVBOX_BASE_IMAGE`.
- Copy `.env.example` to `.env` beside the Compose file if needed. Provide the Webapp admin password in `webapp_password` in that same directory. Both local files are Git-ignored; never print or commit their contents.
- Track `docker-compose.override.example.yml` only. Keep `docker-compose.override.yml` local. See README.md → Optional host folders before changing mounts.
- Default local `terminal.cwd` to `/workspaces` for fresh installs. Omit `HERMES_DEVBOX_WORKSPACE`: the base image accepts only a direct child there. Preserve saved settings and the checkout at `/workspaces/jarvis`.
- `SOUL.md` is shared default-profile behavior, mounted read-only at `/home/hermes/.hermes/SOUL.md`. Keep repository maintenance guidance here in `AGENTS.md`, not in that identity file.
- `.dockerignore` excludes everything except `Dockerfile`. The workspace is a runtime bind mount, not image content. Account for this before adding a `COPY` instruction.
- The separate `.devcontainer/` setup, when present, uses service `devcontainer`, its own Compose file and secret, and a different base image. Its Dockerfile does not explicitly enable the Webapp. Don't substitute it for the root setup.

## Startup contract

- Compose sets `HERMES_AUTOSTART_SERVICES` to `0` **inside** the container to defer startup. It passes the host setting through `WES_HERMES_AUTOSTART_SERVICES` to the Dockerfile. For a shell only, set `HERMES_AUTOSTART_SERVICES=0` in `.env` and recreate the container.
- Preserve the base entrypoint for volume preparation. The root `CMD` runs Bash as `hermes` and chains these commands with `&&` before writing the setup marker:

```sh
hermes webapp password --username admin --password-stdin < /run/secrets/webapp_password
hermes config set webapp.port 9120
hermes config set webapp.host 0.0.0.0
hermes config set webapp.enabled true
```

- `$HOME/.wes-webapp-password-configured` skips that entire block on restart. It lives outside the `hermes-data` volume at `/home/hermes/.hermes`, so recreating the container can reapply setup even when saved configuration persists.
- The root Compose file comments out `HERMES_SKILLS_TAPS` and `HERMES_SKILLS_INSTALL`. Editing those values in `.env` alone won't pass them to `assistant`.

## Verification

- Run `python3 -B -m unittest discover -s tests -v` with Compose v2. Rendering does not prove login, service health or live mount permissions. Never recreate a live deployment without approval.
- Check startup logs and Webapp sign-in, not just container status. Configuration and `hermes-start-services` errors go to stderr, but `exec sleep infinity` keeps the container running.
- Check the host port mapping: `.env.example` selects `127.0.0.1:9120`, while an unset `HERMES_WEBAPP_PUBLISH_PORT` requests a dynamic host port. Keep host publication local even though the Webapp listens on `0.0.0.0:9120` inside the container. The dashboard on `9119` is not published by root Compose.
