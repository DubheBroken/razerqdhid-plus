<script setup lang="ts">
import { ref } from 'vue';

const props = defineProps<{
  py: Function
}>();

const pythonCode = ref('device.get_serial()');
const pythonResponse = ref('');

async function userRunPython() {
  pythonResponse.value = await props.py(pythonCode.value, {repr: true});
}

</script>
<template>
  <details>
    <summary>运行 Python 代码</summary>
    <div class="flex flex-col gap-2">
      <textarea class="textarea textarea-bordered w-full font-mono"
        v-model="pythonCode"
      ></textarea>
      <button class="btn btn-sm w-full block col-span-2" @click="userRunPython">运行</button>
      <textarea class="textarea textarea-bordered w-full"
        :value="pythonResponse"
        readonly
      ></textarea>
    </div>
  </details>
</template>