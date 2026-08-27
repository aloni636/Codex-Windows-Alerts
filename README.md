# Codex Windows Alerts

![Preview](./assets/preview.png)

A small utility (not affiliated with OpenAI Codex™) to send Windows-11
toast notifications whenever a Codex instance in WSL (or devcontainer)
demands attention.

Currently will notify when Codex asks for permission, user input during
plan mode or when it finished its turn.

It works by opening a small TCP server and listening to specific Codex hooks. \
In WSL the network mode must be set to mirrored. \
In devcontainer the localhost port must be mapped to the container.

## Tooling

`uv` for Python project management, `just` for task running.
