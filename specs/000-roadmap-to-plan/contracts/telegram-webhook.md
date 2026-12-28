# Channel contract: Telegram webhook (used from unit 001; defined now)

The core talks only to the `ChannelAdapter` port. Telegram is one implementation (CH-1, D12).

```python
class ChannelAdapter(Protocol):
    async def send_nudge(self, link: ChannelLink, nudge: NudgeView) -> DeliveryReceipt: ...
    async def send_text(self, link: ChannelLink, text: str, buttons: list[Button] | None = None, silent: bool = False) -> DeliveryReceipt: ...
    async def answer_action(self, action_id: str, toast: str) -> None: ...
    def parse_inbound(self, payload: dict) -> InboundEvent | None: ...   # → ButtonPressed | TextReceived | LinkStarted
```

## Endpoint
`POST /telegram/webhook/{path_secret}`
- Telegram is registered with `setWebhook(url, secret_token=<random 32>)`.
- The server **rejects** a request unless the `X-Telegram-Bot-Api-Secret-Token` header matches, *and* the path secret matches.
- Updates from any `chat.id` other than the linked one get the generic reply "This is a private instructor", and nothing is stored (FR-015 of 001).
- The server always returns `200` quickly. Work is queued, so Telegram doesn't retry.

## Linking (one time)
1. The web app sends `POST /api/channels/telegram/link-code` and gets back `{ deep_link: "https://t.me/<bot>?start=<code>", expires_at }`. The code is single-use, valid for 10 minutes, and stored only as a hash.
2. The learner taps the link, then **Start** in Telegram. The bot receives `/start <code>`.
3. The server checks the code and stores `channel_link.external_chat_id` (encrypted). The bot replies: "Linked. Professor Agenty will nudge you here."

## Outbound nudge: two messages (PQ-3)
| # | Telegram call | Content | Notifies? |
|---|---|---|---|
| 1 | `sendMessage` | `"{instructor}: time for tonight's session."` | yes (generic text; this is all the lock screen shows) |
| 2 | `sendMessage` with `disable_notification=true` and an `inline_keyboard` | The intention echo + mission + target + station progress | silent |

The inline keyboard's `callback_data` (≤ 64 bytes) is `n:{session_short_id}:{option}`, with option ∈ `start|ten|later|another|cant`. Sub-menus use the same prefix, e.g. `n:{id}:later:30`.

## Inbound
| Telegram update | InboundEvent | Handling |
|---|---|---|
| `callback_query` with `n:…` | `ButtonPressed(session_id, option, arg)` | Idempotent: the first answer wins (001 FR-006). `answerCallbackQuery` within 5 s. |
| `message.text` while a note is open | `TextReceived(kind=note_part)` | Appended to the open note |
| `message.text` otherwise | `TextReceived(kind=free_text)` | Unit 002: an LLM parse into an action. Unit 001: a fixed reply asking the learner to use the buttons. |
| `/start <code>` | `LinkStarted(code)` | The linking flow |

## Delivery guarantees
- Outbound messages go through an **outbox** table, `(session_id, kind)` unique, which gives exactly once.
- A send is retried with backoff for up to 60 s. After that, it's recorded as `delivery_failed`.
- Telegram's 429 `retry_after` is respected.
