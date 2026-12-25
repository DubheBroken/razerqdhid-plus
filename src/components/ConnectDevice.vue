<script setup lang="ts">
import { desktop, session } from '../native';
import { ref, inject, computed, onMounted, onUnmounted } from 'vue';
import type { Ref } from 'vue';
import PythonRunner from './PythonRunner.vue';
const emit = defineEmits(['deviceCreated', 'deviceNotCreated']);
const runPython = inject<Ref<Function | null>>('runPython');

const writable = ref(false);
const waiting = ref(desktop)
const preferenceError=ref('')
async function preference(value:boolean|null=null){
  waiting.value=true
  try{
    writable.value=await (window as any).pywebview.api.write_preference(value)
    preferenceError.value=''
  }catch(e){
    writable.value=value===true
    preferenceError.value='无法保存或读取写入设置，仅本次生效。请检查程序目录权限。'
  }finally{waiting.value=false}
}
function restore(){void preference()}
onMounted(()=>{
  if(!desktop)return
  if((window as any).pywebview?.api)restore()
  else window.addEventListener('pywebviewready',restore,{once:true})
})
onUnmounted(()=>window.removeEventListener('pywebviewready',restore))
const customPath = ref(null);
const connecting = ref(false);
const connectError = ref('');

async function requestDevice(){
  if (!runPython?.value || connecting.value || waiting.value) {
    return;
  }
  connecting.value = true;
  session.writable = writable.value;
  connectError.value = '';
  try {
  await runPython.value(`
    import hid
    hid.set_await_js(await_js)
    import qdrazer.protocol as pt
    # Import both device classes and try the new PID first
    from basilisk_v3.device import BasiliskV3ProDevice, BasiliskV3Device
    if 'original_sr_with' not in globals():
        globals()['original_sr_with'] = BasiliskV3Device.sr_with
        def sr_with(self, *args, **kwargs):
            print(f's: {hex(args[0])} {args[1:]}, {kwargs}')
            r = original_sr_with(self, *args, **kwargs)
            print(f'r: {r}')
            return r
        BasiliskV3Device.sr_with = sr_with

    # On Windows the same mouse is listed once per HID collection with the same
    # product name. Restrict the picker to the collections that can carry the
    # control protocol where possible, otherwise picking a wrong entry is easy.
    hid_filters = []
    for DeviceClass in (BasiliskV3ProDevice, BasiliskV3Device):
        if getattr(DeviceClass, 'pid_wireless', None) is not None:
            hid_filters.append({'vendorId': DeviceClass.vid, 'productId': DeviceClass.pid_wireless})
        if DeviceClass.vid == 0x1532 and DeviceClass.pid == 0x0099:
            hid_filters.append({'vendorId': DeviceClass.vid, 'productId': DeviceClass.pid, 'usagePage': 12, 'usage': 1})
        else:
            hid_filters.append({'vendorId': DeviceClass.vid, 'productId': DeviceClass.pid})
    hid.webhid_request_device(hid_filters)
    device = None
    for DeviceClass in [BasiliskV3ProDevice, BasiliskV3Device]:
        try:
            device = DeviceClass()
            device.connect(path=custom_path)
            print('Connected with device:', DeviceClass.__name__)
            break
        except Exception as e:
            print(f'Failed to connect with {DeviceClass.__name__}: {e}')
            continue
    else:
        selected = '; '.join(
            'usage_page={} usage={} feature_reports={}'.format(d['usage_page'], d['usage'], list(d['fio_count']))
            for d in hid.enumerate())
        raise RuntimeError(
            'Could not connect to any device. Selected: ' + selected +
            '. The browser did not expose a collection that can send feature '
            'reports. On Windows, Chromium-based browsers 153 and newer block '
            'WebHID access to the Razer control collection.')

    print('device created', device.get_serial())
  `, {add: {custom_path: customPath.value}});
  emit('deviceCreated');
  } catch (error) {
    const text = error instanceof Error ? error.message : String(error);
    connectError.value = text.includes('Could not connect to any device')
      ? '连接失败，浏览器未提供鼠标控制接口。Windows 用户请使用桌面版。\n\n' + text
      : text;
    console.error('Failed to connect to device:', error);
  } finally {
    connecting.value = false;
  }
}
async function noHardwareMode(){
  if (!runPython?.value) {
    return;
  }
  await runPython.value(`
    import hid
    hid.set_await_js(await_js)
    import qdrazer.protocol as pt
    print('no hardware mode')
  `);
  emit('deviceNotCreated');
}

function hasHid(){
  return Boolean(navigator.hid);
}

const customVid = ref(0);
const customPid = ref(0);

async function setCustomVidPid() {
  await runPython.value(`
    from basilisk_v3.device import BasiliskV3Device, BasiliskV3ProDevice
    BasiliskV3Device.vid = int(vid)
    BasiliskV3Device.pid = int(pid)
    BasiliskV3ProDevice.vid = int(vid)
    BasiliskV3ProDevice.pid = int(pid)
  `, {locals: {vid: customVid.value, pid: customPid.value}});
}

const isPythonReady = computed(() => {
  return !waiting.value && Boolean(runPython?.value);
});

</script>
<template>
  <div class="w-min-[30em] *:my-2">
    <h1><img src="/snakemouse.svg" class="inline h-[1em]" />雷蛇巴塞利斯蛇 V3 板载配置工具</h1>
    <div v-if="desktop" class="space-y-3">
      <p>Windows · USB HID　支持 Basilisk V3 / V3 Pro</p>
      <label class="flex gap-2 items-center"><input class="checkbox checkbox-sm" type="checkbox"  :checked="writable" @change="preference(($event.target as HTMLInputElement).checked)" :disabled="connecting||waiting"/>允许写入鼠标配置（记住选择）</label>
      <p class="text-sm">{{ writable ? '已开启写入，连接后部分设置会自动写入鼠标。' : '当前只读，可查看配置，修改不会保存。' }}</p>
      <p class="text-error" v-if="preferenceError">{{preferenceError}}</p>
    </div>
    <template v-else>
    <div>请使用支持 WebHID 的浏览器，点击「连接鼠标」后选择设备。</div>
    <div>请选择 Razer Basilisk V3（1532:0099）</div>
    <div>也支持 V3 Pro（1532:00AA、1532:00AB）</div>
    <div><a href="https://developer.mozilla.org/en-US/docs/Web/API/WebHID_API#browser_compatibility" class="link">当前浏览器</a> <span class="bg-success text-success-content" v-if="hasHid()">可能支持 WebHID</span><span class="bg-error text-error-content" v-else>不支持 WebHID</span></div>
    <div class="text-sm opacity-70">Windows 上的 Chromium 153 及更高版本可能限制鼠标控制接口。若连接失败，请使用桌面版，或运行 <code>public/py</code> 中的 Python 脚本（需要 HIDAPI）。</div>
    </template>
    <button id="connect" class="btn btn-primary block w-96" @click="requestDevice" :class="{'btn-disabled': !isPythonReady || connecting}">
      <span v-if="connecting" class="loading loading-spinner loading-sm"></span>{{ connecting ? '正在连接…' : '连接鼠标' }}
    </button>
    <div v-if="connectError" class="alert alert-error block w-full max-h-64 overflow-auto whitespace-pre-wrap text-sm">{{ connectError }}</div>
    <button class="btn block w-96" @click="noHardwareMode" :class="{'btn-disabled': !isPythonReady}">离线使用（不连接鼠标）</button>
    <div v-if="!isPythonReady"><span class="loading loading-spinner"></span><span>正在加载 Python…</span></div>
    <PythonRunner :py="runPython ?? (() => null)" />
    <details>
      <summary class="opacity-30">自定义 VID/PID</summary>
      <div>
        <div>仅供高级用户使用，请先确认设备型号和接口。</div>
        <div>向不兼容的设备发送命令可能损坏硬件。</div>
        <div>VID: <input type="text" class="input input-bordered input-sm" @change="(event) => customVid = parseInt(event.target?.value) ?? 0"/></div>
        <div>PID: <input type="text" class="input input-bordered input-sm" @change="(event) => customPid = parseInt(event.target?.value) ?? 0"/></div>
        <button class="btn btn-sm btn-error" @click="setCustomVidPid">应用</button>
        <div>自定义路径 <input type="text" class="input input-bordered input-sm" @change="(event) => customPath = JSON.parse(event.target?.value)"/></div>
      </div>
    </details>
  </div>
</template>
