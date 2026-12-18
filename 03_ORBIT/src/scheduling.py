"""BHST scheduling and spatial reuse. IDs are one-based; matrices [beam,slot]."""
import math
import bootstrap
import numpy as np
from scipy.cluster.vq import kmeans2
from geometry import ecef,angle_between

def reserve(pattern,occupied,count,rng):
    flat=pattern.flatten(order='F')
    free=[i for i,v in enumerate(flat) if v==0 or v not in occupied]
    for i in free:
        flat[i]=0
    slots=rng.sample(free,min(count,len(free)))
    return flat.reshape(pattern.shape,order='F'),set(slots)

def clusters(centers,beam_count,seed):
    if len(centers)<10:
        return {k:1 for k in centers}
    keys=sorted(centers)
    values=np.array([centers[k] for k in keys])
    _,labels=kmeans2(values,min(beam_count,len(values)),minit='++',seed=seed,missing='warn')
    return {key:int(label)+1 for key,label in zip(keys,labels)}

def pattern(previous,foot_users,users,method,rng,centers,satpos,height_km,reserved=(),beam_clusters=None,isolation_deg=10,initial=False):
    out=np.array(previous,dtype=int,copy=True)
    beams,slots=out.shape
    flat=out.flatten(order='F')
    connected={foot for foot,ids in foot_users.items() if any(users[i]['state'] in ('connected','msg2','msg3','msg4','handover') for i in ids)}
    pending={foot for foot,ids in foot_users.items() if any(users[i]['state']=='waiting' for i in ids)}
    if initial:
        flat[:]=0
        pending=set(foot_users)
    else:
        for i,v in enumerate(flat):
            if v not in connected:
                flat[i]=0
    free=[i for i,v in enumerate(flat) if v==0 and i not in reserved]
    if not pending or not free:
        return flat.reshape(out.shape,order='F')
    demand={foot:sum(users[i]['expectDown'] for i in foot_users[foot] if users[i]['state']=='waiting') for foot in pending}
    feet=sorted(pending)
    if method in (1,2,5):
        if method==1:
            feet=sorted(pending-set(int(v) for v in flat))
            if len(feet)>len(free):
                feet=rng.sample(feet,len(free))
        elif method==2:
            feet.sort(key=lambda k:(-demand[k],k))
        else:
            maximum=max(demand.values(),default=1) or 1
            feet.sort(key=lambda k:(0 if demand[k]/maximum>=.7 else 1 if demand[k]/maximum>=.3 else 2,k))
        selected=feet[:len(free)]+[0]*max(0,len(free)-len(feet))
        rng.shuffle(selected)
        for pos,foot in zip(free,selected):
            flat[pos]=foot
    elif method in (3,4):
        groups=beam_clusters or {k:1 for k in centers}
        origin=ecef(satpos,height_km*1000)
        for seq,pos in enumerate(free):
            row,col=pos%beams,pos//beams
            matching=[k for k in feet if groups.get(k)==row+1]
            candidates=matching or feet
            if method==3:
                if seq in (0,4):
                    candidates=sorted(candidates,key=lambda k:abs(centers[k][0]-satpos[0])+abs(centers[k][1]-satpos[1]))[:125]
                    candidates.sort(key=lambda k:(-len(foot_users[k]),k))
                else:
                    candidates=candidates.copy()
                    rng.shuffle(candidates)
            for foot in candidates:
                # Repair source's linear-index/footprint-index mixup for beams 3/5.
                if method==4 and row in (2,4) and beams>=5:
                    other=4 if row==2 else 2
                    other_foot=int(flat[col*beams+other])
                    if other_foot in centers:
                        sep=math.degrees(angle_between(ecef(centers[foot])-origin,ecef(centers[other_foot])-origin))
                        if sep<isolation_deg:
                            continue
                if foot in flat[col*beams:(col+1)*beams]:
                    continue
                flat[pos]=foot
                break
    else:
        raise ValueError('BH_Method 必须为 1–5')
    return flat.reshape(out.shape,order='F')
