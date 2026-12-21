from dataclasses import dataclass
from collections.abc import Callable

from flaskr.models import decision_status_as_string
from flaskr.utils.time import MONTREAL

@dataclass(frozen=True)
class Column:
    id: int
    titles: tuple[str]
    width: int | None
    get_value: Callable

# TODO: Is this translated ?
_format_time = lambda date: date.astimezone(MONTREAL).strftime("%Y-%m-%d") if date else " "

get_column_definitions = lambda lang: [
    Column(1, ("N", "N"), 5, lambda line: str(line.number)),
    Column(2, ("R", "M"), 5, lambda line: str(line.meetingId)), # Should it be the number ?
    Column(3, ("Action", "Action"), None, lambda line: line.description),
    Column(4, ("Responsable", "Responsible"), 15, lambda line: line.responsibleName),
    Column(5, ("Échéance", "Due Date"), 12, lambda line: _format_time(line.dueDate)),
    Column(6, ("Statut", "Status"), 12, lambda line: decision_status_as_string(line.status, lang)),
    Column(7, ("Date de fin", "Completed Date"), 12, lambda line: _format_time(line.completedDate)),
    Column(8, ("Message de clôture", "Completion Message"), None, lambda line: line.completionMessage or " ")
]

class ReportLineManager:
    @staticmethod
    def process(lines, column_ids, lang):
        columns = [col for col in get_column_definitions(lang) if col.id in column_ids]

        values = ReportLineManager.get_column_values(lines, columns)
        headers = ReportLineManager.get_column_headers(columns, lang)
        widths = ReportLineManager.get_column_widths([col.width for col in columns])
        return values, headers, widths

    @staticmethod
    def get_column_values(lines, columns):
        values = []
        for line in lines:
            line_values = []
            for column in columns:
                line_values.append(column.get_value(line))
            values.append(line_values)
        return values

    @staticmethod
    def get_column_headers(columns, lang):
        lang_index = 0 if lang == "fr" else 1
        return [col.titles[lang_index] for col in columns]

    @staticmethod
    def get_column_widths(widths):
        if not widths:
            return []

        fixed_widths = [width for width in widths if width is not None]
        flexible_count = len(widths) - len(fixed_widths)
        if not flexible_count:
            total_fixed_width = sum(fixed_widths)
            if total_fixed_width:
                widths = [
                    width * 100 / total_fixed_width for width in fixed_widths
                ]
            else:
                widths = [100 / len(fixed_widths)] * len(fixed_widths)
            return [f"{width:g}%" for width in widths]

        flexible_width = (100 - sum(fixed_widths)) / flexible_count
        return [
            f"{flexible_width if width is None else width:g}%"
            for width in widths
        ]


ALL_REPORT_COLUMNS = {column.id for column in get_column_definitions("en")}
PARTICIPANT_REPORT_COLUMNS = {1, 3, 5, 6, 7, 8}
PARTICIPANTS_REPORT_COLUMNS = PARTICIPANT_REPORT_COLUMNS
MEETING_REPORT_DECISION_COLUMNS = {1, 3, 4, 5, 6, 7, 8}
PROJECT_REPORT_DECISION_COLUMNS = {1, 2, 3, 4, 5, 6, 7, 8}

MEETING_REVIEW_COLUMNS = ReportLineManager.get_column_widths([None, 14, 14, 14, 14, 14])
