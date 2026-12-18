"""
Simulation Tkinter Module

This module implements a complete SLAM-based autonomous exploration and navigation
system with Tkinter GUI. It includes frontier exploration, A* path planning, and 
DWA local navigation.
"""

import math
import random
import time
import threading
import platform
import heapq
from collections import deque
import tkinter as tk
from tkinter import ttk

import numpy as np
import cv2
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from PIL import Image, ImageTk
from scipy.ndimage import gaussian_filter, sobel
from skimage import morphology, measure

from Maze import Maze
from Robot import Robot
from Slam import MySlam, MyLidar

# Try different Canny import methods
try:
    from skimage.filters import canny
except ImportError:
    try:
        from skimage.feature import canny
    except ImportError:
        # If scikit-image's Canny is not available, use OpenCV's Canny
        def canny(image, sigma=1.0, low_threshold=0.1, high_threshold=0.3):
            """
            Canny edge detection fallback using OpenCV.
            
            Args:
                image: Input image (0-1 range)
                sigma: Gaussian smoothing parameter
                low_threshold: Low threshold for edge detection
                high_threshold: High threshold for edge detection
                
            Returns:
                Boolean array of detected edges
            """
            # Convert image to 0-255 range
            image_uint8 = (image * 255).astype('uint8')
            # Use OpenCV's Canny
            edges = cv2.Canny(image_uint8, int(low_threshold * 255), 
                            int(high_threshold * 255))
            # Convert back to boolean array
            return edges > 0

# Set matplotlib to support better rendering
matplotlib.use('TkAgg')

# Configure Chinese font support based on operating system
system = platform.system()
if system == "Windows":
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 
                                        'Arial Unicode MS']
elif system == "Darwin":  # macOS
    plt.rcParams['font.sans-serif'] = ['PingFang SC', 'Arial Unicode MS', 
                                        'Heiti SC']
else:  # Linux
    plt.rcParams['font.sans-serif'] = ['WenQuanYi Micro Hei', 'DejaVu Sans', 
                                        'Liberation Sans']

plt.rcParams['axes.unicode_minus'] = False

# Configure matplotlib style - use more compatible settings
matplotlib.rcParams['figure.facecolor'] = 'white'
matplotlib.rcParams['axes.facecolor'] = 'white'
matplotlib.rcParams['savefig.facecolor'] = 'white'
matplotlib.rcParams['axes.edgecolor'] = 'black'
matplotlib.rcParams['axes.linewidth'] = 0.8
matplotlib.rcParams['grid.color'] = 'gray'
matplotlib.rcParams['grid.alpha'] = 0.3
matplotlib.rcParams['text.color'] = 'black'
matplotlib.rcParams['axes.labelcolor'] = 'black'
matplotlib.rcParams['axes.titlecolor'] = 'black'
matplotlib.rcParams['xtick.color'] = 'black'
matplotlib.rcParams['ytick.color'] = 'black'


class FrontierExplorer:
    """
    Frontier-based exploration algorithm.
    
    This class implements frontier detection and selection for autonomous
    exploration in SLAM-generated maps.
    
    Attributes:
        map_size_pixels (int): Size of the map in pixels
        map_size_meters (int): Size of the map in meters
        downsample_size (int): Size for downsampled map processing
        scale_factor (float): Scaling factor between full and downsampled map
        frontier_points (list): List of detected frontier points
        current_target (tuple): Currently selected target point
        target_threshold (float): Distance threshold for reaching target
        min_frontier_score (float): Minimum score for valid frontier
        max_frontier_points (int): Maximum number of frontier points to track
    """
    
    def __init__(self, map_size_pixels=400, map_size_meters=5, downsample_size=100):
        """
        Initialize the frontier explorer.
        
        Args:
            map_size_pixels (int): Size of the map in pixels (default: 400)
            map_size_meters (int): Size of the map in meters (default: 5)
            downsample_size (int): Size for processing (default: 100)
        """
        self.map_size_pixels = map_size_pixels
        self.map_size_meters = map_size_meters
        self.downsample_size = downsample_size
        self.scale_factor = downsample_size / map_size_pixels
        
        # Target point related
        self.frontier_points = []
        self.current_target = None
        self.target_threshold = 0.3  # Threshold for reaching target (meters)
        
        # Frontier detection parameters
        self.min_frontier_score = 5.0  # Minimum frontier score
        self.max_frontier_points = 8   # Maximum number of frontier points
        
    def preprocess_map(self, mapbytes):
        """
        Preprocess SLAM map for frontier detection.
        
        Args:
            mapbytes: Raw SLAM map bytes
            
        Returns:
            np.ndarray: Processed and normalized map (0-1 range)
        """
        # Convert to numpy array
        map_array = np.array(mapbytes, dtype=np.uint8)
        map_image = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
        
        # Downsample image
        small_map = cv2.resize(map_image, (self.downsample_size, self.downsample_size))
        
        # Gaussian filtering for noise reduction
        small_map = gaussian_filter(small_map.astype(np.float32), sigma=1.0)
        
        # Normalize to 0-1 range
        small_map = (small_map - small_map.min()) / (small_map.max() - small_map.min() + 1e-8)
        
        return small_map
    
    def detect_frontiers(self, processed_map):
        """检测边界点（灰色和白色的交界处）"""
        frontiers = []
        h, w = processed_map.shape
        
        # 改进的边界检测：直接在原始分辨率地图上检测
        # 将100x100的处理结果放大回400x400进行精确检测
        
        # 使用形态学梯度检测边界
        kernel = morphology.disk(1)
        gradient = morphology.gradient(processed_map, kernel)
        
        # 找到梯度较大的区域（边界候选）
        threshold = np.percentile(gradient, 85)  # 取85%分位数作为阈值
        boundary_candidates = gradient > threshold
        
        # 在边界候选点中寻找真正的边界点
        frontier_mask = np.zeros_like(processed_map, dtype=bool)
        
        for i in range(2, h-2):
            for j in range(2, w-2):
                if boundary_candidates[i, j]:
                    # 检查3x3邻域
                    neighborhood = processed_map[i-1:i+2, j-1:j+2]
                    
                    # 计算邻域的变化程度
                    std_dev = np.std(neighborhood)
                    mean_val = np.mean(neighborhood)
                    
                    # 边界条件：
                    # 1. 标准差大（有变化）
                    # 2. 均值在中等范围（不是纯黑或纯白）
                    # 3. 同时包含较暗和较亮的区域
                    if (std_dev > 0.15 and 
                        0.2 < mean_val < 0.8 and
                        np.min(neighborhood) < 0.4 and 
                        np.max(neighborhood) > 0.6):
                        frontier_mask[i, j] = True
        
        # 连通域分析
        labeled_frontiers = measure.label(frontier_mask)
        
        for region in measure.regionprops(labeled_frontiers):
            if region.area >= self.min_frontier_size:
                # 取区域的质心作为边界点
                centroid_y, centroid_x = region.centroid
                
                # 转换到显示坐标系（与SLAM地图显示一致）
                # 注意：这里需要与draw_slam_map中的坐标变换保持一致
                display_x = (centroid_x / self.downsample_size) * self.map_size_meters
                display_y = (centroid_y / self.downsample_size) * self.map_size_meters
                
                # 检查边界是否在有效区域内
                if (0.3 <= display_x <= self.map_size_meters - 0.3 and 
                    0.3 <= display_y <= self.map_size_meters - 0.3):
                    frontiers.append((display_x, display_y, region.area))
        
        return frontiers
    
    def select_best_target(self, frontiers, robot_x, robot_y, robot_theta):
        """
        Select the best frontier target based on multiple criteria.
        
        Args:
            frontiers (list): List of frontier points with scores
            robot_x (float): Current robot X position
            robot_y (float): Current robot Y position
            robot_theta (float): Current robot orientation in radians
            
        Returns:
            tuple: Best target (x, y) coordinates, or None if no valid target
        """
        if not frontiers:
            return None
        
        best_target = None
        best_total_score = float('-inf')
        
        print(f"🎯 Evaluating {len(frontiers)} frontier candidates:")
        
        for fx, fy, frontier_score in frontiers:
            # Calculate distance
            distance = math.sqrt((fx - robot_x)**2 + (fy - robot_y)**2)
            
            # Calculate directional consistency
            target_angle = math.atan2(fy - robot_y, fx - robot_x)
            angle_diff = abs(target_angle - robot_theta)
            angle_diff = min(angle_diff, 2*math.pi - angle_diff)  # Take smaller angle
            
            # Calculate综合scores
            distance_score = 10.0 / (1.0 + distance)  # Closer is better
            angle_score = 5.0 / (1.0 + angle_diff)    # More aligned is better
            
            # Total score = weighted combination of scores
            total_score = distance_score * 0.75 + angle_score * 0.25
            
            print(f"   Frontier ({fx:.2f}, {fy:.2f}): quality={frontier_score:.1f}, "
                  f"distance={distance:.2f}m, angle={math.degrees(angle_diff):.1f}°, "
                  f"score={total_score:.1f}")
            
            if total_score > best_total_score:
                best_total_score = total_score
                best_target = (fx, fy)
        
        if best_target:
            print(f"🏆 Selected best target: ({best_target[0]:.2f}, {best_target[1]:.2f}), "
                  f"score: {best_total_score:.1f}")
        
        return best_target


class AStarPlanner:
    """
    A* path planning algorithm based on SLAM map.
    
    This class implements A* algorithm for global path planning using
    the SLAM-generated occupancy grid map.
    
    Attributes:
        map_size_pixels (int): Size of the map in pixels
        map_size_meters (float): Size of the map in meters
        grid_resolution (float): Resolution of each grid cell
        step_size (int): Step size for neighbor generation
        safety_radius (int): Safety radius around obstacles
        white_threshold (int): Threshold for passable areas
        strict_white_threshold (int): Strict threshold for highly confident areas
    """
    
    def __init__(self, map_size_pixels=400, map_size_meters=8):
        """
        Initialize the A* planner.
        
        Args:
            map_size_pixels (int): Size of the map in pixels (default: 400)
            map_size_meters (float): Size of the map in meters (default: 8)
        """
        self.map_size_pixels = map_size_pixels
        self.map_size_meters = map_size_meters
        self.grid_resolution = map_size_meters / map_size_pixels
        
        # Path planning parameters - optimized settings
        self.step_size = 3  # Step size for pathfinding
        self.safety_radius = 7  # Safety radius around robot
        self.white_threshold = 110  # Threshold for passable areas
        self.strict_white_threshold = 150  # Strict white threshold
        
    def world_to_grid(self, world_x, world_y):
        """
        Convert world coordinates to grid coordinates with SLAM transformation.
        
        Args:
            world_x (float): World X coordinate
            world_y (float): World Y coordinate
            
        Returns:
            tuple: Grid coordinates (grid_x, grid_y)
        """
        # Convert to SLAM coordinate system
        slam_x = 1000 * (self.map_size_meters - world_x)
        slam_y = 1000 * (self.map_size_meters - world_y)
        
        # Convert to display coordinate system
        display_x = self.map_size_meters * 1000 - slam_x
        display_y = self.map_size_meters * 1000 - slam_y
        
        # Convert to pixel coordinates
        grid_x = int((display_x / (self.map_size_meters * 1000)) * self.map_size_pixels)
        grid_y = int((display_y / (self.map_size_meters * 1000)) * self.map_size_pixels)
        
        return grid_x, grid_y
    
    def grid_to_world(self, grid_x, grid_y):
        """
        Convert grid coordinates to world coordinates with SLAM transformation.
        
        Args:
            grid_x (int): Grid X coordinate
            grid_y (int): Grid Y coordinate
            
        Returns:
            tuple: World coordinates (world_x, world_y)
        """
        # Pixel coordinates to display coordinates
        display_x = (grid_x / self.map_size_pixels) * (self.map_size_meters * 1000)
        display_y = (grid_y / self.map_size_pixels) * (self.map_size_meters * 1000)
        
        # Convert to SLAM coordinate system
        slam_x = self.map_size_meters * 1000 - display_x
        slam_y = self.map_size_meters * 1000 - display_y
        
        # Convert to world coordinates
        world_x = self.map_size_meters - slam_x / 1000.0
        world_y = self.map_size_meters - slam_y / 1000.0
        
        return world_x, world_y
    
    def is_valid_position(self, grid_x, grid_y, slam_map, debug=False):
        """检查位置是否有效（放宽检查条件）"""
        # 检查边界
        if (grid_x < self.safety_radius or grid_x >= self.map_size_pixels - self.safety_radius or 
            grid_y < self.safety_radius or grid_y >= self.map_size_pixels - self.safety_radius):
            if debug:
                print(f"    边界检查失败: ({grid_x}, {grid_y}) 超出边界")
            return False
        
        # 应用与显示相同的翻转操作
        flipped_map = np.fliplr(slam_map)
        flipped_map = np.flipud(flipped_map)
        
        # 检查当前位置的像素值
        center_pixel = flipped_map[grid_y, grid_x]
        if debug:
            print(f"    中心点像素值: {center_pixel}")
        
        # 更宽松的检查：只要中心点不是明显的黑色障碍物即可
        if center_pixel < 110:  # 降低黑色阈值，只排除明显的黑色障碍物
            if debug:
                print(f"    失败原因: 中心点是明显黑色障碍物 ({center_pixel} < 60)")
            return False
        
        # 检查3x3邻域（更小的安全区域）
        safe_pixels = 0
        total_checked = 0
        
        for dx in range(-self.safety_radius, self.safety_radius + 1):
            for dy in range(-self.safety_radius, self.safety_radius + 1):
                check_x = grid_x + dx
                check_y = grid_y + dy
                
                # 边界检查
                if (check_x >= 0 and check_x < self.map_size_pixels and 
                    check_y >= 0 and check_y < self.map_size_pixels):
                    pixel_value = flipped_map[check_y, check_x]
                    if pixel_value >= self.white_threshold:  # 可通行区域
                        safe_pixels += 1
                    total_checked += 1
        
        # 要求至少70%的邻域是安全的
        safe_ratio = safe_pixels / max(total_checked, 1)
        if debug:
            print(f"    安全像素比例: {safe_pixels}/{total_checked} = {safe_ratio:.2%}")
        
        return safe_ratio >= 0.99
    
    def get_neighbors(self, grid_x, grid_y):
        """获取相邻网格点（使用小步长提高精度）"""
        neighbors = []
        
        # 使用8方向移动，每次移动1个像素
        directions = [
            (-self.step_size, 0), (self.step_size, 0),      # 左右
            (0, -self.step_size), (0, self.step_size),      # 上下
            (-self.step_size, -self.step_size), (self.step_size, self.step_size),  # 对角线
            (-self.step_size, self.step_size), (self.step_size, -self.step_size)
        ]
        
        for dx, dy in directions:
            new_x, new_y = grid_x + dx, grid_y + dy
            # 计算移动成本
            cost = math.sqrt(dx*dx + dy*dy) * self.grid_resolution
            neighbors.append((new_x, new_y, cost))
            
        return neighbors
    
    def heuristic(self, x1, y1, x2, y2):
        """启发函数（欧几里得距离）"""
        return math.sqrt((x2 - x1)**2 + (y2 - y1)**2) * self.grid_resolution
    
    def plan_path(self, start_x, start_y, goal_x, goal_y, slam_map):
        """使用改进的A*算法在SLAM地图规划路径"""
        print(f"🗺️ 改进A*规划: 从({start_x:.2f}, {start_y:.2f})到({goal_x:.2f}, {goal_y:.2f})")
        
        # 转换为网格坐标
        start_grid = self.world_to_grid(start_x, start_y)
        goal_grid = self.world_to_grid(goal_x, goal_y)
        
        print(f"📍 网格坐标: 起点{start_grid}, 终点{goal_grid}")
        
        # 统计地图状况
        flipped_map = np.fliplr(slam_map)
        flipped_map = np.flipud(flipped_map)
        
        total_pixels = slam_map.size
        white_pixels = np.sum(flipped_map >= self.white_threshold)
        gray_pixels = np.sum((flipped_map >= 60) & (flipped_map < self.white_threshold))
        black_pixels = np.sum(flipped_map < 60)
        
        print(f"📊 地图状况: 白色={white_pixels}({white_pixels/total_pixels:.1%}), "
              f"灰色={gray_pixels}({gray_pixels/total_pixels:.1%}), "
              f"黑色={black_pixels}({black_pixels/total_pixels:.1%})")
        
        # 检查起点和终点是否有效
        print(f"🔍 检查起点有效性:")
        # if not self.is_valid_position(start_grid[0], start_grid[1], slam_map, debug=True):
        #     print(f"⚠️ 起点无效，尝试在附近寻找有效起点...")
        #     start_grid = self.find_nearest_valid_position(start_grid[0], start_grid[1], slam_map)
        #     if start_grid is None:
        #         print(f"❌ 找不到有效起点，无法规划路径")
        #         return []
        #     print(f"✅ 找到有效起点: {start_grid}")
        
        print(f"🔍 检查终点有效性:")
        # if not self.is_valid_position(goal_grid[0], goal_grid[1], slam_map, debug=True):
        #     print(f"⚠️ 终点无效，直接换目标")
        #     return []
        
        print(f"✅ 起点和终点都有效，开始改进A*搜索")
        
        # A*算法 - 增加搜索能力
        open_set = []
        heapq.heappush(open_set, (0, start_grid))
        
        came_from = {}
        g_score = {start_grid: 0}
        f_score = {start_grid: self.heuristic(start_grid[0], start_grid[1], goal_grid[0], goal_grid[1])}
        
        closed_set = set()  # 添加闭集避免重复访问
        nodes_explored = 0
        max_nodes = 50000  # 增加搜索节点数
        
        while open_set and nodes_explored < max_nodes:
            current = heapq.heappop(open_set)[1]
            
            if current in closed_set:
                continue
                
            closed_set.add(current)
            nodes_explored += 1
            
            # 每500个节点输出一次进度
            if nodes_explored % 500 == 0:
                distance_to_goal = math.sqrt(
                    (current[0] - goal_grid[0])**2 + (current[1] - goal_grid[1])**2
                )
                print(f"    搜索进度: {nodes_explored}/{max_nodes}, 距离目标: {distance_to_goal:.1f}像素")
            
            # 检查是否到达目标（允许一定的距离误差）
            distance_to_goal = math.sqrt((current[0] - goal_grid[0])**2 + (current[1] - goal_grid[1])**2)
            if distance_to_goal <= 5.0:  # 距离阈值设为2像素
                # 重建路径
                path = []
                while current in came_from:
                    world_pos = self.grid_to_world(current[0], current[1])
                    path.append(world_pos)
                    current = came_from[current]
                
                # 添加起点
                world_pos = self.grid_to_world(start_grid[0], start_grid[1])
                path.append(world_pos)
                path.reverse()
                
                print(f"✅ 改进A*成功: 路径长度{len(path)}点, 探索节点{nodes_explored}")
                return path
            
            for neighbor_x, neighbor_y, move_cost in self.get_neighbors(current[0], current[1]):
                neighbor = (neighbor_x, neighbor_y)
                
                if neighbor in closed_set:
                    continue
                
                if not self.is_valid_position(neighbor_x, neighbor_y, slam_map):
                    continue
                
                tentative_g_score = g_score[current] + move_cost
                
                if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    f_score[neighbor] = tentative_g_score + self.heuristic(neighbor_x, neighbor_y, goal_grid[0], goal_grid[1])
                    
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        print(f"❌ 改进A*失败: 探索了{nodes_explored}个节点，未找到路径")
        print(f"💡 建议: 检查起点到终点之间是否有连通的可通行区域")
        return []  # 没有找到路径
    
    def find_nearest_valid_position(self, grid_x, grid_y, slam_map, search_radius=10):
        """在给定位置附近寻找最近的有效位置"""
        print(f"🔎 在({grid_x}, {grid_y})附近搜索有效位置...")
        
        for radius in range(1, search_radius + 1):
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    if abs(dx) == radius or abs(dy) == radius:  # 只检查边界点
                        new_x, new_y = grid_x + dx, grid_y + dy
                        if self.is_valid_position(new_x, new_y, slam_map):
                            print(f"✅ 找到有效位置: ({new_x}, {new_y}), 距离原点: {radius}像素")
                            return (new_x, new_y)
        
        print(f"❌ 在{search_radius}像素范围内未找到有效位置")
        return None


class DWAPlanner:
    """
    DWA (Dynamic Window Approach) local path planning algorithm.
    
    This class implements DWA for local obstacle avoidance and navigation.
    
    Attributes:
        max_speed (float): Maximum linear velocity
        max_angular_speed (float): Maximum angular velocity
        max_accel (float): Maximum linear acceleration
        max_angular_accel (float): Maximum angular acceleration
        dt (float): Time step for prediction
        predict_time (float): Prediction time horizon
        to_goal_cost_gain (float): Weight for goal-reaching cost
        speed_cost_gain (float): Weight for speed cost
        obstacle_cost_gain (float): Weight for obstacle cost
        speed_resolution (float): Resolution for velocity sampling
        angular_speed_resolution (float): Resolution for angular velocity sampling
    """
    
    def __init__(self, max_speed=1.2, max_angular_speed=2.5, max_accel=1.5, 
                 max_angular_accel=3.0):
        """
        Initialize the DWA planner.
        
        Args:
            max_speed (float): Maximum linear velocity (default: 1.2)
            max_angular_speed (float): Maximum angular velocity (default: 2.5)
            max_accel (float): Maximum linear acceleration (default: 1.5)
            max_angular_accel (float): Maximum angular acceleration (default: 3.0)
        """
        self.max_speed = max_speed
        self.max_angular_speed = max_angular_speed
        self.max_accel = max_accel
        self.max_angular_accel = max_angular_accel
        
        # DWA parameters - optimized for exploration tasks
        self.dt = 0.25
        self.predict_time = 1.5  # Reduce prediction time for faster reaction
        self.to_goal_cost_gain = 2.0  # Increase goal orientation
        self.speed_cost_gain = 0.2   # Encourage higher speed
        self.obstacle_cost_gain = 1.5  # Reduce obstacle penalty for exploration
        
        # Velocity sampling - increase resolution
        self.speed_resolution = 0.15
        self.angular_speed_resolution = 0.15
    
    def predict_trajectory(self, x, y, theta, v, omega):
        """
        Predict future trajectory given current state and velocities.
        
        Args:
            x (float): Current X position
            y (float): Current Y position
            theta (float): Current orientation in radians
            v (float): Linear velocity
            omega (float): Angular velocity
            
        Returns:
            list: List of trajectory points [(x, y, theta), ...]
        """
        trajectory = []
        for t in np.arange(0, self.predict_time, self.dt):
            x += v * math.cos(theta) * self.dt
            y += v * math.sin(theta) * self.dt
            theta += omega * self.dt
            trajectory.append((x, y, theta))
        return trajectory
    
    def calc_obstacle_cost(self, trajectory, current_scan, distance_no_detection_mm, map_size_meters, slam_map=None):
        """计算障碍物成本 - 使用SLAM地图检测障碍物"""
        if not trajectory:
            return float('inf')
        
        min_distance = float('inf')
        
        # 检查轨迹中的每个点是否与SLAM地图中的障碍物冲突
        for x, y, theta in trajectory:
            if slam_map is not None:
                # 检查在SLAM地图中的障碍物
                if self.is_collision_with_slam_map(x, y, slam_map, map_size_meters):
                    return float('inf')  # 撞到SLAM地图中的障碍物，返回无穷大成本
            
            # 同时检查LiDAR数据作为补充
            robot_heading_deg = math.degrees(theta) % 360
            
            for angle_offset in range(-30, 31, 15):  # 前方60度范围
                scan_angle = int((robot_heading_deg + angle_offset) % 360)
                
                if scan_angle < len(current_scan):
                    scan_distance_mm = current_scan[scan_angle]
                    if scan_distance_mm > 0 and scan_distance_mm < distance_no_detection_mm:
                        scan_distance_m = scan_distance_mm / 1000.0
                        if scan_distance_m < min_distance:
                            min_distance = scan_distance_m
        
        # 调整避障逻辑
        if min_distance < 0.3:  # 较近，高成本
            return 3.0 / min_distance
        else:  # 安全距离，低成本
            return 0.8 / min_distance
    
    def is_collision_with_slam_map(self, x, y, slam_map, map_size_meters):
        """检查给定世界坐标是否与SLAM地图中的障碍物冲突"""
        map_size_pixels = slam_map.shape[0]
        
        # 转换为SLAM坐标系（与机器人坐标系转换一致）
        slam_x = 1000 * (map_size_meters - x)
        slam_y = 1000 * (map_size_meters - y)
        
        # 转换为显示坐标系（与draw_slam_map保持一致）
        display_x = map_size_meters * 1000 - slam_x
        display_y = map_size_meters * 1000 - slam_y
        
        # 转换为像素坐标
        pixel_x = int((display_x / (map_size_meters * 1000)) * map_size_pixels)
        pixel_y = int((display_y / (map_size_meters * 1000)) * map_size_pixels)
        
        # 检查边界
        if pixel_x < 0 or pixel_x >= map_size_pixels or pixel_y < 0 or pixel_y >= map_size_pixels:
            return True  # 超出边界视为碰撞
        
        # 为了与显示保持一致，对地图进行同样的翻转操作
        flipped_map = np.fliplr(slam_map)
        flipped_map = np.flipud(flipped_map)
        
        # 检查机器人周围的安全区域（考虑机器人大小）
        robot_radius_pixels = 2  # 机器人半径对应的像素数（稍微减小以避免过于严格）
        
        for dx in range(-robot_radius_pixels, robot_radius_pixels + 1):
            for dy in range(-robot_radius_pixels, robot_radius_pixels + 1):
                check_x = pixel_x + dx
                check_y = pixel_y + dy
                
                # 检查边界
                if check_x < 0 or check_x >= map_size_pixels or check_y < 0 or check_y >= map_size_pixels:
                    continue
                
                # 检查是否是障碍物（黑色像素值较低）
                pixel_value = flipped_map[check_y, check_x]
                if pixel_value < 100:  # 黑色障碍物（稍微放宽阈值）
                    return True
        
        return False
    
    def calc_to_goal_cost(self, trajectory, goal_x, goal_y):
        """计算到目标的成本"""
        if not trajectory:
            return float('inf')
        
        last_pos = trajectory[-1]
        distance_to_goal = math.sqrt((goal_x - last_pos[0])**2 + (goal_y - last_pos[1])**2)
        return distance_to_goal
    
    def calc_speed_cost(self, v):
        """计算速度成本"""
        return self.max_speed - v
    
    def plan_velocity(self, current_x, current_y, current_theta, current_v, current_omega, 
                     goal_x, goal_y, current_scan, distance_no_detection_mm, map_size_meters, slam_map=None):
        """规划速度命令"""
        # 计算动态窗口
        v_min = max(0, current_v - self.max_accel * self.dt)
        v_max = min(self.max_speed, current_v + self.max_accel * self.dt)
        
        omega_min = max(-self.max_angular_speed, current_omega - self.max_angular_accel * self.dt)
        omega_max = min(self.max_angular_speed, current_omega + self.max_angular_accel * self.dt)
        
        best_v = 0
        best_omega = 0
        min_cost = float('inf')
        
        # 采样速度空间
        for v in np.arange(v_min, v_max, self.speed_resolution):
            for omega in np.arange(omega_min, omega_max, self.angular_speed_resolution):
                # 预测轨迹
                trajectory = self.predict_trajectory(current_x, current_y, current_theta, v, omega)
                
                # 计算成本 - 现在包含SLAM地图检查
                obstacle_cost = self.calc_obstacle_cost(trajectory, current_scan, distance_no_detection_mm, map_size_meters, slam_map)
                to_goal_cost = self.calc_to_goal_cost(trajectory, goal_x, goal_y)
                speed_cost = self.calc_speed_cost(v)
                
                # 总成本
                total_cost = (self.to_goal_cost_gain * to_goal_cost + 
                             self.speed_cost_gain * speed_cost + 
                             self.obstacle_cost_gain * obstacle_cost)
                
                if total_cost < min_cost:
                    min_cost = total_cost
                    best_v = v
                    best_omega = omega
        
        return best_v, best_omega


class SimulationTkinter:
    """
    Main simulation class integrating SLAM, exploration, and GUI.
    
    This class implements a complete autonomous exploration system with:
    - Real-time SLAM mapping
    - Frontier-based exploration
    - A* global path planning
    - DWA local navigation
    - Tkinter-based visualization
    
    Attributes:
        rows (int): Number of maze rows
        cols (int): Number of maze columns
        maze (Maze): Maze environment
        robot (Robot): Robot instance
        slam (MySlam): SLAM system
        lidar (MyLidar): LiDAR sensor
        frontier_explorer (FrontierExplorer): Frontier exploration module
        astar_planner (AStarPlanner): A* path planner
        dwa_planner (DWAPlanner): DWA local planner
        exploration_phase (str): Current exploration phase
        is_running (bool): Simulation running status
    """
    
    def __init__(self, rows, cols, distance_no_detection_mm=4000, file_path: str = None):
        """
        Initialize the simulation system.
        
        Args:
            rows (int): Number of maze rows
            cols (int): Number of maze columns
            distance_no_detection_mm (int): Maximum LiDAR detection range in mm
            file_path (str, optional): Path to load maze from JSON file
        """
        self.rows = rows
        self.cols = cols
        self.ridar_information = []
        
        # Load maze from file if provided
        if file_path is not None:
            import json
            with open(file_path, 'r') as f:
                self.maze_dict = json.load(f)
            self.dict_walls = self.maze_dict["segments"]
            self.rows = 0
            self.cols = 0
            for wall in self.dict_walls:
                self.rows = max(self.rows, wall["start"][0], wall["end"][0])
                self.cols = max(self.cols, wall["start"][1], wall["end"][1])
            
            # Downsample large mazes for better performance
            if (self.rows > 10 or self.cols > 10) and self.rows % 2 == 0 and self.cols % 2 == 0:
                self.rows = self.rows // 2
                self.cols = self.cols // 2
                for wall in self.dict_walls:
                    wall["start"][0] = wall["start"][0] // 2
                    wall["start"][1] = wall["start"][1] // 2
                    wall["end"][0] = wall["end"][0] // 2
                    wall["end"][1] = wall["end"][1] // 2

        # Initialize maze
        self.maze = Maze(self.rows, self.cols)
        if file_path is None:
            self.maze.generate()
            self.maze.merge_walls()
            self.maze.separate_wall()
            self.maze.get_entrances()
        else:
            self.maze.get_walls_from_list(self.dict_walls)
        
        # Initialize LiDAR and SLAM
        self.distance_no_detection_mm = distance_no_detection_mm
        self.lidar = MyLidar(self.distance_no_detection_mm)
        
        self.map_size_meters = max(self.cols, self.rows)
        self.map_size_pixels = 400
        self.slam = MySlam(self.lidar, self.map_size_pixels, self.map_size_meters)
        
        # Get start and end coordinates from maze entrances
        end_x = (self.maze.entrances[-1].coords[0][0] + self.maze.entrances[-1].coords[1][0]) / 2
        end_y = (self.maze.entrances[-1].coords[0][1] + self.maze.entrances[-1].coords[1][1]) / 2
        start_x = (self.maze.entrances[0].coords[0][0] + self.maze.entrances[0].coords[1][0]) / 2
        start_y = (self.maze.entrances[0].coords[0][1] + self.maze.entrances[0].coords[1][1]) / 2
        
        # Adjust start position if on boundary (move inward by 0.5)
        if abs(start_x) < 0.01 or abs(start_x - self.rows) < 0.01 or abs(start_y) < 0.01 or abs(start_y - self.cols) < 0.01:
            if abs(start_x) < 0.01:
                start_x += 0.5
            elif abs(start_x - self.rows) < 0.01:
                start_x -= 0.5
            if abs(start_y) < 0.01:
                start_y += 0.5
            elif abs(start_y - self.cols) < 0.01:
                start_y -= 0.5
        
        # Adjust end position if on boundary (move inward by 0.5)
        if abs(end_x) < 0.01 or abs(end_x - self.rows) < 0.01 or abs(end_y) < 0.01 or abs(end_y - self.cols) < 0.01:
            if abs(end_x) < 0.01:
                end_x += 0.5
            elif abs(end_x - self.rows) < 0.01:
                end_x -= 0.5
            if abs(end_y) < 0.01:
                end_y += 0.5
            elif abs(end_y - self.cols) < 0.01:
                end_y -= 0.5
        
        # Initialize robot and SLAM map
        self.robot = Robot(end_x, end_y, start_x, start_y)
        self.mapbytes = bytearray(self.map_size_pixels * self.map_size_pixels)
        xxx, yyy, ttt = self.change_robot_pose_to_slam_pose()
        self.slam.set_pose(xxx, yyy, ttt)
        
        # Initialize intelligent exploration system
        self.frontier_explorer = FrontierExplorer(self.map_size_pixels, 
                                                  self.map_size_meters, 
                                                  downsample_size=100)
        self.astar_planner = AStarPlanner(self.map_size_pixels, self.map_size_meters)
        self.dwa_planner = DWAPlanner(max_speed=1.2, max_angular_speed=2.5, 
                                     max_accel=1.5, max_angular_accel=3.0)
        
        # Exploration state
        self.current_target = None
        self.planned_path = []
        self.path_index = 0
        self.frontier_points = []
        self.exploration_complete = False
        
        # Exploration phase management
        # Phases: EXPLORING, RETURNING_TO_START, PLANNING_FINAL_PATH, 
        #         FINAL_NAVIGATION, COMPLETED
        self.exploration_phase = "EXPLORING"
        self.final_path = []  # Final path from start to end
        self.is_simulation_complete = False
        
        # Robot state tracking
        self.current_velocity = 0.0
        self.current_angular_velocity = 0.0
        
        # A* navigation state management
        self.navigation_state = "TURNING"  # TURNING or MOVING
        self.angle_tolerance = 0.05  # Angle tolerance for turning completion (~3 degrees)
        self.target_lock_distance = 2.0  # Lock target when distance exceeds this value
        
        # Simulation control
        self.is_running = False
        self.simulation_thread = None
        self.dt = 0.25  # Time step for simulation
        
        # Exploration parameters
        self.frontier_update_interval = 15  # Update frontiers every 15 steps
        self.step_counter = 0
        self.target_reached_threshold = 0.3  # Threshold for reaching target (meters)
        self.stuck_threshold = 0.1  # Stuck detection threshold
        
        # Anti-stuck mechanisms
        self.stuck_counter = 0
        self.max_stuck_count = 50
        self.last_positions = []
        self.position_history_size = 20
        
        # Create GUI
        self.root = tk.Tk()
        self.root.title("🤖 Intelligent SLAM Exploration System")
        self.root.geometry("1400x900")
        self.root.resizable(True, True)
        self.root.configure(bg='#f8f9fa')
        self.setup_gui()
        
        # Initialize matplotlib figures
        self.setup_plots()


    def setup_gui(self):
        """
        Set up the GUI layout and components.
        
        Creates the main window layout with control panel, map displays,
        and status information.
        """
        # Configure modern theme style
        style = ttk.Style()
        
        # Try to use the most suitable theme
        available_themes = style.theme_names()
        if 'winnative' in available_themes:
            style.theme_use('winnative')
        elif 'clam' in available_themes:
            style.theme_use('clam')
        else:
            style.theme_use('default')
        
        # Custom styles - use safe font configuration
        try:
            style.configure('Title.TLabel', 
                           font=('Microsoft YaHei', 16, 'bold'),
                           foreground='#2c3e50',
                           background='#f8f9fa')
        except:
            style.configure('Title.TLabel', 
                           font=('Arial', 16, 'bold'),
                           foreground='#2c3e50',
                           background='#f8f9fa')
        
        try:
            style.configure('Info.TLabel', 
                           font=('Microsoft YaHei', 10),
                           foreground='#34495e',
                           background='#f8f9fa')
        except:
            style.configure('Info.TLabel', 
                           font=('Arial', 10),
                           foreground='#34495e',
                           background='#f8f9fa')
        
        try:
            style.configure('Control.TButton', 
                           font=('Microsoft YaHei', 10, 'bold'),
                           padding=(8, 3))
        except:
            style.configure('Control.TButton', 
                           font=('Arial', 10, 'bold'),
                           padding=(8, 3))
        
        try:
            style.configure('Action.TButton', 
                           font=('Microsoft YaHei', 9),
                           padding=(6, 2))
        except:
            style.configure('Action.TButton', 
                           font=('Arial', 9),
                           padding=(6, 2))
        
        # Configure LabelFrame style
        try:
            style.configure('TLabelFrame.Label', 
                           font=('Microsoft YaHei', 12, 'bold'),
                           foreground='#2c3e50',
                           background='#f8f9fa')
        except:
            style.configure('TLabelFrame.Label', 
                           font=('Arial', 12, 'bold'),
                           foreground='#2c3e50',
                           background='#f8f9fa')
        
        # Main frame
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Title frame
        title_frame = ttk.Frame(main_frame)
        title_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Title
        title_label = ttk.Label(title_frame, text="🤖 Intelligent SLAM Exploration & Navigation System", 
                               style='Title.TLabel')
        title_label.pack()
        
        # Subtitle
        subtitle_label = ttk.Label(title_frame, 
                                  text="Frontier-based Autonomous Navigation • Real-time SLAM • A* Path Planning", 
                                  font=('Microsoft YaHei', 10), 
                                  foreground='#7f8c8d', 
                                  background='#f8f9fa')
        subtitle_label.pack(pady=(3, 0))
        
        # Maps frame - two column layout
        maps_frame = ttk.Frame(main_frame)
        maps_frame.pack(fill=tk.BOTH, expand=True)
        
        # Left frame - Real map
        left_frame = ttk.LabelFrame(maps_frame, text="🗺️ Real Map & LiDAR Scan", padding=12)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))
        
        # Right frame - SLAM map
        right_frame = ttk.LabelFrame(maps_frame, text="🎯 SLAM Mapping & Exploration", padding=12)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))
        
        # Create matplotlib canvas
        self.real_map_frame = left_frame
        self.slam_map_frame = right_frame
        
        # Control panel
        control_frame = ttk.LabelFrame(main_frame, text="🎮 Control Panel", padding=10)
        control_frame.pack(fill=tk.X, pady=(10, 0))
        
        # First row: Control instructions
        info_row = ttk.Frame(control_frame)
        info_row.pack(fill=tk.X, pady=(0, 8))
        
        control_info = ttk.Label(info_row,
                                text="🤖 Autonomous Mode • 🟠Real Path 🟣SLAM Path 📡LiDAR 🟢Heading",
                                style='Info.TLabel')
        control_info.pack(side=tk.LEFT)
        
        # Second row: Status info and control buttons
        status_row = ttk.Frame(control_frame)
        status_row.pack(fill=tk.X)
        
        # Robot status information
        status_frame = ttk.Frame(status_row)
        status_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.info_label = ttk.Label(status_frame, text="📍 Position: (0.50, 0.50) 🧭 Angle: 0.0° 🏃 Speed: 0.2 m/s",
                                   style='Info.TLabel')
        self.info_label.pack(side=tk.LEFT)
        
        # Control buttons
        button_frame = ttk.Frame(status_row)
        button_frame.pack(side=tk.RIGHT, padx=(15, 0))
        
        # Start/Pause buttons
        self.start_button = ttk.Button(button_frame, text="▶️ Start", 
                                      command=self.start_simulation,
                                      style='Control.TButton')
        self.start_button.grid(row=0, column=0, padx=3, pady=1)
        
        self.pause_button = ttk.Button(button_frame, text="⏸️ Pause", 
                                      command=self.pause_simulation,
                                      style='Control.TButton')
        self.pause_button.grid(row=0, column=1, padx=3, pady=1)
        
        # Reset button
        ttk.Button(button_frame, text="🔄 Reset", command=self.reset_simulation,
                  style='Control.TButton').grid(row=0, column=2, padx=3, pady=1)
        
        # Clear path button
        ttk.Button(button_frame, text="🗑️ Clear Path", command=self.clear_path,
                  style='Action.TButton').grid(row=0, column=3, padx=(10, 1), pady=1)
        
        # Speed control
        speed_frame = ttk.Frame(button_frame)
        speed_frame.grid(row=1, column=0, columnspan=4, pady=5)
        
        ttk.Label(speed_frame, text="Speed:", style='Info.TLabel').pack(side=tk.LEFT)
        self.speed_var = tk.DoubleVar(value=self.robot.speed)
        speed_scale = ttk.Scale(speed_frame, from_=0.1, to=1.0, variable=self.speed_var,
                               orient=tk.HORIZONTAL, length=150, command=self.update_speed)
        speed_scale.pack(side=tk.LEFT, padx=6)
        
        # Status display
        radar_frame = ttk.Frame(status_row)
        radar_frame.pack(side=tk.RIGHT, padx=(10, 0))
        
        self.radar_label = ttk.Label(radar_frame, text="📡 LiDAR: 4.0m range | 🎯 Status: Ready", 
                                    style='Info.TLabel')
        self.radar_label.pack()

    def setup_plots(self):
        """
        Set up matplotlib plotting canvases.
        
        Creates figure objects and embeds them in Tkinter frames for
        displaying real map and SLAM map visualizations.
        """
        # Force color configuration
        matplotlib.rcParams.update({
            'axes.prop_cycle': matplotlib.cycler('color', ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']),
            'figure.facecolor': 'white',
            'axes.facecolor': 'white',
            'axes.edgecolor': 'black',
            'axes.linewidth': 1.0,
            'grid.color': '#b0b0b0',
            'grid.linestyle': '-',
            'grid.linewidth': 0.5,
            'grid.alpha': 0.5,
            'text.color': 'black',
            'axes.labelcolor': 'black',
            'axes.titlecolor': 'black',
            'xtick.color': 'black',
            'ytick.color': 'black',
            'font.size': 10
        })
        
        # Real map figure - reserve space for legend on right side
        self.fig_real = Figure(figsize=(6, 5.5), dpi=100, facecolor='white', edgecolor='black')
        self.fig_real.subplots_adjust(right=0.75)
        self.ax_real = self.fig_real.add_subplot(111, facecolor='white')
        self.canvas_real = FigureCanvasTkAgg(self.fig_real, master=self.real_map_frame)
        self.canvas_real.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=3, pady=3)
        
        # SLAM map figure - reserve space for legend on right side
        self.fig_slam = Figure(figsize=(6, 5.5), dpi=100, facecolor='white', edgecolor='black')
        self.fig_slam.subplots_adjust(right=0.75)
        self.ax_slam = self.fig_slam.add_subplot(111, facecolor='white')
        self.canvas_slam = FigureCanvasTkAgg(self.fig_slam, master=self.slam_map_frame)
        self.canvas_slam.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=3, pady=3)
        
        # Set chart properties and colors
        for ax in [self.ax_real, self.ax_slam]:
            ax.set_aspect('equal')
            ax.set_facecolor('white')
            ax.grid(True, alpha=0.3, linestyle='-', linewidth=0.5, color='gray')
            ax.tick_params(colors='black')
            for spine in ax.spines.values():
                spine.set_edgecolor('black')
                spine.set_linewidth(1.0)

    def plot_maze_walls(self, ax):
        """Plot maze walls on the given axes"""
        for wall in self.maze.merged_walls:
            coords = list(wall.coords)
            x_coords = [coord[0] for coord in coords]
            y_coords = [coord[1] for coord in coords]
            ax.plot(x_coords, y_coords, 'k-', linewidth=2)

        # Plot entrances
        for entrance in self.maze.entrances:
            coords = list(entrance.coords)
            x_coords = [coord[0] for coord in coords]
            y_coords = [coord[1] for coord in coords]
            ax.plot(x_coords, y_coords, 'r-', linewidth=4)

    def plot_robot(self, ax):
        """在指定轴上绘制机器人"""
        # 机器人本体（蓝色圆圈）
        ax.plot(self.robot.x, self.robot.y, 'bo', markersize=12, markeredgecolor='navy', 
                markeredgewidth=2, label='机器人位置')

        # 机器人朝向（绿色箭头）
        arrow_length = 0.3
        dx = arrow_length * math.cos(self.robot.theta)
        dy = arrow_length * math.sin(self.robot.theta)
        ax.arrow(self.robot.x, self.robot.y, dx, dy,
                head_width=0.15, head_length=0.15, fc='limegreen', ec='darkgreen', 
                linewidth=3, alpha=0.8)

        # 绘制路径
        if len(self.robot.path) > 1:
            path_x = [p[0] for p in self.robot.path]
            path_y = [p[1] for p in self.robot.path]
            ax.plot(path_x, path_y, 'darkorange', linewidth=2, alpha=0.8, 
                   label='真实轨迹', linestyle='-')

    def plot_lidar_scan(self, ax):
        """在指定轴上绘制激光雷达扫描"""
        # 获取当前扫描数据
        current_scan = self.maze.get_all_dis(self.robot.x, self.robot.y,
                                            math.degrees(self.robot.theta),
                                            self.distance_no_detection_mm)

        # 绘制激光雷达范围圆圈
        max_range_meters = self.distance_no_detection_mm / 1000.0
        circle = plt.Circle((self.robot.x, self.robot.y), max_range_meters,
                           fill=False, color='dodgerblue', linestyle='--', 
                           alpha=0.6, linewidth=2)
        ax.add_patch(circle)

        # 绘制扫描射线（每30度）
        for scan_angle_deg in range(0, 360, 30):
            scan_distance_mm = current_scan[scan_angle_deg] if current_scan[
                                                                  scan_angle_deg] > 0 else self.distance_no_detection_mm
            scan_distance_meters = scan_distance_mm / 1000.0

            # 计算射线角度
            actual_angle_rad = self.robot.theta + math.radians(scan_angle_deg)

            # 计算射线终点
            end_x = self.robot.x + scan_distance_meters * math.cos(actual_angle_rad)
            end_y = self.robot.y + scan_distance_meters * math.sin(actual_angle_rad)

            if scan_distance_mm < self.distance_no_detection_mm:
                # 检测到障碍物 - 红色射线
                ax.plot([self.robot.x, end_x], [self.robot.y, end_y], 'r-', 
                       linewidth=1.5, alpha=0.7)
                ax.plot(end_x, end_y, 'r.', markersize=5)
            else:
                # 无障碍物 - 灰色射线
                ax.plot([self.robot.x, end_x], [self.robot.y, end_y], 'lightgray', 
                       linewidth=0.8, alpha=0.5)

        # 绘制前方主射线（绿色）
        front_distance_mm = current_scan[0] if current_scan[0] > 0 else self.distance_no_detection_mm
        front_distance_meters = front_distance_mm / 1000.0
        front_end_x = self.robot.x + front_distance_meters * math.cos(self.robot.theta)
        front_end_y = self.robot.y + front_distance_meters * math.sin(self.robot.theta)
        ax.plot([self.robot.x, front_end_x], [self.robot.y, front_end_y], 'limegreen', 
               linewidth=4, alpha=0.9, label='前方射线')

    def intelligent_exploration_step(self):
        """
        Execute one step of intelligent exploration.
        
        Manages the state machine for different exploration phases:
        - EXPLORING: Main exploration phase
        - RETURNING_TO_START: Returning to start after exploration
        - PLANNING_FINAL_PATH: Planning optimal path from start to end
        - FINAL_NAVIGATION: Navigating to final destination
        - COMPLETED: Exploration and navigation complete
        """
        if not self.is_running:
            return
        
        self.step_counter += 1
        
        # Track position history for stuck detection
        self.last_positions.append((self.robot.x, self.robot.y))
        if len(self.last_positions) > self.position_history_size:
            self.last_positions.pop(0)
        
        # State machine handling different exploration phases
        if self.exploration_phase == "EXPLORING":
            self.handle_exploring_phase()
        elif self.exploration_phase == "RETURNING_TO_START":
            self.handle_returning_to_start_phase()
        elif self.exploration_phase == "PLANNING_FINAL_PATH":
            self.handle_planning_final_path_phase()
        elif self.exploration_phase == "FINAL_NAVIGATION":
            self.handle_final_navigation_phase()
        elif self.exploration_phase == "COMPLETED":
            self.handle_completed_phase()
    
    def handle_exploring_phase(self):
        """
        Handle the main exploration phase.
        
        Periodically updates frontier points, checks for exploration completion,
        and manages target selection and path following.
        """
        # Periodically update frontier points
        if self.step_counter % self.frontier_update_interval == 0:
            self.update_frontier_points()
        
        # Check if exploration is complete
        if self.check_exploration_complete():
            import json
            import time
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"迷宫/迷宫/ridar_{timestamp}.json"
            with open(filename, "w") as f:
                json.dump(self.ridar_information, f)
            print("🏠 探索完成，开始返回起点...")
            self.exploration_phase = "RETURNING_TO_START"
            self.current_target = (self.robot.start_x, self.robot.start_y)
            self.planned_path = []
            self.path_index = 0
            self.plan_astar_path()
            return

        # 原有的探索逻辑
        # 检查当前目标是否仍然有效
        if self.current_target:
            is_reached = self.is_target_reached()
            is_invalid = self.is_target_invalid()
            
            if is_reached:
                print(f"🎯目标 ({self.current_target[0]:.2f}, {self.current_target[1]:.2f}) 已到达！")
                self.current_target = None
                self.planned_path = []
                self.path_index = 0
            elif is_invalid:
                print(f"⚠️目标 ({self.current_target[0]:.2f}, {self.current_target[1]:.2f}) 已失效！")
                self.current_target = None
                self.planned_path = []
                self.path_index = 0
            else:
                # 目标仍然有效，输出当前状态
                if self.current_target:  # 额外安全检查
                    distance_to_target = math.sqrt(
                        (self.current_target[0] - self.robot.x)**2 + 
                        (self.current_target[1] - self.robot.y)**2
                    )
                    if self.step_counter % 5 == 0:  # 每5步输出一次状态
                        print(f"🚀 前往目标 ({self.current_target[0]:.2f}, {self.current_target[1]:.2f})，距离: {distance_to_target:.2f}m")
                else:
                    print("⚠️ 目标意外为空，重置状态")
                    self.current_target = None
                    self.planned_path = []
                    self.path_index = 0
        else:
            # 如果没有当前目标，选择新目标
            if self.frontier_points:
                self.select_new_target()

        # 如果有目标，执行A*路径跟踪
        if self.current_target:
            self.execute_astar_path_following()
        else:
            # 没有目标，使用备用策略继续探索
            if not self.frontier_points:
                if not self.exploration_complete:
                    print("🎉 边界探索完成，切换到备用探索模式")
                    self.exploration_complete = True
                self.fallback_exploration()
            else:
                # 尝试重新选择目标
                self.select_new_target()
                # 如果仍然没有目标，使用备用探索
                if not self.current_target:
                    self.fallback_exploration()
    
    def handle_returning_to_start_phase(self):
        """
        Handle the return-to-start phase.
        
        Navigates the robot back to the starting position after exploration
        is complete.
        """
        # Check if reached start position
        start_distance = math.sqrt(
            (self.robot.start_x - self.robot.x)**2 + 
            (self.robot.start_y - self.robot.y)**2
        )
        
        if start_distance < 0.5:  # Reached start
            print("🏠 Reached start! Planning shortest path from start to end...")
            self.exploration_phase = "PLANNING_FINAL_PATH"
            self.current_target = None
            self.planned_path = []
            self.path_index = 0
            return
        
        # Continue navigating to start
        if self.step_counter % 10 == 0:
            print(f"🏠 Returning to start, distance: {start_distance:.2f}m")
        
        # Execute navigation to start
        self.execute_astar_path_following()
    
    def handle_planning_final_path_phase(self):
        """
        Handle the final path planning phase.
        
        Plans the optimal path from start to end position using complete
        SLAM map information.
        """
        try:
            # Get current SLAM map
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            print(f"🗺️ Planning shortest path from start to end...")
            print(f"   Start: ({self.robot.start_x:.2f}, {self.robot.start_y:.2f})")
            print(f"   End: ({self.robot.end_x:.2f}, {self.robot.end_y:.2f})")
            
            # Use A* to plan path from start to end
            final_path = self.astar_planner.plan_path(
                self.robot.start_x, self.robot.start_y,
                self.robot.end_x, self.robot.end_y,
                slam_map
            )
            
            if final_path and len(final_path) > 1:
                self.final_path = final_path
                self.current_target = (self.robot.end_x, self.robot.end_y)
                self.planned_path = final_path
                self.path_index = 0
                self.exploration_phase = "FINAL_NAVIGATION"
                
                print(f"✅ 最终路径规划成功！路径包含 {len(final_path)} 个点")
                print(f"🎯 开始前往终点...")
                
                # 输出路径点
                for i, (px, py) in enumerate(final_path):
                    print(f"   最终路径点{i}: ({px:.2f}, {py:.2f})")
                    
            else:
                print(f"❌ 最终路径规划失败！终点可能不可达")
                self.exploration_phase = "COMPLETED"
                self.is_simulation_complete = True
                self.pause_simulation()
                
        except Exception as e:
            print(f"⚠️ 规划最终路径时出错: {e}")
            import traceback
            traceback.print_exc()
            self.exploration_phase = "COMPLETED"
            self.is_simulation_complete = True
            self.pause_simulation()
    
    def handle_final_navigation_phase(self):
        """
        Handle the final navigation phase.
        
        Navigates the robot from start to end following the optimal path.
        """
        # Check if reached end position
        end_distance = math.sqrt(
            (self.robot.end_x - self.robot.x)**2 + 
            (self.robot.end_y - self.robot.y)**2
        )
        
        if end_distance < 0.3:  # Reached end
            print("🎉 Successfully reached destination! Simulation complete!")
            self.exploration_phase = "COMPLETED"
            self.is_simulation_complete = True
            self.pause_simulation()
            return
        
        # Continue navigating to end
        if self.step_counter % 10 == 0:
            print(f"🎯 Navigating to end, distance: {end_distance:.2f}m")
        
        # Execute final navigation
        self.execute_astar_path_following()
    
    def handle_completed_phase(self):
        """
        Handle the completed phase.
        
        Simulation is complete, robot stops all movement.
        """
        # Simulation complete, stop all movement
        if self.step_counter % 100 == 0:
            print("✅ Simulation complete, robot stopped")
        pass  # No movement execution
    
    def update_frontier_points(self):
        """
        Update frontier points for exploration.
        
        Detects frontier boundaries between explored and unexplored areas
        in the SLAM map.
        """
        try:
            # Use original SLAM map for frontier detection, no downsampling
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            # Gaussian filtering for noise reduction
            slam_map_filtered = gaussian_filter(slam_map.astype(np.float32), sigma=1.0)
            
            # Normalize to 0-1 range
            slam_map_normalized = (slam_map_filtered - slam_map_filtered.min()) / (slam_map_filtered.max() - slam_map_filtered.min() + 1e-8)
            
            print(f"🗺️ SLAM map stats: min={slam_map.min()}, max={slam_map.max()}, mean={slam_map.mean():.1f}")
            
            # Detect frontier points
            self.frontier_points = self.detect_frontiers_on_full_map(slam_map_normalized)
            #self.frontier_points = self.filter_valid_frontier_points()
            # new_frontiers = self.detect_frontiers_on_full_map(slam_map_normalized)
            
                    
            # self.frontier_points = filtered_frontiers
            print(f"🔍 发现 {len(self.frontier_points)} 个有效边界点")
            
            # 输出边界点位置用于调试
            for i, (fx, fy, area) in enumerate(self.frontier_points):
                print(f"   边界点{i+1}: ({fx:.2f}, {fy:.2f}), 面积: {area}")
            
        except Exception as e:
            print(f"⚠️ 更新边界点时出错: {e}")
            import traceback
            traceback.print_exc()
            
    def is_still_valid_frontier(self, fx, fy, slam_map_normalized):
        """
        Check if a frontier point is still valid.
        
        Args:
            fx (float): Frontier X coordinate
            fy (float): Frontier Y coordinate
            slam_map_normalized: Normalized SLAM map
            
        Returns:
            bool: True if frontier is still valid, False otherwise
        """
        try:
            # Convert to pixel coordinates
            pixel_x = int((fx / self.map_size_meters) * self.map_size_pixels)
            pixel_y = int((fy / self.map_size_meters) * self.map_size_pixels)
            
            # Flip coordinates
            display_map = np.fliplr(slam_map_normalized)
            display_map = np.flipud(display_map)
            
            # Check boundaries
            h, w = display_map.shape
            if pixel_x < 10 or pixel_x >= w - 10 or pixel_y < 10 or pixel_y >= h - 10:
                return False
            
            # Check surrounding area
            region = display_map[pixel_y-5:pixel_y+6, pixel_x-5:pixel_x+6]
            
            # Count different types of pixels
            unknown_pixels = np.sum((region >= 0.3) & (region <= 0.7))
            free_pixels = np.sum(region >= 0.8)
            
            # Still a frontier condition: enough unknown area and some free space
            return unknown_pixels >= 8 and free_pixels >= 3
            
        except Exception as e:
            print(f"⚠️ Error checking frontier validity: {e}")
            return False
            
    def detect_frontiers_on_full_map(self, slam_map_normalized):
        """
        Redesigned frontier detection algorithm on full-resolution map.
        
        Detects white cells with balanced white-gray neighborhoods (no black) + clustering.
        
        Args:
            slam_map_normalized: Normalized SLAM map (0-1 range)
            
        Returns:
            list: List of clustered frontier points with scores
        """
        frontiers = []
        h, w = slam_map_normalized.shape
        
        # Apply same flipping operations for display consistency
        display_map = np.fliplr(slam_map_normalized)
        display_map = np.flipud(display_map)
        
        print(f"🔍 New frontier detection - map size: {h}×{w}")
        print(f"🔍 Map stats: min={display_map.min():.3f}, max={display_map.max():.3f}")
        
        # Define thresholds
        white_threshold = 0.7    # White threshold
        gray_min = 0.25          # Gray lower limit
        gray_max = 0.7          # Gray upper limit
        black_threshold = 0.2   # Black threshold
        
        print(f"🎯 Thresholds: white>={white_threshold:.2f}, gray[{gray_min:.2f}, {gray_max:.2f}], black<{black_threshold:.2f}")
        
        candidate_points = []
        check_radius = 8  # Check radius (7×7 neighborhood)
        
        total_checked = 0
        white_centers = 0
        good_neighborhoods = 0
        
        # Traverse SLAM map with 5-pixel spacing
        for i in range(check_radius, h - check_radius, 5):
            for j in range(check_radius, w - check_radius, 5):
                total_checked += 1
                current_val = display_map[i, j]
                
                # Check if current cell is white
                if current_val >= white_threshold:
                    white_centers += 1
                    
                    # Check neighborhood (7×7)
                    neighborhood = display_map[i-check_radius:i+check_radius+1, 
                                             j-check_radius:j+check_radius+1]
                    
                    # Count pixels in neighborhood
                    white_pixels = np.sum(neighborhood >= white_threshold)
                    gray_pixels = np.sum((neighborhood >= gray_min) & (neighborhood <= gray_max))
                    black_pixels = np.sum(neighborhood < black_threshold)
                    total_pixels = neighborhood.size
                    
                    # Calculate ratios
                    white_ratio = white_pixels / total_pixels
                    gray_ratio = gray_pixels / total_pixels
                    black_ratio = black_pixels / total_pixels
                    
                    # Check conditions: white and gray balanced, minimal black
                    # Tolerance: white 30-70%, gray 30-70%, black <1%
                    if (0.3 <= white_ratio <= 0.7 and 
                        0.3 <= gray_ratio <= 0.7 and 
                        black_ratio < 0.01):
                        
                        good_neighborhoods += 1
                        
                        # Convert to world coordinates
                        world_x = (j / self.map_size_pixels) * self.map_size_meters
                        world_y = (i / self.map_size_pixels) * self.map_size_meters
                        
                        # Calculate score (based on white-gray balance)
                        balance_score = 1.0 - abs(white_ratio - gray_ratio)  # Closer ratios = higher score
                        no_black_bonus = 1.0 - black_ratio  # Less black = higher score
                        score = balance_score * 10 + no_black_bonus * 5
                        
                        candidate_points.append((world_x, world_y, score))
                        
                        print(f"    📍 Candidate frontier ({world_x:.2f}, {world_y:.2f}): "
                              f"white={white_ratio:.1%}, gray={gray_ratio:.1%}, black={black_ratio:.1%}, score={score:.1f}")
        
        print(f"📊 Scan stats: checked={total_checked}, white_centers={white_centers}, qualified={good_neighborhoods}")
        print(f"🔍 Found {len(candidate_points)} candidate frontiers")
        
        # Perform clustering and deduplication
        self.frontier_points = candidate_points
        candidate_points = self.filter_valid_frontier_points()
        
        clustered_frontiers = self.cluster_frontier_points(candidate_points)
        
        print(f"✅ After clustering: {len(clustered_frontiers)} frontiers")
        
        return clustered_frontiers
    
    def cluster_frontier_points(self, candidate_points):
        """
        Cluster frontier points, keeping only one from nearby candidates.
        
        Args:
            candidate_points (list): List of candidate frontier points
            
        Returns:
            list: Clustered frontier points with minimum separation distance
        """
        if not candidate_points:
            return []
        
        # Sort candidates (by score from high to low if needed)
        sorted_candidates = candidate_points
        
        clustered_points = []
        min_cluster_distance = 0.9  # Minimum cluster distance (meters)
        
        print(f"🔗 Starting clustering, min distance threshold: {min_cluster_distance:.1f}m")
        
        for candidate in sorted_candidates:
            # Check if too close to already selected points
            too_close = False
            for existing in clustered_points:
                distance = math.sqrt(
                    (candidate[0] - existing[0])**2 +
                    (candidate[1] - existing[1])**2
                )
                if distance < min_cluster_distance:
                    too_close = True
                    print(f"    🚫 Skip point ({candidate[0]:.2f}, {candidate[1]:.2f}): "
                          f"distance to selected ({existing[0]:.2f}, {existing[1]:.2f}) only {distance:.2f}m")
                    break
            
            if not too_close:
                clustered_points.append((
                    candidate[0],
                    candidate[1],
                    candidate[2]
                ))
        
        return clustered_points
    
    def detect_frontiers_simple_fallback(self, display_map):
        """
        Simplified fallback frontier detection algorithm.
        
        Args:
            display_map: Display-oriented SLAM map
            
        Returns:
            list: List of frontier points detected by fallback algorithm
        """
        print("🔄 Using simplified fallback frontier detection...")
        
        h, w = display_map.shape
        candidate_points = []
        
        # More lenient conditions
        white_threshold = 0.75
        gray_min = 0.35
        gray_max = 0.75
        
        # Scan map with larger spacing
        for i in range(5, h-5, 8):
            for j in range(5, w-5, 8):
                current_val = display_map[i, j]
                
                # Current point is white or light gray
                if current_val >= white_threshold:
                    # Check 5×5 neighborhood
                    neighborhood = display_map[i-3:i+3, j-3:j+3]
                    
                    # Count pixels
                    white_pixels = np.sum(neighborhood >= white_threshold)
                    gray_pixels = np.sum((neighborhood >= gray_min) & (neighborhood <= gray_max))
                    black_pixels = np.sum(neighborhood < 0.35)
                    
                    # Simplified condition: has white and gray, not too much black
                    if white_pixels >= 10 and gray_pixels >= 10 and black_pixels <= 5:
                        # Convert to world coordinates
                        world_x = (j / self.map_size_pixels) * self.map_size_meters
                        world_y = (i / self.map_size_pixels) * self.map_size_meters
                        
                        score = white_pixels + gray_pixels - black_pixels
                        candidate_points.append((world_x, world_y, score))
                        
                        print(f"    🔧 Fallback frontier: ({world_x:.2f}, {world_y:.2f}), "
                              f"white={white_pixels}, gray={gray_pixels}, black={black_pixels}")
        
        # Simple deduplication
        final_points = candidate_points
        
        print(f"🔧 Fallback algorithm found {len(final_points)} frontiers")
        return final_points
    
    def select_new_target(self):
        """
        Select a new target point for exploration.
        
        Filters valid frontier points and selects the best target using
        the frontier explorer.
        """
        if not self.frontier_points:
            return
        
        # First filter out frontiers that don't meet standards
        valid_frontier_points = self.filter_valid_frontier_points()
        
        if not valid_frontier_points:
            print("⚠️ All frontier points fail exploration criteria")
            return
        
        # Use frontier explorer to select best target
        best_target = self.frontier_explorer.select_best_target(
            valid_frontier_points, self.robot.x, self.robot.y, self.robot.theta)
        
        if best_target:
            self.current_target = best_target
            print(f"🎯 Selected new target: ({best_target[0]:.2f}, {best_target[1]:.2f})")
            
            # Plan A* path
            self.plan_astar_path()
    
    def filter_valid_frontier_points(self):
        """
        Filter out frontier points that don't meet exploration criteria.
        
        Returns:
            list: List of valid frontier points worthy of exploration
        """
        if not self.frontier_points:
            return []
        
        valid_points = []
        
        try:
            # Get SLAM map
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            # Flip map
            slam_map = np.fliplr(slam_map)
            slam_map = np.flipud(slam_map)
            
            # Normalize
            slam_map_normalized = slam_map.astype(np.float32) / 255.0
            
            print(f"🔍 Checking exploration value of {len(self.frontier_points)} frontiers")
            
            for i, (fx, fy, area) in enumerate(self.frontier_points):
                # Get frontier position in SLAM map
                frontier_pixel_x = int((fx / self.map_size_meters) * self.map_size_pixels)
                frontier_pixel_y = int((fy / self.map_size_meters) * self.map_size_pixels)
                
                # Check boundaries
                if (frontier_pixel_x < 4 or frontier_pixel_x >= self.map_size_pixels - 4 or
                    frontier_pixel_y < 4 or frontier_pixel_y >= self.map_size_pixels - 4):
                    print(f"   ❌ Frontier{i+1} ({fx:.2f}, {fy:.2f}): out of map bounds")
                    continue
                
                # Check 10x10 area around frontier
                region = slam_map_normalized[frontier_pixel_y-5:frontier_pixel_y+6, 
                                           frontier_pixel_x-5:frontier_pixel_x+6]
                
                # Count pixel types in region
                free_pixels = np.sum(region >= 0.8)  # Free space
                unknown_pixels = np.sum((region >= 0.35) & (region <= 0.7))  # Unknown area
                black_pixels = np.sum(region < 0.35)  # Black obstacles
                
                # Exploration value assessment
                is_valid = True
                reasons = []
                
                # If too little unknown area around target, consider it sufficiently explored
                if unknown_pixels <= 5:
                    is_valid = False
                    reasons.append(f"too little unknown ({unknown_pixels} pixels)")
                
                # If too many black obstacles, not worth exploring
                if black_pixels > 1:
                    is_valid = False
                    reasons.append(f"too many obstacles ({black_pixels} pixels)")
                
                if is_valid:
                    valid_points.append((fx, fy, area))
                    print(f"   ✅ Frontier{i+1} ({fx:.2f}, {fy:.2f}): valid, "
                          f"unknown={unknown_pixels}, free={free_pixels}, obstacles={black_pixels}")
                else:
                    print(f"   ❌ Frontier{i+1} ({fx:.2f}, {fy:.2f}): invalid, {', '.join(reasons)}")
            
            print(f"📊 Frontier filter result: {len(valid_points)}/{len(self.frontier_points)} valid")
            
        except Exception as e:
            print(f"⚠️ Error filtering frontiers: {e}")
            # Return all original frontiers on error
            return self.frontier_points
        
        return valid_points
    
    def plan_astar_path(self):
        """
        Plan path to target using A* algorithm.
        
        Uses current SLAM map to plan optimal path from robot position
        to current target.
        """
        if not self.current_target:
            return
        
        try:
            # Get current SLAM map
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            print(f"🗺️ SLAM map stats: min={slam_map.min()}, max={slam_map.max()}, mean={slam_map.mean():.1f}")
            
            # Count pixel value distribution
            white_count = np.sum(slam_map >= 180)
            gray_count = np.sum((slam_map >= 120) & (slam_map < 180))
            black_count = np.sum(slam_map < 120)
            total_pixels = slam_map.size
            print(f"📊 Pixel distribution: white={white_count}({white_count/total_pixels*100:.1f}%), "
                  f"gray={gray_count}({gray_count/total_pixels*100:.1f}%), "
                  f"black={black_count}({black_count/total_pixels*100:.1f}%)")
            
            # Use A* to plan path
            path = self.astar_planner.plan_path(
                self.robot.x, self.robot.y,
                self.current_target[0], self.current_target[1],
                slam_map
            )
            
            if path and len(path) > 1:
                self.planned_path = path
                self.path_index = 0
                print(f"✅ A* planning success: path contains {len(path)} waypoints")
                
                # Output waypoints for debugging
                for i, (px, py) in enumerate(path):
                    print(f"   Waypoint{i}: ({px:.2f}, {py:.2f})")
            else:
                print(f"❌ A* planning failed, clearing target, selecting new target")
                self.current_target = None
                self.planned_path = []
                self.path_index = 0
        
        except Exception as e:
            print(f"⚠️ Error during A* planning: {e}")
            import traceback
            traceback.print_exc()
            print(f"🔄 Clearing current target, selecting new target")
            self.current_target = None
            self.planned_path = []
            self.path_index = 0
    
    def check_path_validity(self):
        """
        Check if current planned path is valid (no obstacle collisions).
        
        Returns:
            bool: True if path is valid, False if obstacles detected
        """
        if not self.planned_path:
            return True  # If no path, consider it valid
        
        try:
            # Get current SLAM map
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            # Check path starting from current waypoint
            start_index = max(0, self.path_index - 1)  # Start from current or previous waypoint
            
            obstacle_count = 0
            total_checked = 0
            
            for i in range(start_index, len(self.planned_path)):
                path_x, path_y = self.planned_path[i]
                total_checked += 1
                
                # Use same collision detection logic as DWA
                if self.dwa_planner.is_collision_with_slam_map(path_x, path_y, slam_map, self.map_size_meters):
                    obstacle_count += 1
                    
                    # If consecutive points have obstacles, consider path invalid
                    if obstacle_count >= 3:
                        print(f"🚫 Path check: obstacle found near waypoint {i} ({path_x:.2f}, {path_y:.2f})")
                        print(f"📊 Path validity: {total_checked - obstacle_count}/{total_checked} points safe")
                        return False
                else:
                    # Reset obstacle counter (allow occasional single obstacle points)
                    obstacle_count = 0
            
            # If obstacle ratio too high, also consider path invalid
            if total_checked > 0:
                safe_ratio = (total_checked - obstacle_count) / total_checked
                if safe_ratio < 0.8:  # Require at least 80% of path points safe
                    print(f"📊 Path safety ratio too low: {safe_ratio:.1%} < 80%, path invalid")
                    return False
            
            # If enough points checked and most are safe, consider path valid
            if total_checked > 5:  # Only output log when enough points checked
                print(f"✅ Path check: {total_checked - obstacle_count}/{total_checked} points safe, path valid")
            
            return True
            
        except Exception as e:
            print(f"⚠️ Error checking path validity: {e}")
            return True  # On error, consider path valid to avoid excessive replanning
             
    def execute_astar_path_following(self):
        """
        Execute A* path following - enhanced version with distance locking.
        
        Follows planned A* path with waypoint tracking, path validity checking,
        and dynamic adjustment of navigation strategy.
        """
        if not self.current_target:
            return
        
        # If no planned path, try to replan
        if not self.planned_path:
            self.plan_astar_path()
            return
        
        # Check if current path is still valid (no obstacle collisions)
        if not self.check_path_validity():
            print(f"⚠️ New obstacles detected on path, replanning A* path")
            self.plan_astar_path()
            return
        
        # If path following complete, clear target
        if self.path_index >= len(self.planned_path):
            print(f"🎯 A* path following complete")
            self.current_target = None
            self.planned_path = []
            self.path_index = 0
            self.navigation_state = "TURNING"  # Reset state
            return
        
        # Get current waypoint
        current_waypoint = self.planned_path[self.path_index]
        
        # Check if reached current waypoint
        distance_to_waypoint = math.sqrt(
            (current_waypoint[0] - self.robot.x)**2 + 
            (current_waypoint[1] - self.robot.y)**2
        )
        
        # Dynamically adjust reach threshold
        if distance_to_waypoint > self.target_lock_distance:
            reach_threshold = 0.15  # Relax threshold at far distance
        else:
            reach_threshold = 0.15  # Tighten threshold at close distance
        
        if distance_to_waypoint < reach_threshold:
            self.path_index += 3
            self.navigation_state = "TURNING"  # Reset state to turning
            
            if self.path_index < len(self.planned_path):
                next_waypoint = self.planned_path[self.path_index]
                next_distance = math.sqrt(
                    (next_waypoint[0] - self.robot.x)**2 + 
                    (next_waypoint[1] - self.robot.y)**2
                )
                print(f"✅ Reached waypoint {self.path_index-1}, moving to next: ({next_waypoint[0]:.2f}, {next_waypoint[1]:.2f}), distance={next_distance:.2f}m")
            else:
                print(f"🎯 All waypoints complete, target reached!")
                map_array = np.array(self.mapbytes, dtype=np.uint8)
                slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
                
                # Gaussian filtering for noise reduction
                slam_map_filtered = gaussian_filter(slam_map.astype(np.float32), sigma=1.0)
                
                # Normalize to 0-1 range
                slam_map_normalized = (slam_map_filtered - slam_map_filtered.min()) / (slam_map_filtered.max() - slam_map_filtered.min() + 1e-8)
                self.frontier_points = self.detect_frontiers_on_full_map(slam_map_normalized)
                return
        
        # Move toward current waypoint - use improved turn-then-move strategy
        self.move_to_waypoint(current_waypoint)
    
    def move_to_waypoint(self, waypoint):
        """
        Move to specified waypoint - turn-then-move strategy.
        
        Args:
            waypoint (tuple): Target waypoint coordinates (x, y)
        """
        target_x, target_y = waypoint
        
        # Calculate direction and distance to waypoint
        target_angle = math.atan2(target_y - self.robot.y, target_x - self.robot.x)
        angle_diff = target_angle - self.robot.theta
        distance_to_waypoint = math.sqrt((target_x - self.robot.x)**2 + (target_y - self.robot.y)**2)
        
        # Normalize angle
        while angle_diff > math.pi:
            angle_diff -= 2 * math.pi
        while angle_diff < -math.pi:
            angle_diff += 2 * math.pi
        
        # Get SLAM map to check forward safety
        map_array = np.array(self.mapbytes, dtype=np.uint8)
        slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
        
        # State machine: turn first then move
        if self.navigation_state == "TURNING":
            # Turning phase: must complete turning first
            if abs(angle_diff) > self.angle_tolerance:
                max_turn_angle = math.pi / 4  # 45 degrees in radians
                turn_angle = min(abs(angle_diff), max_turn_angle)
                self.robot.theta += math.copysign(turn_angle, angle_diff)
                self.robot.theta = self.robot.theta % (2 * math.pi)
                
                if self.step_counter % 10 == 0:
                    print(f"🔄 Turning phase: angle_diff={math.degrees(angle_diff):.1f}°, turn_angle={math.degrees(turn_angle):.1f}°")
            else:
                # Turning complete, switch to moving phase
                self.navigation_state = "MOVING"
                print(f"✅ Turning complete, switching to moving phase, distance={distance_to_waypoint:.2f}m")
        
        elif self.navigation_state == "MOVING":
            # Moving phase: angle aligned, start moving forward
            # But if angle deviation too large, need to return to turning phase
            if abs(angle_diff) > self.angle_tolerance * 3:  # Allow some angle deviation
                self.navigation_state = "TURNING"
                print(f"⚠️ Angle deviation too large ({math.degrees(angle_diff):.1f}°), returning to turning")
                return
            
            # Move forward to waypoint
            move_speed = min(1.2, distance_to_waypoint * 2.5)  # Dynamically adjust speed
            
            dx = move_speed * self.dt * math.cos(self.robot.theta)
            dy = move_speed * self.dt * math.sin(self.robot.theta)
            
            new_x = self.robot.x + dx
            new_y = self.robot.y + dy
            
            # Check if new position is safe (boundaries + SLAM map)
            if (0.1 <= new_x <= self.map_size_meters - 0.1 and 
                0.1 <= new_y <= self.map_size_meters - 0.1 and
                not self.dwa_planner.is_collision_with_slam_map(new_x, new_y, slam_map, self.map_size_meters)):
                
                self.robot.x = new_x
                self.robot.y = new_y
                self.robot.path.append((self.robot.x, self.robot.y))
                
                if self.step_counter % 15 == 0:
                    print(f"🚀 Moving phase: speed={move_speed:.2f}m/s, distance={distance_to_waypoint:.2f}m")
            else:
                # Forward path unsafe, replan
                print(f"⚠️ Forward path unsafe, replanning A* path")
                self.navigation_state = "TURNING"  # Reset state
                self.plan_astar_path()
    
    def execute_dwa_navigation(self):
        """
        Use DWA for direct navigation to target.
        
        Integrates LiDAR scans and SLAM map for velocity planning
        and obstacle avoidance.
        """
        if not self.current_target:
            return
        
        # Get current LiDAR scan data
        current_scan = self.maze.get_all_dis(self.robot.x, self.robot.y,
                                           math.degrees(self.robot.theta),
                                           self.distance_no_detection_mm)
        
        # Get current SLAM map data
        map_array = np.array(self.mapbytes, dtype=np.uint8)
        slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
        
        # Use DWA to plan velocity, including SLAM map obstacle avoidance
        try:
            target_v, target_omega = self.dwa_planner.plan_velocity(
                self.robot.x, self.robot.y, self.robot.theta,
                self.current_velocity, self.current_angular_velocity,
                self.current_target[0], self.current_target[1],
                current_scan, self.distance_no_detection_mm, self.map_size_meters, slam_map
            )
            
            # Apply DWA planned velocity
            if target_v > 0.1:  # If DWA gives reasonable forward velocity
                self.current_velocity = target_v
                self.current_angular_velocity = target_omega
                
                # Update robot position
                dx = self.current_velocity * self.dt * math.cos(self.robot.theta)
                dy = self.current_velocity * self.dt * math.sin(self.robot.theta)
                self.robot.theta += self.current_angular_velocity * self.dt
                
                new_x = self.robot.x + dx
                new_y = self.robot.y + dy
                
                # Boundary check
                if 0.1 <= new_x <= self.map_size_meters - 0.1 and 0.1 <= new_y <= self.map_size_meters - 0.1:
                    self.robot.x = new_x
                    self.robot.y = new_y
                    self.robot.path.append((self.robot.x, self.robot.y))
                    
                    if self.step_counter % 10 == 0:
                        distance_to_target = math.sqrt(
                            (self.current_target[0] - self.robot.x)**2 + 
                            (self.current_target[1] - self.robot.y)**2
                        )
                        print(f"🤖 DWA+SLAM navigation: v={target_v:.2f}m/s, ω={math.degrees(target_omega):.1f}°/s, distance={distance_to_target:.2f}m")
                else:
                    # Hit boundary, use simple avoidance
                    self.simple_boundary_avoidance()
            else:
                # DWA didn't give reasonable velocity, use backup navigation
                self.backup_navigation()
        
        except Exception as e:
            print(f"⚠️ DWA planning failed: {e}")
            self.backup_navigation()
        
        # Normalize angle
        self.robot.theta = self.robot.theta % (2 * math.pi)
    
    def backup_navigation(self):
        """
        Backup navigation when DWA fails.
        
        Uses simple turn-and-move strategy with SLAM map collision checking.
        """
        # Get SLAM map
        map_array = np.array(self.mapbytes, dtype=np.uint8)
        slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
        
        # Calculate direction to target
        target_angle = math.atan2(self.current_target[1] - self.robot.y, 
                                 self.current_target[0] - self.robot.x)
        angle_diff = target_angle - self.robot.theta
        
        # Normalize angle
        while angle_diff > math.pi:
            angle_diff -= 2 * math.pi
        while angle_diff < -math.pi:
            angle_diff += 2 * math.pi
        
        # Check forward obstacles
        current_scan = self.maze.get_all_dis(self.robot.x, self.robot.y,
                                           math.degrees(self.robot.theta),
                                           self.distance_no_detection_mm)
        front_distance = current_scan[0] / 1000.0 if len(current_scan) > 0 and current_scan[0] > 0 else 4.0
        
        if abs(angle_diff) > 0.2:
            # Turn toward target - limit maximum turn to 45° per step
            max_turn_angle = math.pi / 4  # 45 degrees in radians
            turn_angle = min(abs(angle_diff), max_turn_angle)
            self.robot.theta += math.copysign(turn_angle, angle_diff)
            print(f"🔄 Turning to target: angle_diff={math.degrees(angle_diff):.1f}°, turn_angle={math.degrees(turn_angle):.1f}°")
        elif front_distance > 0.4:
            # Check if forward direction is safe (avoid hitting walls in SLAM map)
            move_speed = min(1.0, front_distance * 2)
            dx = move_speed * self.dt * math.cos(self.robot.theta)
            dy = move_speed * self.dt * math.sin(self.robot.theta)
            
            new_x = self.robot.x + dx
            new_y = self.robot.y + dy
            
            # Check if new position would collide with SLAM map
            if (0.1 <= new_x <= self.map_size_meters - 0.1 and 
                0.1 <= new_y <= self.map_size_meters - 0.1 and
                not self.dwa_planner.is_collision_with_slam_map(new_x, new_y, slam_map)):
                self.robot.x = new_x
                self.robot.y = new_y
                self.robot.path.append((self.robot.x, self.robot.y))
            else:
                # Forward path unsafe, turn for avoidance
                print(f"⚠️ Backup navigation detected SLAM map collision, turning for avoidance")
                self.simple_boundary_avoidance()
        else:
            # Obstacle avoidance turn
            self.simple_boundary_avoidance()
    
    def simple_boundary_avoidance(self):
        """
        Simple boundary and obstacle avoidance.
        
        Checks left and right distances and turns toward the more open direction.
        """
        current_scan = self.maze.get_all_dis(self.robot.x, self.robot.y,
                                           math.degrees(self.robot.theta),
                                           self.distance_no_detection_mm)
        
        # Check left and right directions
        left_distance = current_scan[45] / 1000.0 if len(current_scan) > 45 and current_scan[45] > 0 else 4.0
        right_distance = current_scan[315] / 1000.0 if len(current_scan) > 315 and current_scan[315] > 0 else 4.0
        
        if left_distance > right_distance:
            self.robot.theta += math.pi/3 * self.dt  # Turn left 60°/s
        else:
            self.robot.theta -= math.pi/3 * self.dt  # Turn right 60°/s
        
        print(f"🚧 Avoidance turn: left={left_distance:.2f}m, right={right_distance:.2f}m")
    
    def is_target_reached(self):
        """
        Check if target has been reached.
        
        Returns:
            bool: True if robot is within threshold distance of target
        """
        if not self.current_target:
            return False
        
        distance = math.sqrt(
            (self.current_target[0] - self.robot.x)**2 + 
            (self.current_target[1] - self.robot.y)**2
        )
        
        reached = distance < self.target_reached_threshold
        if reached:
            print(f"📍 Target reached: distance={distance:.2f}m < threshold={self.target_reached_threshold:.2f}m")
        
        return reached
        
    def is_target_invalid(self):
        """
        Check if target is still valid (still in unknown area).
        
        Returns:
            bool: True if target is invalid, False if still valid
        """
        if not self.current_target:
            return True
        
        try:
            # Get target position in SLAM map
            target_pixel_x = int((self.current_target[0] / self.map_size_meters) * self.map_size_pixels)
            target_pixel_y = int((self.current_target[1] / self.map_size_meters) * self.map_size_pixels)
            
            # Flip coordinates to match display
            target_pixel_x = self.map_size_pixels - 1 - target_pixel_x
            target_pixel_y = self.map_size_pixels - 1 - target_pixel_y
            
            # Check boundaries
            if (target_pixel_x < 4 or target_pixel_x >= self.map_size_pixels - 4 or
                target_pixel_y < 4 or target_pixel_y >= self.map_size_pixels - 4):
                print(f"⚠️ Target exceeds map boundaries, marked invalid")
                return True
            
            # Get SLAM map
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            # Flip map
            slam_map = np.fliplr(slam_map)
            slam_map = np.flipud(slam_map)
            
            # Normalize
            slam_map_normalized = slam_map.astype(np.float32) / 255.0
            
            # Check 10x10 area around target
            region = slam_map_normalized[target_pixel_y-5:target_pixel_y+6, target_pixel_x-5:target_pixel_x+6]
            
            # Count pixel types in region
            free_pixels = np.sum(region >= 0.8)  # Free space
            unknown_pixels = np.sum((region >= 0.25) & (region <= 0.7))  # Unknown area
            
            return False
            
        except Exception as e:
            print(f"⚠️ Error checking target validity: {e}")
            return True
        
    def fallback_exploration(self):
        """
        Fallback exploration strategy when no frontier points available.
        
        Searches for most open direction and navigates toward it with
        SLAM-based obstacle avoidance.
        """
        # Get LiDAR scan data
        current_scan = self.maze.get_all_dis(self.robot.x, self.robot.y,
                                           math.degrees(self.robot.theta),
                                           self.distance_no_detection_mm)
        
        # Check forward obstacles
        front_distance = current_scan[0] / 1000.0 if len(current_scan) > 0 and current_scan[0] > 0 else 4.0
        
        if front_distance < 0.5:  # Obstacle ahead
            # Find most open direction
            best_angle = 0
            max_distance = 0
            
            for angle_deg in range(0, 360, 30):  # Check every 30 degrees
                if angle_deg < len(current_scan):
                    scan_distance = current_scan[angle_deg] / 1000.0 if current_scan[angle_deg] > 0 else 4.0
                    if scan_distance > max_distance:
                        max_distance = scan_distance
                        best_angle = angle_deg
            
            # Turn toward most open direction
            target_angle = self.robot.theta + math.radians(best_angle)
            angle_diff = target_angle - self.robot.theta
            
            # Normalize angle
            while angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            while angle_diff < -math.pi:
                angle_diff += 2 * math.pi
            
            # Turn - limit maximum turn to 45° per step
            max_turn_angle = math.pi / 4  # 45 degrees in radians
            turn_angle = min(abs(angle_diff), max_turn_angle)
            self.robot.theta += math.copysign(turn_angle, angle_diff)
            self.robot.theta = self.robot.theta % (2 * math.pi)
            
            if self.step_counter % 20 == 0:
                print(f"🔄 Fallback explore: turn to open dir {best_angle}°, dist={max_distance:.2f}m, turn_angle={math.degrees(turn_angle):.1f}°")
        else:
            # Forward is safe, move forward
            move_speed = min(self.robot.speed * 1.8, 1.2)  # Increase fallback exploration speed
            dx = move_speed * self.dt * math.cos(self.robot.theta)
            dy = move_speed * self.dt * math.sin(self.robot.theta)
            
            new_x = self.robot.x + dx
            new_y = self.robot.y + dy
            
            # Get SLAM map for collision check
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            # Boundary and SLAM map collision check
            if (0.1 <= new_x <= self.map_size_meters - 0.1 and 
                0.1 <= new_y <= self.map_size_meters - 0.1 and
                not self.dwa_planner.is_collision_with_slam_map(new_x, new_y, slam_map, self.map_size_meters)):
                self.robot.x = new_x
                self.robot.y = new_y
                self.robot.path.append((self.robot.x, self.robot.y))
                
                if self.step_counter % 20 == 0:
                    print(f"🚀 Fallback explore: moving forward, speed={move_speed:.2f}m/s")
            else:
                # Hit boundary or SLAM map obstacle, random turn - limit to 45° range
                self.robot.theta += random.uniform(-math.pi/4, math.pi/4)
                self.robot.theta = self.robot.theta % (2 * math.pi)
                if self.step_counter % 20 == 0:
                    print(f"🔄 Fallback explore: avoidance turn")
        
        # Occasionally add some randomness to prevent getting stuck in loops
        if random.random() < 0.1:
            self.robot.theta += random.uniform(-0.5, 0.5)
            self.robot.theta = self.robot.theta % (2 * math.pi)

    def start_simulation(self):
        """
        Start the simulation.
        
        Enables simulation loop and updates button states.
        """
        self.is_running = True
        self.start_button.config(state='disabled')
        self.pause_button.config(state='normal')
        
        # Start the simulation loop
        self.simulation_loop()
    
    def pause_simulation(self):
        """
        Pause the simulation.
        
        Stops simulation loop and updates button states.
        """
        self.is_running = False
        self.start_button.config(state='normal')
        self.pause_button.config(state='disabled')
    
    def reset_simulation(self):
        """
        Reset the simulation.
        
        Resets robot position, exploration state, and SLAM map to initial conditions.
        """
        self.is_running = False
        self.start_button.config(state='normal')
        self.pause_button.config(state='disabled')
        
        # Reset robot position
        entrance = self.maze.entrances[0].coords[0]
        self.robot.x = entrance[0] + 0.5
        self.robot.y = entrance[1] + 0.5
        self.robot.theta = 0.0
        self.robot.path = [(self.robot.x, self.robot.y)]
        
        # Reset exploration state
        self.current_target = None
        self.planned_path = []
        self.path_index = 0
        self.frontier_points = []
        self.exploration_complete = False
        self.step_counter = 0
        
        # Reset exploration phase state
        self.exploration_phase = "EXPLORING"
        self.final_path = []
        self.is_simulation_complete = False
        
        # Reset robot state
        self.current_velocity = 0.0
        self.current_angular_velocity = 0.0
        
        # Reset navigation state
        self.navigation_state = "TURNING"
        
        # Reset anti-stuck mechanisms
        self.stuck_counter = 0
        self.last_positions = []
        
        # Reset SLAM
        self.mapbytes = bytearray(self.map_size_pixels * self.map_size_pixels)
        
        # Update display
        self.update_slam()
        self.update_display()
        
        print("🔄 Simulation reset")
    
    def simulation_loop(self):
        """
        Main simulation loop.
        
        Executes one step of exploration, updates SLAM, and schedules next iteration.
        """
        if self.is_running:
            # Execute intelligent exploration step
            self.intelligent_exploration_step()
            
            # Update SLAM
            self.update_slam()
            
            # Update display
            self.update_display()
            
            # Schedule next iteration
            self.root.after(int(self.dt * 1000), self.simulation_loop)
    
    def update_speed(self, value):
        """
        Update robot speed.
        
        Args:
            value: New speed value from GUI slider
        """
        self.robot.speed = float(value)
    
    def change_robot_pose_to_slam_pose(self):
        """
        Convert robot pose to SLAM coordinate system.
        
        Returns:
            tuple: (x, y, theta) in SLAM coordinates
        """
        x = 1000 * (self.map_size_meters - self.robot.x)
        y = 1000 * (self.map_size_meters - self.robot.y)
        theta = math.degrees(self.robot.theta)
        return x, y, theta
    
    def update_slam(self):
        """
        Update SLAM map with current LiDAR scan.
        
        Performs SLAM update and stores scan data for analysis.
        """
        x, y, theta = self.change_robot_pose_to_slam_pose()
        self.slam.update(self.maze.get_all_dis(self.robot.x, self.robot.y, 
                                               math.degrees(self.robot.theta),
                                               self.distance_no_detection_mm))
        print(self.maze.get_all_dis(self.robot.x, self.robot.y, 
                                    math.degrees(self.robot.theta),
                                    self.distance_no_detection_mm))
        self.ridar_information.append((x, y, theta, 
                                      self.maze.get_all_dis(self.robot.x, self.robot.y, 
                                                           math.degrees(self.robot.theta),
                                                           self.distance_no_detection_mm)))
        old_mapbytes = self.mapbytes.copy()
        self.slam.getmap(self.mapbytes)
        # 比较新旧地图，保持黑色区域不变
        # if old_mapbytes != self.mapbytes:
        # old_map_array = np.array(old_mapbytes, dtype=np.uint8)
        # new_map_array = np.array(self.mapbytes, dtype=np.uint8)
        # # 如果旧地图是全黑的，直接使用新地图
        # if np.all(old_map_array < 50):
        #     pass  # 不进行任何处理，直接使用新地图
        # else:
        #     # 找到旧地图中的黑色区域（像素值<50）
        #     black_mask = old_map_array < 90
                
        #     # 将新地图中对应位置的像素值强制设为旧地图的值
        #     new_map_array[black_mask] = np.minimum(old_map_array[black_mask], new_map_array[black_mask])
                
        #     # 更新mapbytes
        #     self.mapbytes = bytearray(new_map_array)

    def draw_real_map(self):
        """
        Draw the real maze map.
        
        Visualizes the true maze layout with walls, start/end positions,
        LiDAR scans, and robot trajectory.
        """
        self.ax_real.clear()
        
        # Set up plot
        self.ax_real.set_xlim(0, self.rows)
        self.ax_real.set_ylim(0, self.cols)
        self.ax_real.set_aspect('equal')
        self.ax_real.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
        self.ax_real.set_title('Real Maze Map with LiDAR Scan', fontsize=14, fontweight='bold', 
                              color='#2c3e50', pad=20)
        self.ax_real.set_xlabel('X Coordinate (meters)', fontsize=12, color='#34495e')
        self.ax_real.set_ylabel('Y Coordinate (meters)', fontsize=12, color='#34495e')
        
        # Draw maze walls
        self.plot_maze_walls(self.ax_real)
        
        # Draw start and end point markers
        # Start point (green square)
        self.ax_real.scatter(self.robot.start_x, self.robot.start_y, 
                           c='green', s=200, marker='s', 
                           edgecolors='darkgreen', linewidth=3, 
                           label='Start', alpha=0.8)
        self.ax_real.text(self.robot.start_x + 0.1, self.robot.start_y + 0.1, 
                         'START', fontsize=10, fontweight='bold', color='darkgreen')
        
        # End point (red square)
        self.ax_real.scatter(self.robot.end_x, self.robot.end_y, 
                           c='red', s=200, marker='s', 
                           edgecolors='darkred', linewidth=3, 
                           label='End', alpha=0.8)
        self.ax_real.text(self.robot.end_x + 0.1, self.robot.end_y + 0.1, 
                         'END', fontsize=10, fontweight='bold', color='darkred')
        
        # Draw LiDAR scan
        self.plot_lidar_scan(self.ax_real)
        
        # Draw robot
        self.plot_robot(self.ax_real)
        
        # Add legend to right side
        legend_elements = []
        legend_labels = []
        
        # Start point
        legend_elements.append(plt.Line2D([0], [0], marker='s', color='green', 
                                        markeredgecolor='darkgreen', linewidth=0, markersize=10))
        legend_labels.append('Start')
        
        # End point
        legend_elements.append(plt.Line2D([0], [0], marker='s', color='red', 
                                        markeredgecolor='darkred', linewidth=0, markersize=10))
        legend_labels.append('End')
        
        # Robot position
        legend_elements.append(plt.Line2D([0], [0], marker='o', color='blue', 
                                        markeredgecolor='navy', linewidth=0, markersize=8))
        legend_labels.append('Robot Position')
        
        # Robot heading
        legend_elements.append(plt.Line2D([0], [0], color='limegreen', linewidth=3, alpha=0.8))
        legend_labels.append('Robot Heading')
        
        # True trajectory
        if len(self.robot.path) > 1:
            legend_elements.append(plt.Line2D([0], [0], color='darkorange', linewidth=2, alpha=0.8))
            legend_labels.append('True Path')
        
        # LiDAR scan
        legend_elements.append(plt.Line2D([0], [0], color='dodgerblue', linewidth=2, 
                                        linestyle='--', alpha=0.6))
        legend_labels.append('LiDAR Range')
        
        # Forward ray
        legend_elements.append(plt.Line2D([0], [0], color='limegreen', linewidth=4, alpha=0.9))
        legend_labels.append('Forward Ray')
        
        # Obstacle detection
        legend_elements.append(plt.Line2D([0], [0], color='red', linewidth=1.5, alpha=0.7))
        legend_labels.append('Obstacle Detection')
        
        # Place legend on right side
        if legend_elements:
            self.ax_real.legend(legend_elements, legend_labels, 
                              bbox_to_anchor=(1.05, 1), loc='upper left',
                              frameon=True, fancybox=True, shadow=True, 
                              fontsize=8, borderpad=0.5, columnspacing=0.5)
        
        # Update canvas
        self.canvas_real.draw()

    def draw_slam_map(self):
        """
        Draw the SLAM map.
        
        Visualizes the SLAM-generated map with robot position, trajectory,
        frontier points, and planned path.
        """
        self.ax_slam.clear()
        
        # Get SLAM map data
        map_array = np.array(self.mapbytes, dtype=np.uint8)
        map_image = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
        
        # Flip image to match coordinate system
        map_image = np.fliplr(map_image)
        map_image = np.flipud(map_image)
        
        # Display SLAM map
        im = self.ax_slam.imshow(map_image, cmap='gray', origin='lower',
                                extent=[0, self.map_size_meters, 0, self.map_size_meters],
                                alpha=0.8)
        
        # Mark start point (green square)
        # Convert start coordinates to SLAM display coordinates
        start_slam_x = 1000 * (self.map_size_meters - self.robot.start_x)
        start_slam_y = 1000 * (self.map_size_meters - self.robot.start_y)
        start_display_x = self.map_size_meters * 1000 - start_slam_x
        start_display_y = self.map_size_meters * 1000 - start_slam_y
        start_pixel_x = (start_display_x / (self.map_size_meters * 1000)) * self.map_size_meters
        start_pixel_y = (start_display_y / (self.map_size_meters * 1000)) * self.map_size_meters
        
        # 确保起点坐标在边界内
        start_pixel_x = max(0, min(self.map_size_meters, start_pixel_x))
        start_pixel_y = max(0, min(self.map_size_meters, start_pixel_y))
        
        self.ax_slam.scatter(start_pixel_x, start_pixel_y, 
                           c='green', s=200, marker='s', 
                           edgecolors='darkgreen', linewidth=3, 
                           label='起点', alpha=0.8)
        self.ax_slam.text(start_pixel_x + 0.1, start_pixel_y + 0.1, 
                         'START', fontsize=9, fontweight='bold', color='darkgreen')

        # 检查终点是否可达，如果可达则标注
        # 使用已经reshape的2D map_image数组，但不使用翻转后的版本
        map_2d = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
        endpoint_reachable = self.check_endpoint_reachable(map_2d)
        if endpoint_reachable:
            # 转换终点坐标到SLAM显示坐标
            end_slam_x = 1000 * (self.map_size_meters - self.robot.end_x)
            end_slam_y = 1000 * (self.map_size_meters - self.robot.end_y)
            end_display_x = self.map_size_meters * 1000 - end_slam_x
            end_display_y = self.map_size_meters * 1000 - end_slam_y
            end_pixel_x = (end_display_x / (self.map_size_meters * 1000)) * self.map_size_meters
            end_pixel_y = (end_display_y / (self.map_size_meters * 1000)) * self.map_size_meters
            
            # 确保终点坐标在边界内
            end_pixel_x = max(0, min(self.map_size_meters, end_pixel_x))
            end_pixel_y = max(0, min(self.map_size_meters, end_pixel_y))
            
            self.ax_slam.scatter(end_pixel_x, end_pixel_y, 
                               c='red', s=200, marker='s', 
                               edgecolors='darkred', linewidth=3, 
                               label='终点(可达)', alpha=0.8)
            self.ax_slam.text(end_pixel_x + 0.1, end_pixel_y + 0.1, 
                             'END', fontsize=9, fontweight='bold', color='darkred')

        # 获取机器人在SLAM坐标系中的位置
        slam_x, slam_y, slam_theta = self.change_robot_pose_to_slam_pose()

        # 转换为显示坐标
        slam_x = self.map_size_meters * 1000 - slam_x
        slam_y = self.map_size_meters * 1000 - slam_y
        pixel_x = (slam_x / (self.map_size_meters * 1000)) * self.map_size_meters
        pixel_y = (slam_y / (self.map_size_meters * 1000)) * self.map_size_meters

        # 确保坐标在边界内
        pixel_x = max(0, min(self.map_size_meters, pixel_x))
        pixel_y = max(0, min(self.map_size_meters, pixel_y))

        # 绘制机器人位置（红色圆圈）
        self.ax_slam.plot(pixel_x, pixel_y, 'o', color='red', markersize=10, 
                         markeredgecolor='darkred', markeredgewidth=2, label='机器人位置')

        # 绘制机器人方向（绿色箭头）
        arrow_length = 0.3
        arrow_end_x = pixel_x + arrow_length * math.cos(math.radians(slam_theta))
        arrow_end_y = pixel_y + arrow_length * math.sin(math.radians(slam_theta))
        self.ax_slam.arrow(pixel_x, pixel_y,
                          arrow_end_x - pixel_x, arrow_end_y - pixel_y,
                          head_width=0.15, head_length=0.15, fc='limegreen', ec='darkgreen',
                          linewidth=2, alpha=0.8)

        # 绘制边界点（前沿点）
        if self.frontier_points:
            frontier_x = []
            frontier_y = []
            for fx, fy, area in self.frontier_points:
                frontier_x.append(fx)
                frontier_y.append(fy)
            
            self.ax_slam.scatter(frontier_x, frontier_y, c='cyan', s=100, marker='*', 
                               edgecolors='blue', linewidth=2, label='前沿边界点', alpha=0.9)
        
        # 高亮当前目标点
        if self.current_target:
            self.ax_slam.scatter(self.current_target[0], self.current_target[1], 
                               c='red', s=200, marker='X', 
                               edgecolors='darkred', linewidth=3, label='当前目标点', alpha=0.9)

        # 绘制SLAM轨迹
        if len(self.robot.path) > 1:
            slam_path_x = []
            slam_path_y = []
            for i in range(len(self.robot.path)):
                real_x, real_y = self.robot.path[i]
                # 转换为SLAM坐标
                s_x = 1000 * (self.map_size_meters - real_x)
                s_y = 1000 * (self.map_size_meters - real_y)

                # 转换为显示坐标
                s_x = self.map_size_meters * 1000 - s_x
                s_y = self.map_size_meters * 1000 - s_y
                p_x = (s_x / (self.map_size_meters * 1000)) * self.map_size_meters
                p_y = (s_y / (self.map_size_meters * 1000)) * self.map_size_meters

                slam_path_x.append(p_x)
                slam_path_y.append(p_y)

            self.ax_slam.plot(slam_path_x, slam_path_y, 'purple', linewidth=2, 
                             alpha=0.8, label='SLAM轨迹', linestyle='-')

        # 绘制A*规划路径
        if self.planned_path and len(self.planned_path) > 1:
            path_x = [p[0] for p in self.planned_path]
            path_y = [p[1] for p in self.planned_path]
            
            # 根据探索阶段选择不同的路径样式
            if (self.exploration_phase == "FINAL_NAVIGATION" or self.exploration_phase == "COMPLETED")and self.final_path:
                # 最终路径：特殊标注（粗红色实线）
                self.ax_slam.plot(path_x, path_y, 'red', linewidth=3, alpha=0.9, 
                                linestyle='-', label='最短路径(起点→终点)', zorder=10)
                
                # 添加路径点标记
                self.ax_slam.scatter(path_x, path_y, c='yellow', s=50, marker='o', 
                                   edgecolors='red', linewidth=2, alpha=0.8, zorder=11)
                
                # 特别标注起点和终点
                if len(path_x) > 0:
                    # 路径起点（绿色大圆圈）
                    self.ax_slam.scatter(path_x[0], path_y[0], c='lime', s=300, marker='o', 
                                       edgecolors='darkgreen', linewidth=4, 
                                       label='路径起点', alpha=0.9, zorder=12)
                    
                    # 路径终点（红色大X）
                    self.ax_slam.scatter(path_x[-1], path_y[-1], c='crimson', s=400, marker='X', 
                                       edgecolors='darkred', linewidth=4, 
                                       label='路径终点', alpha=0.9, zorder=12)
            else:
                # 普通A*路径：蓝色实线
                self.ax_slam.plot(path_x, path_y, 'blue', linewidth=3, alpha=0.8, 
                                linestyle='-', label='A*规划路径')
            
            # 标记当前目标路径点
            if self.path_index < len(self.planned_path):
                current_wp = self.planned_path[self.path_index]
                self.ax_slam.scatter(current_wp[0], current_wp[1], 
                                   c='orange', s=120, marker='o', 
                                   edgecolors='red', linewidth=2, label='当前路径点', alpha=0.9)



        # 设置图表属性
        self.ax_slam.set_xlim(0, self.map_size_meters)
        self.ax_slam.set_ylim(0, self.map_size_meters)
        self.ax_slam.set_aspect('equal')
        self.ax_slam.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
        self.ax_slam.set_title('SLAM建图与智能探索导航', fontsize=14, fontweight='bold',
                              color='#2c3e50', pad=20)
        self.ax_slam.set_xlabel('X坐标 (米)', fontsize=12, color='#34495e')
        self.ax_slam.set_ylabel('Y坐标 (米)', fontsize=12, color='#34495e')

        # 添加图例到右侧外部
        legend_elements = []
        legend_labels = []
        
        # 首先添加当前状态信息
        status_text = ""
        if self.exploration_phase == "EXPLORING":
            status_text = "状态: 探索中"
        elif self.exploration_phase == "RETURNING_TO_START":
            status_text = "状态: 返回起点"
        elif self.exploration_phase == "PLANNING_FINAL_PATH":
            status_text = "状态: 规划最短路径"
        elif self.exploration_phase == "FINAL_NAVIGATION":
            status_text = "状态: 前往终点"
        elif self.exploration_phase == "COMPLETED":
            status_text = "状态: 仿真完成"
        
        # 添加状态标识（使用不可见的线条作为占位符）
        legend_elements.append(plt.Line2D([0], [0], color='none'))
        legend_labels.append(status_text)
        
        # 添加分隔线
        legend_elements.append(plt.Line2D([0], [0], color='gray', linewidth=1))
        legend_labels.append('─────────────')
        
        # 起点
        legend_elements.append(plt.Line2D([0], [0], marker='s', color='green', 
                                        markeredgecolor='darkgreen', linewidth=0, markersize=10))
        legend_labels.append('起点')
        
        # 终点（只有在可达时才添加）
        if endpoint_reachable:
            legend_elements.append(plt.Line2D([0], [0], marker='s', color='red', 
                                            markeredgecolor='darkred', linewidth=0, markersize=10))
            legend_labels.append('终点(可达)')
        
        # 机器人位置
        legend_elements.append(plt.Line2D([0], [0], marker='o', color='red', 
                                        markeredgecolor='darkred', linewidth=0, markersize=8))
        legend_labels.append('机器人位置')
            
        if len(self.robot.path) > 1:
            legend_elements.append(plt.Line2D([0], [0], color='purple', linewidth=2, alpha=0.8))
            legend_labels.append('SLAM轨迹')
            
        if self.frontier_points:
            legend_elements.append(plt.Line2D([0], [0], marker='*', color='cyan', 
                                            markeredgecolor='blue', linewidth=0, markersize=8))
            legend_labels.append('前沿边界点')
            
        if self.current_target:
            legend_elements.append(plt.Line2D([0], [0], marker='X', color='red', 
                                            markeredgecolor='darkred', linewidth=0, markersize=10))
            legend_labels.append('当前目标点')
            
        # 根据探索阶段添加不同的路径图例
        if self.planned_path:
            if self.exploration_phase == "FINAL_NAVIGATION" and self.final_path:
                # 最终路径图例
                legend_elements.append(plt.Line2D([0], [0], color='red', linewidth=5, alpha=0.9))
                legend_labels.append('最短路径')
                
                if len(self.final_path) > 0:
                    # 路径起点图例
                    legend_elements.append(plt.Line2D([0], [0], marker='o', color='lime', 
                                                    markeredgecolor='darkgreen', linewidth=0, markersize=12))
                    legend_labels.append('路径起点')
                    
                    # 路径终点图例
                    legend_elements.append(plt.Line2D([0], [0], marker='X', color='crimson', 
                                                    markeredgecolor='darkred', linewidth=0, markersize=14))
                    legend_labels.append('路径终点')
            else:
                # 普通A*路径图例
                legend_elements.append(plt.Line2D([0], [0], color='blue', linewidth=2, alpha=0.8))
                legend_labels.append('A*规划路径')
            
        if self.path_index < len(self.planned_path) if self.planned_path else False:
            legend_elements.append(plt.Line2D([0], [0], marker='o', color='orange', 
                                            markeredgecolor='red', linewidth=0, markersize=8))
            legend_labels.append('当前路径点')

        # 将图例放在右侧外部
        if legend_elements:
            self.ax_slam.legend(legend_elements, legend_labels, 
                              bbox_to_anchor=(1.05, 1), loc='upper left',
                              frameon=True, fancybox=True, shadow=True, 
                              fontsize=8, borderpad=0.5, columnspacing=0.5)

        # 更新画布
        self.canvas_slam.draw()

    def clear_path(self):
        """
        Clear movement trajectory.
        
        Resets the robot's path history while keeping current position.
        """
        self.robot.path = [(self.robot.x, self.robot.y)]
        self.update_display()
        print("Path cleared")
    
    def update_info(self):
        """
        Update robot position information display.
        
        Updates GUI labels with current robot status, position, and exploration state.
        """
        # Display current speed (DWA speed or set speed)
        display_speed = self.current_velocity if self.current_velocity > 0 else self.robot.speed
        info_text = f"📍 Position: ({self.robot.x:.2f}, {self.robot.y:.2f}) 🧭 Angle: {math.degrees(self.robot.theta):.1f}° 🏃 Speed: {display_speed:.2f} m/s"
        self.info_label.config(text=info_text)
        
        # Update status
        path_count = len(self.robot.path)
        frontier_count = len(self.frontier_points)
        
        # Update status display based on exploration phase
        if self.is_running:
            if self.exploration_phase == "EXPLORING":
                if self.current_target:
                    target_distance = math.sqrt((self.current_target[0] - self.robot.x)**2 + 
                                               (self.current_target[1] - self.robot.y)**2)
                    status = f"🔍 Exploring (target {target_distance:.1f}m)"
                elif frontier_count > 0:
                    status = "🔍 Searching target"
                else:
                    status = "🔍 Fallback exploration"
            elif self.exploration_phase == "RETURNING_TO_START":
                start_distance = math.sqrt((self.robot.start_x - self.robot.x)**2 + 
                                          (self.robot.start_y - self.robot.y)**2)
                status = f"🏠 Returning (distance {start_distance:.1f}m)"
            elif self.exploration_phase == "PLANNING_FINAL_PATH":
                status = "🗺️ Planning path"
            elif self.exploration_phase == "FINAL_NAVIGATION":
                end_distance = math.sqrt((self.robot.end_x - self.robot.x)**2 + 
                                        (self.robot.end_y - self.robot.y)**2)
                status = f"🎯 To destination (distance {end_distance:.1f}m)"
            elif self.exploration_phase == "COMPLETED":
                status = "✅ Complete"
            else:
                status = "🔍 Exploring"
        else:
            status = "⏸️ Paused"
        
        target_info = f"Target: ({self.current_target[0]:.1f}, {self.current_target[1]:.1f})" if self.current_target else "No target"
        radar_text = f"📡 LiDAR: {self.distance_no_detection_mm / 1000:.1f}m |{status} |🛤️Path: {path_count} |🔍Frontiers: {frontier_count} |{target_info}"
        self.radar_label.config(text=radar_text)
    
    def update_display(self):
        """
        Update all display components.
        
        Refreshes both map visualizations and status information.
        """
        self.draw_real_map()
        self.draw_slam_map()
        self.update_info()
    
    def run(self):
        """
        Run the simulation.
        
        Initializes display and starts the main GUI event loop.
        """
        # Initial display
        self.update_slam()
        self.update_display()
        
        # Start GUI main loop
        self.root.mainloop()

    def check_endpoint_reachable(self, slam_map):
        """
        Check if endpoint and its surrounding 3x3 region are passable in SLAM map.
        
        Args:
            slam_map: SLAM occupancy grid map
            
        Returns:
            bool: True if endpoint is reachable, False otherwise
        """
        try:
            # Ensure step_counter is initialized (prevent error on first call)
            if not hasattr(self, 'step_counter'):
                self.step_counter = 0
            
            # Check input parameters
            if slam_map is None:
                print("⚠️ SLAM map is empty, cannot check endpoint")
                return False
            
            # 确保slam_map是2D数组
            if len(slam_map.shape) != 2:
                print(f"⚠️ SLAM地图维度错误: {slam_map.shape}，需要2D数组")
                return False
            
            # 检查地图尺寸
            if slam_map.shape[0] != self.map_size_pixels or slam_map.shape[1] != self.map_size_pixels:
                print(f"⚠️ SLAM map size error: {slam_map.shape}, expected: ({self.map_size_pixels}, {self.map_size_pixels})")
                return False
            
            # Convert endpoint coordinates to SLAM pixel coordinates
            end_slam_x = 1000 * (self.map_size_meters - self.robot.end_x)
            end_slam_y = 1000 * (self.map_size_meters - self.robot.end_y)
            
            # Convert to display coordinates
            end_display_x = self.map_size_meters * 1000 - end_slam_x
            end_display_y = self.map_size_meters * 1000 - end_slam_y
            
            # Convert to pixel coordinates
            end_pixel_x = int((end_display_x / (self.map_size_meters * 1000)) * self.map_size_pixels)
            end_pixel_y = int((end_display_y / (self.map_size_meters * 1000)) * self.map_size_pixels)
            
            # Check boundaries
            if (end_pixel_x < 3 or end_pixel_x >= self.map_size_pixels - 3 or
                end_pixel_y < 3 or end_pixel_y >= self.map_size_pixels - 3):
                print(f"⚠️ Endpoint exceeds boundaries: ({end_pixel_x}, {end_pixel_y})")
                return False
            
            # Safely flip map (check if 2D array first)
            try:
                flipped_map = np.fliplr(slam_map)
                flipped_map = np.flipud(flipped_map)
            except Exception as flip_error:
                print(f"⚠️ Error flipping map: {flip_error}")
                # If flipping fails, use original map
                flipped_map = slam_map
            
            # Check 3x3 region
            try:
                region = flipped_map[end_pixel_y-1:end_pixel_y+2, end_pixel_x-1:end_pixel_x+2]
                
                # Check if region is empty
                if region.size == 0:
                    print(f"⚠️ Endpoint region is empty: ({end_pixel_x}, {end_pixel_y})")
                    return False
                
                # Count white pixels (traversable area)
                white_threshold = 150  # White threshold
                white_pixels = np.sum(region >= white_threshold)
                total_pixels = region.size
                
                # If at least 70% of 3x3 region is white (traversable), endpoint is reachable
                white_ratio = white_pixels / total_pixels
                is_reachable = white_ratio >= 0.7
                
                if self.step_counter % 50 == 0:  # Output every 50 steps to avoid log spam
                    if is_reachable:
                        print(f"✅ Endpoint reachable: {white_pixels}/{total_pixels} pixels traversable in 3x3 region ({white_ratio:.1%})")
                    else:
                        print(f"❌ Endpoint unreachable: only {white_pixels}/{total_pixels} pixels traversable in 3x3 region ({white_ratio:.1%})")
                    
                return is_reachable
                
            except Exception as region_error:
                print(f"⚠️ Error analyzing endpoint region: {region_error}")
                return False
            
        except Exception as e:
            print(f"⚠️ Error checking endpoint reachability: {e}")
            import traceback
            traceback.print_exc()
            return False

    def check_exploration_complete(self):
        """
        Check if exploration is complete.
        
        Conditions: No frontier points and map >90% known (walls or free space).
        
        Returns:
            bool: True if exploration is complete, False otherwise
        """
        try:
            # Condition 1: No frontier points
            if len(self.frontier_points) > 0:
                return False
            
            map_array = np.array(self.mapbytes, dtype=np.uint8)
            map_2d = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            if not self.check_endpoint_reachable(map_2d):
                return False
            
            # Condition 2: Check map coverage
            slam_map = map_array.reshape(self.map_size_pixels, self.map_size_pixels)
            
            # Count different types of pixels
            total_pixels = slam_map.size
            
            # Define thresholds
            black_threshold = 80     # Black (walls)
            white_threshold = 150    # White (free space)
            
            # Count pixel types
            black_pixels = np.sum(slam_map < black_threshold)        # Walls
            white_pixels = np.sum(slam_map >= white_threshold)       # Free space
            gray_pixels = np.sum((slam_map >= black_threshold) & 
                                (slam_map < white_threshold))         # Unknown area
            
            # Calculate known area ratio (walls + free space)
            known_pixels = black_pixels + white_pixels
            known_ratio = known_pixels / total_pixels
            
            # Output statistics
            if self.step_counter % 100 == 0:  # Every 100 steps
                print(f"📊 Map exploration statistics:")
                print(f"   Wall pixels: {black_pixels} ({black_pixels/total_pixels:.1%})")
                print(f"   Free pixels: {white_pixels} ({white_pixels/total_pixels:.1%})")
                print(f"   Unknown area: {gray_pixels} ({gray_pixels/total_pixels:.1%})")
                print(f"   Known area: {known_pixels} ({known_ratio:.1%})")
                print(f"   Frontier points: {len(self.frontier_points)}")
            
            # Exploration complete condition: known area > 90%
            exploration_threshold = 0.90
            is_complete = known_ratio >= exploration_threshold
            
            if is_complete and not self.exploration_complete:
                print(f"🎉 Exploration complete! Known area: {known_ratio:.1%} (≥{exploration_threshold:.0%})")
                print(f"📍 Stats: walls={black_pixels/total_pixels:.1%}, "
                      f"free={white_pixels/total_pixels:.1%}, "
                      f"unknown={gray_pixels/total_pixels:.1%}")
            
            return is_complete
            
        except Exception as e:
            print(f"⚠️ Error checking exploration status: {e}")
            return False


if __name__ == "__main__":
    # Load from file:
    # simulation = SimulationTkinter(4, 4, file_path="path/to/maze.json")
    
    # Generate random maze:
    simulation = SimulationTkinter(4, 4)
    simulation.run() 