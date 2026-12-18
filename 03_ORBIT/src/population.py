"""Reproducible spherical population models, independent of protocol RNG."""
import math
import bootstrap
import numpy as np

RADIUS_KM=6371.393

def generate(region,density,distribution,seed,fixed=True,limit=500):
    (west,east),(south,north)=region
    if not math.isfinite(density) or density<0:
        raise ValueError('人口密度必须为有限非负值')
    area=RADIUS_KM**2*math.radians(east-west)*(math.sin(math.radians(north))-math.sin(math.radians(south)))
    globe=4*math.pi*RADIUS_KM**2
    if density>5_000_000/globe:
        raise ValueError('全球期望人数超过500万，请降低密度')
    rng=np.random.default_rng(seed)
    expected=area*density
    if distribution=='Uniform':
        # Exact thinning of the fixed global population; Poisson thinning
        # instead when variable global population is requested.
        count=int(rng.binomial(math.floor(globe*density+.5),area/globe) if fixed else rng.poisson(expected))
        if count>limit:
            raise ValueError(f'密度场景生成{count}人，超过当前{limit}人容量；请缩小区域或降低密度（区域面积{area:.0f} km²，期望{expected:.1f}人）')
        lon=rng.uniform(west,east,count)
        lat=np.degrees(np.arcsin(rng.uniform(math.sin(math.radians(south)),math.sin(math.radians(north)),count)))
        positions=np.column_stack((lon,lat)).tolist()
        global_count=None
    elif distribution=='Cluster':
        global_count=math.floor(globe*density+.5) if fixed else int(rng.poisson(globe*density))
        if global_count>5_000_000:
            raise ValueError('聚簇全球人数超过500万，请降低密度')
        centers=np.column_stack((rng.uniform(-180,180,1000),rng.uniform(-90,90,1000)))
        # Nonnegative counts with exact total: avoids original negative draws
        # and unfilled [0,0] rows. Spread is the original two degrees.
        counts=rng.multinomial(global_count,np.full(1000,.001))
        positions=[]
        for center,n in zip(centers,counts):
            points=np.clip(rng.normal(center,2,(n,2)),[-180,-90],[180,90])
            mask=(points[:,0]>=west)&(points[:,0]<=east)&(points[:,1]>=south)&(points[:,1]<=north)
            positions.extend(points[mask].tolist())
            if len(positions)>limit:
                raise ValueError(f'聚簇场景区域用户超过当前{limit}人容量，请缩小区域或降低密度')
    else:
        raise ValueError('未知用户分布')
    if not positions:
        raise ValueError('本次密度场景未生成区域用户，请扩大区域、增加密度或更换种子')
    return positions,{'mode':'density','areaKm2':area,'densityPerKm2':density,'expectedUniformUsers':expected,
                     'actualUsers':len(positions),'fixedGlobalCount':bool(fixed),'globalClusterUsers':global_count,
                     'generator':'numpy.default_rng','seed':seed}
