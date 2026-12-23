# Развёртывание в Yandex Cloud

Запускайте команды из корня проекта. Архив delivery/itmo-iac.bundle содержит старую версию для VK Cloud. Для Яндекс Облака используйте текущие файлы и один каталог terraform с общим состоянием для обеих версий.

## 1. Подготовить рабочую машину

Нужны Terraform 1.5+ ветки 1.x, Python 3, OpenSSH, Ansible Core 2.16+ и [Yandex Cloud CLI](https://yandex.cloud/ru/docs/cli/quickstart). Выполните `yc init`, если профиль ещё не настроен. Выберите облако и каталог itmo-iac. Для v1 в каждой из зон ru-central1-a и ru-central1-d нужны 2 vCPU, 4 ГиБ RAM и 20 ГиБ сетевого HDD. Для облака нужны две ВМ, два публичных IPv4, сеть, две подсети и группа безопасности. После apply облако начисляет плату за ресурсы.

Создайте ключ командой `ssh-keygen -t ed25519 -f ~/.ssh/itmo_iac`, если его ещё нет. Добавьте ключ в агент командой `ssh-add ~/.ssh/itmo_iac`.

Если terraform/terraform.tfvars отсутствует, скопируйте terraform/terraform.tfvars.example под этим именем. Получите значения в порядке cloud_id, folder_id, image_id и внешний адрес для operator_cidr.

```bash
yc config get cloud-id
yc config get folder-id
yc compute image get-latest-from-family ubuntu-2404-lts --folder-id standard-images
curl -4 https://api.ipify.org
```

Добавьте к IPv4 маску /32. При смене сети обновите адрес и повторите plan. Сохраните один image_id для обеих версий. Скрипт получает IAM-токен из yc для plan и apply или использует заданный YC_TOKEN. Для установки провайдера применяется зеркало Яндекса из terraform/cli.tfrc. Не публикуйте локальные параметры, планы, состояние и закрытые ключи.

## 2. Проверить код локально

```bash
python3 -B -m unittest discover -s app -v
ansible-playbook -i ansible/inventory.example.yml ansible/site.yml --syntax-check
ansible-playbook -i ansible/inventory.example.yml ansible/check.yml -e @profiles/v1.tfvars.json
TF_CLI_CONFIG_FILE="$PWD/terraform/cli.tfrc" terraform -chdir=terraform init
terraform -chdir=terraform validate
```

Для отдельной проверки приложения можно выполнить `docker build -t infra-demo:local app`, затем `docker run --rm -p 127.0.0.1:8080:8080 -e PROJECT_VERSION=v1 infra-demo:local`. Из другого терминала проверьте `curl http://127.0.0.1:8080/` и `curl http://127.0.0.1:8080/health`.

## 3. Развернуть v1

```bash
scripts/lab plan v1
scripts/lab apply v1
```

Перед apply прочитайте план со списком платных ресурсов. Скрипт применяет сохранённый план и создаёт `.local/inventory.yml` с адресами из Terraform. После изменения ресурсов публичный IP может измениться. Проверьте отпечатки SSH-ключей узлов через консоль облака и примите их при первом SSH-соединении с каждым адресом из inventory. Для отдельного ключа можно задать `export ANSIBLE_PRIVATE_KEY_FILE="$HOME/.ssh/itmo_iac"`.

```bash
scripts/lab configure v1
scripts/lab verify v1
```

Ansible ждёт завершения cloud-init, обновляет Ubuntu, устанавливает Docker и фиксированный выпуск K3s, подключает worker по внутреннему адресу и собирает образ на обоих узлах. Сначала создаётся namespace `exam`, затем приложение и персональные права. Контрольный прогон проверяет обе ВМ и запрос к ClusterIP. Логи пишутся в `.local/v1-configure.log` и `.local/v1-verify.log`. После устранения сетевой ошибки повторите ту же команду configure.

## 4. Показать приложение и доступ

Откройте SSH-сессию на cp1 под облачным SSH-пользователем. Команды ниже выполняются на этой ВМ:

```bash
sudo k3s kubectl get nodes -o wide
sudo k3s kubectl -n exam get deploy,pods,svc -o wide
sudo -iu developer
docker ps
kubectl get pods
exit
sudo k3s kubectl -n exam port-forward service/infra-demo 8080:80
```

Пока port-forward работает, во второй SSH-сессии на cp1 выполните `curl http://127.0.0.1:8080/`. Версия ответа должна совпадать с профилем. Сохраните доказательства v1 до изменения инфраструктуры.

У `admin` роль admin в namespace `exam`, у остальных — view. На узлах kubeconfig каждого пользователя хранится с режимом 0600. Доступ к локальному Docker через группу docker даёт широкие права на самой ВМ. Учетные записи предназначены для доверенных участников учебного стенда.

## 5. Применить v2

Для worker1 нужны 4 vCPU и 8 ГиБ RAM в ru-central1-d. Если лимит ядер в этой зоне равен 2, заранее [запросите увеличение](https://yandex.cloud/ru/docs/quota-manager/operations/set-quotas) до 4 и дождитесь подтверждения. Проверить квоту можно до создания платных ресурсов. Успешный plan сам по себе не подтверждает наличие квоты.

Перед переходом сохраните проверенную базовую версию в Git. Во второй ревизии добавьте profiles/v2.tfvars.json. Каталог с Terraform state должен остаться тем же. План должен показать изменение CPU и RAM worker с остановкой ВМ. Если в плане появляется замена control plane, остановитесь и проверьте образ, зону, параметры провайдера и выбранный state.

```bash
scripts/lab plan v2
scripts/lab apply v2
scripts/lab configure v2
scripts/lab verify v2
```

Worker получит 4 vCPU и 8 ГиБ RAM, на обеих ВМ появится operator, приложение вернёт v2. Если облако пересоздало worker с тем же именем и K3s сообщает о несовпадении node password, убедитесь в консоли облака, что старой ВМ больше нет. Удалите устаревшую регистрацию командой `sudo k3s kubectl delete node worker1` на cp1 и повторите configure. При смене SSH host key сверьте новый отпечаток с консолью перед обновлением known_hosts.

## 6. Сдать и удалить стенд

Перенесите подтверждённые результаты в [отчёт](report.md), приложите скриншоты, сохраните отчёт отдельным коммитом после тега v2. Для публикации в своём пустом репозитории задайте его URL как origin и отправьте ветку main и теги. Сохраните Terraform state до окончания практики.

После демонстрации подготовьте план удаления для последней развёрнутой версии. Изучите список удаляемых ресурсов, затем отдельно примените его:

```bash
scripts/lab destroy-plan v2
scripts/lab destroy v2
unset YC_TOKEN
```

В панели Yandex Cloud проверьте удаление обеих ВМ, дисков и публичных IP. Для стенда, остановленного на v1, используйте v1 в обеих командах.
