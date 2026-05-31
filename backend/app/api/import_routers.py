from fastapi import APIRouter, File, HTTPException, UploadFile, status

from ai.rag.chromaClient import get_embeddings
from db.database import SessionDep
from services.document_import import (
    SUPPORTED_EMPLOYEE_EXTENSIONS,
    SUPPORTED_KNOWLEDGE_EXTENSIONS,
    import_employees_from_file,
    import_knowledge_from_file,
    save_uploaded_file,
)


import_router = APIRouter(prefix="/import", tags=["import"])


def _validate_extension(upload_file: UploadFile, allowed_extensions: set[str], label: str) -> str:
    filename = upload_file.filename or ""
    extension = filename.lower()
    suffix = ""
    if "." in extension:
        suffix = extension[extension.rfind(".") :]
    if suffix not in allowed_extensions:
        readable = ", ".join(sorted(allowed_extensions))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{label} 仅支持 {readable} 文件",
        )
    return suffix


@import_router.post("/employees")
async def import_employee_documents(
    session: SessionDep,
    file: UploadFile = File(...),
):
    _validate_extension(file, SUPPORTED_EMPLOYEE_EXTENSIONS, "员工资料导入")
    try:
        stored_path = await save_uploaded_file(file, "employees")
        result = await import_employees_from_file(
            session=session,
            file_path=stored_path,
            original_filename=file.filename or stored_path.name,
        )
        return {
            "message": "员工资料导入完成",
            **result,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"员工资料导入失败: {exc}",
        ) from exc


@import_router.post("/knowledge")
async def import_knowledge_documents(
    file: UploadFile = File(...),
):
    _validate_extension(file, SUPPORTED_KNOWLEDGE_EXTENSIONS, "知识库导入")
    try:
        embeddings = get_embeddings()
        if hasattr(embeddings, "reason"):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=getattr(embeddings, "reason"),
            )

        stored_path = await save_uploaded_file(file, "knowledge")
        result = await import_knowledge_from_file(
            file_path=stored_path,
            original_filename=file.filename or stored_path.name,
        )
        return {
            "message": "知识文档入库完成",
            **result,
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"知识文档入库失败: {exc}",
        ) from exc
