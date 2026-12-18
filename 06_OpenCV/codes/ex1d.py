import numpy as np

import cv2

from coursework_io import read_image, save_image

import sys

import math



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex1d')







def bilateral_filter_gray(image, kernel_size, sigma_r, sigma_s):

    if kernel_size <= 0 or kernel_size % 2 == 0 or min(sigma_r, sigma_s) <= 0:

        raise ValueError('Use a positive odd kernel size and positive sigmas')

    radius = kernel_size // 2

    # uint8相减可能回绕，例如0-255不会得到-255，因此先转浮点。

    source = image.astype(np.float64)

    h, w = source.shape

    padded = np.pad(source, radius, mode='reflect')

    numerator = np.zeros_like(source)

    denominator = np.zeros_like(source)

    for y in range(kernel_size):

        for x in range(kernel_size):

            neighbour = padded[y:y + h, x:x + w]

            # sigma_s控制空间影响范围；sigma_r控制允许混合的灰度差。

            spatial = ((y - radius) ** 2 + (x - radius) ** 2) / (2 * sigma_s ** 2)

            # 相邻但灰度差大的像素权重较小，因此可减少跨边缘平滑。

            weight = np.exp(-spatial - (neighbour - source) ** 2 / (2 * sigma_r ** 2))

            # 分子累加w*I，分母累加w；灰度权重依赖中心像素，不能共用一个分母。

            numerator += weight * neighbour

            denominator += weight

    # 中心像素与自身距离为0、灰度差为0，权重为1，所以分母不会为0。

    return numerator / denominator





im_gray = read_image('cat.png',0)



result_bf1 = bilateral_filter_gray(im_gray, 11, 30.0, 3.0)

result_bf2 = bilateral_filter_gray(im_gray, 11, 30.0, 30.0)

result_bf3 = bilateral_filter_gray(im_gray, 11, 100.0, 3.0)

result_bf4 = bilateral_filter_gray(im_gray, 11, 100.0, 30.0)

result_bf5 = bilateral_filter_gray(im_gray, 5, 100.0, 30.0)



result_bf1 = np.uint8(result_bf1)

result_bf2 = np.uint8(result_bf2)

result_bf3 = np.uint8(result_bf3)

result_bf4 = np.uint8(result_bf4)

result_bf5 = np.uint8(result_bf5)





save_image('ex1d_bf_11_30_3.jpg', result_bf1)

save_image('ex1d_bf_11_30_30.jpg', result_bf2)

save_image('ex1d_bf_11_100_3.jpg', result_bf3)

save_image('ex1d_bf_11_100_30.jpg', result_bf4)

save_image('ex1d_bf_5_100_30.jpg', result_bf5)



