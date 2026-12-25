import assert from 'node:assert/strict'
import {expand,encode} from '../src/components/macroSteps.ts'

for(const method of ['shift','pan']){
  for(const direction of ['left','right']){
    for(const value of [1,3,127]){
      const steps=[{kind:'mouse_wheel',method,direction,value}]
      const data=encode(steps)
      assert.deepEqual(expand(data),steps)
      if(method==='pan'){
        assert.equal(data[0].raw,direction==='left'?'050236':'050237')
        assert.equal(data[2].raw,'050000')
        assert.equal(data.length,value*4)
      }else{
        assert.equal(data[2].value,direction==='left'?value:-value)
        assert.equal(data[0].key,225)
        assert.equal(data[4].is_up,true)
      }
    }
  }
}
console.log('12 horizontal scroll round trips passed')
