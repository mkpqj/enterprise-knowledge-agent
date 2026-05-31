from __future__ import annotations

import csv
from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path
from typing import Iterable

from openpyxl import Workbook

from db.models.employee import Employee


EXPORT_FIELDS: list[tuple[str, str]] = [
    ("id", "ID"),
    ("employee_no", "员工编号"),
    ("name", "姓名"),
    ("gender", "性别"),
    ("birth_date", "出生日期"),
    ("department_id", "部门ID"),
    ("position", "职位"),
    ("phone", "手机号"),
    ("email", "邮箱"),
    ("status", "状态"),
    ("entry_date", "入职日期"),
    ("create_time", "创建时间"),
    ("edit_time", "更新时间"),
]


def serialize_employee(employee: Employee) -> dict[str, object]:
    return {
        field: _format_cell(getattr(employee, field, None))
        for field, _ in EXPORT_FIELDS
    }


def serialize_employees(employees: Iterable[Employee]) -> list[dict[str, object]]:
    return [serialize_employee(employee) for employee in employees]


def _format_cell(value: object) -> object:
    if isinstance(value, datetime):
        return value.isoformat(sep=" ", timespec="seconds")
    return "" if value is None else value


def build_employee_csv(employees: Iterable[Employee]) -> bytes:
    buffer = StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=[field for field, _ in EXPORT_FIELDS],
        extrasaction="ignore",
    )
    writer.writerow({field: label for field, label in EXPORT_FIELDS})
    for employee in employees:
        writer.writerow(
            {
                field: value
                for field, value in serialize_employee(employee).items()
            }
        )
    return buffer.getvalue().encode("utf-8-sig")


def build_employee_xlsx(employees: Iterable[Employee]) -> bytes:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "员工数据"
    worksheet.append([label for _, label in EXPORT_FIELDS])

    for employee in employees:
        row = serialize_employee(employee)
        worksheet.append([row[field] for field, _ in EXPORT_FIELDS])

    for column_cells in worksheet.columns:
        max_length = max(len(str(cell.value or "")) for cell in column_cells)
        worksheet.column_dimensions[column_cells[0].column_letter].width = min(
            max(max_length + 2, 12),
            32,
        )

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def save_employee_export(
    employees: Iterable[Employee],
    export_dir: Path,
    file_format: str = "csv",
) -> Path:
    export_dir.mkdir(parents=True, exist_ok=True)
    suffix = file_format.lower().lstrip(".")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_path = export_dir / f"employees_{timestamp}.{suffix}"

    if suffix == "csv":
        file_path.write_bytes(build_employee_csv(employees))
        return file_path
    if suffix == "xlsx":
        file_path.write_bytes(build_employee_xlsx(employees))
        return file_path

    raise ValueError("导出格式只支持 csv 或 xlsx")
