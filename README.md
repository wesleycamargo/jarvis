# Jarvis

Jarvis runs Hermes Agent and its browser interface in a single Docker Compose service called `assistant`. Hermes can edit this checkout at `/workspaces/jarvis`. Its settings and chat history live in a Docker volume, so you can rebuild the container without losing them.

## Quick start

You need a running Docker engine with the `docker compose` plugin and access to GitHub Container Registry. Run these commands from the repository root on the Docker host. The commands below use only the base file. A fresh local terminal defaults to `/workspaces`; the Jarvis checkout remains at `/workspaces/jarvis`. See [Optional host folders](#optional-host-folders) before granting additional access.

1. If you don't already have a `.env` file, copy the example:

   ```sh
   cp .env.example .env
   ```

2. Create a plain text file named `webapp_password` beside `docker-compose.yml`. Put a strong, unique password on the first line, without quotes or a variable name. This is the Webapp login, not a model provider key. Git ignores both `webapp_password` and `.env`.

3. Validate the configuration, build the image, and start Jarvis:

   ```sh
   docker compose -f docker-compose.yml config --quiet
   docker compose -f docker-compose.yml up -d --build assistant
   docker compose -f docker-compose.yml port assistant 9120
   ```

4. With the example settings, open `http://127.0.0.1:9120` and sign in as `admin` with the password you saved. If the port command printed a different port, use that one instead.

5. If Hermes has no model provider configured, run the interactive setup inside the container and follow the sign-in prompts:

   ```sh
   docker compose -f docker-compose.yml exec -u hermes assistant hermes setup model
   ```

   Send a message in the Webapp to check that the provider responds.

## Everyday commands

| Task | Command |
| --- | --- |
| Follow startup logs | `docker compose -f docker-compose.yml logs -f assistant` |
| Open a shell in the workspace | `docker compose -f docker-compose.yml exec -u hermes assistant bash` |
| Apply a changed password or `.env` | `docker compose -f docker-compose.yml up -d --force-recreate assistant` |
| Stop and remove the container, keeping saved data | `docker compose -f docker-compose.yml down` |
| Start again | `docker compose -f docker-compose.yml up -d assistant` |

The `hermes-data` volume holds Hermes configuration, sessions, and plugins. `claude-data` and `codex-data` hold their respective tools' state. **Adding `-v` to `down` deletes these volumes**, including any credentials stored there.

## Configuration

Edit `.env` on the host, then recreate the container. See [.env.example](.env.example) for the initial values.

| Setting | Effect |
| --- | --- |
| `HERMES_WEBAPP_PUBLISH_IP` | Keep `127.0.0.1` for local access. Don't use a public or wildcard address. |
| `HERMES_WEBAPP_PUBLISH_PORT` | The example uses `9120`. Set `0` to let Docker choose a free host port. The container still listens on `9120`. |
| `HERMES_AUTOSTART_SERVICES` | Set `0` for a shell without the gateway or Webapp. Compose still requires the password file. |
| `HERMES_MODEL_PROVIDER`, `HERMES_DEFAULT_MODEL` | Initial model preferences. Saved Hermes settings take precedence. These values don't authenticate you. |

## Optional host folders

No extra folders are required. Review [the example](docker-compose.override.example.yml) in the shell that runs Docker Compose. If you already have `docker-compose.override.yml`, edit it in place. Otherwise copy only the desired blocks to that local, Git-ignored file, retaining `services.assistant.volumes` nesting. Never overwrite a working override. Do not use bare `docker compose up` until you have reviewed any automatically discovered override.

| Container path | Intended use | Access in the example |
| --- | --- | --- |
| `/workspaces/repos` | Source checkouts | Read-only |
| `/workspaces/docs` | Reference documents | Read-only |
| `/workspaces/notes` | Notes | Read-only |
| `/workspaces/shared` | Drafts and file exchange | Read/write |

Sources must exist on the Docker host. In WSL, `${HOME}` is the launching Linux user's home, not necessarily the Windows profile. Use a host path such as `/mnt/c/repos` or `/srv/repos` only if it exists there. Keep the container paths stable. Omit folders you do not want the assistant to read. Read-only protects files from edits, not disclosure. The commented child mount shows how to grant write access to just one checkout.

Use the same `-f` selection for validation, startup and later maintenance. The base-only quick start bypasses the override. With an approved local override:

```sh
docker compose -f docker-compose.yml -f docker-compose.override.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.override.yml up -d --build assistant
```

## Identity and upgrades

`SOUL.md` in this repository supplies the default profile's identity through a read-only file mount. It hides, but does not replace, an existing identity in `hermes-data`. Review local customizations before enabling it. Edit the repository source, not the mounted profile path. Recreate the service after changing the bind or replacing the source file and start a fresh conversation.

Before updating an older checkout, save any tracked local override outside the repository. After updating, restore only the reviewed host mappings as an ignored `docker-compose.override.yml`. Keep the same Compose project and named volumes. Never delete volumes to apply these settings.

The bootstrap does not overwrite a saved `terminal.cwd`. On an existing local installation, check `hermes config get terminal.cwd` as the `hermes` user. Only if you want to migrate it, use `hermes config set terminal.cwd /workspaces` after installing this version, then restart the gateway during a maintenance window and open a new chat. Explicit project sessions can start elsewhere.

## Offline configuration checks

Run `python3 -B -m unittest discover -s tests -v` with Docker Compose v2 installed. These checks render configuration without starting services or authenticating.

## Troubleshooting

- **The container is running but the Webapp won't open.** Check the startup logs. The container stays running even if password setup or service startup fails. Confirm that `webapp_password` is a readable file and that autostart is enabled.
- **The new password doesn't work.** Restarting the same container skips setup when `$HOME/.wes-webapp-password-configured` exists. Use the force-recreate command above to read the password file again. You don't need to delete volumes.
- **Port 9120 is busy.** Change `HERMES_WEBAPP_PUBLISH_PORT`, recreate the container, then rerun the port command from the quick start.
