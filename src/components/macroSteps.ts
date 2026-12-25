export type Step = {
  kind: string, key?: number, is_up?: boolean, value?: number, mask?: number,
  method?: string, raw?: string, button?: number, direction?: string, seconds?: boolean
}
export const buttons = ['左键','右键','中键','后退','前进']
export const directions: Record<string,string> = {up:'↑ 向上',down:'↓ 向下',left:'← 向左',right:'→ 向右'}
export const horizontal = (r: Step) => r.kind==='mouse_wheel' && (r.direction==='left'||r.direction==='right')

// Compile horizontal scrolling into ordinary on-board operations. A wheel
// report only has a vertical axis. Consumer Pan Left/Right are discrete keys.
function compileWheel(r:Step, shiftHeld:boolean):Step[]{
  const left=r.direction==='left'
  const wheel={kind:'mouse_wheel',value:(left?1:-1)*r.value!}
  if(r.method!=='pan'){
    if(shiftHeld)return [wheel]
    return [{kind:'keyboard',key:225,is_up:false},{kind:'delay',value:10},wheel,
            {kind:'delay',value:10},{kind:'keyboard',key:225,is_up:true}]
  }
  const ops:Step[]=[]
  for(let i=0;i<r.value!;i++){
    ops.push({kind:'consumer',raw:left?'050236':'050237'},{kind:'delay',value:10},
             {kind:'consumer',raw:'050000'},{kind:'delay',value:10})
  }
  return ops
}

// Recognize only the precise sequences emitted by this editor.
function fold(data:Step[]){
  const result:Step[]=[]
  const pause=(s?:Step)=>s?.kind==='delay'&&s.value===10
  for(let i=0;i<data.length;i++){
    const [a,b,c,d,e]=data.slice(i,i+5)
    if(a.kind==='keyboard'&&a.key===225&&!a.is_up&&pause(b)&&c?.kind==='mouse_wheel'&&c.value&&c.value<=127&&
       pause(d)&&e?.kind==='keyboard'&&e.key===225&&e.is_up){
      result.push({kind:'mouse_wheel',direction:c.direction==='up'?'left':'right',value:Math.abs(c.value),method:'shift'})
      i+=4
    }else if(a.kind==='consumer'&&(a.raw==='050236'||a.raw==='050237')&&pause(b)&&c?.raw==='050000'&&pause(d)){
      const direction=a.raw==='050236'?'left':'right'
      const last=result[result.length-1]
      if(last?.method==='pan'&&last.direction===direction&&last.value!<127)last.value=last.value!+1
      else result.push({kind:'mouse_wheel',direction,value:1,method:'pan'})
      i+=3
    }else result.push(a)
  }
  return result
}


// The device sends the complete button state. Display just the changes.
export function expand(data: Step[]) {
  let mask=0
  const steps:Step[]=[]
  for(const r of data){
    if(r.kind==='mouse_button'){
      const next=r.mask!
      if(!Number.isInteger(next)||next<0||next>31)throw Error('未知的鼠标按键状态')
      for(let button=0;button<5;button++){
        const bit=1<<button
        if((mask^next)&bit)steps.push({kind:r.kind,button,is_up:!(next&bit)})
      }
      mask=next
    }else if(r.kind==='mouse_wheel'){
      steps.push({kind:r.kind,direction:r.value!<0?'down':'up',value:Math.abs(r.value!)})
    }else steps.push({...r})
  }
  return fold(steps)
}
export function encode(steps:Step[]){
  let mask=0
  const shifts=new Set<number>()
  return steps.flatMap((r):Step[]=>{
    if(r.kind==='keyboard'&&(r.key===225||r.key===229)){
      if(r.is_up)shifts.delete(r.key)
      else shifts.add(r.key)
    }
    const kind=r.kind
    if(kind==='mouse_button'){
      const bit=1<<r.button!
      mask=r.is_up?mask&~bit:mask|bit
      return [{kind,mask}]
    }
    if(kind==='mouse_wheel'){
      if(horizontal(r)){
        if(fieldError(r))throw Error(fieldError(r))
        return compileWheel(r,shifts.size>0)
      }
      return [{kind,value:r.direction==='down'?-r.value!:r.value}]
    }
    if(kind==='delay')return [{kind,value:r.value}]
    return [{...r}]
  })
}
export function fieldError(r:Step){
  const v=r.value!
  if(r.kind==='delay' && (!Number.isInteger(v)||v<1||v>65535))
    return r.seconds?'请输入 0.001 至 65.535 秒，精确到毫秒':'请输入 1 至 65535 的整数毫秒'
  if(r.kind==='mouse_wheel'){
    const max=r.direction==='down'?128:127
    if(!Object.hasOwn(directions,r.direction??'')||!Number.isInteger(v)||v<1||v>max)return '请输入 1 至 '+max+' 的整数格数'
  }
  return ''
}

const codes:Record<string,number> = {
  Enter:40,Escape:41,Backspace:42,Tab:43,Space:44,Minus:45,Equal:46,BracketLeft:47,BracketRight:48,
  Backslash:49,Semicolon:51,Quote:52,Backquote:53,Comma:54,Period:55,Slash:56,CapsLock:57,
  PrintScreen:70,ScrollLock:71,Pause:72,Insert:73,Home:74,PageUp:75,Delete:76,End:77,PageDown:78,
  ArrowRight:79,ArrowLeft:80,ArrowDown:81,ArrowUp:82,NumLock:83,NumpadDivide:84,NumpadMultiply:85,
  NumpadSubtract:86,NumpadAdd:87,NumpadEnter:88,NumpadDecimal:99,IntlBackslash:100,ContextMenu:101,
  NumpadEqual:103,IntlRo:135,IntlYen:137,ControlLeft:224,ShiftLeft:225,AltLeft:226,MetaLeft:227,
  ControlRight:228,ShiftRight:229,AltRight:230,MetaRight:231
}
for(let i=0;i<26;i++)codes['Key'+String.fromCharCode(65+i)]=4+i
for(let i=0;i<10;i++){
  codes['Digit'+((i+1)%10)]=30+i
  codes['Numpad'+((i+1)%10)]=89+i
}
for(let i=1;i<=24;i++)codes['F'+i]=i+(i<=12?57:91)
export function physicalKey(code:string){return codes[code]}
