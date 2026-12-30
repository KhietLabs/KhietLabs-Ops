import React, { useEffect, useState } from 'react'
import { BellRing, Check, Send, Trash2 } from 'lucide-react'
import { Any, api } from './types'

type T = (vi: string, en: string) => string

export default function Webhooks({ t }: { t: T }) {
  const [state, setState] = useState<Any>()
  const [url, setUrl] = useState('')
  const [chatId, setChatId] = useState('')
  const [redact, setRedact] = useState(true)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  async function load() {
    try {
      const s = await api('watch/webhook')
      setState(s)
      setRedact(s.redact_notes ?? true)
      setErr('')
    } catch {
      setErr(t('Không tải được cấu hình Webhook.', 'Could not load Webhook settings.'))
    }
  }

  useEffect(() => {
    load()
  }, [])

  async function save(e: React.FormEvent) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setMsg('')
    setErr('')
    try {
      const s = await api('watch/webhook', { action: 'save', url: url.trim(), chat_id: chatId.trim(), redact })
      setState(s)
      setUrl('')
      setChatId('')
      setMsg(t('Đã mã hóa và lưu cấu hình Webhook vào kho nhóm.', 'Webhook configuration encrypted and saved to vault.'))
    } catch (e) {
      const code = (e as Error).message
      setErr(
        code === 'webhook_chat_id'
          ? t('Telegram yêu cầu nhập Chat ID.', 'Telegram requires a Chat ID.')
          : t('URL không hợp lệ. Chỉ chấp nhận HTTPS hợp lệ.', 'Invalid URL. Only valid HTTPS endpoints are accepted.')
      )
    } finally {
      setBusy(false)
    }
  }

  async function ping() {
    if (busy) return
    setBusy(true)
    setMsg('')
    setErr('')
    try {
      const s = await api('watch/webhook', { action: 'test' })
      setState(s)
      setMsg(t('Đã gửi bản tin kiểm tra thành công.', 'Test alert delivered successfully.'))
    } catch {
      setErr(t('Gửi thử thất bại. Kiểm tra đường dẫn HTTPS, tường lửa và SSRF.', 'Test failed. Check HTTPS URL, firewall, and SSRF policy.'))
      await load()
    } finally {
      setBusy(false)
    }
  }

  async function clear() {
    if (busy) return
    setBusy(true)
    setMsg('')
    setErr('')
    try {
      const s = await api('watch/webhook', { action: 'clear' })
      setState(s)
      setMsg(t('Đã tắt cảnh báo Webhook.', 'Webhook alerts disabled.'))
    } catch {
      setErr(t('Không thể xóa cấu hình.', 'Could not clear configuration.'))
    } finally {
      setBusy(false)
    }
  }

  const stamp = (v: number) =>
    v ? new Date((v + 25200) * 1000).toISOString().slice(0, 19).replace('T', ' ') + ' ICT' : '—'

  return (
    <section className="wan24" aria-busy={busy}>
      <div className="wanIntro">
        <div>
          <h2>
            <BellRing /> {t('Cảnh báo Webhook tức thì', 'Outbound Webhook Alerts')}
          </h2>
          <p>
            {t(
              'Gửi thông báo HTTPS không chặn luồng (Slack, Microsoft Teams, Discord hoặc Telegram Bot) khi có sự cố P1, báo trưởng ca hoặc giao ca. Tự động chặn SSRF và DNS Rebinding.',
              'Send non-blocking HTTPS alerts (Slack, Microsoft Teams, Discord, or Telegram Bot) on P1 incidents, escalations, and handovers with built-in SSRF & DNS-rebinding defense.'
            )}
          </p>
        </div>
        <div className="wanAct">
          <button id="testWebhook" disabled={!state?.enabled || busy} onClick={ping}>
            <Send /> {t('Gửi thử', 'Send test')}
          </button>
          {state?.enabled && (
            <button id="clearWebhook" disabled={busy} onClick={clear}>
              <Trash2 /> {t('Tắt', 'Disable')}
            </button>
          )}
        </div>
      </div>

      {msg && (
        <p role="status">
          <Check /> {msg}
        </p>
      )}
      {err && <p role="alert">{err}</p>}

      <div className="wanGrid">
        <form onSubmit={save} style={{ display: 'grid', gap: '12px' }}>
          <label style={{ display: 'grid', gap: '6px', fontWeight: 600 }}>
            {t('URL HTTPS Webhook mới (Slack / Teams / Discord / Telegram)', 'New HTTPS Webhook URL (Slack / Teams / Discord / Telegram)')}
            <input
              id="webhookUrlInput"
              type="url"
              required
              placeholder={state?.masked_url || 'https://hooks.slack.com/services/...'}
              value={url}
              onChange={e => setUrl(e.target.value)}
              maxLength={512}
              autoComplete="off"
            />
          </label>
          <label style={{ display: 'grid', gap: '6px', fontWeight: 600 }}>
            {t('Telegram Chat ID (chỉ bắt buộc nếu dùng api.telegram.org)', 'Telegram Chat ID (required only for api.telegram.org)')}
            <input
              id="webhookChatInput"
              type="text"
              placeholder="-1001234567890"
              value={chatId}
              onChange={e => setChatId(e.target.value)}
              maxLength={64}
              autoComplete="off"
            />
          </label>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
            <input type="checkbox" checked={redact} onChange={e => setRedact(e.target.checked)} />
            <span>
              {t(
                'Ẩn tiêu đề và nội dung ghi chú sự cố (Khuyến nghị bảo mật dữ liệu khách hàng)',
                'Redact incident titles & notes (Recommended for customer PII protection)'
              )}
            </span>
          </label>
          <div>
            <button type="submit" className="primary" disabled={busy || !url.trim()}>
              {busy ? '…' : t('Lưu vào kho mã hóa', 'Save to encrypted vault')}
            </button>
          </div>
        </form>

        <div className="wanStats" aria-live="polite">
          <div>
            {t('Trạng thái', 'Status')}
            <strong>{state?.enabled ? state.provider.toUpperCase() : t('Đang tắt', 'Disabled')}</strong>
          </div>
          <div>
            {t('Đích đang lưu', 'Configured endpoint')}
            <strong>{state?.masked_url || '—'}</strong>
          </div>
          <div>
            {t('Đã gửi / Lỗi', 'Sent / Failed')}
            <strong>
              {state?.sent || 0} / {state?.failed || 0}
            </strong>
          </div>
          <div>
            {t('Lần gửi cuối', 'Last delivery')}
            <strong>{stamp(state?.last_sent || 0)}</strong>
          </div>
          {state?.last_error && <small>{t('Mã lỗi gần nhất: ', 'Last error: ') + state.last_error}</small>}
        </div>
      </div>
    </section>
  )
}
