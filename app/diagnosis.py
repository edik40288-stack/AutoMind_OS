from __future__ import annotations

from typing import List
from .models import DiagnosisItem, DiagnosisResult, ScanResult


def diagnose(scan: ScanResult) -> DiagnosisResult:
    codes = {d.code for d in scan.dtcs}
    live = scan.live_data
    observations: List[str] = []
    causes: List[DiagnosisItem] = []

    if scan.dtcs:
        observations.append("Найдены ошибки: " + ", ".join(sorted(codes)))
    else:
        observations.append("Стандартные ошибки двигателя не найдены.")

    if live.battery_v is not None:
        observations.append(f"Напряжение бортовой сети: {live.battery_v:.2f} В.")
    if live.fuel_trim_short_pct is not None:
        observations.append(f"Краткосрочная коррекция смеси: {live.fuel_trim_short_pct:.1f}%.")
    if live.fuel_trim_long_pct is not None:
        observations.append(f"Долгосрочная коррекция смеси: {live.fuel_trim_long_pct:.1f}%.")

    if "P0562" in codes or (live.battery_v is not None and live.battery_v < 11.8):
        causes.append(DiagnosisItem(
            title="Низкое напряжение или плохой контакт питания",
            probability=82,
            explanation="Низкое питание может создавать сразу несколько ложных ошибок.",
            checks=[
                "Измерить напряжение аккумулятора при выключенном двигателе.",
                "Измерить падение напряжения во время запуска.",
                "Проверить клеммы аккумулятора и массу двигателя.",
            ],
        ))

    misfire_codes = {c for c in codes if c.startswith("P030")}
    lean = "P0171" in codes
    high_trim = (
        (live.fuel_trim_short_pct is not None and live.fuel_trim_short_pct > 12)
        or (live.fuel_trim_long_pct is not None and live.fuel_trim_long_pct > 10)
    )

    if misfire_codes and lean and high_trim:
        causes.extend([
            DiagnosisItem(
                title="Подсос воздуха после расходомера",
                probability=52,
                explanation="Бедная смесь и высокая положительная коррекция часто означают лишний воздух.",
                checks=[
                    "Осмотреть патрубки впуска на трещины и слетевшие соединения.",
                    "Проверить вентиляцию картера.",
                    "Провести дым-тест впуска.",
                ],
            ),
            DiagnosisItem(
                title="Катушка или свеча проблемного цилиндра",
                probability=29,
                explanation="Есть пропуски зажигания в конкретном цилиндре.",
                checks=[
                    "Переставить катушку в другой цилиндр.",
                    "Повторить сканирование.",
                    "Если ошибка переместилась — катушка неисправна.",
                ],
            ),
            DiagnosisItem(
                title="Форсунка или механическая проблема цилиндра",
                probability=14,
                explanation="Если катушка и свеча исправны, остаются топливо и компрессия.",
                checks=[
                    "Проверить управление форсункой.",
                    "Сравнить коррекции цилиндров, если автомобиль их отдаёт.",
                    "Измерить компрессию.",
                ],
            ),
        ])
    elif misfire_codes:
        causes.extend([
            DiagnosisItem(
                title="Катушка или свеча зажигания",
                probability=55,
                explanation="Это одна из самых частых причин пропусков зажигания.",
                checks=[
                    "Переставить катушку в другой цилиндр.",
                    "Осмотреть свечу.",
                    "Повторить сканирование.",
                ],
            ),
            DiagnosisItem(
                title="Форсунка или компрессия",
                probability=25,
                explanation="Рассматривать после проверки зажигания.",
                checks=[
                    "Проверить импульс форсунки.",
                    "Проверить давление топлива.",
                    "Измерить компрессию.",
                ],
            ),
        ])

    if "P0102" in codes:
        causes.append(DiagnosisItem(
            title="Датчик расхода воздуха, питание или проводка",
            probability=65,
            explanation="Блок управления видит слишком низкий сигнал MAF.",
            checks=[
                "Проверить разъём и питание датчика.",
                "Проверить сигнальный провод.",
                "Сравнить показания MAF с расчётной нагрузкой двигателя.",
            ],
        ))

    if "P0340" in codes or "P0335" in codes:
        sensor = "распредвала" if "P0340" in codes else "коленвала"
        causes.append(DiagnosisItem(
            title=f"Цепь датчика {sensor}",
            probability=68,
            explanation="Причиной может быть датчик, контакт, питание или сигнальный провод.",
            checks=[
                "Проверить питание и массу на разъёме.",
                "Осмотреть разъём на масло и окисление.",
                "Снять осциллограмму сигнала при прокрутке стартером.",
            ],
        ))

    if not causes:
        causes.append(DiagnosisItem(
            title="Недостаточно данных для точного вывода",
            probability=40,
            explanation="Стандартный OBD показывает только часть состояния автомобиля.",
            checks=[
                "Записать жалобу водителя.",
                "Снять живые параметры во время проявления неисправности.",
                "Подключить марочный или профессиональный сканер при необходимости.",
            ],
        ))

    causes = sorted(causes, key=lambda x: x.probability, reverse=True)
    max_prob = causes[0].probability
    severity = "high" if max_prob >= 80 else "medium" if max_prob >= 55 else "low"

    return DiagnosisResult(
        summary=f"Главная версия: {causes[0].title}.",
        severity=severity,
        confidence=max_prob,
        likely_causes=causes[:5],
        observations=observations,
        safety_note=(
            "MVP работает только в режиме чтения. Не используйте результат как единственное "
            "основание для замены дорогих деталей или вмешательства в тормоза, подушки и высоковольтные системы."
        ),
    )
