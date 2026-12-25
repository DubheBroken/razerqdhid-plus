import { ref } from 'vue'
import { desktop } from '../native'
import type { RunPython } from '../main'

export const aliases = ref<Record<number,string>>({})
let scope = ''
export function macroTitle(id:number){
  return aliases.value[id] ? aliases.value[id]+' · #'+id : '宏 #'+id
}
export async function loadNames(py:RunPython){
  const key = await py("__import__('hashlib').sha256(device.get_serial()).hexdigest()[:24]")
  if(scope===key)return
  const values = desktop ? await (window as any).pywebview.api.macro_names(key,null,null)
    : JSON.parse(localStorage.getItem('macro-names-'+key) || '{}')
  scope=key
  aliases.value=values
}
export async function renameMacro(id:number, name:string){
  if(!scope)throw Error('名称存储未就绪')
  if(desktop){
    aliases.value=await (window as any).pywebview.api.macro_names(scope,id,name.trim())
  }else{
    const values={...aliases.value}
    if(name.trim())values[id]=name.trim()
    else delete values[id]
    localStorage.setItem('macro-names-'+scope,JSON.stringify(values))
    aliases.value=values
  }
}
