"""Explicit random-access state and traceable collision/backoff handling."""

from collections import Counter

import math



BACKOFF=[0,0,0,0,1,1,2,3,4,6,8,12,24,48]



def preamble_round(users,rng,fdm=4,preambles=8,ro=2,max_attempts=4,choices=None):

    if fdm<1 or ro<1 or preambles<ro or preambles%ro:

        raise ValueError('PRACH 资源配置不合法')

    attempts=[]

    for u in users:

        if u.get('backoff',0)>0:

            u['backoff']-=1

            continue

        choice=choices[u['id']] if choices is not None else (rng.randrange(ro),rng.randrange(fdm),rng.randrange(preambles//ro))

        attempts.append((u,tuple(choice)))

    counts=Counter(key for _,key in attempts)

    success=[]

    failed=[]

    collisions=[]

    for u,key in attempts:

        u['attempts']=u.get('attempts',0)+1

        if counts[key]==1:

            success.append(u['id'])

        else:

            collisions.append(u['id'])

            if u['attempts']>=max_attempts:

                failed.append(u['id'])

            maximum=rng.choice(BACKOFF)

            u['backoff']=rng.randint(1,maximum) if maximum else 0

    return {'success':success,'failed':failed,'collisions':collisions,'attempts':len(attempts)}



def dci_capacity(bandwidth_hz,symbols,ratios,aggregation,slot_duration_s=.005):

    nrb=264 if bandwidth_hz==400e6 else 132 if bandwidth_hz==200e6 else None

    if nrb is None:

        raise ValueError('原 PDCCH 只定义 200/400 MHz')

    rate=sum(a*b for a,b in zip(ratios,(.6,.7,.8,.9,1)))

    cce=rate*nrb*symbols/6

    return int(cce/aggregation)*8*slot_duration_s*1000



def pci_scheme2(planes,per_plane,beams=7):

    unit=[[0,1,2],[13,14,3],[26,12,25]]

    step=[[24,48,48],[48,48,12],[48,24,48]]

    x=(per_plane+2)//3

    signal=[]

    for plane in range(planes):

        for slot in range(per_plane):

            row,col=plane%3,slot%3

            signal.append((unit[row][col]+step[row][col]*(slot//3+x*(plane//3)))%1008)

    return signal,[[(v+12*(b+1))%1008 for b in range(beams)] for v in signal]





def pci_scheme1(planes, per_plane, rng, polar=False, first_choices=None, last_choices=None, repair=False):

    """Port getPCI1.m for one constellation component, in plane-major order.



    Optional one-based choices permit reference comparisons without assuming

    Python and MATLAB have the same random stream. The source polar component

    searches only two candidates on interior planes and leaves six traffic

    columns zero. Both behaviors are retained here.

    """

    if planes < 2 or per_plane < 1:

        raise ValueError('PCI方案1需要至少两个轨道面，每面至少一颗卫星')

    elevation = math.radians(40.46 if not polar and planes*per_plane == 1800 else 20)

    alpha = math.acos(6371.393e3*math.cos(elevation)/(6371.393e3+1150e3))-elevation

    groups_count = math.ceil(per_plane*alpha/math.pi)

    extra = math.ceil(per_plane/groups_count)

    remainder = per_plane % groups_count

    groups = [0]*per_plane

    low, high = per_plane//extra, math.ceil(per_plane/extra)

    for g in range(1, remainder+1):

        if per_plane % extra == 0:

            positions = [high*i+g-1 for i in range(extra)]

        else:

            x = extra*high-per_plane

            y = per_plane-extra*low

            positions = [g-1+i*low for i in range(x+1)]

            positions += [g-1+x*low+j*high for j in range(1,y)]

        for i in positions:

            groups[i] = g

    remaining = iter((list(range(remainder+1,groups_count+1))*per_plane))

    groups = [g or next(remaining) for g in groups]

    candidates = [[(8*groups_count*p+8*(g-1)+j)%1008 for j in range(8)]

                  for p in range(planes) for g in groups]

    signal = [0]*(planes*per_plane)

    width = 2 if polar and not repair else 8

    for i in range(per_plane):

        choice = first_choices[i] if first_choices is not None else rng.randint(1,width)

        if choice not in range(1,width+1):

            raise ValueError('初始PCI选择越界')

        signal[i] = candidates[i][choice-1]

    def compatible(a,b):

        return a%3 != b%3 and a%4 != b%4

    for p in range(1,planes-1):

        for i in range(per_plane):

            idx=p*per_plane+i

            for value in candidates[idx][:width]:

                if compatible(signal[idx-per_plane],value):

                    signal[idx]=value

                    break

    for i in range(per_plane):

        idx=(planes-1)*per_plane+i

        choice = last_choices[i] if last_choices is not None else rng.randint(1,8)

        if choice not in range(1,9):

            raise ValueError('末轨PCI选择越界')

        signal[idx]=candidates[idx][choice-1]

        for value in candidates[idx]:

            if compatible(signal[idx-per_plane],value) and compatible(signal[i],value):

                signal[idx]=value

                break

    if repair:

        # Greedy last-plane selection may have no candidate compatible with

        # both neighbors. Dynamic programming solves the entire closed ring.

        for slot in range(per_plane):

            preferred=signal[slot]

            solution=None

            for first in [preferred]+[v for v in candidates[slot] if v!=preferred]:

                paths={first:[first]}

                for plane in range(1,planes):

                    next_paths={}

                    for value in candidates[plane*per_plane+slot]:

                        for previous,path in paths.items():

                            if compatible(previous,value):

                                next_paths[value]=path+[value]

                                break

                    paths=next_paths

                solution=next((path for last,path in paths.items() if compatible(last,first)),None)

                if solution is not None:

                    break

            if solution is None:

                raise ValueError('PCI轨道闭环分配不存在兼容解')

            for plane,value in enumerate(solution):

                signal[plane*per_plane+slot]=value

    traffic = [[(v+12*(b+1))%1008 if repair or not polar or b==0 else 0 for b in range(7)] for v in signal]

    return signal,traffic



def ssb_scheme(planes,per_plane,polar_planes=6,polar_per_plane=10,multiple=True):

    if not multiple:

        return [0]*(planes*per_plane),[0]*(polar_planes*polar_per_plane)

    return ([1 if p<planes/2 else 2 for p in range(planes) for _ in range(per_plane)],

            [3 if p<polar_planes/2 else 4 for p in range(polar_planes) for _ in range(polar_per_plane)])

