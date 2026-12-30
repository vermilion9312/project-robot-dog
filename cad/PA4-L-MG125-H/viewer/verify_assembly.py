"""Test real assembly steps, the neutral CAD part schedule and tap selection."""
from pathlib import Path
import json
V=Path(__file__).resolve().parent
E=V.parent/'evidence'
def load(file):
    return json.loads((E/file).read_text('utf8'))

def verify_assembly(page,prefix=''):
    plan=load('assembly-steps.json')
    total=sum(len(load(k+'-meta.json'))*m for k,m in [('frame',1),('leg',4)])
    page.locator('#tabs [data-tab=assembly]').click()
    page.wait_for_selector('#assemblyDetail')
    page.wait_for_timeout(270)
    assert page.locator('#assemblyList button').count()==len(plan)
    def shot(name):
        page.wait_for_timeout(270)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.screenshot(path=V/(prefix+name+'.png'))
    shot('Assembly')
    panel=page.locator('#assemblyPanel')
    page.locator('#nextStage').click()
    assert panel.get_attribute('data-stage')=='2'
    page.locator('#prevStage').click()
    assert panel.get_attribute('data-stage')=='1'
    report=page.evaluate("""()=>{
      const get=id=>document.getElementById(id),out=[];
      for(const b of get('assemblyList').children){
        b.click();
        const record={...get('assemblyPanel').dataset,title:get('assemblyTitle').textContent,
          text:get('assemblyText').textContent,hardware:get('assemblyHardware').textContent,
          note:get('assemblyNote').textContent,
          wrap:get('assemblyDetail').scrollWidth<=get('assemblyDetail').clientWidth};
        get('showAdded').click();record.solo=+get('assemblyPanel').dataset.visible;
        get('fitAllStages').click();record.totalFit=+get('assemblyPanel').dataset.visible;
        out.push(record)
      }
      return out
    }""")
    installed=0
    for i,(step,test) in enumerate(zip(plan,report)):
        count=len(step['parts'])
        installed+=count
        assert int(test['added'])==count
        assert int(test['visible'])==int(test['installed'])==test['totalFit']==installed,(i,test)
        assert int(test['highlighted'])==count and test['solo']==(count or installed),(i,test)
        assert test['wrap'] and test['title']==step['title'] and test['text']==step['text'],(i,test)
        for k in ['hardware','note']:
            text=step.get(k) or ''
            assert test[k]==(' · '.join(text) if isinstance(text,list) else text),(i,k,test[k],text)
    assert installed==total and len(plan)==len(report)
    index=next((i for i,r in enumerate(plan) if 'FR_H_Servo' in r['parts']),1)
    page.locator('#assemblyList button').nth(index).click()
    shot('AssemblyMotors')
    page.locator('#stepTaps').click()
    page.wait_for_selector('#tapHole')
    page.locator('#tapUnit').select_option('leg')
    page.locator('#tapPart').select_option('P02_Cradle')
    shot('Taps')
    data=page.evaluate("""()=>{
      const el=id=>document.getElementById(id),out=[];
      for(const unit of ['leg','frame']){
        el('tapUnit').value=unit;el('tapUnit').dispatchEvent(new Event('change'));
        for(const node of el('tapPart').options){
          el('tapPart').value=node.value;el('tapPart').dispatchEvent(new Event('change'));
          for(const hole of el('tapHole').options){
            el('tapHole').value=hole.value;el('tapHole').dispatchEvent(new Event('change'));
            const t=el('tapSpec');
            out.push({...t.dataset,unit,fit:t.scrollWidth<=t.clientWidth})
          }
        }
      }
      return out
    }""")
    seen={}
    for unit in ['frame','leg']:
        expected=load(unit+'-tap.json')
        table={r['hole']:r for r in data if r['unit']==unit}
        seen[unit]=len(table)
        assert len(expected)==len(table)
        for row in expected:
            val=table[row['key']]
            assert val['part']==('FR_' if unit=='leg' else '')+row['part']
            assert val['fit'] and val['metric']==row['metric'] and float(val['pilot'])==row['pilot_diameter'],val
            assert abs(float(val['depth'])-row['depth'])<.00001
    assert page.locator('#tapGuide').get_attribute('href')=='Taps.html'
    page.locator('#tapBack').click()
    page.wait_for_selector('#assemblyList')
    assert panel.get_attribute('data-stage')==str(index+1)
    result=dict(steps=len(plan),parts=installed,taps=seen,totalTaps=seen['frame']+4*seen['leg'])
    print(prefix+' assembly',result,flush=True)
    return result
