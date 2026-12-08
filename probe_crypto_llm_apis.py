#!/usr/bin/env python3
"""
probe_crypto_llm_apis.py — Read-only live endpoint & threshold verifier
for no-KYC / crypto-funded LLM APIs (Venice x402, NanoGPT, OpenRouter, PPQ.ai).

Zero API keys required. Zero funds spent. Pure HTTP status & JSON payload check.
"""

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

UA = "crypto-llm-api-audit/1.0"


def http_req(url: str, method: str = "GET", payload: dict | None = None, timeout: int = 12):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return 0, {}, str(e)


def probe_venice_x402():
    status, _, body = http_req("https://api.venice.ai/api/v1/x402/top-up", "POST", {})
    m_status, _, m_body = http_req("https://api.venice.ai/api/v1/models", "GET")
    model_count = None
    if m_status == 200:
        try:
            model_count = len(json.loads(m_body).get("data", []))
        except Exception:
            pass
    accepts = []
    if status == 402:
        try:
            accepts = json.loads(body).get("accepts", [])
        except Exception:
            pass
    networks = [
        {
            "network": a.get("network"),
            "asset": a.get("asset"),
            "min_atomic": a.get("amount"),
            "min_usdc": (int(a["amount"]) / 1e6) if str(a.get("amount", "")).isdigit() else None,
            "fee_payer": (a.get("extra") or {}).get("feePayer"),
        }
        for a in accepts
    ]
    return {
        "provider": "Venice.ai (x402)",
        "topup_status": status,
        "models_status": m_status,
        "public_model_count": model_count,
        "x402_accepts": networks,
    }


def probe_openrouter():
    status, _, body = http_req(
        "https://openrouter.ai/api/v1/credits/coinbase",
        "POST",
        {"amount": 5, "sender": "0x0000000000000000000000000000000000000000", "chain_id": 8453},
    )
    m_status, _, m_body = http_req("https://openrouter.ai/api/v1/models", "GET")
    model_count = None
    if m_status == 200:
        try:
            model_count = len(json.loads(m_body).get("data", []))
        except Exception:
            pass
    msg = body
    try:
        msg = json.loads(body).get("error", {}).get("message", body[:200])
    except Exception:
        msg = body[:200]
    return {
        "provider": "OpenRouter",
        "legacy_coinbase_api_status": status,
        "legacy_coinbase_message": msg,
        "models_status": m_status,
        "public_model_count": model_count,
    }


def probe_nanogpt():
    m_status, _, m_body = http_req("https://nano-gpt.com/api/v1/models", "GET")
    model_count = None
    if m_status == 200:
        try:
            model_count = len(json.loads(m_body).get("data", []))
        except Exception:
            pass
    # Also check legacy path behavior
    old_status, _, _ = http_req("https://nano-gpt.com/api/supported-models", "GET")
    return {
        "provider": "NanoGPT",
        "models_v1_status": m_status,
        "public_model_count": model_count,
        "legacy_supported_models_status": old_status,
    }


def probe_ppq():
    m_status, _, m_body = http_req("https://api.ppq.ai/v1/models", "GET")
    model_count = None
    if m_status == 200:
        try:
            model_count = len(json.loads(m_body).get("data", []))
        except Exception:
            pass
    return {
        "provider": "PPQ.ai (PayPerQ)",
        "models_status": m_status,
        "public_model_count": model_count,
    }


def main():
    report = {
        "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "providers": [
            probe_venice_x402(),
            probe_openrouter(),
            probe_nanogpt(),
            probe_ppq(),
        ],
    }
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2))
        return

    print(f"Crypto LLM API Live Probe @ {report['checked_at_utc']}\n")
    for p in report["providers"]:
        print(f"== {p['provider']} ==")
        for k, v in p.items():
            if k == "provider":
                continue
            print(f"  {k}: {v}")
        print()


if __name__ == "__main__":
    main()
