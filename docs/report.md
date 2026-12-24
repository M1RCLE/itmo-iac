# Отчёт по итоговому проекту

[Репозиторий проекта](https://github.com/M1RCLE/itmo-iac) · Yandex Cloud · каталог `itmo-iac` · 24 декабря 2026 года

## Что приложить для каждой версии

| Проверка | Ожидание v1 | Ожидание v2 | Фактические результаты v1 / v2 |
| --- | --- | --- | --- |
| ВМ в Yandex Cloud | cp1 и worker1, по 2 vCPU / 4 ГиБ | cp1 прежний, worker1 4 vCPU / 8 ГиБ | Зоны ru-central1-a и ru-central1-d, по 2 vCPU, 4 ГиБ и 20 ГиБ HDD / cp1 без изменений, worker1 **2 vCPU и 8 ГиБ** по квоте |
| Готовность кластера | Оба узла Ready, Docker runtime | Оба узла Ready после изменения | Оба Ready, K3s v1.35.11+k3s1, Docker 29.1.3 / Оба Ready, Docker |
| Учётные записи на каждом узле | developer, admin | developer, admin, operator | developer и admin на обоих узлах / developer, admin, operator на обеих ВМ |
| Команды без sudo | docker ps и kubectl get pods | Те же команды для трёх пользователей | Обе команды успешно выполнены от каждого пользователя на двух узлах / Обе команды прошли для всех трёх пользователей на двух ВМ |
| Развёртывание | 2 доступные реплики, Service отвечает | 2 доступные реплики после rollout | 2/2 доступны, 0 перезапусков / 2/2 доступны, 0 перезапусков |
| HTTP | /health → ok, / → v1 | /health → ok, / → v2 | HTTP 200 на обоих маршрутах, ok и v1 / HTTP 200, ok и v2 |
| Версионирование | Хеш коммита v1 | Хеш коммита v2, разница профилей | `19b336c` / `85dbc8b` |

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

## Проверка v2 от 24 декабря 2026 года

План составлен с файлом `profiles/v2.tfvars.json` и дополнительным параметром `-var=worker_cpus=2` (эквивалент локального файла `.local/v2-quota.tfvars.json`, переданного последним). Лимит зоны ru-central1-d составлял 2 vCPU. Ресурсы изменены только по памяти. Исходный профиль тега v2 запрашивает 4 vCPU. Обычная команда `scripts/lab plan v2` снова предложит 4 vCPU.

Terraform обновил одну ВМ без создания или удаления ресурсов. После смены публичного адреса worker1 выполнен refresh-only с теми же параметрами. Ansible установил приложение и добавил operator. Команда `scripts/lab verify v2` завершилась с кодом 0. На cp1 прошли 14 задач, на worker1 прошли 4. Для каждой ВМ changed=0, failed=0 и unreachable=0.

```text
NAME      STATUS   ROLES           AGE     VERSION
cp1       Ready    control-plane   3h49m   v1.35.11+k3s1
worker1   Ready    <none>          3h48m   v1.35.11+k3s1
NAME                         READY   UP-TO-DATE   AVAILABLE   AGE     CONTAINERS   IMAGES                       SELECTOR
deployment.apps/infra-demo   2/2     2            2           3h48m   app          infra-demo:v2-ed38a2a61bc4   app=infra-demo

NAME                              READY   STATUS    RESTARTS   AGE   IP          NODE      NOMINATED NODE   READINESS GATES
pod/infra-demo-686c85b995-bp98h   1/1     Running   0          75s   10.42.1.4   worker1   <none>           <none>
pod/infra-demo-686c85b995-qcv8c   1/1     Running   0          71s   10.42.0.6   cp1       <none>           <none>

NAME                 TYPE        CLUSTER-IP      EXTERNAL-IP   PORT(S)   AGE     SELECTOR
service/infra-demo   ClusterIP   10.43.161.103   <none>        80/TCP    3h48m   app=infra-demo
deployment "infra-demo" successfully rolled out
```

Через туннель к ClusterIP проверены HTML, маршруты /, /health и /api/info. В браузере из 11 ответов /api/info четыре пришли от cp1 и семь от worker1. В счётчик вошли первый запрос при открытии и серия из десяти.

![Панель работающего сервиса v2](dashboard-v2-live.png)
