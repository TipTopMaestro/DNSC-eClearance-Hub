from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response
)

from app.schemas import (
    SlipIssueRequest,
    SlipVerifyRequest
)

from app.security.permissions import require_roles

from app.services.slip_service import (
    issue_slip,
    verify_slip,
    SlipNotFoundError,
    SlipNotEligibleError
)


router = APIRouter(
    prefix="/api/v1/slips",
    tags=["Clearance Slips"]
)


@router.post("", status_code=201)
def create_clearance_slip(
    body: SlipIssueRequest,
    response: Response,
    user: dict = Depends(require_roles("STUDENT"))
):
    response.headers["Cache-Control"] = "no-store"

    try:
        return issue_slip(
            student_id=user["student_id"],
            period_id=body.period_id
        )

    except SlipNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except SlipNotEligibleError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )


@router.post("/verify")
def verify_clearance_slip(
    body: SlipVerifyRequest,
    response: Response,
    user: dict = Depends(
        require_roles("STAFF", "ADMIN")
    )
):
    response.headers["Cache-Control"] = "no-store"

    return verify_slip(body.token)