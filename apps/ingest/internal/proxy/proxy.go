// Package proxy is a stdlib HTTP pipe: POST /events → API_UPSTREAM /events.
package proxy

import (
	"io"
	"net/http"
	"strings"
)

var hopHeaders = map[string]struct{}{
	"connection":          {},
	"keep-alive":          {},
	"proxy-authenticate":  {},
	"proxy-authorization": {},
	"te":                  {},
	"trailers":            {},
	"transfer-encoding":   {},
	"upgrade":             {},
	"host":                {},
}

// New returns a handler that forwards POST /events to upstream and serves GET /health.
// upstream must be a base URL without a trailing slash (e.g. http://127.0.0.1:8000).
func New(upstream string, client *http.Client) http.Handler {
	if client == nil {
		client = http.DefaultClient
	}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte("ok"))
	})
	mux.HandleFunc("POST /events", func(w http.ResponseWriter, r *http.Request) {
		forward(w, r, client, upstream+"/events")
	})
	return mux
}

func forward(w http.ResponseWriter, r *http.Request, client *http.Client, target string) {
	body := r.Body
	defer body.Close()

	req, err := http.NewRequestWithContext(r.Context(), http.MethodPost, target, body)
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadGateway)
		return
	}
	copyHeaders(r.Header, req.Header)

	resp, err := client.Do(req)
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadGateway)
		return
	}
	defer resp.Body.Close()

	copyHeaders(resp.Header, w.Header())
	w.WriteHeader(resp.StatusCode)
	_, _ = io.Copy(w, resp.Body)
}

func copyHeaders(from, to http.Header) {
	for k, vals := range from {
		if _, hop := hopHeaders[strings.ToLower(k)]; hop {
			continue
		}
		for _, v := range vals {
			to.Add(k, v)
		}
	}
}
