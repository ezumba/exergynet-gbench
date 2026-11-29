"""CLI runner for launching the ExergyNet gBench OpenAI compatibility adapter."""

from __future__ import annotations

import argparse
import os
import signal
import time

from .adapter import AdapterConfig, ExergyNetGbenchAdapter


def main() -> None:
    parser = argparse.ArgumentParser(description="ExergyNet gBench compatibility adapter")
    parser.add_argument(
        "--upstream",
        default=os.environ.get("EXERGYNET_BASE_URL", "https://portal.exergynet.org"),
    )
    parser.add_argument(
        "--mode",
        choices=["conventional", "exergynet_governed"],
        default="conventional",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8091)
    args = parser.parse_args()

    cfg = AdapterConfig(
        upstream_base_url=args.upstream,
        api_key=os.environ.get("EXERGYNET_API_KEY"),
        mode=args.mode,
        host=args.host,
        port=args.port,
    )
    adapter = ExergyNetGbenchAdapter(cfg)
    url = adapter.start()
    print(f"exergynet-gbench-adapter listening on {url} (mode={args.mode})", flush=True)

    stop = False

    def _handle(*_: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle)
    signal.signal(signal.SIGTERM, _handle)
    try:
        while not stop:
            time.sleep(0.5)
    finally:
        adapter.stop()


if __name__ == "__main__":
    main()
