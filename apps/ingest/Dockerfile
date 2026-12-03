# syntax=docker/dockerfile:1
FROM golang:1.23.6-bookworm AS build
WORKDIR /src
COPY go.mod ./
COPY . .
RUN CGO_ENABLED=0 go test ./... \
 && CGO_ENABLED=0 go build -o /out/ingest ./cmd/ingest

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/ingest /ingest
USER nonroot:nonroot
EXPOSE 8080
ENV INGEST_LISTEN=:8080
ENTRYPOINT ["/ingest"]
