"""Test real assembly steps, the neutral CAD part schedule and tap selection."""
from collections import Counter
from pathlib import Path
import json
V=Path(__file__).resolve().parent
E=V.parent/'evidence'
def load(file):
    return json.loads((E/file).read_text('utf8'))

def verify_assembly(page,prefix=''):
    plan=load('assembly-steps.json')
    total=sum(len(load(k+'-meta.json'))*m for k,m in [('frame',1),('leg',4)])
    assert total==954 and len(plan)==31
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
          note:get('assemblyNote').textContent,target:get('stepTaps').textContent,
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
        assert int(test['brass'])==sum(k.startswith(('I_','FR_I_','FL_I_','RR_I_','RL_I_')) for k in step['parts']),(i,test)
        for part,target in [('B_CrownF1','CrownF1'),('FR_B_HDisc1','HDisc1'),('FR_B_KDisc1','KDisc1'),('FR_B_REar1','REar1')]:
            if part in step['parts']:assert target in test['target'],(i,part,test)
        assert test['wrap'] and test['title']==step['title'] and test['text']==step['text'],(i,test)
        for k in ['hardware','note']:
            text=step.get(k) or ''
            assert test[k]==(' · '.join(text) if isinstance(text,list) else text),(i,k,test[k],text)
    assert installed==total and len(plan)==len(report)
    assert sum(int(r['brass']) for r in report)==40
    page.locator('#assemblyList button').first.click()
    page.locator('#stepTaps').click()
    page.wait_for_selector('#tapSpec[data-kind=insert]')
    assert page.locator('#tapSpec').get_attribute('data-hole')=='MountL1'
    shot('Inserts')
    page.locator('#tapBack').click()
    page.wait_for_selector('#assemblyList')
    assert panel.get_attribute('data-stage')=='1'
    index=next((i for i,r in enumerate(plan) if 'FR_H_Servo' in r['parts']),1)
    page.locator('#assemblyList button').nth(index).click()
    shot('AssemblyMotors')
    page.locator('#stepTaps').click()
    page.wait_for_selector('#tapHole')
    assert page.locator('#tapSpec').get_attribute('data-kind')=='tap'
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
            out.push({...t.dataset,unit,text:t.textContent,fit:t.scrollWidth<=t.clientWidth})
          }
        }
      }
      return out
    }""")
    seen={};counts=Counter()
    for unit in ['frame','leg']:
        expected=load(unit+'-tap.json')
        table={r['hole']:r for r in data if r['unit']==unit}
        seen[unit]=len(table)
        assert len(expected)==len(table)
        for row in expected:
            val=table[row['key']]
            assert val['part']==('FR_' if unit=='leg' else '')+row['part']
            assert val['fit'] and val['metric']==row['metric']=='M3' and float(val['pilot'])==row['pilot_diameter'],val
            assert val['kind']==row['kind'] and int(val['length'])==row['length'],val
            assert '손탭 188' in val['text'] and '인서트 40' in val['text'] and 'M2' not in val['text']
            if row['kind']=='insert':
                assert float(val['socket'])==6 and 'Ø4.00 × 6 mm' in val['text'],val
            else:assert val['socket']=='' and 'Ø2.50 mm' in val['text'],val
            counts[val['kind']]+=4 if unit=='leg' else 1
            for key in ['engagement','penetration']:assert abs(float(val[key])-row[key])<.00001
            assert abs(float(val['depth'])-row['depth'])<.00001
    assert counts=={'insert':40,'tap':188}
    # The front deck has both operations on one face. Confirm the Crown
    # screw link and show both marker shapes in the same captured view.
    page.locator('#tapPart').select_option('F01_Front')
    page.locator('#tapHole').select_option(label='CrownF1 · 인서트')
    assert page.locator('#tapSpec').get_attribute('data-length')=='14'
    shot('Crown')
    assert page.locator('#tapGuide').get_attribute('href')=='Taps.html'
    page.locator('#tapBack').click()
    page.wait_for_selector('#assemblyList')
    assert panel.get_attribute('data-stage')==str(index+1)
    result=dict(steps=len(plan),parts=installed,receivers=seen,totalReceivers=sum(counts.values()),totalTaps=counts['tap'],inserts=counts['insert'])
    print(prefix+' assembly',result,flush=True)
    return result
