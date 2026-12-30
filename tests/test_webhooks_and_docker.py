import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient

from shiftops import server, teams, webhooks
from shiftops.inputs import Invalid
from tests import test_sla_contracts


class CrossPlatformVaultAndDockerTests(unittest.TestCase):
    def test_aead_vault_roundtrip_and_tamper_detection(self):
        key = 'khietlabs-production-master-key-32chars-minimum!'
        plaintext = b'SQLite format 3\x00test-payload-for-linux-docker-vault'
        blob = teams.aead_protect(plaintext, key, opening=False)
        self.assertTrue(blob.startswith(b'KLO-AEAD1\x00'))
        self.assertNotIn(b'SQLite format 3', blob)
        self.assertEqual(teams.aead_protect(blob, key, opening=True), plaintext)

        # Reject short master keys
        with self.assertRaises(Invalid):
            teams.aead_protect(plaintext, 'too-short', opening=False)

        # Reject wrong master key or tampered ciphertext
        with self.assertRaises(Invalid):
            teams.aead_protect(blob, 'different-production-master-key-32chars-minimum!', opening=True)
        tampered = bytearray(blob)
        tampered[-1] ^= 0xFF
        with self.assertRaises(Invalid):
            teams.aead_protect(bytes(tampered), key, opening=True)

    def test_multi_host_allowlist_and_csrf_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = server.make_app(
                Path(tmp) / 'shifts.db',
                '127.0.0.1:8080',
                extra_hosts=('ops.internal:8080', '192.168.10.20:8080'),
            )
            with TestClient(app) as client:
                # Permitted LAN host works
                r_ok = client.get('/healthz', headers={'Host': 'ops.internal:8080'})
                self.assertEqual(r_ok.status_code, 200)

                # Unlisted host is blocked (DNS-rebinding defense)
                r_bad = client.get('/healthz', headers={'Host': 'evil.attacker.local:8080'})
                self.assertEqual(r_bad.status_code, 403)

                # Cross-origin POST is blocked even on permitted host
                r_csrf = client.post(
                    '/api/pilot',
                    content=b'{"data":""}',
                    headers={
                        'Host': 'ops.internal:8080',
                        'Origin': 'http://evil.attacker.local:8080',
                        'Content-Type': 'application/json',
                        'X-Shift': '1',
                    },
                )
                self.assertEqual(r_csrf.status_code, 403)


class WebhookSecurityAndDispatchTests(unittest.TestCase):
    setUp = test_sla_contracts.Policy.setUp
    create = test_sla_contracts.Policy.create
    enroll = test_sla_contracts.Policy.enroll
    start = test_sla_contracts.Policy.start
    post = test_sla_contracts.Policy.post

    def test_webhook_url_validation_and_ssrf_defense(self):
        # Reject plain HTTP, embedded credentials, or empty path
        for bad in (
            'http://hooks.slack.com/services/T1/B1/X1',
            'https://user:secret@hooks.slack.com/services/T1/B1/X1',
            'https://hooks.slack.com/',
        ):
            with self.assertRaises(Invalid):
                webhooks.parse_webhook_url(bad)

        # Block cloud metadata / loopback SSRF on delivery
        with patch('shiftops.webhooks.socket.getaddrinfo', return_value=[(2, 1, 6, '', ('169.254.169.254', 443))]):
            with self.assertRaises(Invalid) as ctx:
                webhooks.deliver_https('https://hooks.example.com/webhook', b'{}')
            self.assertEqual(str(ctx.exception), 'webhook_ssrf_blocked')

    def test_slack_and_telegram_formatting_with_note_redaction(self):
        delivered = []
        notifier = webhooks.Notifier(
            url='https://api.telegram.org/bot123456:ABCDEF/sendMessage',
            telegram_chat_id='-100998877',
            redact=True,
            sender=lambda url, body: delivered.append((url, json.loads(body.decode('utf8')))) or 200,
            async_worker=False,
        )
        ok = notifier.notify(
            'incident.escalated',
            team='noc-vn',
            actor='nam.noc',
            site='HN',
            severity='critical',
            title='Sensitive customer circuit identifier',
        )
        self.assertTrue(ok)
        self.assertEqual(len(delivered), 1)
        _, payload = delivered[0]
        self.assertEqual(payload['chat_id'], '-100998877')
        self.assertIn('incident.escalated', payload['text'])
        self.assertNotIn('Sensitive customer circuit identifier', payload['text'])

    def test_admin_only_webhook_endpoint_and_action_trigger(self):
        self.start()
        sent = []
        self.app.state.webhooks = webhooks.Notifier(
            url='https://hooks.slack.com/services/T000/B000/XXXX',
            sender=lambda url, body: sent.append(json.loads(body.decode('utf8'))) or 200,
            async_worker=False,
        )
        # Non-admin roles cannot access /api/watch/webhook
        for role in ('operator', 'lead', 'viewer'):
            self.assertFalse(teams.access(role, 'GET', '/api/watch/webhook'))
            self.assertFalse(teams.access(role, 'POST', '/api/watch/webhook'))

        # Admin can test webhook and critical incident opening triggers alert
        status = self.post('watch/webhook').json()
        self.assertEqual(status['sent'], 1)
        self.post('watch/action', action='open', title='Core router down', site='HN', severity='critical', note='Investigating fiber cut')
        self.assertEqual(len(sent), 2)
        self.assertEqual(sent[1]['event'], 'incident.open')
        self.assertEqual(sent[1]['meta']['severity'], 'critical')

        # Admin can save new encrypted webhook URL to vault and clear it
        saved = self.post('watch/webhook', action='save', url='https://hooks.slack.com/services/T111/B222/YYYY', redact=True).json()
        self.assertTrue(saved['enabled'])
        self.assertIn('hooks.slack.com', saved['masked_url'])
        self.assertNotIn('T111/B222', saved['masked_url'])
        self.assertIn('••••', saved['masked_url'])
        cleared = self.post('watch/webhook', action='clear').json()
        self.assertFalse(cleared['enabled'])
