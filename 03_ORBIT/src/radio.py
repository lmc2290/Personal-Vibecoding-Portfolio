"""Source-traced scalar models; units are explicit at public boundaries."""
import bisect
import math

DL_THRESHOLDS = [-6.8,-6.4,-6,-5.6,-5.3,-4.8,-4.6,-3,-2.1,-.9,1,1.9,2.3,3,3.7,4.9,5.4,6.1,6.9,7.7,8.8,9.3,10.1,11.1,12.4,15.1,16.4,17.3,18.7]
DL_SE = [.0586,.0781,.0977,.125,.1523,.1934,.2344,.3066,.377,.4902,.6016,.7402,.877,1.0273,1.1758,1.3281,1.4766,1.6953,1.9141,2.1602,2.4063,2.5703,2.7305,3.0156,3.3125,3.6094,3.9023,4.2129,4.5234]
UL_THRESHOLDS = [-7.3,-6.9,-6.6,-5.9,-5.3,-4.9,-4.6,-3,-2.1,-.9,1,1.9,2.3,3,3.7,4.3,5.4,6.3,7,8.1,9.05,9.7,10.3,11.1,12,12.7,15.1,16.4]
UL_SE = [.5086,.0781,.0977,.125,.1523,.1934,.2344,.3066,.377,.4902,.6016,.7402,.877,1.0273,1.1758,1.3262,1.4766,1.6953,1.9141,2.1602,2.4063,2.5703,2.7305,3.0156,3.2109,3.4102,3.6094,3.9023]

def spectral_efficiency(snr_db, down=True):
    """Faithfully preserves original SINR2SE ceiling-index selection, including UL first entry."""
    thresholds, values = (DL_THRESHOLDS, DL_SE) if down else (UL_THRESHOLDS, UL_SE)
    return values[min(bisect.bisect_left(thresholds, snr_db), len(values)-1)]

def useful_fraction(nrb, down=True, period_s=.08):
    """Exact algebra from app/+tools/getRealPro.m, no silent clipping."""
    if nrb <= 0 or period_s <= 0:
        raise ValueError('NRB and period must be positive')
    slots = period_s/.000125
    total = slots*nrb*12*12
    dmrs = slots*nrb*6*3
    if down:
        overhead = dmrs + 20*12*7.5*16 + 2*48*12*8.5 + nrb*3*2 + slots*nrb*12*2
    else:
        overhead = dmrs + nrb*6*2 + 6*12*10.5 + slots*12*10.5
    return 1-overhead/total

def satellite_parameters(elevation_deg):
    """Original linkBudget.m interp1 linear+extrap."""
    if elevation_deg <= 45:
        f=(elevation_deg-20)/25
        return 34+f, -4+f
    f=(elevation_deg-45)/30
    return 35+3*f, -3+3*f

def fspl(distance_km, frequency_ghz):
    return 20*math.log10(4*math.pi*distance_km*1000*frequency_ghz*1e9/3e8)

def joint_budget(distance_km, elevation_deg, down_ghz, up_ghz, gt_dbk=12, user_eirp_dbw=46, bandwidth_mhz=200):
    eirp, gt = satellite_parameters(elevation_deg)
    noise = 10*math.log10(1.38e-23*bandwidth_mhz*1e6)
    return (eirp+gt_dbk-noise-fspl(distance_km, down_ghz),
            user_eirp_dbw+gt-noise-fspl(distance_km, up_ghz))
