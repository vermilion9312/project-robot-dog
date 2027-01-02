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
    assert sum(len(step['parts']) for step in plan)==total and len(plan)==31
    head=plan[23]['parts']
    assert {'F07_Bow','F20_Eye_R','F20_Eye_L','F21_Centre','PCB_Camera'}<=set(head)
    assert {f'B_Optic{i}' for i in range(1,7)}<=set(head)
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
        record.initial={...get('assemblyPanel').dataset};
        if(record.head){
          get('markAdded').click();Object.assign(record,get('assemblyPanel').dataset);
          get('markAdded').click()
        }else get('showAdded').click();
        record.solo=+get('assemblyPanel').dataset.visible;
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
        assert int(test['installed'])==test['totalFit']==installed,(i,test)
        assert int(test['visible'])==(count if i==23 else installed),(i,test)
        if i==23:
            assert test['head']=='inside' and int(test['initial']['highlighted'])==0
            assert 'Optic1' in test['target'],test
        else:assert not test['head']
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
            assert '손탭 190' in val['text'] and '인서트 40' in val['text'] and 'M2' not in val['text']
            if row['kind']=='insert':
                assert float(val['socket'])==6 and 'Ø4.00 × 6 mm' in val['text'],val
            else:assert val['socket']=='' and 'Ø2.50 mm' in val['text'],val
            counts[val['kind']]+=4 if unit=='leg' else 1
            for key in ['engagement','penetration']:assert abs(float(val[key])-row[key])<.00001
            assert abs(float(val['depth'])-row['depth'])<.00001
    assert counts=={'insert':40,'tap':190}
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
    # The board service shortcut leads to a detached assembly. It must not
    # move unrelated parts, carry over explosion, or change the machining link.
    page.locator('#tabs [data-tab=boards]').click()
    assert page.locator('#lid-hidden').get_attribute('aria-pressed')=='true'
    assert '168 × 90 × 1.6 mm' in page.locator('#count').text_content()
    import base64
    link=page.locator('a.pcbDoc[download="PCB-168x90.dxf"]')
    assert base64.b64decode(link.get_attribute('href').split(',',1)[1])==(V.parent/'PCB-168x90.dxf').read_bytes()
    svg=page.locator('a.pcbDoc[target="_blank"]').evaluate('async a=>await (await fetch(a.href)).text()')
    assert svg==(V.parent/'PCB-168x90.svg').read_text('utf8')
    page.locator('#mask-pcb').click()
    assert int(page.locator('#count').get_attribute('data-board-solids'))==sum(len(s['parts']) for s in plan[25:27])
    page.locator('#mask-outline').click()
    assert page.locator('#count').get_attribute('data-board-solids')=='1'
    assert 'Ø3.56' in page.locator('#count').text_content()
    shot('PCBOutline')
    page.locator('#toHead').click()
    page.wait_for_selector('#assemblyPanel[data-head=inside]')
    assert page.url.endswith('#assembly/24')
    assert page.locator('#count').text_content()=='OLED 26.5×27.7 mm  ·  VL53L1X 25×10 mm'
    headText=page.locator('#assemblyText').text_content()
    assert all(note in headText for note in ['4핀','FPC 홈','6핀','양쪽 귀'])
    for mode,file in [('inside','HeadMount'),('spread','HeadExploded'),('front','HeadFront')]:
        button=page.locator(f'button[data-head="{mode}"]')
        button.click()
        assert button.get_attribute('aria-pressed')=='true'
        assert panel.get_attribute('data-head')==mode and int(panel.get_attribute('data-visible'))==len(head)
        assert page.locator('#assemblyDetail').evaluate('(n)=>n.scrollWidth<=n.clientWidth')
        shot(file)
    page.locator('#fitAllStages').click()
    assert int(panel.get_attribute('data-visible'))==int(report[23]['installed']) and not panel.get_attribute('data-head')
    page.locator('#fitStage').click()
    assert panel.get_attribute('data-head')=='inside'
    page.locator('#stepTaps').click()
    page.wait_for_selector('#tapSpec[data-hole="Optic1"]')
    assert page.locator('#tapSpec').get_attribute('data-part')=='F07_Bow'
    page.locator('#tapBack').click()
    page.wait_for_selector('#assemblyPanel[data-head=inside]')
    result=dict(steps=len(plan),parts=installed,headSolids=len(head),headModes=['inside','spread','front'],receivers=seen,totalReceivers=sum(counts.values()),totalTaps=counts['tap'],inserts=counts['insert'])
    print(prefix+' assembly',result,flush=True)
    return result
