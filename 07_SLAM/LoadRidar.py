import json
from Slam import MySlam, MyLidar
with open("迷宫/迷宫/ridar_20250704_100633.json", "r") as f:
    data = json.load(f)

slam = MySlam(MyLidar(),800,16)
for i in data:
    slam.set_pose(i[0],i[1],i[2])
    slam.update(i[3])

mapbytes = bytearray(800*800)
slam.getmap(mapbytes)

import cv2
import numpy as np  
map_array = np.frombuffer(mapbytes, dtype=np.uint8).reshape((800, 800))

cv2.imshow("SLAM Map", map_array)
while True:
    key = cv2.waitKey(0)  # 等待按键，单位是毫秒，0 表示无限等待
    if key == ord('q'):
        break
cv2.destroyAllWindows()