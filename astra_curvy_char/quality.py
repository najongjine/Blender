"""Conformal refinement of the tangent-space Laplacian solution."""
import numpy as np


def refine(bm, pinned, steps=32):
    """Minimize mean ratio distortion of all four corners simultaneously.

    For corner tangents u and v the energy is (u²+v²)/(2 |u x v|).
    A right angle with equal edge lengths is its unique minimum up to scale.
    A diagonal preconditioner and local step limit keep small faces stable.
    """
    verts = list(bm.verts)
    p = np.array([v.co[:] for v in verts])
    quads = np.array([[v.index for v in f.verts] for f in bm.faces])
    # Optimize the positive half; the seam can slide only in YZ.
    quads = quads[p[quads,0].mean(1)>0]
    flat = quads.flatten()
    perm = flat.argsort()
    ids,starts = np.unique(flat[perm],return_index=True)
    def sum_at_vertices(x):
        return np.add.reduceat(x.reshape(len(flat),-1)[perm],starts,axis=0)

    movable = np.ones(len(p),dtype=bool)
    movable[[v.index for v in pinned]]=False
    movable = movable[ids]
    center = p[ids,0]==0
    for _ in range(steps):
        q = p[quads]
        u,v = np.roll(q,-1,axis=1)-q, np.roll(q,1,axis=1)-q
        normal = np.cross(u,v)
        area = np.linalg.norm(normal,axis=2,keepdims=True)
        normal /= area
        ratio = .5*np.sum(u*u+v*v,axis=2,keepdims=True)/area
        du = (u - ratio*np.cross(v,normal))/area
        dv = (v - ratio*np.cross(normal,u))/area
        gradient = np.roll(du,1,axis=1)+np.roll(dv,-1,axis=1)-du-dv
        # Large valence changes can have one disproportionately long edge
        # even with good corner angles. Penalize log-length variance there.
        lengths2 = np.sum(u*u,axis=2,keepdims=True)
        log_size = .5*np.log(lengths2)
        spread = np.ptp(log_size,axis=1,keepdims=True)
        penalty = np.clip((spread-.72)*9.,0.,3.)
        force = penalty*(log_size-log_size.mean(1,keepdims=True))*u/lengths2
        gradient += np.roll(force,1,axis=1)-force
        scale = sum_at_vertices(ratio/area)
        step = -.115*sum_at_vertices(gradient)/scale
        n = sum_at_vertices(normal)
        n[center,0]=0.
        n /= np.linalg.norm(n,axis=1,keepdims=True)
        step -= (n*step).sum(1,keepdims=True)*n
        step[center,0]=0.
        step[~movable]=0.
        cap = .13/np.sqrt(scale[:,0])
        cap[~center]=np.minimum(cap[~center],.25*p[ids[~center],0])
        t = np.minimum(1.,cap/np.maximum(np.linalg.norm(step,axis=1),1.e-12))
        if _==0:
            # Capture the exact mirror pairs before the first update.
            lookup = {tuple(v):i for i,v in enumerate(p)}
            paired = [lookup[-x,y,z] for x,y,z in p[ids]]
        p[ids] += step*t[:,None]
    p[paired] = p[ids]*(-1,1,1)
    for v,co in zip(verts,p):
        v.co=co
    bm.normal_update()
