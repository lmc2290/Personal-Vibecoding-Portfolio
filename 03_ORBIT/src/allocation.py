"""Source BP_Average scalar allocation; zero-sized groups handled explicitly."""
import math

def allocate(users,bandwidth_hz,down_center_hz,up_center_hz,power_ratio=5.5,edge_power=False):
    if not users:
        return {}
    total=132 if bandwidth_hz==200e6 else 264
    pa=[u for u in users if u['isVSAT']]
    phased=[u for u in users if not u['isVSAT']]
    phase_rb=math.ceil(len(phased)/len(users)*total/power_ratio)
    if phase_rb%2:
        phase_rb=phase_rb-1 if phase_rb>1 else phase_rb+1
    pa_rb=total-phase_rb*power_ratio
    if pa_rb<0:
        raise ValueError('终端功率系数导致负 RB 资源')
    result={}
    start_dl=down_center_hz-bandwidth_hz/2
    start_ul=up_center_hz-bandwidth_hz/2
    for group,pool,phase in ((pa,pa_rb,False),(phased,phase_rb,True)):
        if not group:
            continue
        base=math.floor(pool/len(group))
        left=pool-base*len(group)
        for i,u in enumerate(group,1):
            nrb=base+(1 if i<=left else 0)
            bw=nrb*1.44e6
            up_bw=bw*(power_ratio if phase else 1)
            power=nrb/total*(power_ratio if phase else 1)
            result[u['id']]={'nrb':nrb,'band':[start_dl,start_dl+bw],'upBand':[start_ul,start_ul+up_bw],
                             'bandwidth':bw,'upBandwidth':up_bw,'power':power}
            start_dl+=bw
            start_ul+=up_bw
    if edge_power:
        edge=[u for u in users if u.get('edge',False)]
        center=[u for u in users if not u.get('edge',False)]
        edge_sum=sum(result[u['id']]['power'] for u in edge)
        if edge and center and 1.1*edge_sum<1:
            for u in edge:
                result[u['id']]['power']*=1.1
            for u in center:
                result[u['id']]['power']*=(1-1.1*edge_sum)/(1-edge_sum)
    return result
