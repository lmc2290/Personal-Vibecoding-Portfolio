import argparse

import json

import cv2

from coursework_io import INPUTS, read_video, save_video, export_video_results



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex3a')





def track(frames, box):

    x, y, w, h = map(int, box)

    height, width = frames[0].shape[:2]

    if min(x, y) < 0 or min(w, h) <= 0 or x+w > width or y+h > height:

        raise ValueError('ROI must be nonempty and inside the first 360x640 frame')

    # 白纸和黑字的色相不稳定；使用饱和度S与亮度V的二维直方图。

    hsv = cv2.cvtColor(frames[0], cv2.COLOR_BGR2HSV)

    # S、V各分16个区间，得到16×16直方图；区间上界256不包含在内。

    channels, bins, ranges = [1, 2], [16, 16], [0, 256, 0, 256]

    histogram = cv2.calcHist([hsv[y:y+h, x:x+w]], channels, None, bins, ranges)

    # 缩放到0–255便于生成8位反投影图；这里不是把直方图归一化为概率和1。

    cv2.normalize(histogram, histogram, 0, 255, cv2.NORM_MINMAX)

    # 初始直方图在整段视频中固定；Mean-shift仅更新位置，不估计旋转和缩放。

    window = (x, y, w, h)

    # 最多迭代20次，或窗口移动小于设定阈值时停止。

    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 1)

    result = []

    for index, frame in enumerate(frames):

        if index:

            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            # 反投影把每个像素的S/V映射到初始直方图，得到与目标颜色分布的相似度。

            probability = cv2.calcBackProject([hsv], channels, histogram, ranges, 1)

            # 整幅反投影为0时没有可用颜色响应，保留上一帧窗口。

            if probability.any():

                # Mean-shift反复把窗口中心移向窗口内反投影值的加权质心。

                # 只有颜色统计，没有字形/语义识别；相似颜色、遮挡或大位移可能导致漂移。

                _, window = cv2.meanShift(probability, window, criteria)

        x, y, w, h = window

        output = frame.copy()

        cv2.rectangle(output, (x, y), (x+w, y+h), (0, 0, 255), 2)

        result.append(output)

    return result





def main():

    parser = argparse.ArgumentParser()

    parser.add_argument('--paper', nargs=4, type=int)

    parser.add_argument('--id', nargs=4, type=int)

    args = parser.parse_args()

    frames = read_video()

    # 保存的是首帧初始框，不是逐帧答案；更换视频后要重新选择初始框。

    config = INPUTS / 'tracking_rois.json'

    boxes = json.loads(config.read_text()) if config.exists() else {}

    for key, supplied in [('paper', args.paper), ('id', args.id)]:

        if supplied is not None:

            boxes[key] = supplied

        elif key not in boxes:

            title = 'Select {} then ENTER; ESC cancels'.format(key)

            boxes[key] = list(map(int, cv2.selectROI(title, frames[0], False, False)))

            cv2.destroyAllWindows()

        if min(boxes[key][2:]) <= 0:

            raise ValueError('ROI selection cancelled')

        video_name = 'ex3a_meanshift_track_{}.mp4'.format(key)

        save_video(video_name, track(frames, boxes[key]))

        # 两种初始框各输出一段视频和5张指定帧截图。

        export_video_results(video_name, 'ex3a_' + key, [1, 20, 40, 60, 90])

    config.write_text(json.dumps(boxes, indent=2))





if __name__ == '__main__':

    main()



