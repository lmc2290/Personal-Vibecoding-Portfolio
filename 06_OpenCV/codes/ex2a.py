import cv2

import numpy as np

from coursework_io import read_image, save_image



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex2a')





def stitch(im1, im2, affine):

    h1, w1 = im1.shape[:2]

    h2, w2 = im2.shape[:2]

    # 变换四个角点确定画布范围，避免warpAffine把超出原图尺寸的部分裁掉。

    corners = np.float64([[0, 0], [w2, 0], [w2, h2], [0, h2]])

    moved = corners @ affine[:, :2].T + affine[:, 2]

    all_points = np.vstack((moved, [[0, 0], [w1, h1]]))

    low = np.floor(all_points.min(axis=0)).astype(int)

    high = np.ceil(all_points.max(axis=0)).astype(int)

    width, height = high - low

    if width * height > 50000000:

        raise ValueError('Degenerate affine estimate creates an excessive canvas')

    matrix = affine.copy()

    matrix[:, 2] -= low  # 把可能出现的负坐标平移到画布内部。

    warped = cv2.warpAffine(im2, matrix, (int(width), int(height)))

    mask2 = cv2.warpAffine(np.ones((h2, w2), np.uint8), matrix,

                          (int(width), int(height)), flags=cv2.INTER_NEAREST) > 0

    canvas = np.zeros_like(warped)

    mask1 = np.zeros((height, width), dtype=bool)

    x, y = -low

    canvas[y:y + h1, x:x + w1] = im1

    mask1[y:y + h1, x:x + w1] = True

    # 重叠区域取均值；用有效像素掩膜区分黑色像素与画布空白。

    count = mask1.astype(float) + mask2.astype(float)

    merged = (canvas.astype(float) + warped.astype(float)) / np.maximum(count[:, :, None], 1)

    return np.clip(merged, 0, 255).astype(np.uint8)





def main():

    im1, im2 = read_image('Img01.jpg'), read_image('Img02.jpg')

    # SIFT在尺度空间寻找关键点，并以局部梯度生成128维描述子。

    sift = cv2.SIFT_create()

    kp1, des1 = sift.detectAndCompute(cv2.cvtColor(im1, cv2.COLOR_BGR2GRAY), None)

    kp2, des2 = sift.detectAndCompute(cv2.cvtColor(im2, cv2.COLOR_BGR2GRAY), None)

    if des1 is None or des2 is None:

        raise ValueError('Insufficient SIFT features')

    # 每个I1描述子找I2中欧氏距离最近的描述子；匹配中可能有错误对应。

    # 为把I2拼到I1上，求变换时以I2坐标为src、I1坐标为dst。

    matches = cv2.BFMatcher(cv2.NORM_L2).match(des1, des2)

    src = np.float64([kp2[m.trainIdx].pt for m in matches])

    dst = np.float64([kp1[m.queryIdx].pt for m in matches])

    # 每一行[x,y,1]同时求解两个输出坐标的线性方程。

    design = np.column_stack((src, np.ones(len(src))))

    if np.linalg.matrix_rank(design) < 3:

        raise ValueError('Need at least three non-collinear matches')

    # 仿射有6个参数，至少需3对不共线的对应点；最小二乘使用所有匹配。

    affine_ls = np.linalg.lstsq(design, dst, rcond=None)[0].T

    cv2.setRNGSeed(0)

    # RANSAC反复抽样估计模型，以重投影误差<=3像素判断内点，再用内点细化。

    # 错配多时，RANSAC通常比对全部匹配直接最小二乘更稳健。

    affine_ransac, inliers = cv2.estimateAffine2D(

        src, dst, method=cv2.RANSAC, ransacReprojThreshold=3.0,

        maxIters=5000, confidence=0.99, refineIters=10)

    if affine_ransac is None:

        raise ValueError('RANSAC could not estimate an affine transform')

    save_image('ex2a_stitched_noRANSAC.jpg', stitch(im1, im2, affine_ls))

    save_image('ex2a_stitched_RANSAC.jpg', stitch(im1, im2, affine_ransac))

    print('Matches: {}; RANSAC inliers: {}'.format(len(matches), int(inliers.sum())))





if __name__ == '__main__':

    main()

