import type { RunPython } from '../main'
import { label } from './labels'
import codec from './macro_io.py?raw'
import { macroTitle, renameMacro } from './macroNames'

export async function deleteWithBindings(py:RunPython, mid:number) {
  type Address = [string, number, string, string]
  const rows:Address[] = await py(codec,{locals:{action:'bindings',mid,rows:[]}})
  const detail=rows.map(([profile,hs,b]) =>
    label(profile)+(hs?' · Hypershift':'')+' · '+label(b)).join('\n')
  const prompt=rows.length ? '以下 '+rows.length+' 个绑定将先恢复为默认动作：\n'+detail : '未发现绑定此宏的按键。'
  if(!confirm('永久删除 '+macroTitle(mid)+'？\n'+prompt))return null
  const count=await py(codec,{locals:{action:'delete',mid,rows}})
  try{await renameMacro(mid,'')}catch(e){console.warn('本地名称清理失败',e)}
  return '已删除宏，恢复了 '+count+' 个按键绑定。'
}
