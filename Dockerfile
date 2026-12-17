# Put project-specific layers here; CI publishes the base separately.
ARG HERMES_DEVBOX_BASE_IMAGE=ghcr.io/wesleycamargo/docker-images/ai-base-image:latest
FROM ${HERMES_DEVBOX_BASE_IMAGE}

# The base entrypoint prepares the volumes before running this command.
CMD exec runuser -u hermes -- bash -c '\
    if [ "${WES_HERMES_AUTOSTART_SERVICES:-1}" = 1 ]; then \
        marker="$HOME/.wes-webapp-password-configured"; \
        if [ -f "$marker" ] || ( \
            hermes webapp password --username admin --password-stdin < /run/secrets/webapp_password && \
            hermes config set webapp.port 9120 && \
            hermes config set webapp.host 0.0.0.0 && \
            hermes config set webapp.enabled true && \
            touch "$marker" \
        ); then \
            if [ "$HERMES_TERMINAL_CWD" = /workspaces ] && \
               [ "${HERMES_TERMINAL_BACKEND:-local}" = local ] && \
               [ "$(hermes config get terminal.cwd)" = /workspaces/jarvis ] && \
               [ "$(hermes config get terminal.backend)" = local ]; then \
                hermes config set terminal.cwd /workspaces || echo "Jarvis: could not migrate terminal.cwd" >&2; \
            fi; \
            hermes-start-services || echo "WES: Hermes services could not start" >&2; \
        else \
            echo "WES: Hermes Webapp configuration failed; see the errors above" >&2; \
        fi; \
    fi; \
    exec sleep infinity'
