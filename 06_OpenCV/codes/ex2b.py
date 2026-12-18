import cv2

import numpy as np

from coursework_io import INPUTS, read_image, save_image



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex2b')





def draw_lines(image):

    # Canny用梯度和非极大值抑制找边缘；弱边缘需连接到强边缘才保留。

    # 50与150分别是低、高阈值。

    edges = cv2.Canny(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), 50, 150)

    # 霍夫投票使用rho=x*cos(theta)+y*sin(theta)，直线对应参数空间的峰值。

    # rho步长1像素、theta步长1度；threshold是投票阈值。

    # minLineLength限制最短线段，maxLineGap允许连接线段中的小间隙。

    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=80,

                            minLineLength=50, maxLineGap=10)

    result = image.copy()

    if lines is not None:

        for x1, y1, x2, y2 in lines[:, 0]:

            cv2.line(result, (x1, y1), (x2, y2), (0, 0, 255), 2)

    return result







if __name__ == '__main__':

    save_image('ex2b_building_hough.jpg', draw_lines(read_image('building.jpg')))

    if (INPUTS / 'YOUR_OWN.jpg').is_file():

        save_image('YOUR_OWN_hough.jpg', draw_lines(read_image('YOUR_OWN.jpg')))

    else:

        print('Required personal example missing: inputs/YOUR_OWN.jpg')