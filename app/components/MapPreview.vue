<script setup lang="ts">
// MapLibre preview of a candidate: fetches the GeoJSON preview and draws the
// snapped route (solid) + placed target outline (dashed) over OSM raster tiles.
import type { Map as MlMap, GeoJSONSource } from "maplibre-gl";

const props = defineProps<{ previewUrl: string | null }>();

const el = ref<HTMLDivElement | null>(null);
let map: MlMap | null = null;

const EMPTY = { type: "FeatureCollection", features: [] } as const;

async function ensureMap() {
  if (map || !el.value) return;
  const maplibregl = (await import("maplibre-gl")).default;
  map = new maplibregl.Map({
    container: el.value,
    style: {
      version: 8,
      sources: {
        osm: {
          type: "raster",
          tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
          tileSize: 256,
          attribution: "© OpenStreetMap contributors",
        },
      },
      layers: [{ id: "osm", type: "raster", source: "osm" }],
    },
    center: [-122.4194, 37.7749],
    zoom: 12,
  });
  await new Promise<void>((res) => map!.on("load", () => res()));
  map.addSource("preview", { type: "geojson", data: EMPTY as never });
  map.addLayer({
    id: "target",
    type: "line",
    source: "preview",
    filter: ["==", ["get", "role"], "target"],
    paint: { "line-color": "#e23", "line-width": 2, "line-dasharray": [2, 2] },
  });
  map.addLayer({
    id: "route",
    type: "line",
    source: "preview",
    filter: ["==", ["get", "role"], "route"],
    paint: { "line-color": "#1769ff", "line-width": 4 },
  });
}

async function load(url: string) {
  await ensureMap();
  const fc = await $fetch<GeoJSON.FeatureCollection>(url);
  (map!.getSource("preview") as GeoJSONSource).setData(fc);
  const b = bounds(fc);
  if (b) map!.fitBounds(b, { padding: 40, duration: 600 });
}

function bounds(fc: GeoJSON.FeatureCollection): [[number, number], [number, number]] | null {
  let minX = 180, minY = 90, maxX = -180, maxY = -90, seen = false;
  for (const f of fc.features) {
    if (f.geometry.type !== "LineString") continue;
    for (const [x, y] of f.geometry.coordinates as [number, number][]) {
      seen = true;
      minX = Math.min(minX, x); minY = Math.min(minY, y);
      maxX = Math.max(maxX, x); maxY = Math.max(maxY, y);
    }
  }
  return seen ? [[minX, minY], [maxX, maxY]] : null;
}

watch(() => props.previewUrl, (url) => { if (url) load(url); });
onMounted(() => { if (props.previewUrl) load(props.previewUrl); });
onBeforeUnmount(() => { map?.remove(); map = null; });
</script>

<template>
  <div ref="el" class="map" />
</template>

<style scoped>
.map {
  width: 100%;
  height: 360px;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid #e3e3e3;
}
</style>
