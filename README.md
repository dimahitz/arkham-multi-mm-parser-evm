# Arkham Multi Market Maker Parser — EVM

A Python script that extracts EVM addresses, counterparties, and token metadata for one or more Arkham entities by replaying a browser-captured `transfers` request.

> [!IMPORTANT]
> This is an unofficial community tool and is not affiliated with Arkham. It uses request data copied from your authenticated browser session. Follow Arkham's terms, applicable laws, and reasonable rate limits.

## English

### What it does

- Processes multiple Arkham entities in one run.
- Keeps EVM networks and ignores Solana and other non-EVM transfers.
- Extracts entity wallets, hot/cold/deposit wallets, counterparties, and token metadata.
- Classifies known market makers, funds, centralized exchanges, and decentralized exchanges when their labels are recognized.
- Writes per-entity and combined exports in CSV and JSON formats.
- Retries temporary network failures and handles HTTP `429` responses with a configurable delay.

### Requirements

- Python 3.9 or newer
- An Arkham account and access to the entity pages you want to process

Install the dependency:

```bash
python -m pip install -r requirements.txt
```

### Preparing an entity request

1. Sign in to Arkham and open an entity page, for example `https://arkm.com/explorer/entity/wintermute`.
2. Open Developer Tools (`F12`) and select **Network → Fetch/XHR**.
3. Find the `transfers?base=...` request.
4. Right-click it and choose **Copy → Copy as cURL**.
5. Create the `curl_files` directory if it does not exist.
6. Save the complete cURL command as `curl_files/<entity-id>.txt`. The filename must match the entity ID in the URL.

Examples:

```text
curl_files/wintermute.txt
curl_files/dwf-labs.txt
curl_files/gsr.txt
```

Repeat these steps for every entity you want to process.

### Running

```bash
python arkham_multi_mm_parser_evm.py
```

The script creates `arkham_output/` and writes per-entity files such as:

```text
wintermute_addresses_evm.csv
wintermute_special_wallets_evm.csv
wintermute_known_mm_fund_counterparties_evm.csv
wintermute_counterparties_evm.csv
wintermute_tokens_evm.csv
```

It also creates combined files, including:

```text
combined_market_makers_evm.json
combined_market_makers_evm.csv
combined_special_wallets_evm.json
combined_special_wallets_evm.csv
combined_known_mm_fund_counterparties_evm.json
combined_known_mm_fund_counterparties_evm.csv
combined_counterparties_evm.csv
combined_tokens_evm.csv
```

### Configuration

The main settings are constants near the top of the script:

- `START_OFFSET` — first pagination offset.
- `LIMIT` and `MAX_OFFSET` — pagination limits.
- `PAUSE_SECONDS` — delay between pages.
- `PAUSE_BETWEEN_ENTITIES_SECONDS` — delay between entities.
- `RATE_LIMIT_SLEEP_SECONDS` and `RATE_LIMIT_RETRIES` — rate-limit retry behavior.

If you repeatedly receive HTTP `429`, increase the pause values. To resume manually, set `START_OFFSET` to the last offset you reached.

### Security

Files in `curl_files/` can contain your Arkham session cookies and authorization headers. Never publish or share them. This repository ignores the entire directory, but you should still verify staged files before every commit. If a captured request is exposed, invalidate the affected session immediately.

The generated `arkham_output/` directory is ignored as well because exports may reveal your research targets or workflow.

### Limitations

- The script depends on Arkham's web-request format, which can change without notice.
- Classification is label- and keyword-based and may produce incomplete or incorrect categories.
- Output should be independently verified before it is used for research, compliance, or financial decisions.

### License

This project is available under the [MIT License](LICENSE).

---

## Русский

### Что делает скрипт

- Обрабатывает несколько сущностей Arkham за один запуск.
- Сохраняет только EVM-сети и игнорирует Solana и другие не-EVM переводы.
- Извлекает адреса сущности, горячие, холодные и депозитные кошельки, контрагентов и данные токенов.
- По известным меткам распознаёт маркет-мейкеров, фонды, централизованные и децентрализованные биржи.
- Создаёт отдельные и объединённые выгрузки в форматах CSV и JSON.
- Повторяет запросы при временных сетевых ошибках и обрабатывает HTTP `429` с настраиваемой задержкой.

### Требования

- Python 3.9 или новее
- Аккаунт Arkham и доступ к страницам нужных сущностей

Установите зависимость:

```bash
python -m pip install -r requirements.txt
```

### Подготовка запроса сущности

1. Войдите в Arkham и откройте страницу сущности, например `https://arkm.com/explorer/entity/wintermute`.
2. Откройте инструменты разработчика (`F12`) и выберите **Network → Fetch/XHR**.
3. Найдите запрос `transfers?base=...`.
4. Нажмите на него правой кнопкой и выберите **Copy → Copy as cURL**.
5. Создайте папку `curl_files`, если её ещё нет.
6. Сохраните полную cURL-команду в `curl_files/<entity-id>.txt`. Имя файла должно совпадать с ID сущности в URL.

Примеры:

```text
curl_files/wintermute.txt
curl_files/dwf-labs.txt
curl_files/gsr.txt
```

Повторите эти действия для каждой нужной сущности.

### Запуск

```bash
python arkham_multi_mm_parser_evm.py
```

Скрипт создаст папку `arkham_output/` с отдельными файлами для каждой сущности, например:

```text
wintermute_addresses_evm.csv
wintermute_special_wallets_evm.csv
wintermute_known_mm_fund_counterparties_evm.csv
wintermute_counterparties_evm.csv
wintermute_tokens_evm.csv
```

Также будут созданы объединённые файлы:

```text
combined_market_makers_evm.json
combined_market_makers_evm.csv
combined_special_wallets_evm.json
combined_special_wallets_evm.csv
combined_known_mm_fund_counterparties_evm.json
combined_known_mm_fund_counterparties_evm.csv
combined_counterparties_evm.csv
combined_tokens_evm.csv
```

### Настройка

Основные параметры находятся в начале скрипта:

- `START_OFFSET` — начальный offset пагинации.
- `LIMIT` и `MAX_OFFSET` — ограничения пагинации.
- `PAUSE_SECONDS` — задержка между страницами.
- `PAUSE_BETWEEN_ENTITIES_SECONDS` — задержка между сущностями.
- `RATE_LIMIT_SLEEP_SECONDS` и `RATE_LIMIT_RETRIES` — поведение при ограничении запросов.

Если часто появляется HTTP `429`, увеличьте задержки. Для ручного продолжения укажите последний достигнутый offset в `START_OFFSET`.

### Безопасность

Файлы в `curl_files/` могут содержать cookies сессии Arkham и заголовки авторизации. Никогда не публикуйте и не передавайте их. Папка полностью исключена из Git, но перед каждым коммитом всё равно проверяйте подготовленные файлы. Если сохранённый запрос попал в открытый доступ, немедленно завершите соответствующую сессию.

Папка с результатами `arkham_output/` тоже исключена: выгрузки могут раскрывать цели исследования или ваш рабочий процесс.

### Ограничения

- Скрипт зависит от формата веб-запросов Arkham, который может измениться без предупреждения.
- Классификация основана на метках и ключевых словах, поэтому категории могут быть неполными или ошибочными.
- Перед использованием результатов в исследованиях, комплаенсе или финансовых решениях проверяйте их независимо.

### Лицензия

Проект распространяется по условиям [лицензии MIT](LICENSE).
