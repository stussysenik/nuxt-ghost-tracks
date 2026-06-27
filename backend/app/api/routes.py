"""HTTP routes — the public surface of the generation API."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response

from app.api.schemas import (
    AcceptedJob,
    CandidateSummary,
    ErrorResponse,
    GenerationJob,
    GenerationRequest,
    JobStatus,
    Mode,
    Placement,
)
from app.drawing.capture import EmptyDrawingError
from app.export.geojson import candidate_to_geojson
from app.export.gpx import route_to_gpx
from app.jobs.service import GenerationService, canonical_from_request
from app.jobs.store import Job, JobStore

router = APIRouter()


def get_store(request: Request) -> JobStore:
    return request.app.state.store


def get_service(request: Request) -> GenerationService:
    return request.app.state.service


def _job_dto(job: Job, store: JobStore) -> GenerationJob:
    candidates = []
    for cid in job.candidate_ids:
        sc = store.get_candidate(cid)
        if sc is None:
            continue
        c = sc.candidate
        candidates.append(
            CandidateSummary(
                id=cid,
                distance_m=round(c.distance_m, 2),
                shape_error_m=round(c.frechet_m, 3),
                low_fidelity=c.low_fidelity,
                placement=Placement(
                    center_lat=c.placement.center_lat,
                    center_lon=c.placement.center_lon,
                    scale_m=c.placement.scale_m,
                    rotation_rad=c.placement.rotation_rad,
                ),
            )
        )
    return GenerationJob(
        id=job.id,
        mode=Mode(job.mode),
        status=JobStatus(job.status),
        reason=job.reason,
        candidates=candidates,
    )


@router.post(
    "/generations",
    response_model=AcceptedJob,
    status_code=202,
    responses={422: {"model": ErrorResponse}},
)
def create_generation(
    req: GenerationRequest,
    background: BackgroundTasks,
    store: JobStore = Depends(get_store),
    service: GenerationService = Depends(get_service),
) -> AcceptedJob:
    # Validate the drawing up front so an empty/invalid request creates no job.
    try:
        canonical_from_request(req, service._settings.resample_count)
    except EmptyDrawingError as e:
        raise HTTPException(status_code=422, detail=f"invalid drawing: {e}")
    if req.mode == Mode.near_me and (
        req.constraints.user_lat is None or req.constraints.user_lon is None
    ):
        raise HTTPException(status_code=422, detail="near_me mode requires user_lat and user_lon")

    job = store.create_job(req.mode.value, req.model_dump(mode="json"))
    background.add_task(service.run, job.id, req)
    return AcceptedJob(id=job.id, status=JobStatus(job.status))


@router.get(
    "/generations/{job_id}",
    response_model=GenerationJob,
    responses={404: {"model": ErrorResponse}},
)
def get_generation(job_id: str, store: JobStore = Depends(get_store)) -> GenerationJob:
    job = store.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job not found")
    return _job_dto(job, store)


@router.get(
    "/candidates/{candidate_id}/gpx",
    responses={200: {"content": {"application/gpx+xml": {}}}, 404: {"model": ErrorResponse}},
)
def get_candidate_gpx(candidate_id: str, store: JobStore = Depends(get_store)) -> Response:
    sc = store.get_candidate(candidate_id)
    if sc is None:
        raise HTTPException(status_code=404, detail="candidate not found")
    xml = route_to_gpx(sc.candidate.route, name=f"Ghost Track {candidate_id[:8]}")
    return Response(
        content=xml,
        media_type="application/gpx+xml",
        headers={"Content-Disposition": f'attachment; filename="ghost-{candidate_id[:8]}.gpx"'},
    )


@router.get(
    "/candidates/{candidate_id}/preview",
    responses={404: {"model": ErrorResponse}},
)
def get_candidate_preview(candidate_id: str, store: JobStore = Depends(get_store)) -> dict:
    sc = store.get_candidate(candidate_id)
    if sc is None:
        raise HTTPException(status_code=404, detail="candidate not found")
    return candidate_to_geojson(sc.candidate)
