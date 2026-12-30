# KhietLabs Ops — Accountable NOC/SOC Shift Handover & Evidence Control Room

**KhietLabs Ops** is a local-first and self-hosted incident coordination, shift-handover reconciliation, and SLA late-risk forecasting platform built for **NOC, SOC, and Managed Service Provider (MSP)** operations teams.

It bridges the operational blind spot between upstream monitoring signals (**Zabbix 7 JSON-RPC**, **Wazuh / OpenSearch**, **SSH / Windows / Entra Auth Logs**, **Statuspage**) and downstream ticketing deadlines (**Jira Cloud / CSV**)—enforcing **cryptographic data protection at rest**, **explicit two-party ownership transfer**, and **missing-evidence detection** across shift boundaries.

- **Live Interactive Demo & Storefront:** https://khietlabs-ops.khietlabs.workers.dev/
- **Free Browser Handover Worksheet:** https://khietlabs-ops.khietlabs.workers.dev/mau-ban-giao-ca

---

## System Architecture

```mermaid
flowchart LR
    subgraph Upstream["Read-Only Signal Sources"]
        ZBX["Zabbix 7 JSON-RPC"]
        WZH["Wazuh / OpenSearch"]
        LOG["SSH / Windows / Entra Logs"]
        JRA["Jira Cloud / Ticket CSV"]
    end

    subgraph Core["KhietLabs Ops Control Room (Windows Host or Linux Docker)"]
        RDR["Hardened HTTPS Reader<br/>(Anti-SSRF + Socket SNI Pin)"]
        ENG["Reconciliation & Forecast Engine<br/>(O(N·P) Suffix Deadline Optimizer)"]
        API["FastAPI Single-Origin / Allowlist Server<br/>(RBAC + TOTP 2FA + Optimistic Concurrency)"]
        VLT[("Encrypted SQLite Vault<br/>Win DPAPI / Linux AES-256-GCM")]
        WHK["Async Webhook Notifier<br/>(Slack / Teams / Discord / Telegram)"]
    end

    subgraph Fleet["Multi-Site Private Control Plane"]
        HUB["mTLS 1.3 Hub & Standby Replica<br/>(SHA-256 Cert Pinning + Replay Guard)"]
    end

    subgraph Edge["Cloudflare Edge Commerce & Licensing"]
        CFW["Cloudflare Worker + D1<br/>(Idempotent Order State Machine)"]
        POS["payOS Merchant API<br/>(HMAC-SHA256 Verified)"]
        ED["Ed25519 Signed License Receipt<br/>(Offline Device-Bound Verification)"]
    end

    ZBX & WZH --> RDR
    LOG & JRA --> ENG
    RDR --> ENG --> API <--> VLT
    API --> WHK
    API <--> HUB
    CFW <--> POS
    CFW --> ED --> API
```

---

## Key Engineering & Security Highlights

| Area | Implementation Details | Primary Modules |
| :--- | :--- | :--- |
| **Accountable Handover Invariants** | Current owner retains SLA responsibility and original check deadline until the receiving operator explicitly confirms (`offer` → `accept`). Batch handoffs (up to 12 items) enforce optimistic concurrency (`rev`) with atomic full-batch rollback on stale state. | `shiftops/watch14.py`, `shiftops/brief21.py`, `shiftops/store.py` |
| **$O(N \cdot P)$ Late-Check Forecasting** | Models sequential operator check queues and recommends single-item reassignments without inducing new late tasks. Reverse-suffix cost accumulation reduces 300-item optimization latency from **1,481.69 ms → 4.49 ms (~330× speedup)**, verified against exhaustive brute-force across 350 datasets. | `ui/slots23.ts`, `ui/Runway23.tsx`, `ui/check23.cjs` |
| **Encrypted Vault & Crash Durability** | In-memory SQLite (`deserialize`/`serialize`) compressed (`zlib`) and encrypted at rest using **Windows DPAPI** on Windows or **HKDF-SHA256 + AES-256-GCM** on Linux/Docker, with exclusive OS file locking (`msvcrt` / `fcntl.flock`) and atomic write-temp-`fsync`-`os.replace` commits. | `shiftops/teams.py`, `shiftops/business.py` |
| **Anti-SSRF & DNS-Rebinding Defense** | Outbound connectors (Zabbix, Wazuh, Webhooks) resolve DNS once via `socket.getaddrinfo`, block loopback/link-local/multicast/cloud-metadata IPs (`169.254.169.254`, `168.63.129.16`, `100.100.100.200`, IPv4-mapped IPv6), connect directly to the validated socket preserving TLS SNI, and reject HTTP redirects. | `shiftops/reader16.py`, `shiftops/webhooks.py` |
| **mTLS 1.3 Multi-Station Control Plane** | Enforces `TLSv1_3`, mutual certificate verification (`CERT_REQUIRED`), SHA-256 certificate fingerprint pinning, `±45s` clock-skew bounds, `(site, boot) -> seq` monotonic replay protection, and automatic fallback to `readonly` on lease expiry. | `shiftops/fleet.py`, `shiftops/wan.py` |
| **Cryptographic Licensing & Edge Store** | Cloudflare Worker + D1 reserves device-key orders idempotently before calling payOS, verifies HMAC-SHA256 payment proofs, and issues **Ed25519-signed** offline-verifiable license receipts (`PyNaCl` / WebCrypto). Portable backups use **Argon2id + XSalsa20-Poly1305 (`NaCl SecretBox`)**. | `cloud/worker.mjs`, `shiftops/online13.py` |

---

## Quick Start

### Option 1: Multi-Operator Linux / LAN Deployment (Docker Compose)

1. Copy `.env.example` to `.env` and set a strong `KHIETLABS_MASTER_KEY` (≥ 32 characters) plus your LAN `KHIETLABS_PUBLIC_HOST`:
   ```bash
   cp .env.example .env
   docker compose up -d --build
   ```
2. Open `http://localhost:8080` (or your configured LAN `KHIETLABS_PUBLIC_HOST`). Health check is exposed at `/healthz`.

### Option 2: Local Development & Verification (Windows / Linux)

1. **Build Frontend Assets (`React 19` + `TypeScript` + `Vite`):**
   ```bash
   cd ui
   npm ci
   npm run build
   ```
2. **Install Python 3.12 Dependencies & Launch Local Control Room:**
   ```bash
   pip install -r requirements.lock
   python -B -m shiftops.server --store local/shifts.db
   ```
3. **Run Standalone CLI Shift Reconciler:**
   ```bash
   python check_shift.py --events examples/events.json --tickets examples/tickets.csv --strict
   ```

---

## Testing & Verification

The repository includes **100+ automated unit and integration tests** covering reconciliation invariants, optimistic concurrency, DPAPI & AES-256-GCM vault durability, TOTP MFA, mTLS 1.3 fleet policies, Zabbix/Wazuh pagination & burst halving, SSRF defenses, Webhook dispatching, and Ed25519 licensing:

```bash
# Run full Python test suite
python -B -m unittest discover -s tests -v

# Run standalone CLI reconciliation tests
python -B -m unittest test_reconcile.py -v

# Verify O(N*P) forecast optimizer equivalence against brute-force oracle
node ui/check23.cjs
```

---

## Repository Structure

```text
├── shiftops/          # FastAPI backend, encrypted SQLite vault, mTLS 1.3 hub, Zabbix/Wazuh readers, webhooks
├── ui/                # React 19 + TypeScript control room, Gantt late-risk forecaster, bilingual VI/EN UI
├── cloud/             # Cloudflare Worker + D1 storefront, payOS reconciliation, free web handover worksheet
├── windows/           # C# WinForms standalone per-user installer (Setup.cs) & process supervisor (Host.cs)
├── tools/             # Release packaging, SHA-256 Ed25519 catalog signing, MSIX builder, store operator CLI
├── tests/             # Domain-organized automated test suites (vault, fleet, connectors, handoff, webhooks)
├── docs/              # Architecture & Threat Model, Operations Guide, Docker/MSIX Commercial Playbook, CV Guide
├── Dockerfile         # Multi-stage hardened non-root container build
└── docker-compose.yml # Production self-hosted LAN/VPN deployment definition
```

## Documentation

- [Architecture & Security Threat Model](docs/ARCHITECTURE.md)
- [Docker Multi-Host, Webhook Alerts & Commercialization Guide](docs/DOCKER-AND-COMMERCIAL.md)
- [Windows Store & Upgrade Manual (VI)](docs/Store20.md)
- [On-Premises Operations, SLA & mTLS Guide (VI)](docs/OPERATIONS.md)
- [Commercial Discovery & Pilot Methodology (VI)](docs/THUONG_MAI.md)
- [CV Positioning & Technical Interview Deep-Dive](docs/CV-AND-INTERVIEW-GUIDE.md)
