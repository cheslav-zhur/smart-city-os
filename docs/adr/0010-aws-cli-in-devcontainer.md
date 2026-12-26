# 0010. AWS CLI in the city-os Dev Container

- Status: Accepted
- Date: 2026-12-22

## Context

The hosted desk preview is moving toward one AWS project. The city-os Dev Container is the daily engineering environment ([ADR 0004](0004-dev-environment.md)). Putting long-lived access keys in the repo, or mounting the Mac `~/.aws`, would give the container every host profile. The owner wants this checkout to reach only that one AWS project.

## Decision

- Pin AWS CLI v2 and `uv` / `uvx` in `.devcontainer/Dockerfile`. `uvx` is required later for the AWS MCP proxy.
- Keep the login session in the named Docker volume `city-os-aws-config`, mounted at `/home/vscode/.aws` on the Compose `dev` service only.
- Keep Agent Toolkit Cursor files in the named Docker volume `city-os-cursor-config`, mounted at `/home/vscode/.cursor` on the Compose `dev` service only. Do not mount the host `~/.cursor`.
- Log in inside the container with `aws login --remote` on the default profile. Do not create IAM access keys. Do not mount the host `~/.aws`. Do not commit profile names or Region ids.
- Project resources use that project's selected Region. Agent Toolkit calls use `us-east-1`.
- Demo Compose services (`api`, `web`, `worker`, `ingest`) do not mount the AWS or Cursor volumes.

## Consequences

A rebuild keeps the AWS login and the container Cursor toolkit files. Demo and CI paths stay free of cloud credentials and of that Cursor volume. The Mac host still does not need `aws`. After an image rebuild, reopen the folder in the container before using the CLI. The first toolkit install still needs `aws configure agent-toolkit` and a window reload.
