"""JSON API under /api (system-design.md section 3). Used by the graph view, the MCP server and tests."""

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse

from app.repositories.users import User
from app.web.schemas import ArgumentEditIn, ArgumentIn, DebateIn, LoginIn, MemberIn, RegisterIn, WeightIn
from app.web.security import (
    CSRF_COOKIE,
    SESSION_COOKIE,
    api_user,
    csrf_check,
    login_rate_limit,
    new_csrf_token,
    register_rate_limit,
    svc,
)

router = APIRouter(prefix="/api")


def _user_json(u: User) -> dict:
    return {"id": u.id, "display_name": u.display_name, "email": u.email, "role": u.role}


def set_session_cookies(request: Request, response: Response, session_token: str) -> None:
    secure = svc(request).settings.cookie_secure
    response.set_cookie(SESSION_COOKIE, session_token, httponly=True, samesite="lax", secure=secure)
    response.set_cookie(CSRF_COOKIE, new_csrf_token(), samesite="lax", secure=secure)  # rotated at login


@router.get("/csrf")
def csrf(request: Request) -> dict:
    return {"csrf_token": request.state.csrf_token}


@router.post(
    "/auth/register", status_code=201, dependencies=[Depends(register_rate_limit), Depends(csrf_check)]
)
def register(request: Request, body: RegisterIn) -> dict:
    return _user_json(svc(request).auth.register(body.display_name, body.email, body.password, body.role))


@router.post("/auth/login", dependencies=[Depends(login_rate_limit), Depends(csrf_check)])
def login(request: Request, body: LoginIn) -> JSONResponse:
    result = svc(request).auth.login(body.email, body.password)
    response = JSONResponse(_user_json(result.user))
    set_session_cookies(request, response, result.session_token)
    return response


@router.post("/auth/logout", status_code=204)
def logout(request: Request, _u: User = Depends(api_user), _c: None = Depends(csrf_check)) -> Response:
    svc(request).auth.logout(request.cookies.get(SESSION_COOKIE))
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE)
    return response


@router.get("/me")
def me(user: User = Depends(api_user)) -> dict:
    return _user_json(user)


@router.post("/debates", status_code=201)
def create_debate(
    request: Request, body: DebateIn, user: User = Depends(api_user), _c: None = Depends(csrf_check)
) -> dict:
    return svc(request).debates.create(user, body.title, body.claim)


@router.get("/debates")
def list_debates(request: Request, status: str | None = None, user: User = Depends(api_user)) -> list[dict]:
    return svc(request).debates.list_for(user, status if status in ("OPEN", "CLOSED") else None)


@router.get("/debates/{debate_id}")
def get_debate(request: Request, debate_id: int, user: User = Depends(api_user)) -> dict:
    return svc(request).graph.debate_view(user, debate_id)


@router.post("/debates/{debate_id}/members", status_code=201)
def assign(
    request: Request,
    debate_id: int,
    body: MemberIn,
    user: User = Depends(api_user),
    _c: None = Depends(csrf_check),
) -> dict:
    return svc(request).debates.assign(user, debate_id, body.email, body.side)


@router.post("/debates/{debate_id}/close")
def close(
    request: Request, debate_id: int, user: User = Depends(api_user), _c: None = Depends(csrf_check)
) -> dict:
    return svc(request).debates.close(user, debate_id)


@router.post("/debates/{debate_id}/arguments", status_code=201)
def add_argument(
    request: Request,
    debate_id: int,
    body: ArgumentIn,
    user: User = Depends(api_user),
    _c: None = Depends(csrf_check),
) -> dict:
    return svc(request).arguments.add(user, debate_id, body.text, body.target_id, body.relation)


@router.patch("/debates/{debate_id}/arguments/{argument_id}")
def edit_argument(
    request: Request,
    debate_id: int,
    argument_id: int,
    body: ArgumentEditIn,
    user: User = Depends(api_user),
    _c: None = Depends(csrf_check),
) -> dict:
    return svc(request).arguments.edit(user, debate_id, argument_id, body.text)


@router.delete("/debates/{debate_id}/arguments/{argument_id}", status_code=204)
def delete_argument(
    request: Request,
    debate_id: int,
    argument_id: int,
    user: User = Depends(api_user),
    _c: None = Depends(csrf_check),
) -> Response:
    svc(request).arguments.delete(user, debate_id, argument_id)
    return Response(status_code=204)


@router.put("/debates/{debate_id}/nodes/{node_id}/weight")
def set_weight(
    request: Request,
    debate_id: int,
    node_id: int,
    body: WeightIn,
    user: User = Depends(api_user),
    _c: None = Depends(csrf_check),
) -> dict:
    return svc(request).weights.set_weight(user, debate_id, node_id, body.weight)


@router.get("/debates/{debate_id}/result")
def result(request: Request, debate_id: int, user: User = Depends(api_user)) -> dict:
    return svc(request).results.get_result(user, debate_id)
