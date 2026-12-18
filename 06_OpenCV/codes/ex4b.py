import argparse

import pickle

from pathlib import Path

import cv2

import numpy as np

from coursework_io import INPUTS, save_image



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex4b')





def load_data(path):

    if not path.is_file():

        raise FileNotFoundError('Place official CIFAR-10 data_batch_1 at {}.'.format(path))

    with path.open('rb') as stream:

        batch = pickle.load(stream, encoding='bytes')

    data = batch[b'data'][:2200]

    # CIFAR-10原始类别0是airplane；转成二分类后1为飞机、0为其余九类。

    labels = (np.asarray(batch[b'labels'][:2200]) == 0).astype(np.int32)

    if len(data) != 2200:

        raise ValueError('data_batch_1 must contain at least 2200 images')

    # 原始3072维按R、G、B三个平面存储，先恢复(N,3,32,32)，再变为(N,32,32,3)。

    images = data.reshape(-1, 3, 32, 32).transpose(0, 2, 3, 1).copy()

    return images, labels





def features(images, kind):

    if kind == 'RGB':

        # RGB保留像素位置和颜色，32*32*3=3072维；除255把数值缩放到[0,1]。

        return images.reshape(len(images), -1).astype(np.float32) / 255.0

    # 窗口32×32，block16×16，步长8×8，cell8×8，方向分9个bin。

    # 一共3×3个block，每个包含4个cell，所以HOG长度为3*3*4*9=324。

    hog = cv2.HOGDescriptor((32, 32), (16, 16), (8, 8), (8, 8), 9)

    return np.asarray([hog.compute(cv2.cvtColor(im, cv2.COLOR_RGB2GRAY)).ravel()

                       for im in images], dtype=np.float32)





def example_grid(images, labels, prediction, kind, target):

    # 按预测类别选例子，不能只挑预测正确的图片；true标签用于展示误分类。

    indices = np.flatnonzero(prediction == target)[:5]

    canvas = np.full((155, 5 * 150, 3), 255, np.uint8)

    for slot, index in enumerate(indices):

        bgr = cv2.cvtColor(images[index], cv2.COLOR_RGB2BGR)

        x = slot * 150

        canvas[:112, x:x+112] = cv2.resize(bgr, (112, 112), interpolation=cv2.INTER_NEAREST)

        cv2.putText(canvas, '#{} true={}'.format(index + 2001, labels[index]),

                    (x+2, 135), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1)

    if len(indices) < 5:

        print('{}: only {} test predictions for class {}; no fabricated examples'.format(kind, len(indices), target))

    save_image('ex4b_{}_{}.png'.format(kind.lower(), 'airplane' if target else 'not_airplane'), canvas)





def main():

    parser = argparse.ArgumentParser()

    parser.add_argument('--data', type=Path, default=INPUTS / 'cifar-10-batches-py' / 'data_batch_1')

    args = parser.parse_args()

    cv2.setNumThreads(1)  # 限制并行数，减少重复运行的数值差异。

    cv2.setRNGSeed(0)

    images, labels = load_data(args.data)

    y_train, y_test = labels[:2000], labels[2000:2200]

    summary = {}

    for kind in ('RGB', 'HOG'):

        values = features(images, kind)

        train, test = values[:2000], values[2000:2200]

        # 均值和标准差只从训练集估计；测试集使用相同参数，避免数据泄漏。

        mean, std = train.mean(axis=0), train.std(axis=0)

        std[std < 1e-6] = 1  # 常量特征不做缩放，避免除以接近0的数。

        train = np.ascontiguousarray((train - mean) / std, dtype=np.float32)

        test = np.ascontiguousarray((test - mean) / std, dtype=np.float32)

        svm = cv2.ml.SVM_create()

        svm.setType(cv2.ml.SVM_C_SVC)

        svm.setKernel(cv2.ml.SVM_LINEAR)

        # 线性SVM学习w·x+b；C越大，训练误分类的惩罚通常越重。

        svm.setC(0.01)

        # 飞机是少数类；n/(2*n_class)提高少数类误分类的相对代价，只使用训练标签计数。

        counts = np.bincount(y_train, minlength=2)

        svm.setClassWeights((len(y_train) / (2.0 * counts)).astype(np.float32))

        svm.setTermCriteria((cv2.TERM_CRITERIA_MAX_ITER | cv2.TERM_CRITERIA_EPS, 10000, 1e-6))

        svm.train(train, cv2.ml.ROW_SAMPLE, y_train)

        prediction = svm.predict(test)[1].ravel().astype(int)

        # TP为飞机判对，FP为其他类误判飞机，FN为漏掉飞机。

        # precision=TP/(TP+FP)，recall=TP/(TP+FN)，accuracy=(TP+TN)/总数。

        tp = int(np.sum((prediction == 1) & (y_test == 1)))

        tn = int(np.sum((prediction == 0) & (y_test == 0)))

        fp = int(np.sum((prediction == 1) & (y_test == 0)))

        fn = int(np.sum((prediction == 0) & (y_test == 1)))

        # 非飞机占多数，需同时看precision/recall，不能仅凭accuracy评价效果。

        summary[kind] = {'accuracy_percent': 100 * float(np.mean(prediction == y_test)),

                         'precision': tp / max(tp+fp, 1), 'recall': tp / max(tp+fn, 1),

                         'confusion_matrix_true_rows_pred_columns': [[tn, fp], [fn, tp]],

                         'train_size': 2000, 'test_size': 200, 'C': 0.01,

                         'majority_baseline_percent': 100 * float(np.mean(y_test == 0))}

        for target in (1, 0):

            example_grid(images[2000:2200], y_test, prediction, kind, target)

        print(kind, summary[kind])

    # 结果表只保存一张PNG；完整指标同时打印在运行窗口。

    table = np.full((220, 1000, 3), 255, np.uint8)

    columns = [15, 170, 430, 650]

    for x, title in zip(columns, ['Feature', 'Accuracy (%)', 'Precision', 'Recall']):

        cv2.putText(table, title, (x, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    for row, (kind, metrics) in enumerate(summary.items()):

        values = [kind, '{:.1f}'.format(metrics['accuracy_percent']),

                  '{:.3f}'.format(metrics['precision']), '{:.3f}'.format(metrics['recall'])]

        for x, value in zip(columns, values):

            cv2.putText(table, value, (x, 90 + row*48), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1)

    cv2.putText(table, 'Airplane = positive; test images = 200; always-negative baseline = 91.5%',

                (15, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

    save_image('ex4b_classification_results.png', table)





if __name__ == '__main__':

    main()

