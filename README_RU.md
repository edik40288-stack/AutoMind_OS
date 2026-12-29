# AutoMind OS — диагностический ассистент для автомобилей

## Назначение
AutoMind OS — локальный прототип диагностического ассистента. Он получает данные из симулятора, импорта или OBD-II/ELM327, ранжирует возможные причины неисправности, предлагает подтверждающие шаги и может использовать внешний AI для дополнительного объяснения. Это не замена OEM-диагностике; гипотезы требуют проверки.

## Стек
Python, FastAPI, Pydantic, pyserial, SQLite, httpx, HTML/CSS/JavaScript, JSON knowledge base.

## Два диагностических контура

**Legacy scan flow:** app/main.py → /api/scan → simulator либо app/elm327.py → ScanResult → app/diagnosis.py → app/database.py. Опционально вызывается app/ai_engine.py. Этот путь обслуживает существующий web UI.

**Session API v3:** app/api/routes_v3.py → app/services/session_service.py → app/core/inference.py → app/repositories/session_repo.py. Сущности находятся в app/domain/entities.py, знания — data/knowledge/core.json. Поток: создать сессию → передать DTC и measurements → сформировать snapshot гипотез → сохранить → записать результат подтверждающего теста.

Важное различие: v3 ingest принимает уже подготовленные измерения. Наличие ELM327 драйвера не означает, что каждый запрос v3 автоматически опрашивает физический адаптер.

## Inference v3
Для каждой гипотезы берётся base, переводится в log-odds, затем прибавляются веса совпавших сигналов: DTC, префикс DTC, текст жалобы и числовые пороги. Sigmoid переводит score в диапазон 0–1. Это knowledge-base-driven scoring, не обученная нейросеть и не статистически откалиброванная вероятность отказа. Для последнего нужны подтверждённые данные и калибровка.

## База данных
SQLite. Legacy flow использует свой database module. API v3 сохраняет сессии в таблицу sessions с JSON payload. Для локального прототипа SQLite проста; целевой вариант для конкурентной эксплуатации — PostgreSQL с миграциями.

## Структура
- app/main.py — FastAPI app, startup и legacy endpoints;
- app/api/ — HTTP routes;
- app/domain/ — доменные сущности;
- app/core/inference.py — scoring;
- app/services/ — create/ingest/verify;
- app/repositories/ — persistence;
- app/adapters/ — интеграционные адаптеры;
- app/elm327.py — serial ELM327 driver;
- app/diagnosis.py, app/database.py, app/ai_engine.py — legacy контур;
- app/static/ — web UI;
- data/knowledge/ — база знаний;
- tests/ — тесты.

## Локальный запуск
    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    uvicorn app.main:app --reload

Сверить .env.example и startup scripts. Swagger обычно доступен на /docs.

Для физического чтения нужен совместимый OBD-II ELM327 USB/Bluetooth serial адаптер и автомобиль с поддерживаемым протоколом. Начинать следует с симулятора и read-only операций.

## Архитектурная классификация
AutoMind — модульный монолит FastAPI: один backend process, внутри API/domain/services/repositories/adapters/inference. Это не микросервисы. Архитектурный долг — сосуществование legacy и v3 контуров.

## Ограничения
Не выполнять ECU coding, flashing, очистку DTC и активные тесты в обычном read-only workflow. AI — вспомогательный слой. Score — гипотеза, не доказанная вероятность. VIN и диагностические данные нельзя отправлять внешнему провайдеру без согласия. Не заявлять production readiness без испытаний.

Подробнее: docs/REPOSITORY_GUIDE_RU.md и TECHNICAL_GUIDE_RU.md.
