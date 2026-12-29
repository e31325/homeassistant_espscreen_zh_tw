<script setup lang="ts">
// zh-hant fork: New screen's first card, the screens already on the network. A screen with the fixed firmware chooses its
// Wi-Fi on its own glass; Home Assistant finds it, this card lists it with the board it says it is
// (screen_manager/app/glass_screens.py), and Add gives it a key and puts it in Home Assistant. Then it is in the screen
// list like any other, to edit. It looks again every few seconds while the card is open.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { getJson, send } from "../../api";
import { injectInstaller } from "../../composables/useInstaller";
import { t } from "../../i18n";
import { useUiStore } from "../../stores/ui";
import Icon from "../ui/Icon.vue";

type Found = { node: string; name: string; board: string; model: string; reachable: boolean };
const install = injectInstaller();
const ui = useUiStore();
const found = ref<Found[]>([]);
const looking = ref(true);
const adding = ref("");
const problem = ref("");
let timer: ReturnType<typeof setTimeout> | undefined;
let gone = false;

async function look() {
  looking.value = true;
  try {
    const answer = await getJson<{ screens?: Found[] }>("glass/found", 60000);
    found.value = Array.isArray(answer?.screens) ? answer.screens : [];
  } catch { /* the next look tries again */ }
  looking.value = false;
  if (!gone) timer = setTimeout(look, 8000);
}

async function add(screen: Found) {
  adding.value = screen.node; problem.value = "";
  try {
    const answer = await send<{ added: boolean; name: string }>("glass/add", "POST", { node: screen.node });
    ui.toast(t(answer?.added ? "editor.installer.glass.added" : "editor.installer.glass.adding", { name: answer?.name || screen.name }), undefined, 8000);
    install.close();
  } catch (error) {
    problem.value = t("editor.installer.glass.failed", { name: screen.name, why: (error as Error)?.message || "" });
  }
  adding.value = "";
}

onMounted(look);
onBeforeUnmount(() => { gone = true; if (timer) clearTimeout(timer); });
</script>

<template>
  <section class="ob-glass" aria-labelledby="ob-glass-title">
    <h2 id="ob-glass-title">{{ t("editor.installer.glass.title") }}</h2>
    <p class="ob-glass-lead">{{ t("editor.installer.glass.lead") }}</p>
    <ul v-if="found.length" class="ob-glass-list">
      <li v-for="screen in found" :key="screen.node" class="ob-glass-row">
        <Icon name="monitor" />
        <span class="ob-glass-words">
          <b>{{ screen.name }}</b>
          <small>{{ screen.model || (screen.reachable ? t("editor.installer.glass.unknown_model") : t("editor.installer.glass.unreachable")) }}</small>
        </span>
        <button type="button" class="ob-glass-add" :disabled="!!adding" @click="add(screen)">
          <span v-if="adding === screen.node" class="spin small"></span>{{ t("editor.installer.glass.add") }}
        </button>
      </li>
    </ul>
    <p v-else class="ob-glass-none"><span v-if="looking" class="spin small"></span>{{ t(looking ? "editor.installer.glass.looking" : "editor.installer.glass.none") }}</p>
    <p v-if="problem" class="ob-error" role="status">{{ problem }}</p>
  </section>
</template>

<style scoped>
.ob-glass { margin: 0 0 24px; padding: 16px; border: 1px solid var(--line, #ddd); border-radius: 12px; }
.ob-glass h2 { margin: 0 0 4px; font-size: 1.05rem; }
.ob-glass-lead, .ob-glass-none { margin: 0 0 8px; opacity: 0.75; font-size: 0.9rem; display: flex; gap: 8px; align-items: center; }
.ob-glass-list { list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 8px; }
.ob-glass-row { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 10px; background: var(--surface-2, rgba(127, 127, 127, 0.08)); }
.ob-glass-words { flex: 1; display: grid; }
.ob-glass-words small { opacity: 0.7; }
.ob-glass-add { padding: 6px 16px; border-radius: 8px; border: 0; cursor: pointer; background: var(--accent, #03a9f4); color: #fff; font-weight: 600; display: inline-flex; gap: 6px; align-items: center; }
.ob-glass-add:disabled { opacity: 0.6; cursor: default; }
</style>
