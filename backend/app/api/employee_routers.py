from datetime import datetime
from typing import List

from fastapi import APIRouter, HTTPException, Response, status

from ai.tools.oa_tools import get_user_info
from db.database import SessionDep
from db.models.employee import Employee
from db.repository.employee_repo import EmployeeRepository
from services.employee_export import build_employee_csv, build_employee_xlsx


employee_router = APIRouter(prefix="/employee", tags=["employee"])


@employee_router.post("/add", status_code=status.HTTP_201_CREATED)
async def add_employee(employee: Employee, session: SessionDep):
    try:
        await EmployeeRepository.create_employee(session, employee)
        return {"message": "员工新增成功"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"员工新增失败：{e}",
        )


@employee_router.get("/get/{employee_id}", response_model=Employee)
async def get_employee(employee_id: int, session: SessionDep):
    employee = await EmployeeRepository.get_employee(session, employee_id)
    if employee:
        return employee
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="未找到该员工",
    )


@employee_router.get("/get_all", response_model=List[Employee])
async def get_all_employees(session: SessionDep):
    return await EmployeeRepository.get_all_employees(session)


@employee_router.get("/export.csv")
async def export_employees_csv(session: SessionDep):
    employees = await EmployeeRepository.get_all_employees(session)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Response(
        content=build_employee_csv(employees),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="employees_{timestamp}.csv"',
        },
    )


@employee_router.get("/export.xlsx")
async def export_employees_xlsx(session: SessionDep):
    employees = await EmployeeRepository.get_all_employees(session)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Response(
        content=build_employee_xlsx(employees),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="employees_{timestamp}.xlsx"',
        },
    )


@employee_router.put("/update/{employee_id}", response_model=Employee)
async def update_employee(
    employee_id: int,
    employee_data: Employee,
    session: SessionDep,
):
    employee = await EmployeeRepository.update_employee(
        session,
        employee_id,
        employee_data.model_dump(exclude_unset=True),
    )
    if employee:
        return employee
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="未找到该员工",
    )


@employee_router.delete("/delete/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee(employee_id: int, session: SessionDep):
    success = await EmployeeRepository.delete_employee(session, employee_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="未找到该员工",
        )


@employee_router.get("/get_by_name/{name}", response_model=dict)
async def get_employee_by_name(name: str):
    employee = await get_user_info.ainvoke({"user_name": name})
    if employee:
        return employee
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="未找到该员工",
    )
