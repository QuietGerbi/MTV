"""Write a compact Markdown summary of a set of Spin checks."""

from pathlib import Path

from .properties import PROPERTIES


def write_report(results, report_path, spin_version, model_path):
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# HW5 — результаты проверки модели",
        "",
        "Инструмент: Spin (%s). Модель: `%s`." % (spin_version.strip(), model_path),
        "",
        "| Свойство | Вид и смысл | Формула | Результат | Время, с | Материалы |",
        "|---|---|---|---:|---:|---|",
    ]
    for result in results:
        info = PROPERTIES[result.property_name]
        log_link = result.log_path.relative_to(report_path.parent).as_posix()
        materials = "[лог](%s)" % log_link
        if result.replay_path:
            replay_link = result.replay_path.relative_to(report_path.parent).as_posix()
            materials += ", [контрпример](%s)" % replay_link
        lines.append("| `%s` | %s: %s | `%s` | **%s** (ожидалось %s) | %.3f | %s |" % (
            result.property_name, info["kind"], info["description"], info["formula"],
            result.status.lower(), info["expected"], result.elapsed_seconds, materials))
    lines.extend([
        "",
        "## Интерпретация",
        "",
        "Safety-свойства проверяют, что взаимоисключающие метки не совпадают, `s3` недостижимо и `ack` следует за запросом. Ложные liveness-свойства ожидаемы: после входа в `s1` модель допускает бесконечный переход `s1 -> s1`, поэтому ответ может никогда не наступить. Это согласуется с P09; fairness не добавлялась.",
        "",
        "Spin в данной модели запускается без fairness-предположений. Partial order reduction включён по умолчанию; bitstate не включался. Каждая проверка запускается отдельно для выбранного inline LTL claim. Команды точного воспроизведения приведены в README.",
        "",
        "Пути к подробным логам и трассам указаны относительно каталога `results/`.",
        "",
    ])
    report_path.write_text("\n".join(lines), encoding="utf-8")
    return report_path
