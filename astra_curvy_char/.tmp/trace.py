from pathlib import Path
import numpy as np
d=np.load(Path(__file__).parent/'mesh.npz')
p=d['p']
q=d['q']
edges=np.vstack([q[:,i,:] for i in range(4)])
dest=np.vstack([q[:,i-1,:] for i in range(4)])
def cut(axis,height,mask,srt):
    a,b=edges,dest
    k=(a[:,axis]<height)!=(b[:,axis]<height)
    a,b=a[k],b[k]
    inter=a+(b-a)*((height-a[:,axis])/(b-a)[:,axis])[:,None]
    inter=np.unique(inter.round(2),axis=0)
    inter=inter[mask(inter)]
    return inter[np.argsort(inter[:,srt])]
for z in (690,704,719,742,765,790,810,833,853):
    print(z,'front',cut(2,z,lambda p: (p[:,1]<0)&(p[:,0]>=0)&(p[:,0]<150),0)[:,:2].round(1).tolist())
    print(z,'back',cut(2,z,lambda p: (p[:,1]>0)&(p[:,0]>=0)&(p[:,0]<112),0)[:,:2].round(1).tolist())
v=np.roll(q,-1,axis=1)-q
v/=np.linalg.norm(v,axis=2)[:,:,None]
ang=np.max(abs(np.sum(v*np.roll(v,-1,axis=1),axis=2)),axis=1)
import math
for i in np.argsort(-ang)[:18:2]:
    print(i, round(math.degrees(math.acos(ang[i])),2),q[i].round(1).tolist())
