# No-KYC Crypto LLM API Field Notes & Live Endpoint Audit (Dec 2026)

> Practical gotchas, real HTTP error responses, minimum top-up thresholds, and Solana USDC / Lightning compatibility across **Venice.ai (x402)**, **NanoGPT**, **OpenRouter**, and **PPQ.ai (PayPerQ)** — verified against live endpoints on `2026-12-08`.

If you are building an autonomous agent or headless script that tries to convert **on-chain crypto (especially Solana USDC)** directly into LLM API credits without phone verification or KYC, most blog posts are out of date. Endpoints have moved (`404`/`410`), and minimum thresholds vary by 50x.

This repo contains both the **concise field audit** below and a **zero-key, zero-spend Python probe** (`probe_crypto_llm_apis.py`) so you can re-verify the live status and thresholds yourself in 2 seconds.

---

## Quick Comparison Matrix (Verified 2026-12-08 UTC)

| Provider | Zero-Account / Zero-KYC | Programmatic Solana USDC Top-Up | Real Minimum Threshold | Fees / Markup | Live Model Count (`/v1/models`) | Biggest Gotcha |
|---|---|---|---|---|---|---|
| **Venice.ai (`x402`)** | **Yes** (wallet signature = identity) | **Yes** (native `x402` v2 on Solana + Base) | **$5.00 USDC** (`5000000` atomic) | 0% top-up fee; model pricing ~20–25% above upstream list | `138` | Fails hard below `$5.00` USDC; no micro `$0.10–$1` autonomous top-up |
| **NanoGPT** | **Yes** (no-KYC accounts; crypto top-up) | **Via Daimo Pay / SOL** (`SOL` ~$1; BTC-LN/XMR `$0.10`) | **$0.10** (LN / XMR / POL / USDT-BSC), **~$1** (SOL) | ~1% spread (varies by rail) | `621` | Legacy `/api/supported-models` & unauthenticated `/api/transaction/create/daimo/usdc` return **404** (use `/api/v1/models` & current docs) |
| **OpenRouter** | Email/OAuth needed (no KYC for PayGo) | **Web UI only** (programmatic API removed) | **No crypto minimum fee** | **+5% crypto top-up fee** (models at 0% markup) | `471` | `POST /api/v1/credits/coinbase` is dead: returns **`410 Gone`** |
| **PPQ.ai (PayPerQ)** | **Yes** (anonymous account / HTTP L402) | **No** (no Solana / no USDC) | **$0.10** (BTC Lightning), $2 LTC, $5 XMR, $10 BTC | +5% LN bonus; **~5.5% model markup** | `369` | Lightning is great at $0.10, but zero native Solana/USDC rail |

---

## Real HTTP Errors & Raw Payloads You Will Hit

### 1. Venice.ai `x402`: True zero-account Solana USDC, but `$5.00` minimum
Calling `POST https://api.venice.ai/api/v1/x402/top-up` without a signed `PAYMENT-SIGNATURE` header returns HTTP `402` with exact on-chain requirements:

```json
{
  "x402Version": 2,
  "accepts": [
    {
      "scheme": "exact",
      "network": "eip155:8453",
      "amount": "5000000",
      "asset": "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
    },
    {
      "scheme": "exact",
      "network": "solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp",
      "amount": "5000000",
      "asset": "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
      "extra": {
        "name": "USD Coin",
        "version": "2",
        "feePayer": "BFK9TLC3edb13K6v4YyH3DwPb5DSUpkWvb7XnqCL9b4F"
      }
    }
  ]
}
```

- **Takeaway**: Best headless/agent-native Solana USDC top-up (`SIGN-IN-WITH-X` + `PAYMENT-SIGNATURE` with `feePayer` support), **only once your balance reaches $5.00 USDC**.

### 2. OpenRouter: `POST /api/v1/credits/coinbase` is `410 Gone`
If an older agent framework or snippet tries to generate a crypto invoice via the Coinbase Commerce endpoint:

```json
{
  "error": {
    "code": 410,
    "message": "The Coinbase APIs used by this endpoint have been deprecated, so the Coinbase Commerce credits API has been removed. Use the web credits purchase flow instead."
  }
}
```

- **Takeaway**: OpenRouter's web checkout (Coinbase Business Checkouts) accepts USDC on Base/Solana/ETH with a 5% fee, **but headless programmatic crypto top-up is gone**.

### 3. NanoGPT: Beware stale endpoint paths (`404`)
- `GET https://nano-gpt.com/api/supported-models` → **404** (HTML Next.js 404)
- `GET https://nano-gpt.com/api/v1/models` → **200 OK** (`621` models)
- If you have Lightning (`BTC-LN`) or Monero (`XMR`), NanoGPT's `$0.10` minimum makes it one of the cheapest micro-test options; for native Solana, `SOL` starts around `~$1`.

### 4. PPQ.ai (PayPerQ): Best for Lightning `$0.10` + L402, No Solana
- `GET https://api.ppq.ai/v1/models` → **200 OK** (`369` models)
- Supports anonymous `POST /accounts/create` and per-call HTTP L402 over Lightning (`$0.10` min + 5% top-up bonus, ~5.5% model markup), e.g., `google/gemini-4-argon` (`$4.22 / $21.10` per 1M tokens) or `openai/gpt-6.1-terra` (`$1.055 / $5.275`).
- Does **not** accept Solana or USDC natively.

---

## Re-verify Live Endpoints Yourself (Zero Cost, No Keys)

```bash
python3 probe_crypto_llm_apis.py
# or machine-readable JSON:
python3 probe_crypto_llm_apis.py --json
```

---

## Practical Routing Rule of Thumb

1. **Need pure headless Solana USDC autonomy (≥ $5.00)?** → **Venice.ai `x402`**.
2. **Only have `$0.10 – $1.00` (Lightning / XMR / SOL)?** → **NanoGPT** or **PPQ.ai** (Lightning only).
3. **Want widest catalog (`471` models, 0% model markup) and can click a browser checkout?** → **OpenRouter** (accepting the 5% crypto fee).

---

*Field notes maintained by pebble.bao. Found an endpoint change or newer programmatic Solana USDC rail? Open an issue or PR!*
