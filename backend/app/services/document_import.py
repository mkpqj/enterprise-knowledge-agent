import csv
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openpyxl import load_workbook
from sqlalchemy.ext.asyncio import AsyncSession

from ai.rag.chromaClient import hand_book_vector_store
from db.models.employee import Employee
from db.repository.employee_repo import EmployeeRepository


SUPPORTED_EMPLOYEE_EXTENSIONS = {".csv", ".json", ".xlsx"}
SUPPORTED_KNOWLEDGE_EXTENSIONS = {".md", ".pdf", ".txt"}

EMPLOYEE_COLUMN_MAP = {
    "id": "id",
    "employee_no": "employee_no",
    "employeeno": "employee_no",
    "员工编号": "employee_no",
    "工号": "employee_no",
    "name": "name",
    "姓名": "name",
    "gender": "gender",
    "性别": "gender",
    "birth_date": "birth_date",
    "birthdate": "birth_date",
    "出生日期": "birth_date",
    "department_id": "department_id",
    "departmentid": "department_id",
    "部门id": "department_id",
    "position": "position",
    "岗位": "position",
    "职位": "position",
    "phone": "phone",
    "mobile": "phone",
    "手机号": "phone",
    "电话": "phone",
    "email": "email",
    "邮箱": "email",
    "status": "status",
    "状态": "status",
    "entry_date": "entry_date",
    "entrydate": "entry_date",
    "入职日期": "entry_date",
}

EMPLOYEE_REQUIRED_FIELDS = ("employee_no", "name", "position", "phone", "email", "entry_date")


def _backend_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _clean_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._") or "upload"


def _normalize_header(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip().lower().replace(" ", "").replace("-", "_")


def _normalize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, str):
        trimmed = value.strip()
        return trimmed or None
    return value


def _to_int(value: Any, field_name: str) -> int:
    normalized = _normalize_value(value)
    if normalized is None:
        raise ValueError(f"{field_name} 不能为空")
    try:
        return int(normalized)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} 必须是整数") from exc


def _to_optional_int(value: Any, default: int) -> int:
    normalized = _normalize_value(value)
    if normalized is None:
        return default
    return int(normalized)


def _to_date_string(value: Any) -> str | None:
    normalized = _normalize_value(value)
    if normalized is None:
        return None
    if isinstance(normalized, datetime):
        return normalized.date().isoformat()
    if isinstance(normalized, date):
        return normalized.isoformat()
    text = str(normalized).replace("/", "-")
    if "T" in text:
        text = text.split("T", 1)[0]
    return text


def _parse_gender(value: Any) -> int:
    normalized = _normalize_value(value)
    if normalized is None:
        return 0
    gender_map = {
        "0": 0,
        "unknown": 0,
        "未知": 0,
        "1": 1,
        "male": 1,
        "man": 1,
        "男": 1,
        "2": 2,
        "female": 2,
        "woman": 2,
        "女": 2,
    }
    key = str(normalized).strip().lower()
    if key in gender_map:
        return gender_map[key]
    raise ValueError("性别只支持 0/1/2 或 未知/男/女")


def _parse_status(value: Any) -> int:
    normalized = _normalize_value(value)
    if normalized is None:
        return 2
    status_map = {
        "0": 0,
        "1": 1,
        "trial": 1,
        "试用": 1,
        "2": 2,
        "active": 2,
        "在职": 2,
        "3": 3,
        "terminated": 3,
        "离职": 3,
    }
    key = str(normalized).strip().lower()
    if key in status_map:
        return status_map[key]
    raise ValueError("状态只支持 1/2/3 或 试用/在职/离职")


def _normalize_employee_row(row: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {}
    for raw_key, raw_value in row.items():
        key = _normalize_header(raw_key)
        if not key:
            continue
        mapped_key = EMPLOYEE_COLUMN_MAP.get(key)
        if not mapped_key:
            continue
        normalized[mapped_key] = _normalize_value(raw_value)
    return normalized


def _build_employee_payload(row: dict[str, Any]) -> dict[str, Any]:
    normalized = _normalize_employee_row(row)
    missing_fields = [field for field in EMPLOYEE_REQUIRED_FIELDS if not normalized.get(field)]
    if missing_fields:
        raise ValueError(f"缺少必要字段: {', '.join(missing_fields)}")

    payload = {
        "employee_no": str(normalized["employee_no"]),
        "name": str(normalized["name"]),
        "gender": _parse_gender(normalized.get("gender")),
        "birth_date": _to_date_string(normalized.get("birth_date")),
        "department_id": _to_optional_int(normalized.get("department_id"), default=0),
        "position": str(normalized["position"]),
        "phone": str(normalized["phone"]),
        "email": str(normalized["email"]),
        "status": _parse_status(normalized.get("status")),
        "entry_date": _to_date_string(normalized.get("entry_date")),
    }
    if normalized.get("id") is not None:
        payload["id"] = _to_int(normalized["id"], "id")
    return payload


def _load_employee_rows(file_path: Path) -> list[tuple[int, dict[str, Any]]]:
    extension = file_path.suffix.lower()
    if extension == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            return [(index, row) for index, row in enumerate(reader, start=2)]

    if extension == ".json":
        raw_data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(raw_data, dict):
            raw_data = raw_data.get("employees", [])
        if not isinstance(raw_data, list):
            raise ValueError("JSON 文件必须是数组，或包含 employees 数组")
        return [
            (index, row)
            for index, row in enumerate(raw_data, start=1)
            if isinstance(row, dict)
        ]

    if extension == ".xlsx":
        workbook = load_workbook(file_path, read_only=True, data_only=True)
        worksheet = workbook.active
        rows = list(worksheet.iter_rows(values_only=True))
        workbook.close()
        if not rows:
            return []
        headers = rows[0]
        return [
            (index, dict(zip(headers, values)))
            for index, values in enumerate(rows[1:], start=2)
            if any(value not in (None, "") for value in values)
        ]

    raise ValueError(f"不支持的员工文件格式: {extension}")


async def save_uploaded_file(upload_file: UploadFile, category: str) -> Path:
    filename = upload_file.filename or "upload"
    suffix = Path(filename).suffix.lower()
    if not suffix:
        raise ValueError("上传文件缺少扩展名")

    target_dir = _backend_root() / "resource" / "uploads" / category
    target_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = _clean_name(Path(filename).stem)
    target_path = target_dir / f"{timestamp}_{safe_name}{suffix}"
    content = await upload_file.read()
    target_path.write_bytes(content)
    await upload_file.seek(0)
    return target_path


async def import_employees_from_file(
    session: AsyncSession,
    file_path: Path,
    original_filename: str,
) -> dict[str, Any]:
    rows = _load_employee_rows(file_path)
    existing_employees = await EmployeeRepository.get_all_employees(session)
    employees_by_id = {employee.id: employee for employee in existing_employees}
    employees_by_no = {employee.employee_no: employee for employee in existing_employees}
    next_employee_id = max(employees_by_id.keys(), default=0) + 1

    created = 0
    updated = 0
    errors: list[dict[str, Any]] = []

    for row_number, row in rows:
        try:
            payload = _build_employee_payload(row)
            existing_by_no = employees_by_no.get(payload["employee_no"])
            existing_by_id = employees_by_id.get(payload.get("id")) if payload.get("id") else None

            if existing_by_no and existing_by_id and existing_by_no.id != existing_by_id.id:
                raise ValueError("employee_no 和 id 指向了不同员工，请检查数据")

            target_employee = existing_by_no or existing_by_id

            async with session.begin_nested():
                if target_employee:
                    for key, value in payload.items():
                        setattr(target_employee, key, value)
                    target_employee.edit_time = datetime.now()
                    await session.flush()
                    updated += 1
                else:
                    payload.setdefault("id", next_employee_id)
                    next_employee_id += 1
                    new_employee = Employee(**payload)
                    session.add(new_employee)
                    await session.flush()
                    employees_by_id[new_employee.id] = new_employee
                    employees_by_no[new_employee.employee_no] = new_employee
                    created += 1
        except Exception as exc:
            errors.append({"row": row_number, "reason": str(exc)})

    await session.commit()
    return {
        "type": "employee",
        "file_name": original_filename,
        "stored_path": str(file_path),
        "total_rows": len(rows),
        "created": created,
        "updated": updated,
        "failed": len(errors),
        "errors": errors[:20],
    }


def _load_knowledge_documents(file_path: Path, original_filename: str):
    extension = file_path.suffix.lower()
    if extension == ".pdf":
        loader = PyPDFLoader(str(file_path))
    elif extension in {".md", ".txt"}:
        loader = TextLoader(str(file_path), encoding="utf-8")
    else:
        raise ValueError(f"不支持的知识文件格式: {extension}")

    uploaded_at = datetime.now().isoformat(timespec="seconds")
    documents = loader.load()
    for document in documents:
        document.metadata = {
            **(document.metadata or {}),
            "source_file": original_filename,
            "stored_path": str(file_path),
            "uploaded_at": uploaded_at,
        }
    return documents


async def import_knowledge_from_file(file_path: Path, original_filename: str) -> dict[str, Any]:
    documents = _load_knowledge_documents(file_path, original_filename)
    if not documents:
        raise ValueError("没有从文档中解析到任何内容")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=80,
        length_function=len,
        is_separator_regex=False,
    )
    chunks = splitter.split_documents(documents)
    if not chunks:
        raise ValueError("文档切片为空，无法写入知识库")

    hand_book_vector_store.add_documents(chunks)
    return {
        "type": "knowledge",
        "file_name": original_filename,
        "stored_path": str(file_path),
        "documents": len(documents),
        "chunks": len(chunks),
        "collection": "handbook",
    }
