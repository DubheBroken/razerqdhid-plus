<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';

type Pair = [number, number];
const model = defineModel<[Pair[], number]>({required: true});
const props = defineProps<{max: number; profile: string; reading: boolean}>();
const emit = defineEmits<{deleting: []}>();
const stages = computed(() => model.value[0]);
const active = computed(() => model.value[1] - 1);
const split = ref(false);

function toggle() {
  split.value = !split.value;
  if (stages.value.every(([x, y]) => x === y)) return;
  const pairs = stages.value.map(([x, y]): Pair => {
    const value = Math.max(x, y);
    return [value, value];
  });
  model.value = [pairs, model.value[1]];
}

function select(i: number) {
  if (active.value !== i) model.value = [stages.value, i + 1];
}

function edit(event: Event, i: number, axis: number) {
  const input = event.target as HTMLInputElement;
  const pair = stages.value[i];
  if (!Number.isFinite(input.valueAsNumber)) {
    input.value = String(split.value ? pair[axis] : Math.max(...pair));
    return;
  }
  const value = Math.max(100, Math.min(props.max, Math.round(input.valueAsNumber)));
  input.value = String(value);
  const next = stages.value.slice();
  next[i] = split.value ? [...pair] : [value, value];
  next[i][axis] = value;
  model.value = [next, i + 1];
}

function add() {
  const list = stages.value;
  if (!list.length || list.length >= 5) return;
  const [x, y] = list[list.length - 1];
  const increment = (v: number) => Math.min(props.max, v + 100);
  const value = increment(Math.max(x, y));
  const pair: Pair = split.value ? [increment(x), increment(y)] : [value, value];
  model.value = [[...list, pair], model.value[1]];
}

function remove(i: number) {
  if (stages.value.length <= 1 || !stages.value[i]) return;
  const next = stages.value.slice();
  next.splice(i, 1);
  const selected = active.value > i ? active.value - 1 : active.value;
  emit('deleting');
  model.value = [next, Math.min(selected + 1, next.length)];
}

const row = ref<HTMLElement>();
const source = ref(-1);
const target = ref(-1);
let timer: number | undefined;
let pointer: number | undefined;

function cancel() {
  window.clearTimeout(timer);
  pointer = undefined;
  source.value = target.value = -1;
}

function hold(event: PointerEvent, i: number) {
  if (event.button !== 0 || !event.isPrimary) return;
  pointer = event.pointerId;
  (event.currentTarget as HTMLElement).setPointerCapture(pointer);
  timer = window.setTimeout(() => { source.value = target.value = i; }, 300);
}

function move(event: PointerEvent) {
  if (pointer !== event.pointerId || source.value < 0) return;
  let nearest = Infinity;
  row.value?.querySelectorAll('.stage').forEach((card, i) => {
    const rect = card.getBoundingClientRect();
    const distance = Math.abs(event.clientX - rect.left - rect.width / 2);
    if (distance < nearest) {
      nearest = distance;
      target.value = i;
    }
  });
}

function drop(event: PointerEvent, i: number) {
  if (pointer !== event.pointerId) return;
  move(event);
  const to = target.value;
  cancel();
  if (to < 0) return select(i);
  if (to === i) return;
  const next = stages.value.slice();
  const selected = next[active.value];
  next.splice(to, 0, next.splice(i, 1)[0]);
  model.value = [next, next.indexOf(selected) + 1];
}

watch(() => props.profile, () => { cancel(); split.value = false; });
onBeforeUnmount(cancel);
</script>

<template>
  <fieldset :disabled="reading" class="min-w-0">
    <label class="inline-flex cursor-pointer items-center gap-2">
      <input type="checkbox" class="checkbox checkbox-sm" :checked="split" @change="toggle"/>
      横竖方向分别设置DPI
    </label>
    <div ref="row" class="flex items-center gap-2 overflow-x-auto py-3">
      <div v-for="(pair, i) in stages" :key="i" class="flex flex-col items-center gap-2">
        <div class="stage" :class="{active: active === i, dragging: source === i, destination: target === i}"
          @click="!reading && select(i)">
          <button type="button" class="handle" title="长按拖动排序"
            :aria-label="`选择第 ${i+1} 档，长按拖动排序`" :aria-pressed="active === i"
            @pointerdown="hold($event, i)" @pointermove="move" @pointerup="drop($event, i)"
            @pointercancel="cancel" @lostpointercapture="cancel" @click.stop="$event.detail === 0 && select(i)">
            <span aria-hidden="true"></span>
          </button>
          <label v-for="(value, axis) in (split ? pair : [Math.max(...pair)])" :key="axis"
            class="flex items-center gap-1 text-xs">
            <span v-if="split">{{ axis ? 'Y' : 'X' }}</span>
            <input type="number" min="100" :max="max" step="100"
              class="input input-sm input-bordered w-20 px-2"
              :aria-label="`第 ${i+1} 档 ${split ? (axis ? 'Y' : 'X') : ''} DPI`"
              :value="value" @change="edit($event, i, axis)"/>
          </label>
        </div>
        <button type="button" class="btn btn-sm minus" :aria-label="`删除第 ${i+1} 档`"
          :disabled="stages.length <= 1" @click="remove(i)">−</button>
      </div>
      <button v-if="stages.length < 5" type="button" class="btn btn-sm btn-circle mb-10 add"
        aria-label="添加档位" @click="add">+</button>
    </div>
  </fieldset>
</template>

<style scoped>
.stage {
  --accent: var(--mint, #16a36a);
  display: grid;
  gap: 6px;
  padding: 0 8px 8px;
  border: 1px solid var(--edge, #8887);
  border-radius: 10px;
  cursor: pointer;
}
.stage:hover, .stage.active { border-color: var(--accent); }
.stage.active { background: color-mix(in srgb, var(--accent) 20%, transparent); }
.handle { height: 24px; cursor: grab; touch-action: none; user-select: none; }
.handle span {
  display: block;
  margin: auto;
  width: 30px;
  height: 10px;
  background: radial-gradient(circle, currentColor 1.3px, transparent 1.5px) 0 0 / 6px 5px;
  opacity: .65;
}
.dragging { opacity: .55; }
.dragging .handle { cursor: grabbing; }
.destination { outline: 2px dashed var(--accent); outline-offset: -3px; }
.btn.add, .btn.minus { font-size: 20px; line-height: 1; }
.btn.add { border-radius: 50%; flex: none; }
.minus:disabled { opacity: .35; }
</style>
