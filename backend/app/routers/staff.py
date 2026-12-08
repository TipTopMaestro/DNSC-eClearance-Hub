from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query,
    Request,
    Response
)

from starlette.concurrency import run_in_threadpool
from app.schemas import ClearanceUpdate
from app.security.permissions import require_roles
from app.repositories.students import list_students

from app.importers.pipeline import MAX_FILE_BYTES

from app.services.import_service import (
    import_uploaded_file,
    ImportConflictError
)

from app.services.staff_service import (
    get_office_clearance,
    update_office_clearance,
    ClearanceNotFoundError
)
from app.utils.validators import (
    HUB_STUDENT_ID_PATTERN
)


router = APIRouter(
    prefix="/api/v1/staff",
    tags=["Staff"]
)


@router.get("/students")
def get_students(
    user: dict = Depends(require_roles("STAFF"))
):
    return list_students()


@router.get("/clearance/{student_id}")
def get_clearance(
    student_id: str = Path(
        pattern=HUB_STUDENT_ID_PATTERN
    ),
    period_id: int = Query(gt=0),
    user: dict = Depends(require_roles("STAFF"))
):
    try:
        return get_office_clearance(
            student_id,
            period_id,
            user["office"]
        )

    except ClearanceNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@router.patch("/clearance/{student_id}")
def update_clearance(
    body: ClearanceUpdate,
    student_id: str = Path(
        pattern=HUB_STUDENT_ID_PATTERN
    ),
    period_id: int = Query(gt=0),
    user: dict = Depends(require_roles("STAFF"))
):
    try:
        return update_office_clearance(
            student_id,
            period_id,
            user,
            body
        )

    except ClearanceNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )
        

@router.post("/imports", status_code=201)
async def upload_office_import(
    request: Request,
    response: Response,

    period_id: int = Query(gt=0),

    filename: str = Query(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*$"
    ),

    user: dict = Depends(require_roles("STAFF"))
):
    office = user["office"]

    # 1. Restrict importing to the assigned office.
    if office not in {"LIBRARY", "ACCOUNTING"}:
        raise HTTPException(
            status_code=403,
            detail="Your office cannot import files."
        )

    # 2. Enforce the office-specific file extension.
    extension = (
        ".xml"
        if office == "LIBRARY"
        else ".csv"
    )

    if not filename.endswith(extension):
        raise HTTPException(
            status_code=400,
            detail=f"Your office requires {extension} files."
        )

    # 3. Accept only binary file uploads.
    content_type = (
        request.headers
        .get("content-type", "")
        .split(";", 1)[0]
        .strip()
        .lower()
    )

    if content_type != "application/octet-stream":
        raise HTTPException(
            status_code=415,
            detail="Unsupported upload content type."
        )

    # 4. Read the file with a strict size limit.
    buffer = bytearray()

    async for chunk in request.stream():
        if len(buffer) + len(chunk) > MAX_FILE_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Import file is too large."
            )

        buffer.extend(chunk)

    if not buffer:
        raise HTTPException(
            status_code=400,
            detail="Import file is empty."
        )

    # 5. Reuse the synchronous import service.
    # Run it in a worker thread so database and
    # parsing operations do not block the event loop.
    try:
        result = await run_in_threadpool(
            import_uploaded_file,
            bytes(buffer),
            filename,
            period_id,
            user
        )

    except PermissionError:
        raise HTTPException(
            status_code=403,
            detail="Office is not authorized to import files."
        )

    except ImportConflictError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    response.headers["Cache-Control"] = "no-store"

    return result
