<script setup lang="ts">
// Freehand drawing canvas. Emits an ordered list of strokes (each a list of
// {x,y} points) — the strokes shape the backend's `drawing-capture` accepts.
const props = defineProps<{ width?: number; height?: number }>();
const emit = defineEmits<{ (e: "change", strokes: { x: number; y: number }[][]): void }>();

const W = computed(() => props.width ?? 320);
const H = computed(() => props.height ?? 320);

const canvas = ref<HTMLCanvasElement | null>(null);
const strokes = ref<{ x: number; y: number }[][]>([]);
let drawing = false;

function ctx() {
  return canvas.value?.getContext("2d") ?? null;
}

function redraw() {
  const c = ctx();
  if (!c) return;
  c.clearRect(0, 0, W.value, H.value);
  c.lineWidth = 3;
  c.lineCap = "round";
  c.lineJoin = "round";
  c.strokeStyle = "#111";
  for (const stroke of strokes.value) {
    const first = stroke[0];
    if (stroke.length < 2 || !first) continue;
    c.beginPath();
    c.moveTo(first.x, first.y);
    for (const p of stroke.slice(1)) c.lineTo(p.x, p.y);
    c.stroke();
  }
}

function pos(e: PointerEvent) {
  const rect = canvas.value!.getBoundingClientRect();
  return { x: e.clientX - rect.left, y: e.clientY - rect.top };
}

function start(e: PointerEvent) {
  drawing = true;
  strokes.value.push([pos(e)]);
  canvas.value?.setPointerCapture(e.pointerId);
}
function move(e: PointerEvent) {
  if (!drawing) return;
  const current = strokes.value[strokes.value.length - 1];
  if (!current) return;
  current.push(pos(e));
  redraw();
}
function end() {
  if (!drawing) return;
  drawing = false;
  emit("change", strokes.value);
}

function clear() {
  strokes.value = [];
  redraw();
  emit("change", strokes.value);
}

onMounted(redraw);
defineExpose({ clear });
</script>

<template>
  <div class="canvas-wrap">
    <canvas
      ref="canvas"
      :width="W"
      :height="H"
      class="canvas"
      @pointerdown="start"
      @pointermove="move"
      @pointerup="end"
      @pointerleave="end"
    />
    <button type="button" class="clear" @click="clear">Clear</button>
  </div>
</template>

<style scoped>
.canvas-wrap {
  display: inline-flex;
  flex-direction: column;
  gap: 0.5rem;
}
.canvas {
  border: 2px dashed #bbb;
  border-radius: 12px;
  background: #fafafa;
  touch-action: none;
  cursor: crosshair;
}
.clear {
  align-self: flex-start;
  padding: 0.35rem 0.75rem;
  border: 1px solid #ccc;
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
}
</style>
