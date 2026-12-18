import cv2

from coursework_io import INPUTS, read_image, save_image



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex3b')





def detect(image):

    # HOG统计局部梯度方向，并在block内归一化，描述轮廓且减弱整体亮度变化的影响。

    hog = cv2.HOGDescriptor()

    # 加载OpenCV已有的行人SVM权重；此处执行检测，不是在街景图片上重新训练。

    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    # 多尺度扫描允许检测不同大小的行人；检测框仍可能包含误检。

    # winStride是滑窗步长，padding是边缘填充，scale是图像金字塔相邻层缩放比例。

    # weights是检测得分，不应直接当作校准后的概率。

    rects, weights = hog.detectMultiScale(image, winStride=(8, 8), padding=(8, 8), scale=1.05)

    result = image.copy()

    for x, y, w, h in rects:

        cv2.rectangle(result, (x, y), (x+w, y+h), (0, 255, 0), 2)

    print('Pedestrians detected: {}'.format(len(rects)))

    return result





if __name__ == '__main__':

    result = detect(read_image('street_scene.jpg'))

    save_image('ex3d_pedestrian_detected.jpg', result)  # Report filename

    if (INPUTS / 'YOUR_OWN.jpg').is_file():

        save_image('YOUR_OWN_detection.jpg', detect(read_image('YOUR_OWN.jpg')))

    else:

        print('Personal example missing: inputs/YOUR_OWN.jpg')

