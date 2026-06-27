<script setup lang="ts">
import "maplibre-gl/dist/maplibre-gl.css";
import type { CandidateSummary, GenerationRequest, Mode } from "~/composables/useGhostApi";

const api = useGhostApi();

const mode = ref<Mode>("anywhere");
const region = ref("San Francisco, California, USA");
const distanceKm = ref<[number, number]>([3, 8]);
const userLat = ref(37.7749);
const userLon = ref(-122.4194);
const radiusKm = ref(3);

const strokes = ref<{ x: number; y: number }[][]>([]);
const canvasRef = ref<{ clear: () => void } | null>(null);

const status = ref<"idle" | "submitting" | "polling" | "done" | "error">("idle");
const jobStatus = ref<string>("");
const errorMsg = ref<string | null>(null);
const candidates = ref<CandidateSummary[]>([]);
const selected = ref<CandidateSummary | null>(null);

const hasDrawing = computed(() => strokes.value.some((s) => s.length >= 2));
const previewUrl = computed(() => (selected.value ? api.previewUrl(selected.value.id) : null));

function onCanvasChange(s: { x: number; y: number }[][]) {
  strokes.value = s;
}

function buildRequest(): GenerationRequest {
  const [lo, hi] = distanceKm.value;
  const constraints: GenerationRequest["constraints"] = {
    distance_min_m: lo * 1000,
    distance_max_m: hi * 1000,
  };
  if (mode.value === "anywhere") {
    constraints.region = region.value;
  } else {
    constraints.user_lat = userLat.value;
    constraints.user_lon = userLon.value;
    constraints.radius_m = radiusKm.value * 1000;
  }
  return {
    drawing: { kind: "strokes", strokes: strokes.value },
    mode: mode.value,
    constraints,
  };
}

async function generate() {
  errorMsg.value = null;
  candidates.value = [];
  selected.value = null;
  status.value = "submitting";
  try {
    const accepted = await api.submit(buildRequest());
    status.value = "polling";
    const job = await api.pollJob(accepted.id, (j) => (jobStatus.value = j.status));
    if (job.status === "failed") {
      status.value = "error";
      errorMsg.value = job.reason ?? "generation failed";
      return;
    }
    const results = job.candidates ?? [];
    candidates.value = results;
    selected.value = results[0] ?? null;
    status.value = "done";
  } catch (e) {
    status.value = "error";
    errorMsg.value = e instanceof Error ? e.message : String(e);
  }
}
</script>

<template>
  <main class="page">
    <header>
      <h1>👻 Ghost Tracks</h1>
      <p class="tag">Draw a shape — get a runnable route that traces it on real streets.</p>
    </header>

    <section class="grid">
      <div class="panel">
        <h2>1 · Draw</h2>
        <DrawingCanvas ref="canvasRef" @change="onCanvasChange" />

        <h2>2 · Mode</h2>
        <div class="seg">
          <button :class="{ on: mode === 'anywhere' }" @click="mode = 'anywhere'">Fit anywhere</button>
          <button :class="{ on: mode === 'near_me' }" @click="mode = 'near_me'">Near me</button>
        </div>

        <template v-if="mode === 'anywhere'">
          <label>Region
            <input v-model="region" type="text" />
          </label>
        </template>
        <template v-else>
          <label>Lat <input v-model.number="userLat" type="number" step="0.0001" /></label>
          <label>Lon <input v-model.number="userLon" type="number" step="0.0001" /></label>
          <label>Radius (km) <input v-model.number="radiusKm" type="number" min="1" max="20" /></label>
        </template>

        <h2>3 · Distance band (km)</h2>
        <div class="band">
          <input v-model.number="distanceKm[0]" type="number" min="1" max="42" />
          <span>to</span>
          <input v-model.number="distanceKm[1]" type="number" min="1" max="42" />
        </div>

        <button class="go" :disabled="!hasDrawing || status === 'submitting' || status === 'polling'" @click="generate">
          {{ status === "polling" ? `Generating… (${jobStatus})` : "Generate route" }}
        </button>
        <p v-if="!hasDrawing" class="hint">Draw something first.</p>
        <p v-if="errorMsg" class="err">{{ errorMsg }}</p>
      </div>

      <div class="panel">
        <h2>Candidates</h2>
        <p v-if="status === 'idle'" class="hint">Results will appear here.</p>
        <ul v-if="candidates.length" class="cands">
          <li
            v-for="(c, i) in candidates"
            :key="c.id"
            :class="{ sel: selected?.id === c.id }"
            @click="selected = c"
          >
            <strong>#{{ i + 1 }}</strong>
            <span>{{ (c.distance_m / 1000).toFixed(2) }} km</span>
            <span>err {{ c.shape_error_m.toFixed(0) }} m</span>
            <span v-if="c.low_fidelity" class="lowfi">partial</span>
          </li>
        </ul>

        <template v-if="selected">
          <MapPreview :preview-url="previewUrl" />
          <a class="dl" :href="api.gpxUrl(selected.id)" download>⬇ Download GPX</a>
        </template>
      </div>
    </section>
  </main>
</template>

<style scoped>
.page { max-width: 980px; margin: 0 auto; padding: 1.5rem; font-family: system-ui, sans-serif; color: #111; }
header h1 { margin: 0; }
.tag { color: #555; margin-top: 0.25rem; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1.25rem; margin-top: 1rem; }
@media (max-width: 760px) { .grid { grid-template-columns: 1fr; } }
.panel { border: 1px solid #eee; border-radius: 14px; padding: 1rem 1.1rem; background: #fff; }
h2 { font-size: 0.95rem; margin: 1rem 0 0.5rem; }
label { display: block; font-size: 0.85rem; color: #444; margin: 0.35rem 0; }
input { width: 100%; padding: 0.4rem 0.55rem; border: 1px solid #ddd; border-radius: 8px; }
.seg, .band { display: flex; gap: 0.5rem; align-items: center; }
.seg button { flex: 1; padding: 0.45rem; border: 1px solid #ccc; border-radius: 8px; background: #fff; cursor: pointer; }
.seg button.on { background: #111; color: #fff; border-color: #111; }
.band input { width: 5rem; }
.go { margin-top: 1rem; width: 100%; padding: 0.6rem; border: 0; border-radius: 10px; background: #1769ff; color: #fff; font-weight: 600; cursor: pointer; }
.go:disabled { background: #9bbcf0; cursor: not-allowed; }
.hint { color: #888; font-size: 0.85rem; }
.err { color: #c00; font-size: 0.85rem; }
.cands { list-style: none; padding: 0; margin: 0 0 1rem; }
.cands li { display: flex; gap: 0.75rem; align-items: center; padding: 0.5rem 0.6rem; border: 1px solid #eee; border-radius: 8px; margin-bottom: 0.4rem; cursor: pointer; }
.cands li.sel { border-color: #1769ff; background: #f3f7ff; }
.lowfi { color: #b80; font-size: 0.75rem; border: 1px solid #ec8; border-radius: 6px; padding: 0 0.3rem; }
.dl { display: inline-block; margin-top: 0.75rem; color: #1769ff; font-weight: 600; text-decoration: none; }
</style>
