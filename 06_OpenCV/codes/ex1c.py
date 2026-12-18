import numpy as np

import cv2

from coursework_io import read_image, save_image



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex1c')





def gaussian_filter_gray(image, kernel_size, sigma):

    if kernel_size <= 0 or kernel_size % 2 == 0 or sigma <= 0:

        raise ValueError('Use a positive odd kernel size and positive sigma')

    # 奇数窗口才有唯一中心，坐标范围为[-radius, radius]。

    radius = kernel_size // 2

    axis = np.arange(-radius, radius + 1, dtype=np.float64)

    yy, xx = np.meshgrid(axis, axis, indexing='ij')

    # G(x,y)=exp(-(x²+y²)/(2σ²))；归一化时常数1/(2πσ²)会抵消。

    # 固定窗口下，sigma越大，远离中心的像素参与程度越高。

    weights = np.exp(-(xx ** 2 + yy ** 2) / (2 * sigma ** 2))

    # 核权重之和为1，避免整体亮度被放大或缩小。

    weights /= weights.sum()

    h, w = image.shape

    # 转浮点后再累加，避免uint8溢出；反射填充减少零填充造成的边缘变暗。

    padded = np.pad(image.astype(np.float64), radius, mode='reflect')

    result = np.zeros((h, w), dtype=np.float64)

    for y in range(kernel_size):

        for x in range(kernel_size):

            # 每次切出整幅图对应的一个邻域偏移，同时更新所有像素。

            result += weights[y, x] * padded[y:y + h, x:x + w]

    return result





im_gray = read_image('lena.jpg', 0)

# 用整数索引做最近邻缩放；[:,None]与[None,:]广播组成二维采样网格。

im_gray = im_gray[(np.arange(256) * im_gray.shape[0] // 256)[:, None],

                  (np.arange(256) * im_gray.shape[1] // 256)[None, :]]



result_gf1 = gaussian_filter_gray(im_gray, 5, 1.0)

result_gf2 = gaussian_filter_gray(im_gray, 5, 10.0)

result_gf3 = gaussian_filter_gray(im_gray, 21, 1.0)

result_gf4 = gaussian_filter_gray(im_gray, 21, 10.0)



result_gf1 = np.uint8(result_gf1)

result_gf2 = np.uint8(result_gf2)

result_gf3 = np.uint8(result_gf3)

result_gf4 = np.uint8(result_gf4)



save_image('ex1c_gf_5_1.jpg', result_gf1)

save_image('ex1c_gf_5_10.jpg', result_gf2)

save_image('ex1c_gf_21_1.jpg', result_gf3)

save_image('ex1c_gf_21_10.jpg', result_gf4)

