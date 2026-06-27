"""Job + candidate persistence.

The API depends only on the :class:`JobStore` protocol. The default
:class:`InMemoryJobStore` keeps dev/test self-contained; production swaps in a
Postgres/PostGIS-backed store (schema in ``app/db/schema.sql``) without touching
the API or engine. Engine ``Candidate`` objects are held opaquely so geometry
reaches clients only through the export endpoints.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Protocol

from app.engine.types import Candidate


@dataclass
class StoredCandidate:
    id: str
    job_id: str
    candidate: Candidate


@dataclass
class Job:
    id: str
    mode: str
    status: str = "pending"  # pending | running | succeeded | failed
    reason: str | None = None
    candidate_ids: list[str] = field(default_factory=list)
    request: dict = field(default_factory=dict)


class JobStore(Protocol):
    def create_job(self, mode: str, request: dict) -> Job: ...
    def get_job(self, job_id: str) -> Job | None: ...
    def set_running(self, job_id: str) -> None: ...
    def set_succeeded(self, job_id: str, candidates: list[Candidate]) -> Job: ...
    def set_failed(self, job_id: str, reason: str) -> None: ...
    def get_candidate(self, candidate_id: str) -> StoredCandidate | None: ...


class InMemoryJobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._candidates: dict[str, StoredCandidate] = {}

    def create_job(self, mode: str, request: dict) -> Job:
        job = Job(id=str(uuid.uuid4()), mode=mode, status="pending", request=request)
        self._jobs[job.id] = job
        return job

    def get_job(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def set_running(self, job_id: str) -> None:
        if job := self._jobs.get(job_id):
            job.status = "running"

    def set_succeeded(self, job_id: str, candidates: list[Candidate]) -> Job:
        job = self._jobs[job_id]
        ids: list[str] = []
        for cand in candidates:
            cid = str(uuid.uuid4())
            self._candidates[cid] = StoredCandidate(id=cid, job_id=job_id, candidate=cand)
            ids.append(cid)
        job.candidate_ids = ids
        job.status = "succeeded"
        return job

    def set_failed(self, job_id: str, reason: str) -> None:
        if job := self._jobs.get(job_id):
            job.status = "failed"
            job.reason = reason

    def get_candidate(self, candidate_id: str) -> StoredCandidate | None:
        return self._candidates.get(candidate_id)
