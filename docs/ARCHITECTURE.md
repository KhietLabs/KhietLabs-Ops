# Architecture & Security Threat Model

This document details the internal design, cryptographic primitives, concurrency invariants, threat mitigations, and scaling trade-offs of **KhietLabs Ops**.

---

## 1. Security & Cryptographic Primitives

| Subsystem | Primitive / Mechanism | Purpose & Security Property |
| :--- | :--- | :--- |
| **Vault Encryption at Rest (Windows)** | Windows DPAPI (`CryptProtectData` via `ctypes.windll.crypt32`) | Binds team SQLite database blobs (`.klo`) to the OS user credential store without plaintext keys on disk. |
| **Vault Encryption at Rest (Linux/Docker)** | `HKDF-SHA256` + `AES-256-GCM` (`KLO-AEAD1` envelope, 96-bit random nonce, AAD `KhietLabs-Vault-v1`) | Provides authenticated encryption and tamper detection for containerized multi-operator deployments. |
| **Portable Offline Backups** | `Argon2id` (`OPSLIMIT_INTERACTIVE`, `MEMLIMIT_INTERACTIVE`) + `NaCl SecretBox` (`XSalsa20-Poly1305`) | Memory-hard password-protected cross-machine backup archives (`KLB9` header). |
| **User Authentication & MFA** | `scrypt` (`N=32768, r=8, p=3`, 16-byte random salt) + RFC 6238 `TOTP` + single-use recovery codes | Protects local operator identities (`admin`, `lead`, `operator`, `viewer`) with constant-time `hmac.compare_digest` verification and login rate-limiting. |
| **Release & License Signing** | `Ed25519` (`PyNaCl` / WebCrypto PKCS#8) | Offline verification of `SHA256SUMS.sig` package catalogs, delegated store policies (`kl-store-13`), and device-bound license receipts (`kl-online-13`). |
| **Inter-Station Encrypted Relay** | `X25519` ephemeral `SealedBox` + `Ed25519` sender signature | End-to-end encrypted shift handover packets exchanged across air-gapped or regional stations (`shiftops/exchange.py`). |
| **Multi-Site Fleet Control Plane** | `TLS 1.3` Mutual TLS (`CERT_REQUIRED`) + SHA-256 DER Certificate Pinning | Zero-command telemetry & policy lease channel (`local`, `mfa`, `readonly`, `blocked`) with `±45s` clock-skew and monotonic `(site, boot) -> seq` replay defense. |

---

## 2. STRIDE Threat Model & Mitigations

### Spoofing & Cross-Site Request Forgery (CSRF / DNS Rebinding)
- **Threat:** A malicious web page visited by a NOC operator attempts to issue requests to `http://127.0.0.1:<port>` or rebind a domain name to the internal server IP.
- **Mitigation (`shiftops/server.py`):**
  1. Strict `Host` header validation against an explicit allowlist (`127.0.0.1:<ephemeral_port>` by default, or explicit `KHIETLABS_PUBLIC_HOST` entries in Docker mode).
  2. Every mutating request (`POST`/`PUT`/`DELETE`) requires **both** exact `Origin` matching and custom header `X-Shift: 1` + strict `Content-Type: application/json` (triggering CORS preflight in browsers, which receives no `Access-Control-Allow-Origin` header).
  3. Strict `Content-Security-Policy` (`default-src 'self'`, `default-src 'none'` on Cloudflare pages, `frame-ancestors 'none'`).

### Server-Side Request Forgery (SSRF) & DNS Rebinding on Connectors
- **Threat:** An administrator or compromised config points a Zabbix, Wazuh, or Webhook URL at cloud metadata (`169.254.169.254`, `168.63.129.16`, `100.100.100.200`) or uses a short-TTL DNS record that resolves to a public IP during validation and `127.0.0.1` during connection.
- **Mitigation (`shiftops/reader16.py`, `shiftops/webhooks.py`):**
  1. Only `https://` URLs with strict path patterns (`/api_jsonrpc.php` for Zabbix, fixed `/_search` index paths for Wazuh) are accepted; userinfo (`user:pass@`) and HTTP redirects (`301`/`302`) are rejected outright.
  2. `socket.getaddrinfo` is called **once**; every returned IPv4/IPv6 (including IPv4-mapped IPv6 `::ffff:x.x.x.x`) is checked against `permitted(ip)`.
  3. The raw TCP socket connects directly to the validated IP tuple and is wrapped with `ssl_context.wrap_socket(sock, server_hostname=host)`—eliminating the TOCTOU window between DNS validation and socket connection.

### Tampering & Split-Brain Ownership During Handover
- **Threat:** Two operators edit the same incident simultaneously, or an outgoing operator dumps 10 overdue tickets onto a colleague seconds before shift end without the colleague noticing.
- **Mitigation (`shiftops/brief21.py`, `shiftops/watch14.py`, `shiftops/store.py`):**
  1. **Two-Phase Ownership Transfer:** Offering an item (`offer`) sets a pending target without changing `owner` or extending `due`. SLA accountability remains with the current owner until the target operator executes `accept`.
  2. **Optimistic Concurrency Control (OCC):** Every item carries an integer `rev` (and drafts carry `draft_version`). Batch handoffs run inside `BEGIN IMMEDIATE` transactions; if any single row out of 12 has a stale `rev` or closed stage, the entire transaction rolls back (`409 conflict`).

### Payment Double-Charge & License Forgery
- **Threat:** Network timeout during checkout causes duplicate payment orders, or a user manipulates the payment redirect URL (`/?orderCode=...`) to unlock the desktop app.
- **Mitigation (`cloud/worker.mjs`, `shiftops/online13.py`):**
  1. The browser redirect URL renders a static informational page (`default-src 'none'`) and **never** activates a license or echoes query parameters.
  2. D1 `INSERT OR IGNORE INTO purchases` creates a durable reservation keyed by `SHA-256(device_key)` **before** executing the single `POST` to payOS. Uncertain `POST` failures move to `creating` / manual `review` rather than retrying `POST`.
  3. Only after verifying payOS's `HMAC-SHA256` signature, exact `amountPaid`, and unique bank transaction references in `transfer_refs` does the Worker sign an `Ed25519` receipt bound to the device hash.

---

## 3. Data Storage Architecture & Known Trade-offs

```mermaid
sequenceDiagram
    participant Client as Operator Browser
    participant API as FastAPI Middleware
    participant MemDB as In-Memory SQLite (Vault.conn)
    participant Disk as Encrypted .klo File

    Client->>API: POST /api/watch/action (X-Shift: 1, X-Workspace)
    API->>API: Validate Host, Origin, Session, MFA & Lease Policy
    API->>MemDB: Acquire RLock + BEGIN IMMEDIATE
    MemDB->>MemDB: Re-verify active member role & OCC revision
    MemDB->>MemDB: Mutate watch/history + append audit activity
    MemDB->>MemDB: COMMIT in RAM
    MemDB->>Disk: conn.serialize() -> zlib(level=1) -> DPAPI / AES-256-GCM
    Disk->>Disk: Write .saving -> flush() -> os.fsync() -> os.replace()
    alt Disk write fails (e.g. ENOSPC)
        MemDB->>MemDB: Deserialize previous committed ciphertext from RAM
    end
    API-->>Client: 200 OK (JSON)
```

### Design Trade-off Analysis
- **Why In-Memory `serialize()` + Full-File Atomic Rewrite?**
  - Standard SQLite encryption extensions (`SQLCipher`) require native C compilation outside Python's standard library, complicating zero-dependency Windows embedded distribution. By deserializing into `:memory:` and persisting via compressed `DPAPI` / `AES-256-GCM` atomic file replacement (`os.fsync` + `os.replace`), the entire database—including schema, indexes, and free pages—is authenticated as a single cryptographic message with zero partial-write corruption on power loss.
- **Scaling Ceiling & Evolution Path:**
  - For target small NOC/SOC teams (3–15 operators, `< 25 MB` compressed vault), commits complete in `< 8 ms`.
  - At sustained high-volume ingestion (`> 200 MB` database size), full-database serialization introduces $O(\text{DB\_SIZE})$ write amplification per commit. The planned scale-up path for large enterprise tenants is partitioning historical closed shifts into immutable monthly archive `.klo` segments or swapping the `Store` engine to **PostgreSQL / SQLCipher WAL** behind the existing `session(write=bool)` context-manager abstraction.
