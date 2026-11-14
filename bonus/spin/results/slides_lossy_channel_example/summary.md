# HW5 — результаты проверки модели

Инструмент: Spin (Spin Version 6.5.2 -- 6 December 2019). Модель: `lossy_channel.pml`.

| Свойство | Вид и смысл | Формула | Результат | Время, с | Материалы |
|---|---|---|---:|---:|---|
| `p_sent_bound` | Safety: В модели никогда не отправляется больше N сообщений. | `G(sent <= N)` | **true** (ожидалось true) | 0.533 | [лог](p_sent_bound/spin.log) |
| `p_receive_bound` | Safety: Получено не больше сообщений, чем отправлено. | `G(received <= sent)` | **true** (ожидалось true) | 0.442 | [лог](p_receive_bound/spin.log) |
| `p_capacity_bound` | Safety: Число сообщений в канале не превышает его ёмкость CAP. | `G(in_flight <= CAP)` | **true** (ожидалось true) | 0.433 | [лог](p_capacity_bound/spin.log) |
| `p_message_accounting` | Safety: Каждое отправленное сообщение доставлено, потеряно или ещё находится в канале. | `G(sent = received + dropped + in_flight)` | **true** (ожидалось true) | 0.429 | [лог](p_message_accounting/spin.log) |
| `p_delivery_response` | Liveness / response: После отправки всех сообщений все они когда-нибудь будут доставлены. | `G(sent = N -> F(received = N))` | **false** (ожидалось false) | 0.432 | [лог](p_delivery_response/spin.log), [контрпример](p_delivery_response/counterexample.txt) |
| `p_eventual_completion` | Liveness: Когда-нибудь будут доставлены все сообщения. | `F(received = N)` | **false** (ожидалось false) | 0.426 | [лог](p_eventual_completion/spin.log), [контрпример](p_eventual_completion/counterexample.txt) |

## Интерпретация

Safety-свойства должны быть истинны для всех достижимых состояний. Ложные liveness-свойства показывают, что модель допускает бесконечное исполнение без полной доставки: среда может удерживать `loss = true` или терять сообщения. Это не нарушение safety-инварианта; это контрпример к обещанию прогресса без предположения о честности канала.

Spin в данной модели запускается без fairness-предположений. Partial order reduction включён по умолчанию; bitstate не включался. Каждая проверка запускается отдельно для выбранного inline LTL claim. Команды точного воспроизведения приведены в README.

Пути к подробным логам и трассам указаны относительно каталога `results/`.
