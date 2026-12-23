# 5. Расчёты через RabbitMQ

![Маршрутизация сообщений](../design/6.png)

Запускай из корня репозитория в Docker Compose v2. Брокер доступен только в сети Compose. Учебная пара логина и пароля предназначена для локального запуска.

```sh
docker compose -f messaging/compose.yaml up -d --build --wait
docker compose -f messaging/compose.yaml logs -f producer consumer
```

Раз в две секунды producer отправляет JSON в direct exchange `metrics`. Ключ маршрутизации совпадает с именем очереди. Consumer подтверждает сообщение после записи результата в журнал. Останови просмотр через Ctrl+C.

| Ключ | Вход | Результат |
|---|---|---|
| mean | 30, 45, 60 | 45 |
| peak | 48, 71, 33 | 71 |
| ratio | 36, 80 | 45% |
| ratio | 42, 0 | REJECT → failed |

При делении на ноль consumer выполняет `basic_reject(requeue=False)`. RabbitMQ пересылает сообщение через стандартный обменник в DLQ `failed`. После восьми секунд проверь очереди и заголовок `x-death`. Команда check возвращает сообщение обратно в очередь.

```sh
docker compose -f messaging/compose.yaml exec -T rabbit rabbitmqctl list_queues name messages_ready
docker compose -f messaging/compose.yaml exec -T consumer python worker.py check
```

Автопроверка поднимает стенд, ищет три результата и отказ в журнале, затем читает DLQ. Запускай на свежем стенде. Последняя команда удаляет и учебный том очередей.

```sh
sh messaging/smoke.sh
docker compose -f messaging/compose.yaml down -v
```
