"""用于共青团站 4K 序列的相邻帧降噪，输入和输出均为 8 位 BGR。"""
import cv2
import numpy as np


def read(path):
    image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape != (2160, 3840, 3):
        raise ValueError(path)
    return image


def gray(image):
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)


def pixel_grid(width, height):
    return np.dstack(np.meshgrid(np.arange(width), np.arange(height))).astype(np.float32)


def edge_protection(center):
    """3×3 RGB 极差达到 24 的位置及相邻一圈不改，极差 6～24 线性过渡。"""
    local = cv2.morphologyEx(center, cv2.MORPH_GRADIENT, None)
    maximum = np.maximum.reduce(cv2.split(local))
    halo = cv2.dilate(maximum, None)
    return np.clip((24 - halo.astype(np.float32)) / 18, 0, 1)


def blend(previous, center, following, edge_weight=None):
    """双向光流互检，邻帧反投影越界或颜色分歧较大时回退到中心帧。"""
    height, width = center.shape[:2]
    small = (width // 3, height // 3)
    grid = pixel_grid(*small)
    full_grid = pixel_grid(width, height)
    engine = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    target = cv2.resize(gray(center), small, interpolation=cv2.INTER_AREA)
    total = center.astype(np.float32)
    weights = np.ones((height, width), np.float32)
    if edge_weight is None:
        edge_weight = edge_protection(center)
    for neighbor in (previous, following):
        source = cv2.resize(gray(neighbor), small, interpolation=cv2.INTER_AREA)
        forward = engine.calc(target, source, None)
        backward = engine.calc(source, target, None)
        inverse = cv2.remap(backward, grid + forward, None, cv2.INTER_LINEAR)
        mismatch = np.linalg.norm(forward + inverse, axis=2)
        confidence = np.clip(1.0 - mismatch / 0.9, 0, 1)
        coords = full_grid + 3 * cv2.resize(forward, (width, height))
        aligned = cv2.remap(neighbor, coords, None, cv2.INTER_LINEAR)
        valid = cv2.inRange(coords, (1, 1), (width - 2, height - 2))
        diff = gray(cv2.absdiff(aligned, center))
        # 吊灯高光、遮挡轮廓及柱头细线优先保留中心帧。
        weight = cv2.resize(confidence, (width, height))
        weight *= np.clip((26 - diff.astype(np.float32)) / 18, 0, 1)
        weight *= edge_weight
        weight[valid == 0] = 0
        weights += weight
        total += aligned * weight[:, :, None]
    return cv2.convertScaleAbs(total / weights[:, :, None])
