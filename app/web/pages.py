"""HTML pages (Jinja2, Hebrew, RTL). They call the same services as /api (tech.md)."""

import math

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, Response
from pydantic import ValidationError

from app.domain.dfquad import aggregate, combine
from app.domain.model import NodeKind, Side
from app.domain.rules import implied_relation
from app.repositories.users import User
from app.services.errors import AppError
from app.web.api import set_session_cookies
from app.web.errors import HEBREW
from app.web.schemas import ArgumentEditIn, ArgumentIn, DebateIn, LoginIn, MemberIn, RegisterIn
from app.web.security import (
    SESSION_COOKIE,
    csrf_check,
    login_rate_limit,
    optional_user,
    page_user,
    register_rate_limit,
    svc,
)

router = APIRouter()


def render(request: Request, name: str, http_status: int = 200, **ctx) -> Response:  # type: ignore[no-untyped-def]
    ctx.setdefault("user", getattr(request.state, "user", None))
    ctx["csrf_token"] = request.state.csrf_token
    return request.app.state.templates.TemplateResponse(request, name, ctx, status_code=http_status)


def _fields(exc: ValidationError) -> list[str]:
    return sorted({str(e["loc"][-1]) for e in exc.errors() if e["loc"]})


async def _form(request: Request) -> dict:
    return {k: v for k, v in (await request.form()).items() if k != "csrf_token"}


OK_TEXT = {"assigned": "המשתתף נוסף לקבוצה.", "added": "הטיעון נוסף לדיון."}


def _back(debate_id: int, error: str | None = None, ok: str | None = None) -> RedirectResponse:
    query = f"?error={error}" if error else (f"?ok={ok}" if ok else "")
    return RedirectResponse(f"/debates/{debate_id}{query}", status_code=303)


def _safe_next(target: str | None) -> str:
    return target if target and target.startswith("/") and not target.startswith("//") else "/debates"


@router.get("/")
def home(user: User | None = Depends(optional_user)) -> RedirectResponse:
    return RedirectResponse("/debates" if user else "/login", status_code=303)


@router.get("/register")
def register_page(request: Request) -> Response:
    return render(request, "register.html", errors=[], form={})


@router.post("/register", dependencies=[Depends(register_rate_limit), Depends(csrf_check)])
async def register_submit(request: Request) -> Response:
    form = await _form(request)
    form["privacy_accepted"] = form.get("privacy_accepted") == "on"
    try:
        data = RegisterIn(**form)
        svc(request).auth.register(data.display_name, data.email, data.password, data.role)
    except ValidationError as exc:
        return render(request, "register.html", 422, errors=_fields(exc), form=form)
    except AppError as exc:
        return render(request, "register.html", exc.status, errors=exc.fields, form=form)
    return RedirectResponse("/login?registered=1", status_code=303)


@router.get("/login")
def login_page(request: Request, next: str | None = None, registered: str | None = None) -> Response:
    return render(request, "login.html", error=None, next=_safe_next(next), registered=bool(registered))


@router.post("/login", dependencies=[Depends(login_rate_limit), Depends(csrf_check)])
async def login_submit(request: Request) -> Response:
    form = await _form(request)
    target = _safe_next(str(form.pop("next", "")))
    try:
        data = LoginIn(**form)
        result = svc(request).auth.login(data.email, data.password)
    except ValidationError:
        return render(request, "login.html", 422, error="INVALID_CREDENTIALS", next=target, registered=False)
    except AppError as exc:
        return render(request, "login.html", exc.status, error=exc.code, next=target, registered=False)
    response = RedirectResponse(target, status_code=303)
    set_session_cookies(request, response, result.session_token)
    return response


@router.post("/logout", dependencies=[Depends(csrf_check)])
def logout(request: Request) -> RedirectResponse:
    svc(request).auth.logout(request.cookies.get(SESSION_COOKIE))
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE)
    return response


@router.get("/debates")
def debate_list(request: Request, status: str | None = None, user: User = Depends(page_user)) -> Response:
    status = status if status in ("OPEN", "CLOSED") else None
    return render(request, "debates.html", debates=svc(request).debates.list_for(user, status), status=status)


@router.get("/debates/new")
def new_debate(request: Request, user: User = Depends(page_user)) -> Response:
    return render(request, "new_debate.html", errors=[], form={})


@router.post("/debates")
async def create_debate(
    request: Request, user: User = Depends(page_user), _c: None = Depends(csrf_check)
) -> Response:
    form = await _form(request)
    try:
        data = DebateIn(**form)
        created = svc(request).debates.create(user, data.title, data.claim)
    except ValidationError as exc:
        return render(request, "new_debate.html", 422, errors=_fields(exc), form=form)
    return RedirectResponse(f"/debates/{created['id']}", status_code=303)


def _tree_view(view: dict) -> dict:
    """Children per node and, for a participant, the one relation BR-20 allows for each target."""
    children: dict[int, list[dict]] = {view["claim"]["id"]: []}
    for a in view["arguments"]:
        children.setdefault(a["id"], [])
        children.setdefault(a["target_id"], []).append(a)
    relation_for: dict[int, str] = {}
    if view["my_role"] in ("PRO", "CON"):
        side = Side(view["my_role"])
        relation_for[view["claim"]["id"]] = implied_relation(side, NodeKind.CLAIM, None).value
        for a in view["arguments"]:
            relation_for[a["id"]] = implied_relation(side, NodeKind.ARGUMENT, Side(a["side"])).value
    return {"children": children, "relation_for": relation_for, "labels": argument_labels(view)}


def argument_labels(view: dict) -> dict[int, str]:
    """Short graph labels in creation order per side: P1, P2 for Pro and C1, C2 for Con."""
    labels: dict[int, str] = {}
    count = {"PRO": 0, "CON": 0}
    for a in sorted(view["arguments"], key=lambda a: a["id"]):
        count[a["side"]] += 1
        labels[a["id"]] = ("P" if a["side"] == "PRO" else "C") + str(count[a["side"]])
    return labels


@router.get("/debates/{debate_id}")
def debate_page(
    request: Request,
    debate_id: int,
    error: str | None = None,
    ok: str | None = None,
    user: User = Depends(page_user),
) -> Response:
    view = svc(request).graph.debate_view(user, debate_id)
    tree = _tree_view(view)
    strengths: dict[int, float] = {}
    if view["my_role"] == "OWNER" or view["status"] == "CLOSED":
        # Owner preview or the stored result; participants see strengths only after close (REQ-CALC-8).
        result = svc(request).results.get_result(user, debate_id)
        strengths = {n["id"]: n["strength"] for n in result["nodes"]}
    claim_id = view["claim"]["id"]
    graph = {
        "claim": {**view["claim"], "strength": strengths.get(claim_id)},
        "arguments": [
            {**a, "label": tree["labels"][a["id"]], "strength": strengths.get(a["id"])}
            for a in view["arguments"]
        ],
    }
    return render(
        request,
        "debate.html",
        d=view,
        graph=graph,
        strengths=strengths,
        error=HEBREW.get(error or "", None),
        ok=OK_TEXT.get(ok or "", None),
        **tree,
    )


@router.post("/debates/{debate_id}/members")
async def assign(
    request: Request, debate_id: int, user: User = Depends(page_user), _c: None = Depends(csrf_check)
) -> Response:
    try:
        data = MemberIn(**await _form(request))
        svc(request).debates.assign(user, debate_id, data.email, data.side)
    except ValidationError:
        return _back(debate_id, "VALIDATION_ERROR")
    except AppError as exc:
        return _back(debate_id, exc.code)
    return _back(debate_id, ok="assigned")


@router.post("/debates/{debate_id}/arguments")
async def add_argument(
    request: Request, debate_id: int, user: User = Depends(page_user), _c: None = Depends(csrf_check)
) -> Response:
    form = await _form(request)
    try:
        target_id = int(form.get("target_id", "0") or 0)
        relation = str(form.get("relation", ""))
        if not relation:  # the composer form leaves it to the server: BR-20 gives exactly one choice
            relation = _implied_for(svc(request).graph.debate_view(user, debate_id), target_id)
        data = ArgumentIn(text=form.get("text", ""), target_id=target_id, relation=relation)
        svc(request).arguments.add(user, debate_id, data.text, data.target_id, data.relation)
    except (ValidationError, ValueError):
        return _back(debate_id, "VALIDATION_ERROR")
    except AppError as exc:
        return _back(debate_id, exc.code)
    return _back(debate_id, ok="added")


def _implied_for(view: dict, target_id: int) -> str:
    if view["my_role"] not in ("PRO", "CON"):
        return "SUPPORT"  # the service rejects the owner anyway (REQ-ARG-5)
    side = Side(view["my_role"])
    if target_id == view["claim"]["id"]:
        return implied_relation(side, NodeKind.CLAIM, None).value
    target = next((a for a in view["arguments"] if a["id"] == target_id), None)
    if target is None:
        return "SUPPORT"  # the service answers TARGET_NOT_FOUND
    return implied_relation(side, NodeKind.ARGUMENT, Side(target["side"])).value


@router.post("/debates/{debate_id}/arguments/{argument_id}/edit")
async def edit_argument(
    request: Request,
    debate_id: int,
    argument_id: int,
    user: User = Depends(page_user),
    _c: None = Depends(csrf_check),
) -> Response:
    try:
        data = ArgumentEditIn(**await _form(request))
        svc(request).arguments.edit(user, debate_id, argument_id, data.text)
    except ValidationError:
        return _back(debate_id, "VALIDATION_ERROR")
    except AppError as exc:
        return _back(debate_id, exc.code)
    return _back(debate_id)


@router.post("/debates/{debate_id}/arguments/{argument_id}/delete")
def delete_argument(
    request: Request,
    debate_id: int,
    argument_id: int,
    user: User = Depends(page_user),
    _c: None = Depends(csrf_check),
) -> Response:
    try:
        svc(request).arguments.delete(user, debate_id, argument_id)
    except AppError as exc:
        return _back(debate_id, exc.code)
    return _back(debate_id)


@router.post("/debates/{debate_id}/nodes/{node_id}/weight")
async def set_weight(
    request: Request,
    debate_id: int,
    node_id: int,
    user: User = Depends(page_user),
    _c: None = Depends(csrf_check),
) -> Response:
    raw = str((await request.form()).get("weight", "")).strip()
    try:
        weight = float(raw)  # forms send strings; reject nan and inf explicitly (argument-graph design 5.1)
        if not math.isfinite(weight) or not 0 <= weight <= 1:
            raise ValueError
        svc(request).weights.set_weight(user, debate_id, node_id, weight)
    except ValueError:
        return _back(debate_id, "VALIDATION_ERROR")
    except AppError as exc:
        return _back(debate_id, exc.code)
    return _back(debate_id)


@router.post("/debates/{debate_id}/close")
def close(
    request: Request, debate_id: int, user: User = Depends(page_user), _c: None = Depends(csrf_check)
) -> Response:
    try:
        svc(request).debates.close(user, debate_id)
    except AppError as exc:
        return _back(debate_id, exc.code)
    return RedirectResponse(f"/debates/{debate_id}/result", status_code=303)


@router.get("/debates/{debate_id}/result")
def result_page(request: Request, debate_id: int, user: User = Depends(page_user)) -> Response:
    view = svc(request).graph.debate_view(user, debate_id)
    result = svc(request).results.get_result(user, debate_id)
    by_id = {n["id"]: n for n in result["nodes"]}
    for n in result["nodes"]:  # children ordered by size of impact, largest first (dfquad-result design 6)
        n["children"] = sorted(n["children"], key=lambda c: -abs(by_id[c]["impact"] or 0))
    claim = next(n for n in result["nodes"] if n["kind"] == "CLAIM")
    labels = argument_labels(view)
    return render(
        request,
        "result.html",
        d=view,
        r=result,
        by_id=by_id,
        claim=claim,
        labels=labels,
        calc=_claim_calculation(claim, by_id, labels),
    )


def _claim_calculation(claim: dict, by_id: dict, labels: dict[int, str]) -> dict:
    """The last DF-QuAD step, for the result screen: how the claim got its final strength (BR-12, BR-13)."""
    children = sorted((by_id[c] for c in claim["children"]), key=lambda n: n["id"])
    supporters = [(labels[n["id"]], n["strength"]) for n in children if n["relation"] == "SUPPORT"]
    attackers = [(labels[n["id"]], n["strength"]) for n in children if n["relation"] == "ATTACK"]
    vs = aggregate([s for _, s in supporters])
    va = aggregate([s for _, s in attackers])
    return {
        "v0": claim["base_weight"],
        "supporters": supporters,
        "attackers": attackers,
        "vs": vs,
        "va": va,
        "attack_wins": va >= vs,
        "sigma": combine(claim["base_weight"], va, vs),
    }
