<script setup lang="ts">
// zh-hant fork: a screen set up on its own glass (the fixed firmware) says in its head when a newer build of that firmware
// is out, and one tap sends it over Wi-Fi (screen_manager/app/glass_screens.py GlassUpdates). The screen keeps its
// Wi-Fi, its key and its layout. Nothing shows for any other screen, or while the screen runs the newest build. Each board
// has a fixed firmware of its own: a row carries its board's newest build (`latest`).
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { getJson, send } from "../api";
import { t } from "../i18n";
import { useUiStore } from "../stores/ui";
import type { Screen } from "../types";
import Icon from "./ui/Icon.vue";

type Job = { state: "downloading" | "sending" | "restarting" | "done" | "failed"; message?: string; build?: string };
type Latest = { build: string; notes?: string } | null;
type Row = { node: string; board: string | null; build: string | null; due: boolean; online: boolean; latest: Latest; job: Job | null };
type View = { screens: Row[] };

const props = defineProps<{ screen: Screen }>();
const ui = useUiStore();
const view = ref<View | null>(null);
let timer: ReturnType<typeof setTimeout> | undefined;
let gone = false;

const row = computed(() => view.value?.screens.find((one) => one.node === props.screen.node) || null);
const busy = computed(() => ["downloading", "sending", "restarting"].includes(row.value?.job?.state || ""));
const shown = computed(() => !!row.value && (row.value.due || busy.value || row.value.job?.state === "failed"));
const word = computed(() => {
  const job = row.value?.job;
  if (job && busy.value) return t(`editor.glass_update.${job.state}`);
  if (job?.state === "failed") return t("editor.glass_update.retry");
  return t("editor.glass_update.update", { build: row.value?.latest?.build || "" });
});
const tip = computed(() => {
  const job = row.value?.job;
  if (job?.state === "failed") return t("editor.glass_update.failed", { why: job.message || "" });
  const notes = row.value?.latest?.notes;
  return t("editor.glass_update.tip", { from: row.value?.build || t("editor.glass_update.older"), to: row.value?.latest?.build || "" }) + (notes ? `\n${notes}` : "");
});

async function look(again = false) {
  try { view.value = await getJson<View>(`glass/updates${again ? "?again=1" : ""}`); } catch { /* the next look */ }
  if (gone) return;
  if (timer) clearTimeout(timer);
  timer = setTimeout(look, busy.value ? 4000 : 300000);
}

async function update() {
  if (!props.screen.node || busy.value) return;
  try {
    view.value = await send<View>("glass/update", "POST", { node: props.screen.node });
    look();
  } catch (error) {
    ui.toast(t("editor.glass_update.failed", { why: (error as Error)?.message || "" }));
  }
}

// The moment an update ends, said once.
watch(() => row.value?.job?.state, (state, before) => {
  if (state === "done" && before && before !== "done") ui.toast(t("editor.glass_update.done", { build: row.value?.job?.build || "" }), undefined, 8000);
});
onMounted(() => look());
watch(() => props.screen.node, () => look());
onBeforeUnmount(() => { gone = true; if (timer) clearTimeout(timer); });
</script>

<template>
  <button v-if="shown" type="button" class="btn glass-update" :class="{ failed: row?.job?.state === 'failed' }" id="glass-update" :disabled="busy || !row?.online" :title="tip" @click="update">
    <span v-if="busy" class="spin small"></span><Icon v-else name="update" />{{ word }}
  </button>
</template>

<style scoped>
.glass-update { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
.glass-update.failed { color: var(--danger, #d32f2f); }
</style>
