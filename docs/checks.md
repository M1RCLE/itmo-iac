# Проверка стенда и демонстрация приложения

[Вернуться к отчёту](../README.md) · [Инструкция по развёртыванию](run.md)

**Показ v2 без облака.** Выполните `open app/index.html` на Mac или откройте файл из папки проекта. Режим симуляции описан в [README](../README.md). Для просмотра различий выполните `git diff v1 v2 -- profiles/`. Все последующие разделы относятся к запущенному стенду.

**Короткий показ на защите.** На Mac выполните разделы 1 и 2. Подключитесь к `cp1` по разделу 3, покажите узлы и реплики из раздела 4. В отдельном окне на Mac откройте приложение по разделу 5. Для проверки прав используйте раздел 6, для разбора ошибок — раздел 7.

Команды рассчитаны на развёрнутую `v1`. Они не создают и не удаляют облачные ресурсы. Активные ВМ и диски продолжают тарифицироваться. В каждом новом окне на Mac откройте корень проекта, где находятся `scripts/lab` и `terraform/`.

## 1. Какие ресурсы существуют в облаке?

**На Mac** проверьте выбранный каталог и фактическое состояние ресурсов.

```bash
yc config get folder-id
yc compute instance list
yc compute disk list
yc vpc subnet list
yc vpc security-group get itmo-iac-nodes
```

В каталоге `itmo-iac` ожидаются две ВМ со статусом `RUNNING`. Для `itmo-iac-cp1` ожидается зона `ru-central1-a`, для `itmo-iac-worker1` — `ru-central1-d`. Запишите их текущие внешние адреса из столбца `EXTERNAL IP`, если понадобится ручное подключение.

Для сравнения с последним сохранённым состоянием Terraform и версией кода выполните на Mac следующие команды.

```bash
terraform -chdir=terraform state list
terraform -chdir=terraform output -json inventory
git log -1 --oneline v1
```

Terraform показывает сохранённые данные. Если ВМ меняли через консоль, актуальные адреса уточняйте через `yc`. Не публикуйте полный файл состояния и приватные ключи.

## 2. Проходит ли стенд автоматическую проверку?

**На Mac** при наличии локального состояния Terraform и доступа по SSH выполните одну команду.

```bash
scripts/lab verify v1
```

Скрипт обновляет локальный inventory, сверяет CPU и RAM, проверяет права обоих пользователей, готовность узлов, Docker, rollout и два HTTP-маршрута. В конце у обеих ВМ должны быть `unreachable=0` и `failed=0`. Для чтения последнего сохранённого результата без нового запуска используйте следующую команду.

```bash
tail -n 25 .local/v1-verify.log
```

## 3. Как подключиться к нужному серверу?

**На Mac** задайте функцию в текущем терминале. Она получает внешний IP по имени ВМ из активного каталога `yc`. Для этого стенда ключи серверов сверены с облачной консолью и сохранены в `.local/known_hosts`. Если этого файла нет, SSH использует обычный список доверенных ключей. При первом входе сверьте отпечаток с консолью ВМ.

```bash
itmo_ssh() {
  local host ip
  host="$1"
  shift
  ip=$(yc compute instance get "itmo-iac-$host" --format json |
    python3 -c 'import json,sys; print(json.load(sys.stdin)["network_interfaces"][0]["primary_v4_address"]["one_to_one_nat"]["address"])') || return 1
  if [ -s .local/known_hosts ]; then
    set -- -o "UserKnownHostsFile=$PWD/.local/known_hosts" -o StrictHostKeyChecking=yes "$@"
  fi
  ssh -i "$HOME/.ssh/itmo_iac" -o ConnectTimeout=10 "$@" "ubuntu@$ip"
}
```

Для подключения к управляющему узлу выполните на Mac команду ниже.

```bash
itmo_ssh cp1
```

Команда `exit` вернёт вас на Mac. Для входа на рабочий узел используйте `itmo_ssh worker1`. Имена `cp1` и `worker1` назначены в Kubernetes, системное имя Ubuntu может отличаться.

## 4. Где запущены реплики и готовы ли они?

**На cp1** проверьте состояние кластера, Deployment, подов и сервиса.

```bash
sudo k3s kubectl get nodes -o wide
sudo k3s kubectl -n exam rollout status deployment/infra-demo --timeout=30s
sudo k3s kubectl -n exam get deploy,pods,svc -o wide
sudo k3s kubectl -n exam get endpointslices -l kubernetes.io/service-name=infra-demo
```

| Где смотреть | Что должно быть видно |
| --- | --- |
| Узлы, столбцы STATUS и CONTAINER-RUNTIME | Два `Ready`, среда `docker://…` |
| Deployment, READY и AVAILABLE | `2/2` и `2` |
| Поды, READY, STATUS и NODE | Два пода `1/1 Running`. NODE показывает размещение |
| Service и EndpointSlice | Внутренний адрес сервиса и адреса подов, на которые направляется трафик |

Для наблюдения в реальном времени выполните на cp1 следующую команду. Остановите просмотр сочетанием Ctrl+C.

```bash
sudo k3s kubectl -n exam get pods -o wide --watch
```

## 5. Как показать HTTP-запросы в браузере?

**На Mac, окно 1.** В этом окне сначала определите функцию из раздела 3. Команда ниже направляет локальный порт 8080 через cp1 на порт 80 сервиса внутри кластера. Она получает ClusterIP заново и работает независимо от предыдущего туннеля. Оставьте окно открытым.

```bash
service_ip=$(itmo_ssh cp1 -T -o 'RemoteCommand=sudo k3s kubectl -n exam get service infra-demo -o jsonpath={.spec.clusterIP}') &&
  test -n "$service_ip" &&
  itmo_ssh cp1 -N -o ExitOnForwardFailure=yes -L "127.0.0.1:8080:$service_ip:80"
```

**На Mac, окно 2.** Откройте [приложение](http://127.0.0.1:8080/) и [проверку здоровья](http://127.0.0.1:8080/health) в браузере или выведите ответы вместе с HTTP-кодами.

```bash
curl -i http://127.0.0.1:8080/
curl -i http://127.0.0.1:8080/health
curl -i http://127.0.0.1:8080/missing
```

| Путь | HTTP | Что показывает |
| --- | ---: | --- |
| `/` | 200 | `{"service": "infra-demo", "version": "v1"}` |
| `/health` | 200 | `{"status": "ok"}` |
| `/missing` | 404 | `{"error": "not found"}` — ожидаемая реакция на неизвестный путь |

Обе реплики возвращают одинаковый JSON. По одному ответу нельзя определить, какой под его обработал. После показа нажмите Ctrl+C в окне 1. Туннель закроется, приложение продолжит работать в облаке.

**На cp1** можно проверить сервис напрямую, даже если локальный порт занят.

```bash
service_ip=$(sudo k3s kubectl -n exam get svc infra-demo -o jsonpath='{.spec.clusterIP}')
curl -i "http://$service_ip/"
curl -i "http://$service_ip/health"
```

## 6. Какие ресурсы и права есть у пользователей?

**На каждой ВМ** выполните команды сначала на cp1, затем на worker1.

```bash
nproc
free -h
df -h /
systemctl is-active docker k3s
sudo docker image ls infra-demo
id developer
id admin
```

В v1 ожидаются 2 процессора, около 4 ГиБ памяти и два ответа `active`. В списке групп каждого пользователя должна присутствовать `docker`.

**На каждой ВМ** войдите в сессию developer. Внутри неё выполните Docker и kubectl без sudo.

```bash
sudo -iu developer
docker ps
kubectl get pods -n exam
kubectl auth can-i delete pods -n exam
exit
```

Повторите в сессии admin.

```bash
sudo -iu admin
docker ps
kubectl get pods -n exam
kubectl auth can-i delete pods -n exam
exit
```

Оба пользователя должны видеть контейнеры и поды. Проверка `auth can-i` только запрашивает разрешение и не удаляет поды. Ожидается `no` для developer и `yes` для admin. Эти роли действуют в пространстве имён `exam`.

## 7. Что смотреть при ошибке?

| Симптом | Первая проверка |
| --- | --- |
| SSH timeout или Ansible UNREACHABLE | На Mac сравните внешний IP с правилом TCP/22. VPN может менять адрес |
| SSH сообщает о смене ключа | Сверьте адрес ВМ и отпечаток ключа с облачной консолью |
| На Mac порт 8080 занят | Проверьте владельца порта. Для нового туннеля можно заменить локальный 8080 на 8081 и открыть соответствующий URL |
| На Mac нет ответа, но на cp1 сервис работает | Проверьте окно SSH-туннеля и актуальность ClusterIP |
| Под не готов или перезапускается | Посмотрите события, описание пода и логи приложения |
| Узел не в Ready | Проверьте журнал K3s непосредственно на проблемной ВМ |

**На Mac** проверьте адрес выхода в интернет, правило SSH и занятость порта. Запрос к api.ipify.org возвращает внешний IPv4 текущего соединения.

```bash
curl -4fsS --max-time 10 https://api.ipify.org
echo
yc vpc security-group get itmo-iac-nodes
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

**На cp1** посмотрите последние события и логи обеих реплик.

```bash
sudo k3s kubectl -n exam get events --sort-by=.metadata.creationTimestamp
sudo k3s kubectl -n exam describe pods -l app=infra-demo
sudo k3s kubectl -n exam logs -l app=infra-demo --prefix --tail=30
```

**На проблемной ВМ** проверьте сообщения служб.

```bash
sudo journalctl -u k3s -u docker --since '15 minutes ago' --no-pager -n 80
```

Перед публикацией вывода удалите токены и другие данные доступа. Для остановки расходов используйте [инструкцию по удалению стенда](run.md).
