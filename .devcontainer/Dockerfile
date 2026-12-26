# syntax=docker/dockerfile:1
FROM mcr.microsoft.com/devcontainers/python:3.12-bookworm

ARG NODE_MAJOR=24
ARG GO_VERSION=1.23.6
ARG AWS_CLI_VERSION=2.44.5
ARG UV_VERSION=0.14.0
ARG TARGETARCH

# Base packages and the NodeSource apt repo.
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    rm -f /etc/apt/apt.conf.d/docker-clean \
    && rm -f /etc/apt/sources.list.d/yarn.list /etc/apt/sources.list.d/yarn.list.save \
    && find /etc/apt/sources.list.d -iname '*yarn*' -delete \
    && apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl gnupg unzip less \
    && mkdir -p /etc/apt/keyrings \
    && curl -fsSL https://deb.nodesource.com/gpgkey/nodesource-repo.gpg.key \
        | gpg --dearmor -o /etc/apt/keyrings/nodesource.gpg \
    && echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_${NODE_MAJOR}.x nodistro main" \
        > /etc/apt/sources.list.d/nodesource.list

# Node.js and pnpm.
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    apt-get update \
    && apt-get install -y --no-install-recommends nodejs \
    && corepack enable \
    && corepack prepare pnpm@10 --activate

# Go toolchain for the local Ingest edge.
RUN arch="${TARGETARCH:-$(dpkg --print-architecture)}" \
    && curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-${arch}.tar.gz" \
        | tar -C /usr/local -xz

# AWS CLI v2.
RUN arch="${TARGETARCH:-$(dpkg --print-architecture)}" \
    && case "$arch" in \
         arm64|aarch64) aws_arch=aarch64 ;; \
         amd64|x86_64) aws_arch=x86_64 ;; \
         *) echo "unsupported architecture: $arch" >&2; exit 1 ;; \
       esac \
    && curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-${aws_arch}-${AWS_CLI_VERSION}.zip" -o /tmp/awscliv2.zip \
    && unzip -q /tmp/awscliv2.zip -d /tmp \
    && /tmp/aws/install --bin-dir /usr/local/bin --install-dir /usr/local/aws-cli \
    && rm -rf /tmp/aws /tmp/awscliv2.zip

# uv and uvx. uvx is required later for the AWS MCP proxy.
RUN arch="${TARGETARCH:-$(dpkg --print-architecture)}" \
    && case "$arch" in \
         arm64|aarch64) uv_arch=aarch64 ;; \
         amd64|x86_64) uv_arch=x86_64 ;; \
         *) echo "unsupported architecture: $arch" >&2; exit 1 ;; \
       esac \
    && curl -fsSL "https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/uv-${uv_arch}-unknown-linux-gnu.tar.gz" -o /tmp/uv.tar.gz \
    && tar -xzf /tmp/uv.tar.gz -C /tmp \
    && install -m 0755 "/tmp/uv-${uv_arch}-unknown-linux-gnu/uv" /usr/local/bin/uv \
    && install -m 0755 "/tmp/uv-${uv_arch}-unknown-linux-gnu/uvx" /usr/local/bin/uvx \
    && rm -rf /tmp/uv.tar.gz "/tmp/uv-${uv_arch}-unknown-linux-gnu"

# Writable dirs for the AWS login volume, Cursor toolkit volume, and package caches.
RUN mkdir -p /home/vscode/.aws /home/vscode/.cursor /cache/pip /cache/pnpm /cache/uv \
    && chown -R vscode:vscode /home/vscode/.aws /home/vscode/.cursor /cache

ENV PATH="/usr/local/go/bin:${PATH}"
