import re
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
from starlette.datastructures import UploadFile
from starlette.formparsers import (
    MultiPartParser,
    MultiPartException
)

from python_multipart.exceptions import (
    FormParserError
)

from app.security.manifests import (
    MAX_MANIFEST_BYTES
)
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
    STUDENT_ID_PATTERN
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
        pattern=STUDENT_ID_PATTERN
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
        pattern=STUDENT_ID_PATTERN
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

# Source file + manifest + multipart overhead.
MAX_UPLOAD_BYTES = (
    MAX_FILE_BYTES
    + MAX_MANIFEST_BYTES
    + 8192
)


class UploadTooLarge(MultiPartException):
    pass


async def limited_upload_stream(request: Request):

    received = 0

    async for chunk in request.stream():

        received += len(chunk)

        if received > MAX_UPLOAD_BYTES:
            raise UploadTooLarge(
                "Upload exceeds the allowed size."
            )

        yield chunk        


@router.post(
    "/imports",
    status_code=201,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": [
                            "file",
                            "manifest"
                        ],
                        "properties": {
                            "file": {
                                "type": "string",
                                "format": "binary"
                            },
                            "manifest": {
                                "type": "string",
                                "format": "binary"
                            }
                        }
                    }
                }
            }
        }
    }
)
async def upload_office_import(
    request: Request,
    response: Response,

    period_id: int = Query(
        gt=0,
        le=2**63 - 1
    ),

    user: dict = Depends(
        require_roles("STAFF")
    )
):

    office = user["office"]

    # 1. Restrict authorized offices.
    if office not in {
        "LIBRARY",
        "ACCOUNTING"
    }:
        raise HTTPException(
            status_code=403,
            detail="Your office cannot import files."
        )

    # 2. Require multipart form data.
    content_type = (
        request.headers
        .get("content-type", "")
        .split(";", 1)[0]
        .strip()
        .lower()
    )

    if content_type != "multipart/form-data":
        raise HTTPException(
            status_code=415,
            detail="Upload a source file and signed manifest."
        )

    # 3. Parse exactly two file parts,
    # while enforcing the total request limit.
    try:

        parser = MultiPartParser(
            headers=request.headers,
            stream=limited_upload_stream(request),
            max_files=2,
            max_fields=0
        )

        form = await parser.parse()

    except UploadTooLarge as error:

        raise HTTPException(
            status_code=413,
            detail=str(error)
        ) from None

    except (
        MultiPartException,
        FormParserError
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid multipart upload."
        ) from None

    try:

        # 4. Require exactly the expected file fields.
        parts = form.multi_items()

        if (
            len(parts) != 2
            or {name for name, _ in parts}
                != {"file", "manifest"}
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Both the source file and "
                    "signed manifest are required."
                )
            )

        source_file = form.get("file")
        manifest_file = form.get("manifest")

        if not (
            isinstance(source_file, UploadFile)
            and isinstance(manifest_file, UploadFile)
        ):
            raise HTTPException(
                status_code=400,
                detail="Invalid upload fields."
            )

        filename = source_file.filename or ""

        # 5. Validate the source filename.
        if not re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}",
            filename
        ):
            raise HTTPException(
                status_code=422,
                detail="Invalid source filename."
            )

        extension = (
            ".xml"
            if office == "LIBRARY"
            else ".csv"
        )

        if not filename.endswith(extension):
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Your office requires "
                    f"{extension} files."
                )
            )

        # 6. Require the original sidecar filename.
        if manifest_file.filename != (
            filename + ".manifest.json"
        ):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Manifest filename must match "
                    "the selected source file."
                )
            )

        # 7. Read both original files as bytes.
        data = await source_file.read(
            MAX_FILE_BYTES + 1
        )

        manifest_data = await manifest_file.read(
            MAX_MANIFEST_BYTES + 1
        )

        if len(data) > MAX_FILE_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Import file is too large."
            )

        if len(manifest_data) > MAX_MANIFEST_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Manifest is too large."
            )

        if not data or not manifest_data:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Source file and manifest "
                    "must not be empty."
                )
            )

        # 8. Delegate verification and persistence.
        try:

            result = await run_in_threadpool(
                import_uploaded_file,
                data,
                manifest_data,
                filename,
                period_id,
                user
            )

        except PermissionError as error:

            raise HTTPException(
                status_code=403,
                detail=str(error)
            ) from None

        except ImportConflictError as error:

            raise HTTPException(
                status_code=409,
                detail=str(error)
            ) from None

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            ) from None

    finally:

        # Close temporary upload resources,
        # including when validation fails.
        await form.close()

    response.headers["Cache-Control"] = "no-store"

    return result

