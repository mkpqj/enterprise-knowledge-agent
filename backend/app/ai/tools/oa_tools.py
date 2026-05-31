from pathlib import Path

from langchain_core.tools import BaseTool, tool

from db.models.employee import Employee
from db.repository.employee_repo import EmployeeRepository
from db.models.department import Department
from db.repository.department_repo import DepartmentRepository
from db.database import async_session_maker
from dataclasses import dataclass, asdict
from fastapi import Depends
from ai.rag.chromaClient import hand_book_vector_store
from services.employee_export import save_employee_export, serialize_employees


@tool
async def get_user_info(user_name: str) -> dict:
    """根据员工姓名查询员工信息。"""
    async with async_session_maker() as session:
        employee =  await EmployeeRepository.get_employee_by_name(session, name=user_name)
        
        if not employee:
            return {"error": "未找到该员工"}

        return asdict(employee)

@tool
async def get_user_department(user_name: str) -> dict:
    """根据员工姓名查询其所属部门信息。"""
   
    async with async_session_maker() as session: 
        employee = await EmployeeRepository.get_employee_by_name(session, name=user_name)
        
        if not employee:
            return {"error": "未找到该员工"}

        department = await DepartmentRepository.get_department(session, department_id=employee.department_id)
        
        if not department:
            return {"error": "未找到该部门"}
        
        return asdict(department)


@tool
async def export_all_employees(file_format: str = "csv") -> dict:
    """导出所有员工数据，支持 csv 或 xlsx 格式，并返回下载信息。"""
    normalized_format = file_format.lower().lstrip(".")
    if normalized_format not in {"csv", "xlsx"}:
        return {"error": "导出格式只支持 csv 或 xlsx"}

    async with async_session_maker() as session:
        employees = await EmployeeRepository.get_all_employees(session)

    project_backend_dir = Path(__file__).resolve().parents[3]
    export_dir = project_backend_dir / "resource" / "exports"
    file_path = save_employee_export(employees, export_dir, normalized_format)

    return {
        "count": len(employees),
        "format": normalized_format,
        "file_path": str(file_path),
        "download_url": f"/employee/export.{normalized_format}",
        "employees": serialize_employees(employees),
    }

@tool
async def search_handbook(query: str) -> str:
    """检索员工手册、入职流程、考勤、报销、请假等公司内部制度。"""
    try:
        result = hand_book_vector_store.similarity_search(query, k=10)
    except Exception:
        return (
            "员工手册知识库暂时不可用，请稍后重试。"
            "如果问题不依赖员工手册，我仍可以继续查询员工或部门信息。"
        )
    
    if result.__len__ == 0:
        return "未检索到相关内容"
    
    return "\n\n".join(doc.page_content for doc in result)


@tool
async def generate_onboarding_checklist(user_name: str, role: str = "new employee") -> dict:
    """结合员工信息和员工手册，为新员工生成入职办理清单。"""
    async with async_session_maker() as session:
        employee = await EmployeeRepository.get_employee_by_name(session, name=user_name)

        employee_profile = asdict(employee) if employee else {
            "name": user_name,
            "role": role,
            "department_id": None,
        }

        department_profile = None
        if employee and employee.department_id:
            department = await DepartmentRepository.get_department(
                session, department_id=employee.department_id
            )
            department_profile = asdict(department) if department else None

    try:
        handbook_docs = hand_book_vector_store.similarity_search(
            f"{role} onboarding probation attendance reimbursement leave rules", k=5
        )
    except Exception:
        handbook_docs = []
    handbook_context = [doc.page_content for doc in handbook_docs]

    return {
        "employee": employee_profile,
        "department": department_profile,
        "checklist": [
            "确认 OA 系统中的员工档案和所属部门。",
            "阅读员工手册并完成制度确认。",
            "确认考勤、请假、报销和试用期相关要求。",
            "准备账号权限、工位设备和团队入职资料。",
            "安排入职第一周与直属负责人、部门导师的沟通。",
        ],
        "handbook_context": handbook_context,
    }
