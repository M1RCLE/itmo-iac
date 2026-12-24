# Протокол проверки двух версий стенда

24 декабря 2026 года · Yandex Cloud · каталог `itmo-iac` · [Отчёт](../README.md)

## Изменения инфраструктуры

| Запуск Terraform | Создано | Изменено | Удалено |
| --- | ---: | ---: | ---: |
| `v1` · `19b336c` | 6 | 0 | 0 |
| `v2` · `85dbc8b` | 0 | 1 | 0 |

При первом запуске Terraform создал сеть, две подсети, группу безопасности и две ВМ. При втором запуске увеличил память `worker1` с 4 до 8 ГиБ. После файла профиля `v2` был передан дополнительный файл переменных со значением `worker_cpus = 2` из-за квоты зоны. После перезапуска ВМ её публичный IP изменился. Состояние Terraform и список адресов Ansible обновлены через `refresh-only` и `terraform output`.

## Проверка Ansible

Команды `scripts/lab verify v1` и `scripts/lab verify v2` завершились с кодом 0. Итоги обоих запусков совпали.

| Узел | Успешные задачи | Изменения | Ошибки | Недоступность узла |
| --- | ---: | ---: | ---: | ---: |
| `cp1` | 14 | 0 | 0 | 0 |
| `worker1` | 4 | 0 | 0 | 0 |

На каждой ВМ проверены `docker ps` и `kubectl get pods -n exam` без sudo. В первой версии команды выполнили `developer` и `admin`, во второй — также `operator`.

## Kubernetes и HTTP

Состояние узлов и приложения зафиксировано командами `kubectl get nodes` и `kubectl -n exam get deploy,pods,svc`. Запросы к `/` и `/health` отправлены через Service `infra-demo`.

| Запрос | v1 | v2 |
| --- | --- | --- |
| `GET /` | HTTP 200, версия `v1` | HTTP 200, версия `v2` |
| `GET /health` | HTTP 200, статус `ok` | HTTP 200, статус `ok` |

### v1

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

[Снимок экрана v1](v1.png)

### v2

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

Панель открыта через SSH-туннель к внутреннему адресу сервиса. Из 11 запросов к `/api/info` четыре обработал `cp1`, семь — `worker1`. Имена подов в ответах совпали с выводом Kubernetes.

![Распределение запросов между подами v2](dashboard-v2-live.png)
