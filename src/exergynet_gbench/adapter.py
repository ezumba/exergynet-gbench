"""OpenAI-compatible sidecar adapter bridging gBench to ExergyNet Portal APIs.

Addresses two technical compatibility gaps observed on live portal.exergynet.org:
1. portal.exergynet.org does not expose GET /v1/models (HTTP 404), which gbench's
   verify_endpoint_functional() and resolve_served_model() expect.
2. gbench sends vLLM-specific fields (such as return_token_ids) that non-vLLM
   gateways may reject; this adapter strips unsupported fields safely.

Additionally, in `mode="exergynet_governed"`, long session context marked in a
system/context block (or passed via `x-exergynet-xlmp-root`) is resolved through
ExergyNet's external `/api/xlmp/ingest` + `/api/xlmp/zk-query` endpoints before
forwarding bounded evidence to `/v1/chat/completions`.
"""

from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Literal, Optional, Tuple

import httpx

DEFAULT_MODELS = [
    {
        "id": "vanguard-standard",
        "object": "model",
        "owned_by": "exergynet",
        "max_model_len": 131072,
    },
    {"id": "vanguard-pro", "object": "model", "owned_by": "exergynet", "max_model_len": 131072},
    {"id": "vanguard-ultra", "object": "model", "owned_by": "exergynet", "max_model_len": 131072},
]

UNSUPPORTED_VLLM_FIELDS = frozenset({"return_token_ids", "ignore_eos", "top_k"})
CONTEXT_DELIMITER = "\n---END_SESSION_CORPUS---\n"


@dataclass
class AdapterConfig:
    upstream_base_url: str = "https://portal.exergynet.org"
    api_key: Optional[str] = field(default=None, repr=False)
    mode: Literal["conventional", "exergynet_governed"] = "conventional"
    strip_vllm_fields: bool = True
    timeout_s: float = 60.0
    host: str = "127.0.0.1"
    port: int = 0


class TelemetryTracker:
    """Thread-safe request & token telemetry tracker for bounded smoke tests."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.records: List[Dict[str, Any]] = []

    def add(self, record: Dict[str, Any]) -> None:
        with self._lock:
            self.records.append(record)

    def snapshot(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self.records)


class ExergyNetGbenchAdapter:
    """HTTP server translating gBench OpenAI requests to ExergyNet external APIs."""

    def __init__(
        self,
        config: AdapterConfig,
        *,
        upstream_transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.config = config
        self.telemetry = TelemetryTracker()
        self._root_cache: Dict[str, str] = {}
        self._cache_lock = threading.Lock()
        self._http = httpx.Client(
            base_url=config.upstream_base_url.rstrip("/"),
            timeout=httpx.Timeout(config.timeout_s),
            transport=upstream_transport,
        )
        self._server: Optional[ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def base_url(self) -> str:
        if self._server is None:
            raise RuntimeError("Adapter server is not running")
        host, port = self._server.server_address[:2]
        return f"http://{host}:{port}/v1"

    def _upstream_headers(self, incoming_auth: Optional[str]) -> Dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        elif incoming_auth:
            headers["Authorization"] = incoming_auth
        return headers

    def list_models(self, incoming_auth: Optional[str] = None) -> Dict[str, Any]:
        headers = self._upstream_headers(incoming_auth)
        discovered: Dict[str, Dict[str, Any]] = {
            m["id"]: dict(m) for m in DEFAULT_MODELS
        }
        try:
            resp = self._http.get("/api/omega/models", headers=headers)
            if resp.status_code == 200:
                payload = resp.json()
                raw_models = payload.get("models") or []
                for item in raw_models:
                    mid = item.get("id") or item.get("model_id") or item.get("name")
                    if mid:
                        ctx = (
                            item.get("max_model_len")
                            or item.get("context_window")
                            or item.get("context_limit")
                            or 131072
                        )
                        discovered[mid] = {
                            "id": mid,
                            "object": "model",
                            "owned_by": item.get("provider", "exergynet"),
                            "max_model_len": int(ctx),
                        }
        except httpx.HTTPError:
            pass
        return {"object": "list", "data": list(discovered.values())}

    def _govern_messages(
        self,
        messages: List[Dict[str, Any]],
        headers: Dict[str, str],
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Commit session corpus via /api/xlmp/ingest and retrieve bounded evidence."""
        meta: Dict[str, Any] = {"governed": False, "xlmp_root": None}
        if not messages:
            return messages, meta

        last_user_idx = max(
            (i for i, m in enumerate(messages) if m.get("role") == "user"),
            default=-1,
        )
        if last_user_idx < 0:
            return messages, meta

        content = str(messages[last_user_idx].get("content") or "")
        if CONTEXT_DELIMITER not in content:
            return messages, meta

        corpus, question = content.split(CONTEXT_DELIMITER, 1)
        corpus_digest = hashlib.sha256(corpus.encode("utf-8")).hexdigest()

        with self._cache_lock:
            xlmp_root = self._root_cache.get(corpus_digest)

        if not xlmp_root:
            ing = self._http.post(
                "/api/xlmp/ingest",
                headers=headers,
                files={"file": ("session_corpus.txt", corpus.encode("utf-8"), "text/plain")},
            )
            ing.raise_for_status()
            ing_json = ing.json()
            xlmp_root = (ing_json.get("hollow_object") or {}).get("xlmp_root") or ing_json.get(
                "xlmp_root"
            )
            if xlmp_root:
                with self._cache_lock:
                    self._root_cache[corpus_digest] = xlmp_root

        if not xlmp_root:
            return messages, meta

        zk = self._http.post(
            "/api/xlmp/zk-query",
            headers=headers,
            json={"xlmp_root": xlmp_root, "query": question.strip()},
        )
        zk.raise_for_status()
        zk_json = zk.json()
        evidence = ((zk_json.get("journal") or {}).get("result")) or ""

        rewritten = list(messages)
        rewritten[last_user_idx] = {
            "role": "user",
            "content": f"Verified Session Evidence:\n{evidence}\n\nQuestion:\n{question.strip()}",
        }
        meta = {
            "governed": True,
            "xlmp_root": xlmp_root,
            "sha256_integrity": (zk_json.get("seal") or {}).get("sha256_integrity"),
        }
        return rewritten, meta

    def handle_chat_completions(
        self,
        body: Dict[str, Any],
        incoming_auth: Optional[str] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        payload = dict(body)
        if self.config.strip_vllm_fields:
            for k in UNSUPPORTED_VLLM_FIELDS:
                payload.pop(k, None)

        headers = self._upstream_headers(incoming_auth)
        gov_meta: Dict[str, Any] = {"governed": False, "xlmp_root": None}
        if self.config.mode == "exergynet_governed":
            msgs, gov_meta = self._govern_messages(payload.get("messages") or [], headers)
            payload["messages"] = msgs

        resp = self._http.post("/v1/chat/completions", headers=headers, json=payload)
        try:
            resp_json = resp.json()
        except ValueError:
            resp_json = {"error": {"message": resp.text[:300]}}

        usage = resp_json.get("usage") if isinstance(resp_json, dict) else None
        self.telemetry.add(
            {
                "mode": self.config.mode,
                "model": payload.get("model"),
                "status_code": resp.status_code,
                "governed": gov_meta.get("governed"),
                "xlmp_root": gov_meta.get("xlmp_root"),
                "usage": usage,
            }
        )
        return resp.status_code, resp_json

    def start(self) -> str:
        adapter = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format: str, *args: Any) -> None:
                return

            def _send_json(self, status: int, data: Any) -> None:
                raw = json.dumps(data).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:
                auth = self.headers.get("Authorization")
                if self.path in ("/health", "/v1/health"):
                    self._send_json(200, {"status": "ok", "mode": adapter.config.mode})
                    return
                if self.path == "/v1/models":
                    self._send_json(200, adapter.list_models(auth))
                    return
                self._send_json(404, {"error": "not found"})

            def do_POST(self) -> None:
                auth = self.headers.get("Authorization")
                length = int(self.headers.get("Content-Length") or "0")
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    body = json.loads(raw.decode("utf-8"))
                except ValueError:
                    self._send_json(400, {"error": "invalid json"})
                    return

                if self.path == "/v1/chat/completions":
                    status, resp_json = adapter.handle_chat_completions(body, auth)
                    self._send_json(status, resp_json)
                    return
                self._send_json(404, {"error": "not found"})

        self._server = ThreadingHTTPServer((self.config.host, self.config.port), _Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self.base_url

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        self._http.close()

    def __enter__(self) -> "ExergyNetGbenchAdapter":
        self.start()
        return self

    def __exit__(self, *args: Any) -> None:
        self.stop()
