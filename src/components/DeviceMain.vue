<script setup lang="ts">
import { label } from "./labels";
import { inject, ref, computed } from 'vue';
import type { Ref } from 'vue';
import MouseInfo from './MouseInfo.vue';
import BasicConfig from './BasicConfig.vue';
import type { RunPython } from '../main';
import ProfileConfig from './ProfileConfig.vue';
import ButtonConfig from './ButtonConfig.vue';
import VisualMacro from './VisualMacro.vue'
import {watch} from 'vue'
const emit = defineEmits<{state:[dirty:boolean,busy:boolean]}>()
const visited = ref(false)
const pages:Record<string,string>={basic:'基础设置',button:'按键分配',led:'灯光效果',profile:'板载配置',macro:'宏编辑器',sensor:'传感器',info:'设备信息'}
const hints:Record<string,string>={basic:'滚轮、回报率与灵敏度',button:'选择鼠标按键，再指定功能',led:'按区域设置灯效与亮度',profile:'管理配置与备份',macro:'宏由所有配置共享',sensor:'追踪与抬升距离',info:'硬件信息与高级工具'}
import MacroConfig from './MacroConfig.vue';
import SensorConfig from './SensorConfig.vue';
import LedConfig from './LedConfig.vue';
import PythonRunner from './PythonRunner.vue';

const props = defineProps<{
  hard?: boolean;
  modern:boolean;
}>();

const allProfileList = ['direct', 'white', 'red', 'green', 'blue', 'cyan'];
const runPython = inject<Ref<RunPython | null>>('runPython');
const activeProfile = ref('direct');
const activeTab = ref('basic');
watch(activeTab, tab=>{if(tab==='macro')visited.value=true})
const refreshKey = ref(0);
const hasProfileList = ref(['direct', 'white']);
function hasProfile(name: string) {
  return hasProfileList.value.indexOf(name) !== -1;
}
function updateHasProfileList(value: string[]) {
  value = ['direct'].concat(value);
  hasProfileList.value = value;
  if (!value.includes(activeProfile.value)) {
    activeProfile.value = 'direct';
  }
}
const profileConfigData = ref({
  basic: {},
  button: {},
  led: {},
});
const profileConfigStatus = ref({
  basic: {},
  button: {},
  led: {},
});
const isConfigAllIdle = computed(() => {
  for (let [sectionName, sectionValue] of Object.entries(profileConfigStatus.value)) {
    for (let [name, status] of Object.entries(sectionValue)) {
      if (status !== 'idle') {
        return false;
      }
    }
  }
  return true;
});
const enableAllConfigSections = ref(false);


</script>
<template>
  <div class="workspace">
  <h1><img src="/snakemouse.svg" class="inline h-[1em]" />雷蛇巴塞利斯蛇 V3 板载配置工具</h1>
  <div>
    当前配置
    <div class="join">
      <button class="btn btn-sm join-item"
        v-for="p in allProfileList"
        :class="{'btn-active': activeProfile === p}" :disabled="!hasProfile(p)"
        @click="activeProfile = p">{{ label(p) }}</button>
    </div>
    <span class="loading loading-spinner loading-sm" v-if="!isConfigAllIdle"></span>
  </div>
  <main class="flex flex-row">
    <div class="join join-vertical">
      <button data-icon="⚙" data-tab="basic" class="btn join-item" :class="{'btn-active': activeTab === 'basic'}" @click="activeTab = 'basic'; refreshKey++; ">基础设置</button>
      <button data-icon="⊞" data-tab="button" class="btn join-item" :class="{'btn-active': activeTab === 'button'}" @click="activeTab = 'button'; refreshKey++; ">按键</button>
      <button data-icon="☀" data-tab="led" class="btn join-item" :class="{'btn-active': activeTab === 'led'}" @click="activeTab = 'led'; refreshKey++; ">灯光</button>
      <button data-icon="▤" data-tab="profile" class="btn join-item" :class="{'btn-active': activeTab === 'profile'}" @click="activeTab = 'profile'; refreshKey++; ">板载配置</button>
      <button data-icon="≡" data-tab="macro" class="btn join-item" :class="{'btn-active': activeTab === 'macro'}" @click="activeTab = 'macro'; refreshKey++; ">宏</button>
      <button data-icon="◎" data-tab="sensor" class="btn join-item" :class="{'btn-active': activeTab === 'sensor'}" @click="activeTab = 'sensor'; refreshKey++; ">传感器</button>
      <button data-icon="ⓘ" data-tab="info" class="btn join-item" :class="{'btn-active': activeTab === 'info'}" @click="activeTab = 'info'; refreshKey++; ">设备信息</button>
    </div>
    <div class="w-md p-2 panel">
      <div v-if="modern" class="heading">{{pages[activeTab]}}<small>{{hints[activeTab]}}</small></div>
      <VisualMacro v-if="modern && visited && runPython" v-show="activeTab==='macro'"
        :py="runPython" :hard="hard" @state="(dirty,busy)=>emit('state',dirty,busy)"/>
      <div v-if="!runPython">Python 尚未加载</div>
      <div v-else>
        <Suspense>
          <div>
            <BasicConfig v-if="activeTab === 'basic' || enableAllConfigSections" v-show="!enableAllConfigSections"
              :key="refreshKey" :py="runPython" :active-profile="activeProfile" :hard="hard"
              v-model:bridge-data="profileConfigData.basic" v-model:bridge-status="profileConfigStatus.basic"/>
            <ButtonConfig v-if="activeTab === 'button' || enableAllConfigSections" v-show="!enableAllConfigSections"
              :key="refreshKey" :py="runPython" :active-profile="activeProfile" :hard="hard"
              v-model:bridge-data="profileConfigData.button" v-model:bridge-status="profileConfigStatus.button"/>
            <LedConfig v-if="activeTab === 'led' || enableAllConfigSections" v-show="!enableAllConfigSections"
              :key="refreshKey" :py="runPython" :active-profile="activeProfile" :hard="hard"
              v-model:bridge-data="profileConfigData.led" v-model:bridge-status="profileConfigStatus.led"/>
            <MacroConfig v-if="!modern && activeTab === 'macro'"
              :key="refreshKey" :py="runPython" :active-profile="activeProfile" :hard="hard"/>
            <SensorConfig v-if="activeTab === 'sensor'"
              :key="refreshKey" :py="runPython" :active-profile="activeProfile" :hard="hard"/>
            <MouseInfo v-if="activeTab === 'info' && hard"
              :key="refreshKey" :py="runPython"/>
            <div v-if="activeTab === 'info' && !hard">未连接鼠标</div>
            <PythonRunner v-if="activeTab === 'info'" :py="runPython" />
            <!-- v-show is used to load available profiles when initially loaded -->
            <ProfileConfig v-show="activeTab === 'profile'"
              :key="refreshKey" :py="runPython" :hard="hard" @update="updateHasProfileList"
              :is-config-all-idle="isConfigAllIdle"
              v-model:profile-config-data="profileConfigData" v-model:enable-all-config-sections="enableAllConfigSections"/>
          </div>
          <template #fallback>
            <div>正在加载…</div>
          </template>
        </Suspense>
      </div>
    </div>
  </main>
  </div>
</template>
