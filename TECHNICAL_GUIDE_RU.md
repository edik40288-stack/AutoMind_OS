# AutoMind OS — техническая подготовка к собеседованию

## 1. Что делает продукт
Принимает диагностические данные автомобиля, приводит их к внутренним моделям, ранжирует возможные причины неисправности и предлагает проверочные действия. Источники в коде: simulator, ручной импорт и физический ELM327 в legacy scan flow. AI — дополнительный слой объяснения, не источник истины.

## 2. Два реальных потока

### Legacy scan flow
1. Web UI вызывает POST /api/scan в app/main.py.
2. При simulator используется app/simulator.py; при физическом сканировании создаётся ELM327 из app/elm327.py.
3. ELM327 открывает serial/COM port, инициализирует адаптер AT-командами, читает DTC и поддерживаемые live PIDs.
4. Формируется ScanResult.
5. finalize() передаёт данные в app/diagnosis.py.
6. Опционально вызывается app/ai_engine.py.
7. Результат сохраняется через app/database.py.

### Session API v3
1. POST /api/v3/sessions создаёт Session через session_service.create().
2. Доменные типы находятся в app/domain/entities.py.
3. POST /api/v3/sessions/{id}/ingest передаёт DTC и measurements.
4. session_service.ingest() загружает сессию через repository.
5. app/core/inference.py использует data/knowledge/core.json.
6. Создаётся Snapshot с ранжированными Hypothesis.
7. session_repo.save() сериализует сессию в SQLite.
8. Verify endpoint записывает результат шага проверки и меняет score.

V3 ingest получает подготовленные measurements; он не опрашивает ELM327 автоматически. Наличие драйвера и end-to-end hardware integration — разные вещи.

## 3. ELM327
app/elm327.py использует pyserial. list_ports находит serial ports; serial.Serial открывает соединение; AT-команды инициализируют адаптер; Mode 01 PID читает live data; Mode 03 читает DTC. Ответы парсятся из hex и переводятся в значения RPM, температуры, скорости, throttle, fuel trims и напряжения. Поддержка зависит от ECU, автомобиля и качества адаптера. ELM327 не гарантирует доступ ко всем блокам/OEM параметрам.

## 4. Inference: что реально вычисляется
В app/core/inference.py:
- загружается JSON knowledge base;
- base каждой гипотезы преобразуется в log-odds ln(p/(1-p));
- проверяются DTC, DTC prefix, текст жалобы и числовые условия lt/gt;
- за совпавшие сигналы добавляются заданные веса;
- sigmoid переводит итог в диапазон 0..1;
- гипотезы сортируются, возвращается список наиболее релевантных и недостающих измерений.

Это knowledge-base scoring, а не обученная ML-модель. Чтобы score стал статистически интерпретируемой вероятностью, нужны размеченные подтверждённые случаи, train/validation split, калибровка и независимая оценка. Метод verify сейчас использует фиксированную корректировку score; это не полноценный Bayesian update без модели likelihood.

## 5. Структура
- app/main.py — FastAPI app, startup, legacy endpoints и подключение routers.
- app/api/ — HTTP endpoints, в том числе v3.
- app/domain/ — Session, Vehicle, Hypothesis, Measurement и другие сущности.
- app/core/inference.py — scoring engine.
- app/services/session_service.py — create/ingest/verify.
- app/repositories/session_repo.py — SQLite persistence.
- app/adapters/ — адаптерные интеграции.
- app/elm327.py — legacy serial driver.
- app/diagnosis.py — legacy diagnostic logic.
- app/ai_engine.py — legacy AI integration.
- app/database.py — legacy storage.
- app/static/ — web UI.
- data/knowledge/ — диагностические сигналы и гипотезы.
- tests/ — unit tests.

## 6. SQLite и целевая БД
Оба контура используют SQLite через разные storage modules. В v3 таблица sessions содержит id, updated_at, status и JSON payload всей сессии. Это ускоряет изменение модели, но затрудняет запросы по отдельным измерениям и конкурентную запись.

Целевое решение при росте: PostgreSQL + Alembic migrations; нормализованные таблицы для пользователей, автомобилей, сессий, измерений и результатов; JSONB только для гибких payload. Не утверждать, что PostgreSQL уже используется.

## 7. Архитектура: монолит или микросервисы
AutoMind — модульный монолит: один FastAPI deployment, внутри слои API/domain/services/repositories/adapters. Разделение на папки само по себе не создаёт микросервисы.

Почему монолит подходит сейчас: один локальный запуск, меньше инфраструктуры, проще работа с hardware adapter и SQLite, легче отладка. Микросервисы могут быть оправданы позже для telemetry ingestion, inference workers или vehicle-data providers, если появятся независимые нагрузки и команды. Тогда потребуются очереди, retries, idempotency, service auth, tracing и эксплуатация распределённой системы.

## 8. Железо
Для разработки: Windows/Linux, 4-ядерный CPU достаточно, 8 ядер и 16 GB RAM комфортнее, SSD. GPU не нужен для текущего rule-based inference. Для реального чтения нужен OBD-II ELM327 USB или Bluetooth serial и автомобиль с поддерживаемым OBD-II протоколом. Для OEM-диагностики нужны специализированные интерфейсы и лицензированные процедуры. Для раннего API достаточно небольшого Linux VM; требования production зависят от пользователей и частоты запросов.

## 9. Почему сейчас два контура и что делать
Legacy UI и scan flow сохранились от ранней реализации. API v3 вводит более чистые domain/service/repository границы. Это архитектурный долг, а не преимущество.

Порядок улучшения:
1. Интеграционные тесты обоих потоков.
2. Единый доменный контракт ScanResult/Session/Measurement.
3. ELM327 adapter interface, подключённый к v3 ingestion.
4. Перенос legacy routes из main.py.
5. PostgreSQL только при реальных требованиях.
6. Калибровка scoring на подтверждённом датасете.
7. Audit trail, consent и redaction для внешних AI запросов.

## 10. Вопросы на собеседовании

**Это AI?** Основной v3 inference — rule/knowledge-base scoring. Это не обученная нейросеть. AI provider — дополнительный слой.

**Зачем sigmoid?** Переводит итоговый log-odds score в 0..1. Без калибровки это не гарантирует реальную вероятность.

**Что такое ELM327?** Адаптер между OBD-II и serial/USB/Bluetooth интерфейсом компьютера.

**Почему SQLite?** Локальный zero-config прототип. Для конкурентной multi-user эксплуатации лучше PostgreSQL.

**Что бы сделал первым?** Объединил ingestion, inference и persistence в единый session workflow, сохранив legacy API на время миграции и покрыв оба тестами.

## 11. Честное описание
«AutoMind — диагностический прототип с OBD-II ingestion, knowledge-base scoring, локальным хранением и дополнительным AI-assisted объяснением. Он формирует проверяемые гипотезы, но не заменяет OEM-диагностику и не имеет подтверждённой статистической точности на большой выборке».
