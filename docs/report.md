# Отчёт по итоговому проекту

**Репозиторий:** заполнить после публикации. **Исполнитель, каталог Yandex Cloud, дата:** заполнить после запуска.

## Что приложить для каждой версии

| Проверка | Ожидание v1 | Ожидание v2 | Фактические результаты v1 / v2 |
| --- | --- | --- | --- |
| ВМ в Yandex Cloud | cp1 и worker1, по 2 vCPU / 4 ГиБ | cp1 прежний, worker1 4 vCPU / 8 ГиБ | Зоны ru-central1-a и ru-central1-d, по 2 vCPU, 4 ГиБ и 20 ГиБ HDD / — |
| Готовность кластера | Оба узла Ready, Docker runtime | Оба узла Ready после изменения | Оба Ready, K3s v1.35.11+k3s1, Docker 29.1.3 / — |
| Учётные записи на каждом узле | developer, admin | developer, admin, operator | developer и admin на обоих узлах / — |
| Команды без sudo | docker ps и kubectl get pods | Те же команды для трёх пользователей | Обе команды успешно выполнены от каждого пользователя на двух узлах / — |
| Развёртывание | 2 доступные реплики, Service отвечает | 2 доступные реплики после rollout | 2/2 доступны, 0 перезапусков / — |
| HTTP | /health → ok, / → v1 | /health → ok, / → v2 | HTTP 200 на обоих маршрутах, ok и v1 / — |
| Версионирование | Хеш коммита v1 | Хеш коммита v2, разница профилей | `19b336c` / `git rev-parse --short v2` |

Для каждой колонки сохраните скриншоты панели ВМ, `kubectl get nodes -o wide`, вывода `scripts/lab verify` и HTTP-ответа. Поместите изображения в `docs/screenshots/v1/` и `docs/screenshots/v2/` и добавьте ссылки в таблицу. Приложите команду, дату и результат. В отчёт включайте только вывод проверок без токенов, пароля, Terraform state и содержимого kubeconfig.

## Вывод после защиты

Укажите, какие ресурсы изменились по плану Terraform, как прошёл rollout, что вернул сервис и когда были удалены платные ресурсы. Пустая ячейка означает, что подтверждение ещё предстоит собрать.

## Проверка v1 от 24 декабря 2026 года

После `scripts/lab configure v1` Ansible завершил встроенные проверки с failed=0 и unreachable=0 на обоих узлах. Внешний Bash-скрипт завершился с кодом 127 из-за правки во время работы. Отдельно на cp1 выполнены `sudo k3s kubectl get nodes`, `sudo k3s kubectl -n exam get deploy,pods,svc` и запросы curl к / и /health через ClusterIP.

```text
NAME      STATUS   ROLES           AGE     VERSION
cp1       Ready    control-plane   2m34s   v1.35.11+k3s1
worker1   Ready    <none>          2m21s   v1.35.11+k3s1
NAME                         READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/infra-demo   2/2     2            2           115s

NAME                              READY   STATUS    RESTARTS   AGE
pod/infra-demo-7d554c7998-2pfzh   1/1     Running   0          115s
pod/infra-demo-7d554c7998-w7jw4   1/1     Running   0          114s

NAME                 TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)   AGE
service/infra-demo   ClusterIP   10.43.161.103   <none>        80/TCP    115s
{"service": "infra-demo", "version": "v1"}
{"status": "ok"}
```

Повторная проверка `scripts/lab verify v1` завершилась с кодом 0. На cp1 прошли 14 задач, на worker1 прошли 4. Для обоих узлов changed=0, unreachable=0, failed=0. В том числе проверены команды от developer и admin, состояние rollout и оба HTTP-маршрута.

## Подготовка v2

[Панель в режиме симуляции](dashboard-v2.png) показывает поведение приложения локально. [Результаты тестов](local-checks.md) относятся к коду. Облачные результаты v2 в таблице оставлены пустыми до развёртывания.
