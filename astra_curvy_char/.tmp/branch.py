from pathlib import Path
import numpy as np
d=np.load(Path(__file__).parent/'mesh.npz')
p,f=d['p'],d['faces']
for i in [16906,16904,1825]:
    print('FACE',i)
    for j in f[i]:
        linked=np.nonzero(np.any(f==j,axis=1))[0]
        print('v',j,p[j].round(2),len(linked), 'neighbors')
        for k in linked:
            cycle=list(f[k])
            v=cycle[(cycle.index(j)+1)%4]
            print(k,v,p[v].round(1))
print('midline',p[(p[:,0]==0)&(p[:,2]<750)].round(1))
print('apex',p[p[:,1].argmin()],p[p[:,1].argmax()])
