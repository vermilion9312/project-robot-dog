// Neutral-CAD CPU render. Run through locate_cpu.py, never in the user page.
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const THREE=require('./vendor/three.min.js'),dir=process.argv[2];
const file=name=>path.join(dir,name);
const DATA=JSON.parse(fs.readFileSync(file('model.json'),'utf8'));
delete DATA.mobile.packed;
global.gc();
function readBuffer(size){
  const data=fs.readFileSync(file('cad.bin'));
  assert.equal(data.byteLength,size);
  assert.equal(data.buffer.byteLength,size);
  return data.buffer;
}

// Thin surface adapter for the existing canvas software renderer. Only
// control values used by the studio camera are needed for these three shots.
const dims={width:1440,height:990};
const canvas={
  createImageData:(width,height)=>({width,height,data:new Uint8ClampedArray(4*width*height)}),
  putImageData(){} // Raw output is held by software.js in raster.img.
};
function element(){
  return {
    dataset:{},value:'',classList:{add(){},toggle(){},contains:k=>k==='studio'},
    querySelectorAll:()=>[],setAttribute(){},appendChild(){},
    get clientWidth(){return dims.width},get clientHeight(){return dims.height},
    get width(){return 2*dims.width},set width(_){},
    get height(){return 2*dims.height},set height(_){},
    getContext:type=>type==='2d'?canvas:null
  };
}
const controls=new Map();
const document={body:element(),createElement:element,getElementById:id=>{
  if(!controls.has(id))controls.set(id,element());
  return controls.get(id);
}};
const location={search:'?photo=hero',hash:'#whole'},window={};
function run(){
  // Module source is supplied exclusively by checked-in viewer scripts.
  // Geometry, torque data and animation paths are passed as data.
  const prologue='"use strict";\nfunction overlay(){}\n';
  const code=fs.readFileSync(file('modules.js'),'utf8');
  const render=new Function('THREE','document','location','window','DATA','readBuffer','dims','save','gc','assert',
    prologue+code+'\n;('+capture.toString()+')();');
  render(THREE,document,location,window,DATA,readBuffer,dims,
    (name,data)=>fs.writeFileSync(file(name),data),global.gc,assert);
}
function capture(){
  Object.assign(state,defaultState);
  displayGeometry('whole');
  assert.equal(surface.dataset.mesh,'full');
  assert.equal(Number(surface.dataset.triangles),DATA.triangles);
  const delta=window.validateFK();
  for(const k of ['delta','maxMm','maxN','maxMeshAngleErrorDeg'])assert(delta[k]<1e-6,k);
  assert(delta.maxPinionShiftMm<.002);
  assert(delta.ticks>0&&delta.pinionSamples===delta.ticks*3);
  console.log('Validation complete',delta);
  // FK is now verified. The neutral photos require no trajectory history.
  delete DATA.loadData.modes;delete DATA.routines;delete DATA.paths;delete DATA.checks;
  // The software rasterizer consumes each body's projected triangles before
  // starting the next. A single scratch buffer can serve all 1,114 bodies.
  const scratch=new Float32Array(Math.max(...bodies.map(b=>b.object.geometry.attributes.position.array.length)));
  for(const b of bodies)b.projected=scratch;
  gc();
  const cameras={meshHash:DATA.meshHash};
  for(const [key,w,h] of [['hero',1440,990],['overview',1070,738],['detail',840,872]]){
    dims.width=w;dims.height=h;
    let camera;
    if(key==='hero'){
      resizeSurface();update();direction('hero');fit();paint();
      camera={width:w,height:h,matrix:new T.Matrix4().multiplyMatrices(eye.projectionMatrix,eye.matrixWorldInverse).toArray()};
    }else{
      camera=window.takeLocatorView(key);
      assert.equal(camera.meshHash,DATA.meshHash);
      delete camera.meshHash;
    }
    cameras[key]=camera;
    assert.equal(camera.width,w);assert.equal(camera.height,h);
    assert.equal(raster.img.width,2*w);assert.equal(raster.img.height,2*h);
    save(key+'.rgba',raster.img.data);
    raster=null;gc();
  }
  save('results.json',JSON.stringify({cameras,layout:DATA.meshHash,loads:DATA.loadSha256,delta,
    triangles:DATA.triangles,renderer:'software.js / Node',fkError:fkDeviation}));
}
run();
