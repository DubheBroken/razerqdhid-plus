<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue'
import { desktop, session } from '../native'
import { selectableKeys } from './hidcode'
import { loadNames, aliases, macroTitle, renameMacro } from './macroNames'
import { deleteWithBindings } from './deleteMacro'
import codec from './macro_io.py?raw'
import type { RunPython } from '../main'

const props = defineProps<{py:RunPython, hard?:boolean}>()
const emit = defineEmits<{state:[dirty:boolean,busy:boolean]}>()
import {buttons, directions, expand, encode, horizontal, physicalKey, fieldError, type Step} from './macroSteps'
const names:Record<string,string> = {mouse_button:'鼠标按键',keyboard:'键盘',delay:'延时',mouse_wheel:'滚轮',system:'系统',consumer:'多媒体'}
const library = ref<number[]>([])
const target = ref(1)
const title=ref('')
const savedTitle=ref('')
const tapKey = ref(4)
const rows = ref<Step[]>([])
const saved = ref('[]')
function fingerprint(list:Step[]){return JSON.stringify(list,(key,value)=>key==='seconds'?undefined:value)}
const dirty = computed(()=>fingerprint(rows.value)!==saved.value||title.value!==savedTitle.value)
const busy = ref(false)
watch([dirty,busy],()=>emit('state',dirty.value,busy.value),{flush:'sync'})
const canWrite = props.hard && (!desktop || session.writable)
const message = ref('')
const error = ref('')
const history = ref<string[]>([])
const total = computed(()=>rows.value.reduce((n,r)=>n+(r.kind==='delay'?Number(r.value)||0:0),0))
const tilt = ref(false)
const sideways = computed(()=>rows.value.some(horizontal))
const problem = computed(()=>{
  const held = new Set<number>()
  const pressed = new Set<number>()
  for(const [i,r] of rows.value.entries()){
    const prefix='第 '+(i+1)+' 步：'
    const invalid=fieldError(r)
    if(invalid)return prefix+invalid
    if(r.kind==='keyboard' && r.key!==undefined){
      if(r.is_up)held.delete(r.key)
      else held.add(r.key)
    }
    if(r.kind==='mouse_button'){
      const b=r.button!
      if(!Number.isInteger(b)||!buttons[b])return prefix+'无效鼠标键'
      if(pressed.has(b)!==r.is_up)return prefix+buttons[b]+(r.is_up?'尚未按下':'已按下')
      if(r.is_up)pressed.delete(b)
      else pressed.add(b)
    }
  }
  if(pressed.size)return '请添加抬起动作：'+[...pressed].map(b=>buttons[b]).join('、')
  if(held.size)return '请为以下键添加抬起动作：'+[...held].map(k=>Reflect.get(selectableKeys,k)??k).join('、')
  return ''
})
function setDelay(r:Step,event:Event){
  const input=event.target as HTMLInputElement
  const ms=input.valueAsNumber*(r.seconds?1000:1)
  r.value=input.value===''?undefined:Math.abs(ms-Math.round(ms))<1e-8?Math.round(ms):ms
}
const capture = ref<number|null>(null)
function captureKey(i:number,event:KeyboardEvent){
  if(capture.value!==i || event.repeat)return
  const code=physicalKey(event.code)
  if(!Object.hasOwn(selectableKeys,code)){
    error.value='此按键没有对应的 HID 键码，请重新捕获'
  }else{
    snapshot()
    rows.value[i].key=code
  }
  capture.value=null
  ;(event.currentTarget as HTMLButtonElement).blur()
}
const dragging=ref(-1)
const marker=ref(-1)
function startDrag(i:number,event:DragEvent){
  if(busy.value||!event.dataTransfer){event.preventDefault();return}
  event.dataTransfer.effectAllowed='move'
  event.dataTransfer.setData('text/plain',String(i))
  dragging.value=i
}
function mark(i:number,event:DragEvent){
  if(dragging.value<0)return
  const row=event.currentTarget as HTMLElement
  const box=row.getBoundingClientRect()
  marker.value=i+Number(event.clientY>=box.top+box.height/2)
  const list=row.parentElement!
  const area=list.getBoundingClientRect()
  if(event.clientY<area.top+24)list.scrollTop-=18
  if(event.clientY>area.bottom-24)list.scrollTop+=18
}
function endDrag(){dragging.value=marker.value=-1}
function drop(){
  const from=dragging.value
  const to=marker.value-Number(marker.value>from)
  endDrag()
  if(busy.value||from<0||to<0||to===from)return
  snapshot()
  const [item]=rows.value.splice(from,1)
  rows.value.splice(to,0,item)
}

watch([rows,target],()=>{message.value=error.value=''},{deep:true,flush:'sync'})
const validId = computed(()=>Number.isInteger(target.value)&&target.value>=0&&target.value<=65535)
const exists = computed(()=>library.value.includes(target.value))
async function persistTitle(){
  await renameMacro(target.value,title.value)
  savedTitle.value=title.value
}
function rename(){
  task(async()=>{await persistTitle(); message.value='已保存本地名称，不改动鼠标'})
}
function snapshot(){
  history.value.push(JSON.stringify(rows.value))
  if(history.value.length>50)history.value.shift()
  message.value=error.value=''
}
function undo(){if(history.value.length)rows.value=JSON.parse(history.value.pop()!)}
function add(kind:string){
  snapshot()
  const wait={kind:'delay',value:100}
  const key={kind:'keyboard',key:tapKey.value,is_up:false}
  const mouse={kind:'mouse_button',button:0,is_up:false}
  const options:Record<string,Step[]>={click:[mouse,wait,{...mouse,is_up:true}],tap:[key,wait,{...key,is_up:true}],delay:[wait],keyboard:[key],mouse_button:[mouse],mouse_wheel:[{kind,value:1,direction:'up'}]}
  rows.value.push(...options[kind])
}
function replace(list:Step[],id:number){
  target.value=id
  savedTitle.value=title.value=aliases.value[id]??''
  rows.value=list
  history.value=[]
  saved.value=fingerprint(list)
}
function discard(){return !dirty.value || window.confirm('放弃当前宏草稿？')}
function fresh(){
  if(!discard())return
  let n=1
  const used=new Set(library.value)
  while(used.has(n))n++
  replace([],n)
  message.value=error.value=''
}
async function task(fn:()=>Promise<void>){
  if(busy.value)return
  busy.value=true
  error.value=message.value=''
  try{await fn()}catch(e){error.value=String(e).split('\n').filter(Boolean).slice(-2).join(' ')}
  finally{busy.value=false}
}
async function refresh(){
  if(props.hard)library.value=await props.py('device.get_macro_list()')
}
onMounted(()=>task(async()=>{
  if(props.hard)tilt.value=await props.py("any(x['path']==device.path and x['vendor_id']==0x1532 and x['product_id'] in (0x99,0xaa,0xab) for x in hid.enumerate())")
  await refresh()
  if(props.hard)try{await loadNames(props.py)}catch(e){console.warn('名称读取失败',e)}
  fresh()
}))
function run(action:string,mid=target.value){
  return props.py(codec,{locals:{action,mid,rows:action==='read'||action==='delete'?[]:JSON.parse(JSON.stringify(encode(rows.value)))}})
}
function load(id:number){
  if(discard())task(async()=>{replace(expand(await run('read',id)),id);message.value='已读取 '+macroTitle(id)})
}
function remove(){
  if(!canWrite||!exists.value)return
  task(async()=>{
    message.value='正在核对所有配置和 Hypershift 绑定…'
    const result=await deleteWithBindings(props.py,target.value)
    if(result!==null){
      saved.value='[]'
      await refresh()
    }
    message.value=result??'已取消删除'
  })
}
function save(){
  task(async()=>{
    const size=await run('preview')
    if(!canWrite){message.value='校验通过 · '+size+' 字节，未写入鼠标';return}
    const overwrite=exists.value
    if(!confirm((overwrite?'覆盖已有宏 ':'新建宏 ')+('#'+target.value+' '+title.value)+'，共 '+size+' 字节。确认写入鼠标？'))return
    const result=await run(overwrite?'overwrite':'create')
    if(result==='no_info'){
      if(!confirm('宏 #'+target.value+' 可读取动作，但设备未返回描述。继续会重建此宏，无法保留可能存在的雷云描述。建议先导出草稿。继续覆盖？')){
        message.value='未覆盖，鼠标仍使用原宏。'
        return
      }
      await run('overwrite_without_info')
    }
    saved.value=fingerprint(rows.value)
    await refresh()
    try{await persistTitle()}catch(e){throw Error('已写入鼠标，但本地名称保存失败：'+String(e))}
    message.value=(result==='unchanged'?'板载动作已相同，未重复写入。':'已写入并回读核对。')+' 已绑定 '+macroTitle(target.value)+' 的按键无需重复分配。'
  })
}
async function exportDraft(){
  const blob=new Blob([JSON.stringify({version:2,name:title.value,id:target.value,steps:rows.value},null,2)],{type:'application/json'})
  const a=document.createElement('a')
  a.href=URL.createObjectURL(blob)
  a.download='macro-'+target.value+'.json'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
function importDraft(event:Event){
  const input=event.target as HTMLInputElement
  const file=input.files?.[0]
  input.value=''
  if(!file||!discard())return
  task(async()=>{
    if(file.size>1024*1024)throw Error('文件大于 1 MB')
    const {id,steps,version,name}=JSON.parse(await file.text())
    if(!Number.isInteger(id)||id<0||id>65535||!Array.isArray(steps))throw Error('无效的宏草稿')
    if(version!==undefined&&version!==2)throw Error('不支持的草稿版本')
    if(version===2){
      for(const r of steps){
        if(!r||!Object.hasOwn(names,r.kind)||typeof r.kind!=='string')throw Error('未知动作')
        if(r.kind==='mouse_button'&&(!Number.isInteger(r.button)||!buttons[r.button]||typeof r.is_up!=='boolean'))throw Error('无效鼠标动作')
        if(r.kind==='keyboard'&&(!Number.isInteger(r.key)||r.key<0||r.key>255||typeof r.is_up!=='boolean'))throw Error('无效键盘动作')
        if(r.kind==='mouse_wheel'&&!Object.hasOwn(directions,r.direction))throw Error('无效滚轮方向')
      }
      replace(steps,id)
    }else{
      await props.py(codec,{locals:{action:'preview',mid:id,rows:steps}})
      replace(expand(steps),id)
    }
    if(typeof name==='string')title.value=name.slice(0,48)
    saved.value='[]'
    message.value='草稿已导入，尚未写入'
  })
}
</script>
<template>
<fieldset class="studio" :disabled="busy">
  <div class="library">
    <strong>板载宏 · {{ library.length }}</strong>
    <button v-for="id in library" :class="{chosen:target===id}" @click="load(id)">{{macroTitle(id)}}</button>
    <button @click="fresh">＋ 新建</button>
    <button v-if="hard" @click="task(refresh)">刷新</button>
  </div>
  <div class="rowline">
    <label>名称 <input class="macro-title" v-model="title" maxlength="48" placeholder="例如：表格向左滚动"></label>
    <button v-if="hard && exists" :disabled="title===aliases[target]||(!title&&!aliases[target])" @click="rename">保存本地名称</button>
    <label>编号 <input type="number" min="0" max="65535" v-model.number="target"></label>
    <span v-if="!validId">请输入 0 至 65535</span>
    <span>{{ rows.length }} 步 · 延时 {{ total }} ms {{dirty?'· 未保存':''}}</span>
    <button @click="undo" :disabled="!history.length">撤销</button>
    <button class="danger" :disabled="!canWrite||!exists" @click="remove">删除板载宏</button>
  </div>
  <div class="palette">
    <button v-for="(name,k) in {click:'鼠标单击',mouse_button:'鼠标按键',keyboard:'键盘',delay:'延时',mouse_wheel:'滚轮'}" :data-add="k" @click="add(k)">＋ {{name}}</button>
    <select class="key-menu" v-model.number="tapKey" aria-label="选择敲击的按键">
      <option v-for="(name,id) in selectableKeys" :value="Number(id)">{{name}}</option>
    </select>
    <button data-add="tap" @click="add('tap')">＋ 敲击</button>
  </div>
  <div v-if="!rows.length" class="empty">
    <b>添加第一个动作</b>
    <p>选择「鼠标单击」或「敲击」，一次生成按下、延时和抬起三步。</p>
  </div>
  <div class="macro-actions">
    <div v-for="(r,i) in rows" :key="i" class="macro-action" :data-kind="r.kind"
      :class="{moving:dragging===i,before:marker===i,after:marker===rows.length&&i===rows.length-1}"
      @dragover.prevent="mark(i,$event)" @drop.prevent="drop">
      <button class="grip" title="拖拽排序" aria-label="拖拽排序" draggable="true" @dragstart="startDrag(i,$event)" @dragend="endDrag">⠿</button>
      <small>{{String(i+1).padStart(2,'0')}}</small>
      <strong>{{names[r.kind]}}</strong>
      <div class="params">
        <template v-if="r.kind==='mouse_button'||r.kind==='keyboard'">
          <select v-if="r.kind==='mouse_button'" aria-label="鼠标键" :value="r.button" @change="snapshot();r.button=Number(($event.target as HTMLSelectElement).value)">
            <option v-for="(name,j) in buttons" :value="j">{{name}}</option>
          </select>
          <template v-else>
            <select class="key-menu" aria-label="键盘按键" :value="r.key" @change="snapshot();r.key=Number(($event.target as HTMLSelectElement).value)">
              <option disabled v-if="!(r.key! in selectableKeys)" :value="r.key">HID {{r.key}}</option>
              <option v-for="(name,id) in selectableKeys" :value="id">{{name}}</option>
            </select>
            <button class="capture" :class="{chosen:capture===i}" @click="capture=capture===i?null:i"
              @blur="capture=null" @keydown="if(capture===i){$event.preventDefault();$event.stopPropagation();captureKey(i,$event)}">{{capture===i?'请按键…':'捕获'}}</button>
          </template>
          <button :class="{chosen:!r.is_up}" @click="snapshot();r.is_up=false">按下</button>
          <button :class="{chosen:r.is_up}" @click="snapshot();r.is_up=true">抬起</button>
        </template>
        <template v-else-if="r.kind==='delay'">
          <input aria-label="延时" type="number" :min="r.seconds?0.001:1" :step="r.seconds?0.001:1" :max="r.seconds?65.535:65535"
            :aria-invalid="!!fieldError(r)" :value="r.value==null?'':r.seconds?r.value/1000:r.value" @focus="snapshot" @input="setDelay(r,$event)">
          <select aria-label="延时单位" :value="r.seconds?'s':'ms'" @change="r.seconds=($event.target as HTMLSelectElement).value==='s'">
            <option value="ms">毫秒</option><option value="s">秒</option>
          </select>
        </template>
        <template v-else-if="r.kind==='mouse_wheel'">
          <select aria-label="滚轮方向" :value="r.direction" @change="snapshot();r.direction=($event.target as HTMLSelectElement).value">
            <option v-for="dir in (tilt||!hard?['up','down','left','right']:['up','down'])" :value="dir">{{directions[dir]}}</option>
            <option v-if="hard && !tilt && horizontal(r)" disabled :value="r.direction">{{directions[r.direction!]}}（草稿）</option>
          </select>
          <select v-if="horizontal(r)" aria-label="横向滚动方式" class="wheel-method" :value="r.method??'shift'" @change="snapshot();r.method=($event.target as HTMLSelectElement).value">
            <option value="shift">Shift + 滚轮</option>
            <option value="pan">HID AC Pan（实验）</option>
          </select>
          <input aria-label="滚动格数" type="number" min="1" :max="r.direction==='down'?128:127" :aria-invalid="!!fieldError(r)" @focus="snapshot" v-model.number="r.value">格
        </template>
        <code v-else>{{r.raw}} · 保留原始动作</code>
        <span v-if="fieldError(r)" class="field-error" role="alert">{{fieldError(r)}}</span>

      </div>
      <div class="tools">
        <button title="复制" @click="snapshot();rows.splice(i+1,0,{...r})">复制</button>
        <button title="删除动作" class="danger" @click="snapshot();rows.splice(i,1)">×</button>
      </div>
    </div>
  </div>
  <p v-if="problem" class="danger">{{problem}}</p>
  <p v-if="sideways" class="note">浏览器建议先用 Shift + 滚轮。HID AC Pan 是平移键，应用可能不响应。仅需按住横滚，可在「按键」里直接选原生横滚。</p>
  <p class="note">拖动左侧手柄排序。每个按键需分别按下和抬起。{{canWrite?'写入后可在「按键」页绑定宏 ID。':'当前只编辑草稿，不会写入鼠标。'}}</p>
  <div class="rowline">
    <input type="file" accept=".json" hidden ref="fileInput" @change="importDraft">
    <button @click="($refs.fileInput as HTMLInputElement).click()">导入草稿</button>
    <button :disabled="!rows.length||!validId||rows.some(r=>fieldError(r))" @click="task(exportDraft)">导出草稿</button>
    <button class="primary" data-save :disabled="!validId||!rows.length||!!problem||(hard&&!tilt&&sideways)" @click="save">{{busy?'处理中…':canWrite?(exists?'覆盖板载宏':'写入鼠标'):'校验草稿'}}</button>
  </div>
  <p role="status" :class="{danger:error}">{{error||message}}</p>
</fieldset>
</template>
