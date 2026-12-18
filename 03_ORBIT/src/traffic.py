"""Packet models use bytes and integer milliseconds, matching source conventions."""
import math

def poisson(lam,rng):
    # All original packet Poisson calls use lambda=10.
    p=1.0
    threshold=math.exp(-lam)
    k=0
    while p>threshold:
        k+=1
        p*=rng.random()
    return k-1

def pareto(shape,minimum,maximum,rng):
    while True:
        n=math.floor(minimum*(1-rng.random())**(-1/shape)+.5)
        if n<=maximum:
            return n

def packets(kind,duration_ms,rng):
    duration=math.floor(duration_ms+.5)
    out=[0]*duration
    if kind=='VoIP':
        start=rng.randint(1,20)
        for t in range(start,duration+1,20):
            out[t-1]=160
    elif kind=='FTP':
        size=576 if rng.random()<=.24 else 1500
        start=rng.randint(1,10)
        intervals=[max(1,poisson(10,rng)) for _ in range(duration)]
        t=start
        while t<=duration:
            out[t-1]=size
            t+=intervals[t-1]
    elif kind=='Stream':
        starts=[frame*100+pareto(1.2,2.5,12.5,rng) for frame in range(math.ceil(duration/100))]
        for frame,t in enumerate(starts):
            remaining=8
            for k in range(frame*100+1,min(duration,(frame+1)*100)+1):
                if k==t and remaining:
                    out[k-1]=pareto(1.2,40,250,rng)
                    t+=pareto(1.2,2.5,12.5,rng)
                    remaining-=1
    else:
        raise ValueError('未知业务模型：'+kind)
    return out

def cycle_arrivals(kind,duration_ms,cycle_ms,rng,expectation_bits=None):
    raw=packets(kind,duration_ms,rng)
    size=int(round(cycle_ms))
    arrivals=[sum(raw[t:t+size])*8 for t in range(0,len(raw),size)]
    nonzero=[v for v in arrivals if v>0]
    if expectation_bits is not None and nonzero:
        scale=expectation_bits/(sum(nonzero)/len(nonzero))
        arrivals=[v*scale for v in arrivals]
    return arrivals
