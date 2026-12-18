from pathlib import Path

import cv2

import numpy as np



# 根据脚本位置找项目目录，不依赖PyCharm设置的工作目录。

ROOT = Path(__file__).resolve().parent.parent

INPUTS = ROOT / 'inputs'

RESULTS = ROOT / 'results'





def configure_output(exercise):

    """各题显式选择输出文件夹，重复运行覆盖同名结果，不产生多份副本。"""

    global RESULTS

    if exercise not in ('ex1a','ex1b','ex1c','ex1d','ex2a','ex2b','ex2c','ex2d','ex3a','ex3b','ex4a','ex4b'):

        raise ValueError('Unknown exercise: ' + exercise)

    RESULTS = ROOT / 'results' / exercise

    RESULTS.mkdir(parents=True, exist_ok=True)

    return RESULTS







def read_image(name, flags=cv2.IMREAD_COLOR):

    path = INPUTS / name

    if not path.is_file() or path.stat().st_size == 0:

        raise FileNotFoundError('Missing input: {}'.format(path))

    # 先读字节再解码，避免中文路径导致直接读取失败；flags=0时读灰度图。

    image = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), flags)

    if image is None:

        raise ValueError('Cannot decode image: {}'.format(path))

    return image





def save_image(name, image):

    path = RESULTS / name

    ok, data = cv2.imencode(path.suffix, image)

    if not ok:

        raise IOError('Cannot encode {}'.format(path))

    data.tofile(str(path))





def read_video(name='ebu6506_hand.mp4'):

    path = INPUTS / name

    if not path.is_file() or path.stat().st_size == 0:

        raise FileNotFoundError('Missing real video: {} (.txt is only a placeholder)'.format(path))

    cap = cv2.VideoCapture(str(path))

    frames = []

    try:

        # 90帧按30 fps写出，对应3秒；只截取源视频前90帧，不做帧率重采样。

        for _ in range(90):

            ok, frame = cap.read()

            if not ok:

                raise ValueError('Video must contain at least 90 readable frames')

            # OpenCV的尺寸参数是(宽, 高)，数组shape的前两维则是(高, 宽)。

            frames.append(cv2.resize(frame, (360, 640)))

    finally:

        cap.release()

    return frames





def save_video(name, frames):

    h, w = frames[0].shape[:2]

    out = cv2.VideoWriter(str(RESULTS / name), cv2.VideoWriter_fourcc(*'mp4v'), 30, (w, h))

    if not out.isOpened():

        raise IOError('Cannot open video writer: {}'.format(name))

    try:

        for frame in frames:

            out.write(frame)

    finally:

        # 释放writer时才会完成视频封装，之后才能正确读取并截图。

        out.release()





# 截图函数由ex1a、ex1b、ex3a的主程序明确调用。

def export_video_results(name, prefix, frame_numbers):

    """从已经写好的输出视频提取指定帧，只保存单帧PNG，不额外生成拼图。"""

    requested = tuple(frame_numbers)

    if not requested or any(n < 1 for n in requested):

        raise ValueError('Frame numbers must be positive and one-based')

    capture = cv2.VideoCapture(str(RESULTS / name))

    saved = []

    try:

        # 顺序读取避免压缩视频随机定位导致帧号偏差。

        for number in range(1, max(requested) + 1):

            ok, frame = capture.read()

            if not ok:

                raise ValueError('Cannot read frame {} from {}'.format(number, name))

            if number in requested:

                filename = '{}_frame_{:03d}.png'.format(prefix, number)

                save_image(filename, frame)

                saved.append(filename)

    finally:

        capture.release()

    print('Saved screenshots in {}: {}'.format(RESULTS, ', '.join(saved)))

