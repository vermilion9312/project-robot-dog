"""Check live CAD sections, mass data, playback, driven joints and mobile layout offline."""
import json, os, sys, hashlib, math
from pathlib import Path
from playwright.sync_api import sync_playwright
V=Path(__file__).resolve().parent
D=V.parent

def main():
    capture='--build' in sys.argv or '--locate' in sys.argv
    draft='--draft' in sys.argv or capture
    cache=V/'.cache'
    errors=[]
    def load(page,path,hashcode=''):
        page.on("pageerror",lambda e:errors.append(f"{e} {e.stack}"))
        page.on("console",lambda e:print(e.text[:760],flush=True) if e.type=='error' else None)
        page.set_default_timeout(120000)
        page.goto(path.as_uri()+hashcode,wait_until='load')
        try:page.wait_for_function("document.querySelector('#loading').hidden || document.querySelector('#loading').textContent.includes('못했')")
        except Exception:print('errors:',errors,flush=True);raise
        assert not errors and page.locator('#loading').is_hidden(),errors
        page.wait_for_timeout(500)
    def goto(page,key):
        page.evaluate("k=>location.hash=k",key)
        page.wait_for_timeout(350)
        assert not errors,errors
    def confirmPlayback(page):
        # Observe actual forward movement before pausing. Capture a stationary
        # frame so headless software GL does not compete with another render.
        page.wait_for_function("""()=>{
            const button=document.getElementById('play');
            if(!button?.textContent.includes('일시')||!(+document.getElementById('live').dataset.distance>0))return false;
            button.dataset.wasPlaying='1';button.click();
            return true
        }""")
        values=page.evaluate("""()=>{
            const el=id=>document.getElementById(id);
            return {mode:document.body.dataset.motion,repeat:el('repeat').ariaPressed==='true',
              traces:el('trace').ariaPressed==='true',started:el('play').dataset.wasPlaying==='1',
              advancedMm:+el('live').dataset.distance}
        }""")
        assert values['mode']=='walk' and values['repeat'] and not values['traces'] and values['started']
        assert values['advancedMm']>0
        return values
    with sync_playwright() as pl:
        shells=sorted((Path(os.getenv("LOCALAPPDATA","."))/"ms-playwright").glob("chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe"))
        launch={"executable_path":str(shells[-1])} if shells else {"channel":"msedge"} if os.name=="nt" else {}
        gpu=["--disable-gpu","--disable-webgl"] if '--software' in sys.argv else ["--enable-unsafe-swiftshader"]
        browser=pl.chromium.launch(**launch,headless=True,args=gpu+["--disable-background-networking","--disable-component-update","--disable-sync","--disable-extensions","--disable-component-extensions-with-background-pages","--disable-dev-shm-usage","--renderer-process-limit=1"])
        def openPage(w=1440,h=940):
            return browser.new_page(offline=True,viewport={'width':w,'height':h},locale='ko-KR',has_touch=w<600,is_mobile=w<600)
        if draft:
            if '--fast' in sys.argv:
                p=openPage()
                load(p,cache/'Locator.html')
                p.evaluate("()=>document.querySelector('#play')?.click()")
                p.screenshot(path=cache/'Walk.png')
                print(p.evaluate("JSON.stringify(document.body.dataset)"),flush=True)
                result=p.evaluate("""()=>{
                   let r=document.querySelector('#routine');
                   const list={};
                   for(let o of r.options){
                     r.value=o.value;
                     r.dispatchEvent(new Event('change'));
                     list[o.value]=document.getElementById('dynamics').dataset.peak
                   }
                   return list
                }""")
                print(result,errors,flush=True)
                print(p.evaluate("()=>validateFK()"),flush=True)
                assert not errors
                return
            p=openPage(1440,990)
            load(p,cache/'Locator.html','?photo=hero#whole')
            print('FK',p.evaluate("document.body.dataset.fkError"),flush=True)
            if capture:
                p.screenshot(path=V/'Hero.png')
            cams={}
            delta=p.evaluate("()=>validateFK()")
            print("Manual effort verification",delta,flush=True)
            assert delta['delta']<1.e-6 and delta['maxMm']<1.e-6 and delta['maxN']<1.e-6
            assert delta['maxPinionShiftMm']<.002
            assert delta['maxMeshAngleErrorDeg']<1.e-6,delta
            for kind in ['overview','detail']:
                p.set_viewport_size(dict(width=1070 if kind=='overview' else 840,height=738 if kind=='overview' else 872))
                p.wait_for_timeout(280)
                info=p.evaluate("k=>takeLocatorView(k)",kind)
                pic=(V if capture else cache)/('section-'+kind+'.png')
                p.screenshot(path=pic)
                info['imageHash']=hashlib.sha256(pic.read_bytes()).hexdigest()
                cams['meshHash']=info.pop('meshHash')
                cams[kind]=info
            p.close()
            if capture:
                from assemble import build,digest
                (V/'section-cameras.json').write_text(json.dumps(cams,indent=2),'utf8')
                test=dict(layout=cams['meshHash'],loads=digest(D/'evidence'/'loads.json'),delta=delta)
                (cache/'locator-checks.json').write_text(json.dumps(test,indent=2),'utf8')
                if '--locate' in sys.argv:return
                build()
            else:
                p=openPage()
                load(p,cache/'Locator.html')
                p.screenshot(path=cache/'Walk.png')
                print('path',p.evaluate("JSON.stringify(document.body.dataset)"),flush=True)
                for name in ['drive','spring','tension','section','boards','explode']:
                    goto(p,name)
                    p.screenshot(path=cache/(name+'.png'))
                p.close()
                return
        dst=D/'Robot.html'
        outdir=V
        p=openPage()
        load(p,dst)
        playback=confirmPlayback(p)
        p.screenshot(path=outdir/'Motion.png')
        print('Default',p.evaluate("JSON.stringify(document.body.dataset)"),flush=True)

        with dst.open('rb') as html:
            html_digest=hashlib.file_digest(html,'sha256').hexdigest()
        report={'fkError':p.evaluate("Number(document.body.dataset.fkError)"),'motions':{},'sections':{},'playback':playback,
                'solids':p.evaluate("Number(document.body.dataset.solids)"),'sha256':html_digest}
        nsolids=sum(len(json.loads((D/'evidence'/(k+'-meta.json')).read_bytes()))*n for k,n in [('frame',1),('leg',4)])
        assert report['solids']==nsolids and 'MG125-J' in p.title()
        report['sources']={}
        for key in ['frame','leg','loads']:
            sha=p.locator('body').get_attribute('data-'+key+'-sha256')
            with (D/'evidence'/(key+'.json')).open('rb') as fp:
                assert sha==hashlib.file_digest(fp,'sha256').hexdigest(),key
            report['sources'][key+'.json']=sha
        if not capture and (cache/'locator-checks.json').exists():
            from assemble import digest
            test=json.loads((cache/'locator-checks.json').read_text('utf8'))
            cams=json.loads((V/'section-cameras.json').read_text('utf8'))
            assert test['layout']==cams['meshHash'] and test['loads']==digest(D/'evidence'/'loads.json')
            delta=test['delta']
        if capture or (cache/'locator-checks.json').exists():
            report['manualMaxAbsNm']=delta['delta']
            report['springCrosscheck']=delta
        report['headlessSoftwareMode']='--software' in sys.argv
        from assemble import arrangement
        layout=report['layout']=arrangement()
        assert layout['mounts']['FR']==[112,-10,0]
        assert layout['armInset']==5 and tuple(layout['rollPivot'])==(-72,0)
        assert abs(layout['foot'][1]+126.1)<.002
        for axis,out_x in [('H',0),('K',43)]:
            x,y,z=layout['pinions'][axis]
            assert abs(math.hypot(x-out_x,z)-layout['hkPitch'][axis])<.002
            low,high=layout['cases'][axis]
            assert low[2]<z-30 and high[2]<=z+10.002
        assert abs(layout['hkGap']-15.)<.002
        assert layout['hkPost']=={'diameter':13.1,'side':.95}
        assert abs(layout['hkGap']-(layout['hkPost']['diameter']+2*layout['hkPost']['side']))<.002
        assert abs(layout['cases']['K'][0][0]-layout['cases']['H'][1][0]-layout['hkGap'])<.002
        assert layout['driveRatio']==[-3.,3.6,-2.4]
        level=math.sqrt(31**2-17.5**2)
        for axis,x in [('H',-17.5),('K',17.5)]:
            assert math.dist(layout['pinions'][axis],(x,0,level))<.002
            assert abs(layout['cases'][axis][1][2]-level-10)<.002
        assert math.dist(layout['earZ']['H'],layout['earZ']['K'])<.002
        modules=layout['gearModules']
        assert modules['R']==1.10 and modules['H']==1.20
        assert abs(modules['K']-(math.hypot(level,25.5)-.2)/34)<1e-6
        assert abs(layout['hkPitch']['H']-(72-20)*modules['H']/2+.2)<.002
        assert abs(layout['hkPitch']['K']-(48+20)*modules['K']/2-.2)<.002
        assert layout['roof']['F11_Hood']==53.05 and layout['roof']['F14_TrussF']==56.05
        # Midpoints of decimal glass edges need a roundoff allowance.
        visor=dict(cx=-398,radius=600.57,y=53,z=20)
        assert layout['visor'].keys()==visor.keys()
        assert all(abs(layout['visor'][k]-v)<1.e-10 for k,v in visor.items())
        optics=layout['optics']
        boards=layout['headBoards']
        assert all(boards['ToF_'+side][1:]==[25.,10.] for side in 'LFR')
        assert all(boards['OLED_'+side][1:]==[26.5,27.7] for side in 'LR')
        assert all(boards['OLEDglass_'+side][1:]==[25.7,19.1] for side in 'LR')
        assert optics['Lens']==[203.45,0,21.5] and optics['Range_F']==[194.98,0,-5.1]
        for axis,side in [('R',-1),('L',1)]:
            assert optics['OLEDglass_'+axis]==[192.8,side*53,20]
            assert optics['Range_'+axis]==[194.98,side*63,-5.1]
        assert layout['ratios']==[3.,3.6,2.4]
        reference=json.loads((D/'evidence'/'loads.json').read_text(encoding='utf8'))
        massChanges=json.loads((D/'evidence'/'mass-method.json').read_bytes())
        dockDelta=2*sum(massChanges['report'][side]['P01_Dock']['delta_g'] for side in ('leg','left'))
        movements=reference['modes']
        assert abs(float(p.locator('#dynamics').get_attribute('data-total-kg'))-reference['kg'])<1.e-8
        report['assemblyKg']=reference['kg']
        validation=json.loads((D/'evidence'/'loads-validation.json').read_text(encoding='utf8'))
        def checkReactions(page,prefix=''):
            assert '반력 +10%' in page.locator('#loadSheet').text_content()
            assert page.evaluate("()=>{const d=document.getElementById('loadSheet');return d.scrollWidth<=d.clientWidth}")
            values=page.locator('#loadSheet tr[data-reactions]').evaluate_all("""rows=>Object.fromEntries(rows.map(tr=>[
               tr.dataset.reactions,[...tr.querySelectorAll('span')].map(s=>Number(s.textContent.replace('−','-')))]))""")
            expected={k:[reference['target']-v['edge'][field] for field in ('extreme','extreme105','extreme110')]
                      for k,v in movements.items() if not v['fixture'] and not v['dynamic']}
            assert set(values)==set(expected)
            for k,row in expected.items():
                assert len(values[k])==3 and all(abs(a-b)<.0000501 for a,b in zip(row,values[k])),(k,row,values[k])
            for j,factor in enumerate([105,110],1):
                assert abs(min(v[j] for v in expected.values())-validation[f'minExtreme{factor}MarginNm'])<1.e-8
            page.locator('#loadSheet h3').filter(has_text='극단 편중 시 최소 토크 여유').evaluate("e=>e.scrollIntoView({block:'start'})")
            page.screenshot(path=outdir/(prefix+'ReactionMargins.png'))
            page.locator('#loadSheet').evaluate('e=>e.scrollTop=0')
            return values
        gait=json.loads((D/'evidence'/'gait-report.json').read_text(encoding='utf8'))
        def gaitCheck(p):
            result=p.evaluate("""()=>{
              const get=id=>document.getElementById(id),out={};
              const list=[...document.querySelectorAll('[data-gait]')];
              for(const button of list){
                button.click();
                const bar=get('phaseSeek'),raw=[],pose=[];
                if(!get('play').textContent.includes('재생'))get('play').click();
                for(let i=0;i<=+bar.max;i++){
                  bar.value=i;bar.dispatchEvent(new Event('input'));
                  const legs=[...document.querySelectorAll('#phaseRows [data-planted=true]')].map(r=>r.dataset.leg);
                  raw.push(legs);
                  const attitude=get('walkAttitude');
                  if(attitude){
                    const y=get('walkLateral'),value=parseFloat(y.textContent.split(' ')[1]);
                    if(!(y.offsetWidth>0&&Math.abs(value-Number(attitude.dataset.lateral))<=.050001))throw Error('Lateral readout');
                    pose.push(Object.fromEntries(Object.entries(attitude.dataset).map(([k,v])=>[k,+v])))
                  }
                }
                const d=get('dynamics').dataset;
                out[button.dataset.gait]={frames:raw,pose,period:get('periodLabel').textContent,
                    name:get('title').textContent,stroke:+d.strokePercent,
                    contact:d.contact,dynamic:!get('dynamicNotice').hidden,
                    selected:button.ariaPressed==='true',elapsed:get('clock').textContent,
                    noScroll:document.documentElement.scrollWidth<=innerWidth&&get('gaitPane').scrollWidth<=get('gaitPane').clientWidth};
              }
              return out
            }""")
            assert list(result)==gait['gaitIds']==['gaitCrawl','walk','levelWalk','gaitTrot','gaitPace','bound','gallop']
            paths=json.loads((D/'evidence'/'routines.json').read_text(encoding='utf8'))
            walk=json.loads((D/'evidence'/'torque-paths.json').read_text(encoding='utf8'))['walk']
            # The existing walk remains the original J trajectory, down to the
            # contact schedule and all four legs' angles at every frame.
            original=hashlib.sha256(json.dumps(walk,separators=(',',':'),sort_keys=True).encode()).hexdigest()
            assert original=='c1c76ee224b294995b29398ff0dc6f9673a84193ff6169443dcc6272720e9cdf'
            unique=set()
            for key,record in result.items():
                seq=paths[key]['frames'] if key!='walk' else walk
                frames=record.pop('frames')
                assert len(frames)==len(seq)==97 and all(sorted(f)==sorted(q['contacts']) for f,q in zip(frames,seq)),key
                unique.add(json.dumps(frames))
                poses=record.pop('pose')
                if key in ('walk','levelWalk'):
                    assert len(poses)==len(seq)
                    for i,(pose,sample) in enumerate(zip(poses,seq)):
                        for axis in ('roll','pitch','yaw'):
                            assert abs(pose[axis]-sample[axis+'_deg'])<1.e-6,(key,pose,axis)
                        assert abs(pose['height']-168-sample['shift'][2])<1.e-6
                        assert abs(pose['lateral']-sample['shift'][1])<1.e-6
                        assert abs(pose['trackingX']-sample['shift'][0]+52*i/(len(seq)-1))<1.e-6
                    bounds={k:[min(p[k] for p in poses),max(p[k] for p in poses)] for k in poses[0]}
                    record['body']=bounds
                    if key=='levelWalk':
                        assert max(abs(v) for k in ['roll','pitch','yaw'] for v in bounds[k])<1.e-6
                        assert max(abs(v-168) for v in bounds['height'])<1.e-6
                        assert max(abs(v) for v in bounds['lateral'])<1.e-6
                        assert max(abs(v-3.5) for v in bounds['trackingX'])<1.e-6
                        lift={'RR':(13,23),'FR':(25,35),'RL':(61,71),'FL':(73,83)}
                        for leg,(start,end) in lift.items():
                            assert [i for i,feet in enumerate(frames) if leg not in feet]==list(range(start+1,end))
                        record['touchdowns']={k:next(i for i in range(1,len(frames)) if k in frames[i] and k not in frames[i-1]) for k in lift}
                        record['liftMm']=round(max(168+pt[2] for f in seq for pt in f['feet'].values()),6)
                        assert record['liftMm']==12
                        assert record['name']=='Level Walk · 수평 직진'
                    else:
                        assert bounds['roll'][0]<-5 and bounds['roll'][1]>5
                        record['pathSha256']=original
                else:assert not poses
                assert record['elapsed']=='4.00 s' and record['period']=='52 mm / 4.0 s'
                assert record['selected'] and record['noScroll'] and 0<record['stroke']<=70
                assert record['dynamic']==(key in gait['dynamicIds'])
                assert record['contact']==('screen' if record['dynamic'] else 'concentrated')
            assert len(unique)==7
            return result
        def underbodyCheck(page,prefix=''):
            # Exercise the same bottom, connection and motor-support controls on
            # both viewports. Ensure annotations are visible at the actual fit.
            results={}
            for key,name,count in [('underbody','Underbody',8),('splice','Splice',0),('motorMounts','MotorMounts',8)]:
                page.locator('#underbodyView' if key=='underbody' else '#belly-'+key).click()
                page.wait_for_function('k=>document.getElementById("annotations").dataset.underside===k',arg=key,timeout=16000)
                page.wait_for_timeout(230)
                assert not errors,errors
                assert page.locator('#angle').input_value()=='underbody'
                assert page.locator('#belly-'+key).get_attribute('aria-pressed')=='true'
                note=page.locator('#count').text_content()
                assert 'H 대비' in note
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                mark=page.locator('#annotations')
                assert int(mark.get_attribute('data-mounts'))==count
                results[key]={'caption':note,'parts':int(mark.get_attribute('data-shown'))}
                if key=='motorMounts':assert f'P01 4개 H 대비 {dockDelta:+.2f} g' in note
                if key=='splice':assert results[key]['parts']==25 and '인서트 8개' in note
                page.screenshot(path=outdir/(prefix+name+'.png'))
                if key=='underbody':
                    assert '1.2 mm' in note and '0.85 mm' in note
                    assert mark.get_attribute('data-head-count')=='32'
                    page.locator('#deckCut').click()
                    page.wait_for_selector('#floorDialog[open]')
                    page.wait_for_function("document.getElementById('floorGraph').dataset.cuts==='5'",timeout=10000)
                    section=page.evaluate("({...document.getElementById('floorGraph').dataset})")
                    assert abs(float(section['recess'])-.85)<.002 and float(section['diameter'])==7.72
                    assert abs(float(section['faceZ'])+28)<.002 and section['insert']=='FR_I_MountL2'
                    results[key]['heads']=int(mark.get_attribute('data-head-count'))
                    results[key]['section']=section
                    page.screenshot(path=outdir/(prefix+'BellySection.png'))
                    page.locator('#floorClose').click()
                    page.locator('#massInfo').click()
                    mass=page.locator('#loadSheet').text_content()
                    for text in ('H 기준 g','J 추정 g','40개(11.60 g)','194','234','M3×8 190개','M3×14 44개','M3×16 28개','M3×20 20개'):
                        assert text in mass,text
                    assert page.evaluate("()=>{const d=document.getElementById('loadSheet');return d.scrollWidth<=d.clientWidth}")
                    page.locator('#dismissAnalysis').click()
            page.locator('#bareMounts').click()
            page.wait_for_function('document.getElementById("annotations").dataset.shown==="8"',timeout=12000)
            page.screenshot(path=outdir/(prefix+'BareMounts.png'))
            page.locator('#markBottom').click()
            page.wait_for_function('!document.getElementById("annotations").dataset.underside',timeout=12000)
            page.locator('#returnWhole').click()
            page.wait_for_selector('#underbodyView')
            return results
        report['gaitControls']=gaitCheck(p)
        print('Desktop gait controls passed',flush=True)
        p.evaluate("()=>{document.getElementById('jumpWorst').click()}")
        p.wait_for_timeout(300)
        p.screenshot(path=outdir/'Gallop.png')
        report['edgeAxis']=p.evaluate("""()=>{
           const get=id=>document.getElementById(id);
           document.querySelector('[data-gait="walk"]').click();
           const result={},ctl=get('edgeAxis');
           for(const option of ctl.options){
             if(option.disabled)continue;
             ctl.value=option.value;ctl.dispatchEvent(new Event('change'));
             get('jumpWorst').click();
             result[option.value]=+get('dynamics').dataset.torque
           }
           document.querySelector('[data-contact="concentrated"]').click();
           return result
        }""")
        for n,name in enumerate(['roll','hip','knee']):
            for prefix,prop in [('', 'axisPeaks'),('max-','extremeAxes')]:
                assert abs(report['edgeAxis'][prefix+name]-movements['walk']['edge'][prop][n])<1.e-8
        for button in ['massDetails','openDetails','openCompare','openBalance']:
            p.evaluate('id=>document.getElementById(id).click()',button)
            p.wait_for_timeout(230)
            assert p.locator('#loadSheet tr').count()>3
            if button=='massDetails':
                text=p.locator('#sizeInfo').inner_text()
                assert all(f'{value:.1f}' in text for value in layout['dimensions'])
                assert p.locator('#loadSheet .reportLinks a').count()==2
            if button=='openCompare':
                report['reactionMarginsNm']=checkReactions(p)
            if button=='openBalance':
                assert p.locator('#loadSheet tr[data-reactions=walk]').count()==1
            if button in ['massDetails','openCompare']:p.screenshot(path=outdir/('Mass.png' if button=='massDetails' else 'Compare.png'))
            p.evaluate("()=>document.getElementById('dismissAnalysis').click()")
        report['motions']=p.evaluate("""()=>{
          const el=id=>document.getElementById(id),r=el('routine'),e=el('dynamics'),out={};
          for(const o of r.options){
            r.value=o.value;r.dispatchEvent(new Event('change'));
            if(!el('jumpWorst').disabled)el('jumpWorst').click();
            out[o.value]={...e.dataset,pathError:Number(document.body.dataset.pathError||0)};
          }
          return out
        }""")
        for key,out in report['motions'].items():
            assert not errors,(key,errors)
            assert out['mode']==key and out['pathError']<1e-4,(key,out)
            spec=movements[key]
            expected=spec['screen']['peak'] if spec['dynamic'] else spec['peak'] if spec['fixture'] else spec['edge']['extreme']
            assert abs(float(out['peak'])-expected)<1.e-6 and abs(float(out['torque'])-expected)<1.e-6,(key,out,expected)
        assert len(report['motions'])==len(movements)==34
        print('Torque maxima passed',len(movements),flush=True)
        p.evaluate("()=>{let r=document.querySelector('#joint1');r.value=11;r.dispatchEvent(new Event('input'))}")
        report['manual']=p.evaluate("""()=>{
          const get=id=>document.getElementById(id),out=[];
          for(const [joint,want] of [[0,-6],[1,32],[2,-24],[1,-7],[2,39.2],[0,6]]){
            const ctrl=get('joint'+joint);ctrl.value=want;ctrl.dispatchEvent(new Event('input'));
            const d=get('dynamics').dataset;
            out.push({joint,want,angle:+ctrl.value,blocked:get('motionLoad').dataset.blocked==='true',message:get('motionLoad').textContent,spring:+d.springExtension,tension:+d.hkExtension});
          }
          return out
        }""")
        assert any(r['blocked'] and '자유장 미달' in r['message'] for r in report['manual'])
        for x in report['manual']:
            for k in ['spring','tension']:assert 0<=x[k]<=reference[k]['xmax']*.70,(k,x)
        p.locator('#routine').select_option('crawl')
        p.locator('#jumpWorst').click()
        p.wait_for_timeout(300)
        p.screenshot(path=outdir/'LowCrawl.png')
        p.locator('#openBalance').click()
        p.wait_for_timeout(250)
        p.screenshot(path=outdir/'Travel.png')
        p.locator('#dismissAnalysis').click()
        for key in ['whole','drive','spring','tension','boards','explode','section','compare']:
            goto(p,key)
            if key=='section':
                modes=p.locator("#cut-joint option").evaluate_all("all=>all.map(e=>e.value)")
                for cut in modes:
                    p.locator('#cut-joint').select_option(cut)
                    record=[]
                    for plane in ('axial','transverse'):
                        p.locator('#cut-plane').select_option(plane)
                        p.wait_for_function("([j,m])=>document.querySelector('#cut-map').dataset.joint===j && document.querySelector('#cut-canvas').dataset.plane===m",arg=[cut,plane])
                        n=p.locator('#cut-list button').count()
                        assert n>1,(cut,plane,n)
                        record.append(n)
                        if cut=='HP' and plane=='transverse':p.screenshot(path=outdir/'Section.png')
                    report['sections'][cut]=record
            if key=='drive':
                pin=layout['pinions']
                caption=p.locator('#count').text_content()
                assert f"H·K 피니언 높이 Z {pin['H'][2]:.2f} mm" in caption
                assert f"R {modules['R']:.2f} / H {modules['H']:.2f} / K {modules['K']:.4f}" in caption
                p.evaluate("()=>{let r=document.querySelector('#gearStep');r.value=60;r.dispatchEvent(new Event('input'))}")
                p.wait_for_timeout(350)
                p.screenshot(path=outdir/'Drive.png')
                readings=p.evaluate("""()=>{
                    const results={};
                    for(const axis of ['R','H','K']){
                        document.querySelector('#drive'+axis).click();
                        const data=document.querySelector('#gearReadout').textContent.split('·')[1];
                        results[axis]=data.split('→').map(x=>parseFloat(x))
                    }
                    return results
                }""")
                report['gearAngles']=readings
                for axis,ratio in zip('RHK',layout['driveRatio']):
                    angle,output=readings[axis]
                    assert output>0 and abs(angle-ratio*output)<.23,(axis,angle,output)
            if key=='whole':
                p.evaluate("()=>{const x=document.getElementById('face');x.value='happy';x.dispatchEvent(new Event('change'))}")
                p.wait_for_timeout(350)
                p.screenshot(path=outdir/'Whole.png')
                p.locator('#catalog').click()
                p.locator('#category').select_option('insert')
                assert p.locator('#list [data-id]').count()==40
                assert '황동 인서트' in p.locator('#category option:checked').text_content()
                p.locator('#category').select_option('all')
                p.locator('#close').click()
                report['underbody']=underbodyCheck(p)
                for mask,name,label in [('servo','Servos','H·K 세로 배치'),('reducer','Reducers','H·K 감속기'),('link','Links','P08 단면')]:
                    goto(p,mask+'s')
                    assert label in p.locator('#count').text_content()
                    assert p.locator('#zones').input_value()=='FR'
                    assert p.locator('#mask-'+mask).get_attribute('aria-pressed')=='true'
                    p.wait_for_timeout(420)
                    if mask in ('servo','reducer'):
                        assert p.locator('#angle').input_value()=='right'
                        assert p.locator('#annotations').get_attribute('data-axes')==mask
                        assert abs(float(p.locator('#annotations').get_attribute('data-pinion-height'))-level)<1e-4
                        assert abs(float(p.locator('#annotations').get_attribute('data-case-gap'))-layout['hkGap'])<1e-4
                    if mask=='servo':assert abs(float(p.locator('#annotations').get_attribute('data-post-side'))-.95)<.001
                    if mask=='reducer':assert p.locator('#annotations').get_attribute('data-gear-cuts')=='4'
                    p.screenshot(path=outdir/(name+'.png'))
                    p.locator('#mask-'+mask).click()
                    assert p.locator('#mask-'+mask).get_attribute('aria-pressed')=='false'
            if key=='tension':
                p.screenshot(path=outdir/'Spring.png')
            if key=='boards':
                p.evaluate("()=>document.getElementById('lid-hidden').click()")
                p.wait_for_timeout(350)
                p.screenshot(path=outdir/'Boards.png')
        from verify_assembly import verify_assembly
        report['assembly']=verify_assembly(p)
        print('Desktop views, assembly and sections passed',flush=True)
        p.close()
        p=openPage(390,850)
        load(p,dst)
        report['mobilePlayback']=confirmPlayback(p)
        p.screenshot(path=outdir/'Mobile.png')
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth && +document.getElementById('live').dataset.distance>0")
        report['mobile']=p.evaluate("({...document.body.dataset})")
        assert int(report['mobile']['solids'])==nsolids
        report['mobileGaits']=gaitCheck(p)
        assert report['mobileGaits']==report['gaitControls']
        p.locator('#openCompare').click()
        assert checkReactions(p,'Mobile')==report['reactionMarginsNm']
        p.locator('#dismissAnalysis').click()
        p.locator('#openBalance').click()
        assert p.evaluate("()=>{const d=document.getElementById('loadSheet');return d.scrollWidth<=d.clientWidth}")
        p.locator('#dismissAnalysis').click()
        goto(p,'servos')
        for axis in ('servo','reducer'):
            if axis=='reducer':p.locator('#mask-reducer').click()
            p.wait_for_function("v=>document.getElementById('annotations').dataset.axes===v",arg=axis)
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
            p.screenshot(path=outdir/('MobileServos.png' if axis=='servo' else 'MobileReducers.png'))
        report['mobileUnderbody']=underbodyCheck(p,'Mobile')
        assert report['mobileUnderbody']==report['underbody']
        report['mobileAssembly']=verify_assembly(p,'Mobile')
        assert report['mobileAssembly']==report['assembly']
        p.close()
        assert not errors,errors
        (outdir/'qa.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
        print('Verified',len(modes),'sections',len(report['motions']),'motions',flush=True)

if __name__=='__main__':main()
