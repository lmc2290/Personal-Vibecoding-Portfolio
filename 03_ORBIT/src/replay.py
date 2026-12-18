from server import validate, simulate
import csv,sys
cfg=dict(satellites=96,planes=8,altitude=1200,inclination=55,users=50,lonMin=-15,lonMax=15,latMin=-10,latMax=10,duration=300,step=30,elevation=40,frequency=19.45,bandwidth=200,eirp=38,gt=12,threshold=-6.8,seed=7)
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['time_s','coverage_pct','connected_users'])
for x in simulate(validate(cfg))['frames']:
    out.writerow([x['time'],format(x['coverage'],'.2f'),x['connected']])
