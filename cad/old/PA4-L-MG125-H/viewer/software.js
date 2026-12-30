// Browser fallback for machines with WebGL disabled. Rasterize the original
// indexed triangles against a floating point Z buffer, including recesses.
let raster;
function drawSoftware(){
  const w=surface.width,h=surface.height,ctx=surface.getContext('2d');
  if(!raster||w!==raster.img.width||h!==raster.img.height){
    const img=ctx.createImageData(w,h);
    raster={img,rgb:new Uint32Array(img.data.buffer),z:new Float32Array(w*h)}
  }
  const {img,rgb,z}=raster;
  rgb.fill(0);z.fill(1e9);
  const pv=new T.Matrix4().multiplyMatrices(eye.projectionMatrix,eye.matrixWorldInverse);
  const pixel=(eye.top-eye.bottom)/h;
  const unitX=w/(eye.right-eye.left);
  for(const b of bodies){
    if(!b.object.visible)continue;
    const geom=b.object.geometry;
    const points=geom.attributes.position.array,indices=geom.index.array;
    const morph=geom.morphAttributes.position?.[0]?.array,shiftZ=b.object.morphTargetInfluences?.[0]||0;
    const tmp=b.projected||(b.projected=new Float32Array(points.length));
    const M=new T.Matrix4().multiplyMatrices(pv,b.object.matrixWorld).elements;
    for(let k=0;k<points.length;k+=3){
      const a=points[k]+(morph?shiftZ*morph[k]:0),c=points[k+1]+(morph?shiftZ*morph[k+1]:0),d=points[k+2]+(morph?shiftZ*morph[k+2]:0);
      tmp[k]=(M[0]*a+M[4]*c+M[8]*d+M[12]+1)*w*.5;
      tmp[k+1]=(1-M[1]*a-M[5]*c-M[9]*d-M[13])*h*.5;
      tmp[k+2]=(M[2]*a+M[6]*c+M[10]*d+M[14])*1200
    }
    const col=b.coat.color.getHex();
    const red=col>>16,green=col>>8&255,blue=col&255;
    const recess=b.info.head?.start??indices.length;
    for(let k=0;k<indices.length;k+=3){
      const i=indices[k]*3,j=indices[k+1]*3,m=indices[k+2]*3;
      const x=tmp[i],y=tmp[i+1],depth=tmp[i+2];
      const bx=tmp[j]-x,by=tmp[j+1]-y,bz=tmp[j+2]-depth;
      const cx=tmp[m]-x,cy=tmp[m+1]-y,cz=tmp[m+2]-depth;
      const area=bx*cy-by*cx;
      if(Math.abs(area)<.003)continue;
      const left=Math.max(0,Math.ceil(Math.min(x,tmp[j],tmp[m])));
      const right=Math.min(w-1,Math.floor(Math.max(x,tmp[j],tmp[m])));
      const first=Math.max(0,Math.ceil(Math.min(y,tmp[j+1],tmp[m+1])));
      const last=Math.min(h-1,Math.floor(Math.max(y,tmp[j+1],tmp[m+1])));
      if(right<left||last<first)continue;
      const inv=1/area,nx=(by*cz-bz*cy)*inv*unitX,ny=(bz*cx-bx*cz)*inv/pixel;
      const nz=1/Math.sqrt(1+nx*nx+ny*ny);
      const key=Math.max(0,(.42*nx+.72*ny+.55)*nz);
      const rim=Math.max(0,(-.82*nx-.39*ny-.39)*nz);
      const sheen=Math.max(0,(.26*nx+.39*ny+.87)*nz);
      const shine=b.steel?148*sheen**21+73*rim**3:14*sheen**9+42*rim**3;
      const L=.49+.62*key+.21*rim+(b.steel?.12:0);
      let out=0xff000000|Math.min(255,red*L+shine)|Math.min(255,green*L+shine)<<8|Math.min(255,blue*L+shine)<<16;
      if(k>=recess)out=0xff000000|Math.round(17+28*key)*0x010101;
      if(b.muted){
        const gray=Math.round(35+105*key+27*rim);
        out=0x63000000|gray|(gray+9)<<8|(gray+21)<<16
      }
      const ua=cy*inv,va=-by*inv,shift=b.muted?1e5:0;
      for(let row=first;row<=last;row++){
        let u=((left-x)*cy-(row-y)*cx)*inv,v=((row-y)*bx-(left-x)*by)*inv;
        let p=left+row*w;
        for(let col=left;col<=right;col++,p++,u+=ua,v+=va){
          if(u<-.00001||v<-.00001||u+v>1.00001)continue;
          const at=depth+u*bz+v*cz+shift;
          if(at<z[p]){z[p]=at;rgb[p]=out}
        }
      }
    }
  }
  // Symmetric depth pairs suppress self-darkening on clean sloped planes.
  const s=Math.min(11,Math.max(2,Math.round(1.8/pixel)));
  const directions=[s,w*s,w*s+s,w*s-s,2,s*2,w*2];
  for(let y=s+1;y<h-s-1;y++)for(let x=s*2;x<w-s*2;x++){
    const k=y*w+x;if(z[k]>1e4)continue;
    let score=0;
    for(const inc of directions){
      const da=z[k]-z[k+inc],db=z[k]-z[k-inc];
      if(da+db<.3)continue;
      if(da>.25&&da<10)score+=1-da*.095;
      if(db>.25&&db<10)score+=1-db*.095
    }
    const shade=1-Math.min(.38,.058*score);
    const at=k*4;
    img.data[at]*=shade;img.data[at+1]*=shade;img.data[at+2]*=shade
  }
  ctx.putImageData(img,0,0)
}
