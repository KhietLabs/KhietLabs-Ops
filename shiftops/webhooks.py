"""Hardened outbound webhook notifications (Slack, Teams, Discord, Telegram) with SSRF & DNS-rebinding defense."""
from __future__ import annotations
import http.client, json, os, queue, socket, ssl, threading, time
from urllib.parse import urlsplit
from .inputs import Invalid, check
from .reader16 import permitted
from .store import now


def parse_webhook_url(raw: str) -> tuple[str, int, str, str]:
    check(
        isinstance(raw, str)
        and 12 <= len(raw) <= 512
        and all(32 < ord(c) < 127 for c in raw)
        and raw.startswith('https://')
        and not any(c in raw for c in '\\#@'),
        'webhook_url',
    )
    url = urlsplit(raw)
    host = url.hostname
    port = url.port or 443
    check(bool(host) and not url.netloc.endswith(':') and url.port != 0 and bool(url.path) and url.path != '/', 'webhook_url')
    path = url.path + ('?' + url.query if url.query else '')
    provider = 'telegram' if host == 'api.telegram.org' else 'discord' if (host.endswith('discord.com') or host.endswith('discordapp.com')) else 'webhook'
    return host, port, path, provider


def mask_url(raw: str) -> str:
    if not raw:
        return ''
    try:
        u = urlsplit(raw)
        tail = u.path[-4:] if len(u.path) > 8 else ''
        return f'https://{u.hostname}/••••{tail}'
    except Exception:
        return 'https://••••'


def format_message(event: str, payload: dict, redact: bool = True) -> str:
    actor = payload.get('actor', 'system')
    team = payload.get('team', 'local')
    target = payload.get('target', '')
    site = payload.get('site', '')
    severity = payload.get('severity', '').upper()
    count = payload.get('count', 1)
    parts = [f'[KhietLabs Ops] {event}', f'team={team}', f'actor={actor}']
    if site:
        parts.append(f'site={site}')
    if severity:
        parts.append(f'severity={severity}')
    if target:
        parts.append(f'target={target}')
    if count and count > 1:
        parts.append(f'items={count}')
    if not redact and payload.get('title'):
        parts.append(f"title={str(payload['title'])[:120]}")
    return ' · '.join(parts)


def build_body(provider: str, text: str, event: str, payload: dict, telegram_chat_id: str = '', redact: bool = True) -> bytes:
    if provider == 'telegram':
        check(bool(telegram_chat_id), 'webhook_chat_id')
        body = {'chat_id': telegram_chat_id, 'text': text, 'disable_web_page_preview': True}
    elif provider == 'discord':
        body = {'content': text}
    else:
        clean_meta = {k: payload[k] for k in ('team', 'actor', 'target', 'site', 'severity', 'count') if payload.get(k)}
        if not redact and payload.get('title'):
            clean_meta['title'] = str(payload['title'])[:120]
        body = {'text': text, 'event': event, 'source': 'KhietLabs-Ops', 'timestamp': int(time.time()), 'meta': clean_meta}
    return json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode('utf8')


def deliver_https(url: str, body: bytes, timeout: float = 5.0) -> int:
    host, port, path, _ = parse_webhook_url(url)
    answers = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    check(bool(answers) and all(permitted(x[4][0]) for x in answers), 'webhook_ssrf_blocked')
    ctx = ssl.create_default_context()
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    conn = http.client.HTTPSConnection(host, port, timeout=timeout, context=ctx)
    try:
        sock = None
        for family, kind, proto, _, addr in answers[:3]:
            candidate = socket.socket(family, kind, proto)
            try:
                candidate.settimeout(timeout)
                candidate.connect(addr)
                sock = ctx.wrap_socket(candidate, server_hostname=host)
                break
            except ssl.SSLError:
                candidate.close()
                raise
            except OSError:
                candidate.close()
        check(sock is not None, 'webhook_offline')
        conn.sock = sock
        conn.request(
            'POST',
            path,
            body=body,
            headers={
                'Content-Type': 'application/json; charset=utf-8',
                'User-Agent': 'KhietLabs-Ops-Webhook/21',
                'Connection': 'close',
            },
        )
        resp = conn.getresponse()
        _ = resp.read(4096)
        check(200 <= resp.status < 300, f'webhook_http_{resp.status}')
        return resp.status
    except Invalid:
        raise
    except ssl.SSLError:
        raise Invalid('webhook_tls') from None
    except (OSError, http.client.HTTPException):
        raise Invalid('webhook_offline') from None
    finally:
        conn.close()


class Notifier:
    """Non-blocking bounded webhook dispatcher for shift handoffs and P1 escalations."""

    def __init__(self, url: str = '', telegram_chat_id: str = '', redact: bool = True, sender=deliver_https, async_worker: bool = True):
        self.lock = threading.Lock()
        self.sender = sender
        self.sent = 0
        self.failed = 0
        self.dropped = 0
        self.last_error = ''
        self.last_sent = 0
        self.loaded_from_vault = False
        self.queue: queue.Queue[tuple[str, bytes]] = queue.Queue(maxsize=64)
        self.worker_started = False
        self.use_async = async_worker
        self.url = ''
        self.telegram_chat_id = ''
        self.redact = True
        self.provider = 'disabled'
        if url.strip():
            self.configure(url, telegram_chat_id, redact)

    def _ensure_worker(self):
        if self.use_async and not self.worker_started:
            self.worker_started = True
            self.worker = threading.Thread(target=self._loop, daemon=True)
            self.worker.start()

    def configure(self, url: str, telegram_chat_id: str = '', redact: bool = True):
        clean_url = url.strip()
        clean_chat = telegram_chat_id.strip()
        if not clean_url:
            with self.lock:
                self.url = ''
                self.telegram_chat_id = ''
                self.redact = bool(redact)
                self.provider = 'disabled'
                self.last_error = ''
            return
        _, _, _, provider = parse_webhook_url(clean_url)
        if provider == 'telegram':
            check(bool(clean_chat), 'webhook_chat_id')
        with self.lock:
            self.url = clean_url
            self.telegram_chat_id = clean_chat
            self.redact = bool(redact)
            self.provider = provider
            self.last_error = ''
        self._ensure_worker()

    def sync_from_store(self, store):
        if self.loaded_from_vault or self.url:
            return
        try:
            with store.session() as db:
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='webhook_config'").fetchone():
                    row = db.execute('SELECT url, chat_id, redact FROM webhook_config WHERE id=1').fetchone()
                    if row and row[0]:
                        self.configure(row[0], row[1] or '', bool(row[2]))
            self.loaded_from_vault = True
        except Exception:
            pass

    def persist_to_store(self, store, url: str, telegram_chat_id: str = '', redact: bool = True) -> dict:
        self.configure(url, telegram_chat_id, redact)
        with store.session(True) as db:
            db.execute('CREATE TABLE IF NOT EXISTS webhook_config(id INTEGER PRIMARY KEY CHECK(id=1), url TEXT, chat_id TEXT, redact INTEGER, stamp TEXT)')
            if self.url:
                db.execute('INSERT OR REPLACE INTO webhook_config(id, url, chat_id, redact, stamp) VALUES(1, ?, ?, ?, ?)',
                           (self.url, self.telegram_chat_id, 1 if self.redact else 0, now()))
            else:
                db.execute('DELETE FROM webhook_config WHERE id=1')
        self.loaded_from_vault = True
        return self.status()

    @classmethod
    def from_env(cls) -> 'Notifier':
        url = os.environ.get('KHIETLABS_WEBHOOK_URL', '').strip()
        chat_id = os.environ.get('KHIETLABS_TELEGRAM_CHAT_ID', '').strip()
        redact = os.environ.get('KHIETLABS_WEBHOOK_INCLUDE_NOTES', '0').strip() != '1'
        if not url:
            return cls()
        return cls(url=url, telegram_chat_id=chat_id, redact=redact)

    def _send_one(self, url: str, body: bytes) -> bool:
        try:
            self.sender(url, body)
            with self.lock:
                self.sent += 1
                self.last_sent = int(time.time())
                self.last_error = ''
            return True
        except Exception as exc:
            with self.lock:
                self.failed += 1
                self.last_error = str(exc) if isinstance(exc, Invalid) else 'webhook_failed'
            return False

    def _loop(self):
        while True:
            url, body = self.queue.get()
            try:
                self._send_one(url, body)
            finally:
                self.queue.task_done()

    def notify(self, event: str, **payload) -> bool:
        with self.lock:
            url, provider, chat_id, redact = self.url, self.provider, self.telegram_chat_id, self.redact
        if not url:
            return False
        text = format_message(event, payload, redact=redact)
        body = build_body(provider, text, event, payload, chat_id, redact)
        if not self.use_async:
            return self._send_one(url, body)
        try:
            self.queue.put_nowait((url, body))
            return True
        except queue.Full:
            with self.lock:
                self.dropped += 1
                self.last_error = 'queue_full'
            return False

    def test_ping(self, actor: str, team: str) -> dict:
        with self.lock:
            url, provider, chat_id = self.url, self.provider, self.telegram_chat_id
        check(bool(url), 'webhook_disabled')
        text = format_message('webhook.test', {'actor': actor, 'team': team}, redact=True)
        body = build_body(provider, text, 'webhook.test', {'actor': actor, 'team': team}, chat_id, True)
        ok = self._send_one(url, body)
        check(ok, self.last_error or 'webhook_failed')
        return self.status()

    def status(self) -> dict:
        with self.lock:
            return {
                'enabled': bool(self.url),
                'provider': self.provider,
                'masked_url': mask_url(self.url),
                'has_chat_id': bool(self.telegram_chat_id),
                'redact_notes': self.redact,
                'sent': self.sent,
                'failed': self.failed,
                'dropped': self.dropped,
                'last_sent': self.last_sent,
                'last_error': self.last_error,
            }
