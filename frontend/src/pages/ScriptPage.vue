<script setup lang="ts">
import { computed, ref } from 'vue'
import { ImportOutlined } from '@ant-design/icons-vue'
import { GameBindingBlock } from '@auto-mas/blocks'
import { resolvePluginPopupContainer } from '@auto-mas/controls'
import { usePanel, type PluginPanelContext } from '@auto-mas/host'
import { AppModal, FieldLabelWithHint, PathPickerField, ScriptHardTimeoutField, ScriptRunLimitField, SectionCard, SwitchTile } from '@auto-mas/ui'
import GameControlFields from '../features/script/GameControlFields.vue'
import { request, translator } from '../shared/nativeConfig'
import { actionHint, canRunAction } from '../shared/panelAction'
import { usePanelSaves } from '../shared/panelLeave'

const props = defineProps<{ panel: PluginPanelContext }>()
const panel = usePanel(props.panel)
const t = translator(panel)
const { stage, save, value, failures, discard, track } = usePanelSaves(panel)
const disabled = computed(() => panel.locked.value || panel.busy.value)
const importHint = computed(() => actionHint(panel, 'import_native'))
const updateHint = computed(() => actionHint(panel, 'update_game'))
const importing = ref(false)
const updating = ref(false)
const enabled = computed(() => value('game_options', 'enabled') === true)
const path = computed(() => String(value('info', 'root_path') ?? ''))
const switchMethod = computed(() => {
  const raw = value('game_options', 'account_switch_method')
  return typeof raw === 'string' && raw ? raw : undefined
})
const waitTime = computed(() => {
  const raw = value('game_options', 'wait_time')
  return typeof raw === 'number' && Number.isFinite(raw) ? raw : undefined
})
const hardTimeLimit = computed(() => {
  const raw = value('run', 'hard_time_limit')
  return typeof raw === 'number' && Number.isFinite(raw) ? raw : 1
})
const discovering = ref(false)
const candidates = ref<string[]>([])
const selected = ref<string>()
const modal = ref(false)
const limits = [
  ['daily', 'proxy_times_limit', 'maximumRunsPerDay', 'k0MeansNoLimit'],
  ['retry', 'run_times_limit', 'retryLimit', 'giveUpAfterThis'],
  ['timeout', 'run_time_limit', 'timeout', 'logThatStaysUnchanged'],
] as const

function numberValue(group: string, field: string) {
  const raw = value(group, field)
  return typeof raw === 'number' && Number.isFinite(raw) ? raw : undefined
}

function commitWaitTime() {
  const raw = value('game_options', 'wait_time')
  if (typeof raw !== 'number' || !Number.isFinite(raw) || raw < 0 || raw > 9999) {
    const fallback = panel.values.value.game_options?.wait_time
    if (typeof fallback === 'number') stage('game_options', 'wait_time', fallback)
    return
  }
  void save('game_options', 'wait_time', Math.trunc(raw))
}

async function importNative() {
  if (importing.value) return
  const { confirmed } = await panel.confirm({
    title: t('importNative'),
    message: t('importConfirm'),
    danger: true,
  })
  if (!confirmed || importing.value || disabled.value || !canRunAction(panel, 'import_native')) return
  importing.value = true
  try {
    await track(panel.runAction('action', 'import_native'))
  } catch (error) {
    panel.notify('error', error instanceof Error ? error.message : String(error))
  } finally {
    importing.value = false
  }
}

async function runUpdateGame() {
  if (disabled.value || updating.value || !canRunAction(panel, 'update_game')) return
  updating.value = true
  try {
    await track(panel.runAction('action', 'update_game'))
  } catch (error) {
    panel.notify('error', error instanceof Error ? error.message : String(error))
  } finally {
    updating.value = false
  }
}

async function discover() {
  discovering.value = true
  try {
    const result = await request<{ data: { path: string }[] }>(panel, 'GET', `/editor/script/${panel.target.scriptId}/discover`)
    candidates.value = result.data.map(item => item.path)
    if (candidates.value.length === 1) await save('info', 'root_path', candidates.value[0]!)
    else if (candidates.value.length) {
      selected.value = candidates.value[0]
      modal.value = true
    } else panel.notify('info', t('panel.noCandidates'))
  } catch (error) {
    panel.notify('error', String(error))
  } finally {
    discovering.value = false
  }
}

async function pick() {
  try {
    const result = await panel.pickPath({ mode: 'folder', defaultPath: path.value })
    if (result.path) await save('info', 'root_path', result.path)
    else if (result.ok === false) panel.notify('error', t('core.apiErrors.requestFailed'))
  } catch (error) {
    panel.notify('error', String(error))
  }
}

async function choose() {
  if (!selected.value || disabled.value) return
  const picked = selected.value
  modal.value = false
  await save('info', 'root_path', picked)
}

const replayHint = computed(() =>
  panel.groups.value.find(group => group.name === 'run')?.hints.find(
    hint => hint.field === 'failure_replay_enabled'
  )
)
</script>

<template>
  <div class="okww-page">
    <a-alert v-for="[key, failure] in failures" :key="key" type="error" show-icon :message="failure.message">
      <template #action>
        <a-space>
          <a-button :disabled="disabled" @click="failure.run">{{ t('retrySave') }}</a-button>
          <a-button :disabled="disabled" @click="discard(key)">{{ t('discardReload') }}</a-button>
        </a-space>
      </template>
    </a-alert>

    <SectionCard variant="plain" :title="t('basicInfo')">
      <template v-if="importHint" #actions>
        <a-space wrap>
          <a-button v-if="importHint" :loading="importing || importHint?.state === 'busy'"
            :disabled="disabled || importing || !canRunAction(panel, 'import_native')" @click="importNative">
            <template #icon><ImportOutlined /></template>
            {{ t('importNative') }}
          </a-button>
        </a-space>
      </template>
      <a-form layout="vertical" :disabled="disabled">
        <a-row :gutter="24">
          <a-col :xs="24" :md="8">
            <a-form-item :label="t('scriptName')">
              <a-input size="large" :value="String(value('info', 'name') ?? '')"
                @update:value="stage('info', 'name', $event)" @blur="save('info', 'name')"
                @press-enter="($event.target as HTMLElement).blur()" />
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="16">
            <a-form-item :label="t('core.edit.okWwPath')" @focusout="save('info', 'root_path')">
              <PathPickerField :model-value="path" mode="folder" size="large"
                :placeholder="t('core.edit.pickDirectoryHoldingOk2')" :pick-label="t('core.edit.pickDirectory')"
                :disabled="disabled" :pick-disabled="discovering"
                @update:model-value="stage('info', 'root_path', $event)" @pick="pick">
                <template #before-pick>
                  <a-button type="primary" size="large" :loading="discovering" :disabled="disabled" @click="discover">
                    <template #icon><ImportOutlined /></template>
                    {{ t('core.edit.import') }}
                  </a-button>
                </template>
              </PathPickerField>
            </a-form-item>
          </a-col>
        </a-row>
      </a-form>
    </SectionCard>

    <GameBindingBlock :panel="panel" />

    <SectionCard variant="plain" :title="t('core.edit.gameConfiguration')">
      <a-form layout="vertical" :disabled="disabled">
        <a-row :gutter="24">
          <a-col :xs="24" :md="12">
            <a-form-item>
              <template #label><FieldLabelWithHint variant="form" :text="t('core.edit.launchType')" :hint="t('core.edit.launchTypeHint')" /></template>
              <a-radio-group :value="value('game_options', 'type')" button-style="solid" :disabled="disabled || !enabled" @change="save('game_options', 'type', $event.target.value)">
                <a-radio-button value="Client">{{ t('core.edit.launchDirectly') }}</a-radio-button>
                <a-radio-button value="Launcher">{{ t('core.edit.launchViaLauncher') }}</a-radio-button>
              </a-radio-group>
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="12">
            <a-form-item>
              <template #label><FieldLabelWithHint variant="form" :text="t('core.edit.launchArguments')" :hint="t('core.edit.gameLaunchArgumentsNot2')" /></template>
              <a-input size="large" :value="String(value('game_options', 'arguments') ?? '')" :placeholder="t('core.edit.enterGameLaunchArguments')" :disabled="disabled || !enabled"
                @update:value="stage('game_options', 'arguments', $event)" @blur="save('game_options', 'arguments')"
                @press-enter="($event.target as HTMLElement).blur()" />
            </a-form-item>
          </a-col>
          <a-col :xs="24" :md="12">
            <a-form-item>
              <template #label><FieldLabelWithHint variant="form" :text="t('core.edit.startupWait')" :hint="t('core.edit.howLongWaitAfter')" /></template>
              <a-input-number size="large" :value="waitTime" :min="0" :max="9999" :precision="0"
                class="okww-full-width" :disabled="disabled || !enabled"
                @update:value="stage('game_options', 'wait_time', $event == null ? null : Number($event))"
                @blur="commitWaitTime"
                @press-enter="commitWaitTime" />
            </a-form-item>
          </a-col>
          <GameControlFields :model-value="switchMethod" :panel="panel" :game-enabled="enabled"
            :disabled="disabled" @save="save('game_options', 'account_switch_method', $event)" />
        </a-row>
        <a-row :gutter="[24, 12]" class="okww-control-row">
          <a-col :xs="24" :md="12">
            <SwitchTile :checked="enabled" :title="t('core.edit.enableGameConfiguration')" :description="t('core.edit.masTakesOverStarting')"
              :disabled="disabled" @change="save('game_options', 'enabled', $event)" />
          </a-col>
          <a-col :xs="24" :md="12">
            <SwitchTile :checked="value('game_options', 'if_auto_update') === true" :title="t('core.edit.updateAutomaticallyBeforeLaunching')"
              :description="t('core.edit.beforeLaunchingGameRun')" :disabled="disabled || !enabled" @change="save('game_options', 'if_auto_update', $event)" />
          </a-col>
        </a-row>
      </a-form>
      <div v-if="updateHint" class="okww-maintenance-row">
        <a-button :loading="updating || updateHint?.state === 'busy'"
          :disabled="disabled || updating || !canRunAction(panel, 'update_game')" @click="runUpdateGame">
          {{ t('checkUpdates') }}
        </a-button>
        <span class="okww-control-hint">{{ t('core.edit.masChecksOfficialVersion') }}</span>
      </div>
    </SectionCard>

    <SectionCard variant="plain" :title="t('core.edit.runConfiguration')">
      <a-form layout="vertical" :disabled="disabled">
        <ScriptHardTimeoutField :value="hardTimeLimit" full-width
          @update:value="stage('run', 'hard_time_limit', $event)" @save="save('run', 'hard_time_limit')" />
        <a-row :gutter="24">
          <a-col v-for="[kind, field, label, hint] in limits" :key="field" :xs="24" :md="8">
            <ScriptRunLimitField enhanced :kind="kind" :model-value="numberValue('run', field)"
              :label="t(label)" :hint="hint ? t('core.edit.' + hint) : ''"
              @update:model-value="stage('run', field, $event ?? null)" @save="$event != null && save('run', field, $event)" />
          </a-col>
        </a-row>
        <SwitchTile
          v-if="replayHint"
          :checked="value('run', 'failure_replay_enabled') === true"
          :title="panel.t('script.config.run.failure_replay_enabled.label')"
          :description="panel.t('script.config.run.failure_replay_enabled.tip')"
          :disabled="disabled || !replayHint.editable"
          @change="save('run', 'failure_replay_enabled', $event)"
        />
      </a-form>
    </SectionCard>

    <AppModal v-model:open="modal" :title="t('core.edit.pickImportPath')" :ok-disabled="disabled || !selected" @ok="choose">
      <a-form layout="vertical">
        <a-form-item :label="t('core.edit.severalUsablePathsWere')">
          <a-select v-model:value="selected" size="large" class="okww-full-width" :get-popup-container="resolvePluginPopupContainer"
            :options="candidates.map(item => ({ value: item, label: item }))" />
        </a-form-item>
      </a-form>
    </AppModal>
  </div>
</template>
