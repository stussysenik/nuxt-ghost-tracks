// Typed Ghost Tracks API client, generated-contract-driven.
// `paths` comes from app/types/api.d.ts (openapi-typescript output) — no
// hand-written DTOs (contract-first, decision D6).
import createClient from "openapi-fetch";
import type { paths, components } from "~/types/api";

export type GenerationRequest = components["schemas"]["GenerationRequest"];
export type GenerationJob = components["schemas"]["GenerationJob"];
export type AcceptedJob = components["schemas"]["AcceptedJob"];
export type CandidateSummary = components["schemas"]["CandidateSummary"];
export type Mode = components["schemas"]["Mode"];

export function useGhostApi() {
  const base = useRuntimeConfig().public.apiBase;
  const client = createClient<paths>({ baseUrl: base });

  async function submit(body: GenerationRequest): Promise<AcceptedJob> {
    const { data, error } = await client.POST("/generations", { body });
    if (error || !data) throw new Error(humanError(error) ?? "submit failed");
    return data;
  }

  async function getJob(id: string): Promise<GenerationJob> {
    const { data, error } = await client.GET("/generations/{job_id}", {
      params: { path: { job_id: id } },
    });
    if (error || !data) throw new Error("job fetch failed");
    return data;
  }

  // Poll until the job reaches a terminal state.
  async function pollJob(
    id: string,
    onTick?: (job: GenerationJob) => void,
    intervalMs = 800,
    timeoutMs = 60_000,
  ): Promise<GenerationJob> {
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const job = await getJob(id);
      onTick?.(job);
      if (job.status === "succeeded" || job.status === "failed") return job;
      if (Date.now() > deadline) throw new Error("generation timed out");
      await new Promise((r) => setTimeout(r, intervalMs));
    }
  }

  const previewUrl = (candidateId: string) =>
    `${base}/candidates/${candidateId}/preview`;
  const gpxUrl = (candidateId: string) =>
    `${base}/candidates/${candidateId}/gpx`;

  return { submit, getJob, pollJob, previewUrl, gpxUrl };
}

function humanError(error: unknown): string | undefined {
  if (error && typeof error === "object" && "detail" in error) {
    const d = (error as { detail: unknown }).detail;
    if (typeof d === "string") return d;
  }
  return undefined;
}
