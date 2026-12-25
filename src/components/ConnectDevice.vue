<script setup lang="ts">
import { desktop, session } from '../native';
import { ref, inject, computed } from 'vue';
import type { Ref } from 'vue';
import PythonRunner from './PythonRunner.vue';
const emit = defineEmits(['deviceCreated', 'deviceNotCreated']);
const runPython = inject<Ref<Function | null>>('runPython');

const writable = ref(false);
const customPath = ref(null);
const connecting = ref(false);
const connectError = ref('');

async function requestDevice(){
  if (!runPython?.value || connecting.value) {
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
      ? 'Connection failed: the browser did not expose the mouse control interface. On Windows, use the desktop app.\n\n' + text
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
  return Boolean(runPython?.value);
});

</script>
<template>
  <div class="w-min-[30em] *:my-2">
    <h1><img src="/snakemouse.svg" class="inline h-[1em]" />Razer Basilisk V3 Onboard Memory Tools</h1>
    <div v-if="desktop" class="space-y-3">
      <p>Windows · USB HID　支持 Basilisk V3 / V3 Pro</p>
      <label class="flex gap-2 items-center"><input class="checkbox checkbox-sm" type="checkbox" v-model="writable" :disabled="connecting"/>允许本次连接写入鼠标配置</label>
      <p class="text-sm">{{ writable ? '连接时需再次确认，修改设置会自动写入。' : '默认只读，可查看配置，修改不会保存。' }}</p>
    </div>
    <template v-else>
    <div>Browser must support WebHID to work, Click "Connect to mouse" and select device</div>
    <div>Select Razer Basilisk V3 or (1532:0099)</div>
    <div>V3 Pro is also supported (1532:00AA, 1532:00AB)</div>
    <div><a href="https://developer.mozilla.org/en-US/docs/Web/API/WebHID_API#browser_compatibility" class="link">You browser</a> <span class="bg-success text-success-content" v-if="hasHid()">probably supports WebHID</span><span class="bg-error text-error-content" v-else>does not support WebHID</span></div>
    <div class="text-sm opacity-70">Windows 上的 Chromium 153 及更高版本可能限制鼠标控制接口。若连接失败，请使用桌面版，或运行 <code>public/py</code> 中的 Python 脚本（需要 HIDAPI）。</div>
    </template>
    <button id="connect" class="btn btn-primary block w-96" @click="requestDevice" :class="{'btn-disabled': !isPythonReady || connecting}">
      <span v-if="connecting" class="loading loading-spinner loading-sm"></span>{{ connecting ? '正在连接…' : '连接鼠标' }}
    </button>
    <div v-if="connectError" class="alert alert-error block w-full max-h-64 overflow-auto whitespace-pre-wrap text-sm">{{ connectError }}</div>
    <button class="btn block w-96" @click="noHardwareMode" :class="{'btn-disabled': !isPythonReady}">Use without actual mouse</button>
    <div v-if="!isPythonReady"><span class="loading loading-spinner"></span><span>Loading python</span></div>
    <PythonRunner :py="runPython ?? (() => null)" />
    <details>
      <summary class="opacity-30">Custom VID/PID</summary>
      <div>
        <div>Do not change this if you don't know what you are doing</div>
        <div>It may damage your hardware if it's not a Basilisk V3</div>
        <div>VID: <input type="text" class="input input-bordered input-sm" @change="(event) => customVid = parseInt(event.target?.value) ?? 0"/></div>
        <div>PID: <input type="text" class="input input-bordered input-sm" @change="(event) => customPid = parseInt(event.target?.value) ?? 0"/></div>
        <button class="btn btn-sm btn-error" @click="setCustomVidPid">Set</button>
        <div>自定义路径 <input type="text" class="input input-bordered input-sm" @change="(event) => customPath = JSON.parse(event.target?.value)"/></div>
      </div>
    </details>
  </div>
</template>
