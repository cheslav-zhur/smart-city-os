// Ingest edge: local HTTP door that pipes POST /events to the duty API.
package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
	"strings"

	"github.com/cheslav-zhur/smart-city-os/apps/ingest/internal/proxy"
)

func main() {
	upstream := strings.TrimRight(os.Getenv("API_UPSTREAM"), "/")
	if upstream == "" {
		log.Fatal("API_UPSTREAM is required")
	}
	listen := os.Getenv("INGEST_LISTEN")
	if listen == "" {
		listen = ":8080"
	}

	handler := proxy.New(upstream, nil)
	log.Printf("ingest listening on %s → %s", listen, upstream)
	if err := http.ListenAndServe(listen, handler); err != nil {
		fmt.Fprintf(os.Stderr, "ingest: %v\n", err)
		os.Exit(1)
	}
}
