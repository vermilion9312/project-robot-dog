"""Cross-check the HTML gravity and squat loads by injecting actual Three.js math into a Node test."""
import json,subprocess
from load_math import ROOT,OUT,sample,digest
def test():
    s=(ROOT/'viewer/whole/motion.js').read_text('utf8')
    code=s[s.index('function legMatrices'):s.index('function poseFor')]+s[s.index('function trackAt'):s.index('let worldPath')]
    rules=(ROOT/'source/load_gravity.js').read_text('utf8')
    script="""
const T=require('./viewer/vendor/three.min.js');
const data=require('./evidence/loads.json');
const DATA={loadData:data,angles:"""+json.dumps([sample(i) for i in range(33)])+"""};
const regionKeys=data.order;
const limit=(x,a,b)=>Math.min(b,Math.max(a,x));
const neutral=()=>[0,0,0],selectedLeg='FR',localLegs={FR:neutral(),FL:neutral(),RL:neutral(),RR:neutral()};
let mode='manual',err=0,cases=0,errSpring=0,springs=0;
"""+code+rules+"""
for(const [m,x] of Object.entries(data.modes)){
  for(const f of x.frames)for(let j=0;j<4;j++){
    const s=springAssist(f.Rangle[j]);
    errSpring=Math.max(errSpring,Math.abs(s.springLength-f.springLength[j]),Math.abs(s.forceN-f.forceN[j]),
        Math.abs(s.assist-f.assist[j]),Math.abs(s.arm-f.momentArm[j]));
    springs++;
  }
  if(!x.fixture && m!=='squat')continue;
  mode=m;
  x.frames.forEach((f,i)=>{
    const q=Object.fromEntries(regionKeys.map(k=>[k,anglesAt(k,i/(x.frames.length-1))]));
    const p=gravityFrame(q,m==='squat');
    if(p.torque.length!==12||f.torque.length!==12)throw Error('invalid load');
    err=Math.max(err,Math.abs(p.peak-f.peak),...p.torque.map((v,j)=>Math.abs(v-f.torque[j])));
    if(m==='squat'&&Math.abs(p.support-f.support)>1e-5)throw Error('support');
    cases++;
  });
}
if(!(err<1e-6 && errSpring<1e-7))throw Error('moment comparison '+err+' '+errSpring);
console.log(JSON.stringify({maxDeltaNm:err,fixtureAndSquatSamples:cases,maxSpringDelta:errSpring,springSamples:springs}));
"""
    result=json.loads(subprocess.check_output(['node','-'],input=script,cwd=ROOT,encoding='utf8'))
    result['scriptHash']=digest(ROOT/'source/load_gravity.js')
    result['dataHash']=digest(OUT/'loads.json')
    (OUT/'loads-check.json').write_text(json.dumps(result,indent=2),'utf8')
    print(result)
if __name__=='__main__':test()
