# Pulse

Учебный мониторинг трёх серверов. Загрузка CPU синтетическая, обновляется каждые две секунды. График показывает 31 расчётную точку за минуту. Для запуска нужны Docker и Compose v2. Для третьего задания также нужны kind и kubectl.

| Задание | Что проверить |
|---|---|
| [2. Docker](#2-docker) | Сохраняется ли счётчик в Redis после пересоздания контейнеров |
| [3. Kubernetes](#3-kubernetes) | Как Nginx распределяет запросы между тремя репликами |
| [4. Микросервисы](design/) | [Видео на английском](https://raw.githubusercontent.com/hanglider/pulse/324f020e4fbe2dea0b508a2df1331a39d871682a/design/Pulse.mp4?download=1), схемы и расчёт нагрузки |
| [5. RabbitMQ](messaging/) | Три операции, ручные подтверждения и очередь ошибок |
| [6. CI/CD](#6-cicd) | [Успешный запуск](https://github.com/hanglider/pulse/actions/runs/51379086506) и [Docker-образ](https://github.com/users/hanglider/packages/container/package/pulse-metrics) |

## Быстрый старт

Образы для Linux (amd64 и arm64) — [приложение](https://hub.docker.com/r/hanglider/pulse-app) и [Redis](https://hub.docker.com/r/hanglider/pulse-db).

```sh
git clone https://github.com/hanglider/pulse.git
cd pulse
docker compose pull
docker compose up -d --no-build --wait
```

Открой http://127.0.0.1:18080/ и дождись обновления графика. Внизу страницы отображаются имя контейнера и счётчик запросов. Выполняй остальные команды из каталога pulse в Bash или Zsh.

## 2. Docker

```sh
docker compose build
docker compose up -d --no-build --wait
curl -fsS http://127.0.0.1:18080/api
docker compose exec -T db redis-cli GET visits
docker compose down
docker compose up -d --wait
docker compose exec -T db redis-cli GET visits
curl -fsS http://127.0.0.1:18080/api
```

Выполняй проверку с закрытой вкладкой сайта. Каждый запрос к /api увеличивает visits в Redis. После пересоздания контейнеров оба GET должны показать одно значение, а последний curl — на единицу больше. Redis записывает операции в AOF на именованном томе data. Флаг down -v удаляет том.

Открой http://127.0.0.1:18080/ для просмотра. Остановка — docker compose down.

## 3. Kubernetes

Запусти один раз из корня проекта в отдельном терминале. Конфигурация локального кластера хранится отдельно.

```sh
export KUBECONFIG="$PWD/.kubeconfig"
kind create cluster --name pulse-lab --config kind.yaml --kubeconfig "$KUBECONFIG"
docker pull hanglider/pulse-app:v1
docker pull nginx:alpine
kind load docker-image hanglider/pulse-app:v1 nginx:alpine --name pulse-lab
kubectl create namespace pulse
kubectl -n pulse apply -f k8s
kubectl -n pulse rollout status deployment/backend
kubectl -n pulse rollout status deployment/frontend
kubectl -n pulse get pods,svc
for i in $(seq 1 20); do curl -fsS http://127.0.0.1:18081/api -w '\n'; done
```

Открой http://127.0.0.1:18081/ на хосте вне кластера. kind перенаправляет порт 18081 на NodePort 30080. Nginx передаёт запросы через ClusterIP backend на одну из трёх реплик. Сравни node с именами pod в выводе kubectl. В этом варианте Redis отключён, поэтому visits равен null. При повторных запросах в поле node должны появиться разные имена реплик.

Удаление локального стенда — kind delete cluster --name pulse-lab --kubeconfig "$PWD/.kubeconfig".

## 6. CI/CD

[Конфигурация GitLab CI](.gitlab-ci.yml) · [Запуск в GitHub Actions](https://github.com/hanglider/pulse/actions/runs/51379086506) · [Реестр GHCR](https://github.com/users/hanglider/packages/container/package/pulse-metrics)

В [GitHub Actions](.github/workflows/metrics.yml) сценарий [ci.py](ci.py) читает команды script и after_script из конфигурации GitLab. Очерёдность заданий и права задаёт сам workflow. Для запуска в GitLab нужен runner с поддержкой Docker-in-Docker в привилегированном режиме и включённый Container Registry.

1. Ruff проверяет код и форматирование. Unittest проверяет вычисления, ACK и отклонение ошибочных сообщений.
2. Docker Compose поднимает брокер и два процесса. Проверка читает журнал и достаёт ошибочное сообщение из DLQ.
3. После успешных проверок в main собирается образ для Linux amd64 с тегом полного SHA коммита. В GitHub он публикуется в GHCR, в GitLab используется реестр проекта. При проверке pull request публикация отключена.

Проверка опубликованной версии без брокера и исходников (ожидается 45.0) —

```sh
docker run --rm --platform linux/amd64 --entrypoint python \
  ghcr.io/hanglider/pulse-metrics:4f8a1d201219aeecc49a83a68ea06cb748a49d7e \
  -c 'from worker import calculate; print(calculate("mean", [30,45,60]))'
```
