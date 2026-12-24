# Локальная проверка проекта

При подготовке исходников выполнены следующие проверки:

- Python unittest отправил HTTP-запросы обработчику через локальную пару сокетов. Проверены ответы для v1 и v2, маршрут здоровья и код 404.
- Ansible разобрал inventory и прошёл `--syntax-check`. Для обоих профилей шаблонизатор Ansible отрендерил Deployment, Service, права пользователей, kubeconfig и конфигурацию K3s. Селекторы приложения и Service совпали.
- Проверен синтаксис Bash-сценария управления стендом.

Terraform 1.17.3 с провайдером Yandex Cloud 0.270.0 прошёл fmt, init, validate и plan v1 на macOS arm64. В плане шесть новых ресурсов, включая две ВМ по 2 vCPU и 4 ГиБ в зонах ru-central1-a и ru-central1-d. Провайдер установлен из зеркала Яндекса с локальной контрольной суммой для darwin_arm64.

Образ собран на двух ВМ. Проверки v1 приведены в [отчёте](report.md). Облачная проверка v2 выполнена позже с ограничением в 2 vCPU на worker1.

## Локальные проверки v2

- `python3 -B -m unittest discover -s app -v` — 5 тестов прошли, включая HTML, JSON и передачу имени узла и пода.
- `terraform fmt -check -recursive terraform` и `terraform -chdir=terraform validate` прошли. Квоты этими командами не проверяются.
- `ansible-playbook -i ansible/inventory.example.yml ansible/site.yml --syntax-check` и `ansible-playbook -i ansible/inventory.example.yml ansible/check.yml -e @profiles/v2.tfvars.json` прошли локально.
- В Chrome проверены переключение версий, маршрут запросов при симуляции сбоя и восстановление пода. На ширине 390 пикселей страница помещается в экран.

Результаты последующего развёртывания на ВМ приведены в [отчёте](report.md).
