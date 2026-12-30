from crosscheck import *
b=load('frame');a=load('leg')
p={}; a={k:m.translate([112,-12,0]) for k,m in a.items() if k in ('P01_Dock','P03_Flank','R_Servo','R_Boss','R_Ear1','R_Ear2','H_Servo','K_Servo','Roll_Spring','RLever_Pin')}
for n,m in b.items():
 if n.startswith('F19') or 'PCBMain' in n or 'PCBHead' in n or 'PCBPower' in n or n in ('PCB_Head','PCB_Main','PCB_Power','BAT_Pack','BAT_Strap','BAT_XT60','BAT_XH') or n.startswith('PCB_Port'):
    off=[0.,0.,0.]
    cx,cy=(np.array(m.bounding_box()).reshape(2,3).mean(0))[:2]
    if ('PCB_' in n or 'PCB' in n):
       if abs(cx)>55:
          off[0]=-np.sign(cx)*12
          if 'PCB_' not in n:off[1]=-np.sign(cy)*6
       else:
          off[0]=4 if 'PCB_' in n or cx<0 else 6
          if "PCB_" not in n and cx>0:off[1]=-np.sign(cy)*26.5
    p[n]=m.translate(off)
for k in ('P01_Dock','H_Servo','K_Servo','Roll_Spring'):
 print(k,sorted((round(a[k].min_gap(v,15),3),n) for n,v in p.items())[:5])
for k in ('Spacer_PCBMain3','B_PCBMain3','N_PCBMain3','BAT_Pack','BAT_XT60','PCB_Main','PCB_Head','F19_Keel'):
 print(k,[(n,round(vol,2)) for n,v in p.items() if n!=k and (vol:=(p[k]^v).volume())>.001])
