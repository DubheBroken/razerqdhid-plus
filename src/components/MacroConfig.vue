<script setup lang="ts">
import { deleteWithBindings } from './deleteMacro'
import { desktop, session } from '../native'
import { ref, computed } from 'vue';

import { RunPython } from '../main';
import { BridgeData, BridgeStatus, makeBridge } from './bridge';
import { parse, stringify } from 'yaml';

const props = defineProps<{
  py: RunPython;
  hard?: boolean; // should it interact with hardware or just dummy
  activeProfile: string;
}>();

const bridgeData = defineModel<BridgeData>('bridgeData', {default: {}});
const bridgeStatus = defineModel<BridgeStatus>('bridgeStatus', {default: {}});

const bridge = makeBridge(bridgeData, bridgeStatus, props);

const dummyRefresh = ref(0);

const macroList = bridge<number[]>('macroList', [],
  'device.get_macro_list()', () => ({dummyRefresh: dummyRefresh.value}),
  '', (value) => ({}),
);

const rr = ref();
async function getMacroFunction(macroId: number) {
  return await props.py(`
def macro_op_to_js(macro_op):
  import struct
  try:
    ct = macro_op.get_category()
    if ct == 'mouse_button':
      return ct, {'button': macro_op.get_mouse_button().name}
    it = getattr(macro_op, 'get_' + ct)()
    if not isinstance(it, dict):
      it = {'value': it}
    return ct, it
  except (IndexError, struct.error):
    return 'custom', {'op_type': macro_op.op_type.value, 'op_value': list(macro_op.op_value)}
[macro_op_to_js(x) for x in pt.MacroOp.list_from_bytes(device.get_macro_function(int(macro_id)))]
  `, {locals: {macro_id: macroId}});
}
async function setMacroFunction(macroId: number, func: object[]) {
  return await props.py(`
def f(macro_id, func):
  class DummyEnum:
    def __init__(self, value):
      self.value = value
  def js_to_macro_op(js):
    import struct
    ct, args = js
    if ct == 'custom':
      macro_op = pt.MacroOp(op_type=DummyEnum(args['op_type']), op_value=bytes(args['op_value']))
    elif ct == 'mouse_button':
      macro_op = pt.MacroOp()
      combined_flags = pt.MacroOpMouseButton.NONE
      for flag_str in args['button'].split('|'):
        combined_flags |= pt.MacroOpMouseButton[flag_str.strip().upper()]
      macro_op.set_mouse_button(combined_flags)
    else:
      macro_op = pt.MacroOp()
      if 'value' in args:
        getattr(macro_op, 'set_' + ct)(args['value'])
      else:
        getattr(macro_op, 'set_' + ct)(**args)
    return macro_op
  fn = pt.MacroOp.list_to_bytes([js_to_macro_op(js) for js in func])
  try:
    device.delete_macro(macro_id)
  except pt.RazerException:
    pass
  device.set_macro_function(macro_id, fn)
f(macro_id, func)
  `, {locals: {macro_id: macroId, func: func}});
}
const deleting=ref(false)
const deletionMessage=ref('')

function parseIntDefault(s: string, defaultValue: any) {
  const num = parseInt(s);
  return isNaN(num) ? defaultValue : num;
}

const selectedMacroId = ref<number | null>(null);
const macroContentInput = ref<string>('');
const saveTargetMacroId = ref<number | null>(null);

async function tryDelete() {
  if(selectedMacroId.value===null||deleting.value)return
  deleting.value=true
  deletionMessage.value='正在核对按键绑定…'
  try{
    const result=await deleteWithBindings(props.py,selectedMacroId.value)
    deletionMessage.value=result??'已取消删除'
    if(result!==null){selectedMacroId.value=null;dummyRefresh.value++}
  }catch(e){deletionMessage.value=String(e)}
  finally{deleting.value=false}
}

function tryLoad() {
  if (selectedMacroId.value !== null) {
    const s = selectedMacroId.value;
    getMacroFunction(selectedMacroId.value).then((r) => {
      macroContentInput.value = stringify(r, {collectionStyle: 'flow'});
      saveTargetMacroId.value = s;
    })
  }
}

function trySave() {
  if (saveTargetMacroId.value !== null) {
    setMacroFunction(saveTargetMacroId.value, parse(macroContentInput.value)).then(() => {
      dummyRefresh.value++;
    });
  }
}

const allMacros = ref<string>('');
async function exportMacros() {
  const allMacrosMap: {[key: string]: any} = {};
  for (let macroId of macroList.value) {
    allMacrosMap[macroId] = await getMacroFunction(macroId);
  }
  allMacros.value = stringify(allMacrosMap, {collectionStyle: 'flow'});
}

async function importMacros() {
  const allMacrosMap = parse(allMacros.value);
  for (let [macroId, macroFunction] of Object.entries(allMacrosMap)) {
    if (isNaN(parseInt(macroId))) {
      console.warn(`imported data contains invalid macro id: ${macroId}`);
      continue;
    }
    await setMacroFunction(parseInt(macroId), macroFunction);
  }
  dummyRefresh.value++;
}

</script>
<template>
  <div class="min-w-[30em]">
    <h2>编辑单个宏</h2>
    <p role="status">{{deletionMessage}}</p>
    <label class="flex flex-row gap-4 items-baseline">
      <span class="flex-shrink-0">选择已有宏</span>
      <select class="select select-bordered w-full max-w-xs" v-model="selectedMacroId">
        <option :value="null">（无）</option>
        <option v-for="macroId in macroList" :value="macroId">{{ '0x' + macroId.toString(16).padStart(4, '0') }}</option>
      </select>
      <button class="btn btn-primary" @click="tryLoad">读取</button>
      <button class="btn btn-error" @click="tryDelete" :disabled="deleting||(desktop&&!session.writable)">删除</button>
    </label>
    <textarea
      placeholder="宏内容（YAML）"
      class="textarea textarea-bordered textarea-sm w-full h-40 my-4"
      v-model="macroContentInput"></textarea>
    <div class="flex flex-row gap-4 place-items-center">
      <button class="btn btn-primary" @click="trySave">保存为指定 ID</button>
      <input type="text" class="input input-bordered"
        placeholder="0～65535 或 4 位十六进制数"
        :value="saveTargetMacroId !== null ? '0x' + saveTargetMacroId.toString(16).padStart(4, '0') : ''"
        @change="(event) => saveTargetMacroId = parseIntDefault(event.target?.value, null)" />
    </div>
    <h2>导入或导出全部宏</h2>
    <textarea
      placeholder="全部宏"
      class="textarea textarea-bordered textarea-sm w-full h-40 my-4"
      v-model="allMacros"></textarea>
    <div class="flex flex-row w-full gap-4">
      <button class="btn flex-1" @click="exportMacros">导出</button>
      <button class="btn flex-1" @click="importMacros">导入</button>
    </div>
    <div class="w-[30em]">
      宏由多步操作组成。在上方输入 YAML 列表，每一项包含操作类型和参数对象。可用操作如下。
      <ol class="list-disc">
        <li>
          [ mouse_button , { button: LEFT } ]: 设置鼠标按键状态。button 可选 NONE、LEFT、RIGHT、MIDDLE、BACKWARD、FORWARD，多个按键用「|」组合。模拟单击时先按下，再用 delay 延时，最后用 NONE 松开。
        </li>
        <li>
          [ delay, { value: 100 }]: 延迟，单位为毫秒
        </li>
        <li>
          [ mouse_wheel, { value: 1 }]: 滚动滚轮，value 表示滚动格数
        </li>
        <li>
          [ keyboard, { key: 4, is_up: True }]: 键盘操作。key 是 HID 键码，is_up 为 True 表示松开，False 表示按下。
        </li>
        <li>
          [ system, { key: 0, is_b: false }]: 系统操作，详见逆向分析文档。
        </li>
        <li>
          [ consumer, { key: 0, is_b: false }]: HID 多媒体控制码。is_b 不影响功能。
        </li>
      </ol>
      示例
      <br />
      <br />
      <code><pre>
[
  [ mouse_button, { button: LEFT } ],
  [ delay, { value: 100 } ],
  [ mouse_button, { button: NONE } ],
  [ keyboard, { key: 4, is_up: False }],
  [ delay, { value: 200 } ],
  [ keyboard, { key: 4, is_up: True }],
]
      </pre></code>
    </div>
  </div>
</template>
