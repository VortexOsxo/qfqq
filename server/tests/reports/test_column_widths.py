from types import SimpleNamespace
from datetime import datetime, timezone

import pytest

from flaskr.reports.report_columns import ReportLineManager
from flaskr.reports.meeting_report_builder import format_meeting_date


def test_column_widths_allocate_remaining_space_to_flexible_column():
    assert ReportLineManager.get_column_widths([5, None, 12, 20, 12]) == [
        "5%",
        "51%",
        "12%",
        "20%",
        "12%",
    ]


def test_column_widths_scale_fixed_columns_to_fill_table():
    widths = ReportLineManager.get_column_widths([5, 15, 12, 12, 12])

    assert sum(float(width[:-1]) for width in widths) == pytest.approx(100)


@pytest.mark.parametrize(
    ("lang", "expected_title", "expected_value"),
    [
        ("fr", "Statut", "Terminé"),
        ("en", "Status", "Completed"),
    ],
)
def test_process_uses_language_for_status_value(lang, expected_title, expected_value):
    values, headers, widths = ReportLineManager.process(
        [SimpleNamespace(status="completed")], {6}, lang
    )

    assert values == [[expected_value]]
    assert headers == [expected_title]
    assert widths == ["100%"]


@pytest.mark.parametrize(
    ("lang", "expected_title"),
    [
        ("fr", "Message de clôture"),
        ("en", "Completion Message"),
    ],
)
def test_completion_message_column_is_flexible(lang, expected_title):
    line = SimpleNamespace(description="Action", completionMessage="Completed with notes")

    values, headers, widths = ReportLineManager.process([line], {3, 8}, lang)

    assert values == [["Action", "Completed with notes"]]
    assert headers == ["Action", expected_title]
    assert widths == ["50%", "50%"]


def test_report_dates_use_montreal_time():
    utc_instant = datetime(2026, 1, 15, 2, 30, tzinfo=timezone.utc)
    line = SimpleNamespace(dueDate=utc_instant, completedDate=utc_instant)
    values, _, _ = ReportLineManager.process([line], {5, 7}, "en")
    assert values == [["2026-01-14", "2026-01-14"]]
    assert format_meeting_date(utc_instant) == "January 14, 2026 at 21:30"
