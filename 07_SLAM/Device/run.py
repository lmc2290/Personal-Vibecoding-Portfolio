"""
Autonomous Robot Navigation System
Combines SLAM, A* path planning, and DWA local planning for autonomous navigation
"""

import bluetooth
import numpy as np
import math
from Slam import MySlam, MyLidar
import struct
import time
import cv2
from collections import deque
import heapq


# ==================== Target Position Configuration ====================
TARGET_X = 100      # Target x coordinate (pixel coordinates, 0-1000)
TARGET_Y = 500      # Target y coordinate (pixel coordinates, 0-1000)
GOAL_THRESHOLD = 30 # Goal reaching threshold (pixels, approximately 30cm)

# ==================== Robot Physical Parameters ====================
CAR_RADIUS = 25         # Robot radius (pixels), diameter 25cm = 250mm ≈ 25 pixels
MAX_LINEAR_VEL = 20.0   # Maximum linear velocity (cm/s)
MIN_LINEAR_VEL = 15.0   # Minimum linear velocity (cm/s, below this cannot move forward)
MAX_ANGULAR_VEL = 25.0  # Maximum angular velocity (degrees/s)

# ==================== DWA Parameters ====================
DWA_DT = 0.2                    # Prediction time step (seconds)
DWA_PREDICT_TIME = 1.5          # Trajectory prediction time (seconds)
DWA_V_RESOLUTION = 2.0          # Linear velocity resolution (cm/s)
DWA_W_RESOLUTION = 10.0         # Angular velocity resolution (degrees/s)
DWA_OBSTACLE_COST_GAIN = 20.0   # Obstacle cost gain
DWA_SPEED_COST_GAIN = 0.1       # Speed cost gain
DWA_HEADING_COST_GAIN = 1.0     # Heading cost gain

# ==================== SLAM Map Configuration ====================
# Map size (pixels), choose based on performance and accuracy requirements:
#   200  - Low resolution, fast speed, small memory footprint
#   400  - Medium resolution, balanced performance (recommended)
#   600  - High resolution, good accuracy
#   800  - Very high resolution, requires good performance
#   1000 - Highest resolution, requires strong performance
MAP_SIZE = 1000
REAL_WORLD_MAP_SIZE = 10

# Drawing performance optimization
DRAW_INTERVAL = 1  # Drawing interval, every N frames


# ==================== OpenCV Window Initialization ====================
WINDOW_NAME = 'SLAM'
cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
cv2.resizeWindow(WINDOW_NAME, 800, 800)
slam = MySlam(MyLidar(), MAP_SIZE, REAL_WORLD_MAP_SIZE)
mapbytes = bytearray(MAP_SIZE * MAP_SIZE)
slam.getmap(mapbytes)

# Robot trajectory storage
trajectory = []

# Frame rate statistics
frame_count = 0          # Complete 360° frame count
last_time = time.time()  # Last statistics time
fps_history = []         # Frame rate history
draw_counter = 0         # Drawing counter

# Path planning related variables
global_path = []              # A* global path
navigation_active = True      # Navigation activation status
last_replan_time = 0          # Last replanning time
REPLAN_INTERVAL = 0.5         # Replanning interval (seconds)

def update_slam(range_data, vis):
    """
    Update SLAM map and visualize robot position using OpenCV
    
    Args:
        range_data: Lidar range data for all 360 degrees
        vis: Visibility flags for each angle
        
    Returns:
        tuple: (x, y, theta, mapimg) - robot position, orientation, and map image
    """
    global trajectory, global_path
    
    mapbytes = bytearray(MAP_SIZE * MAP_SIZE)
    slam.update(range_data)
    
    # Get robot position and orientation (units: mm, map coordinate system)
    x, y, theta = slam.getpos()
    x = x / 10000 * MAP_SIZE
    y = y / 10000 * MAP_SIZE
    slam.getmap(mapbytes)
    
    # Calculate distance to goal
    dist_to_goal = math.hypot(TARGET_X - x, TARGET_Y - y)
    print(f"Position: ({x:.1f}, {y:.1f}), Angle: {theta:.1f}°, Dist to goal: {dist_to_goal:.1f}px")
    
    # Save trajectory
    trajectory.append((int(x), int(y), theta + 180))
    if len(trajectory) > 500:  # Limit trajectory points
        trajectory.pop(0)
    
    # Convert byte data to image
    mapimg = np.frombuffer(mapbytes, dtype=np.uint8).reshape((MAP_SIZE, MAP_SIZE))
    
    # Flip image vertically (OpenCV coordinate system, Y-axis points down)
    mapimg_flipped = cv2.flip(mapimg, 0)
    
    # Convert to color image for colored trajectory drawing
    display_img = cv2.cvtColor(mapimg_flipped, cv2.COLOR_GRAY2BGR)
    
    # Draw global path (green)
    if global_path and len(global_path) > 1:
        for i in range(len(global_path) - 1):
            pt1 = (int(global_path[i][0]), MAP_SIZE - int(global_path[i][1]))
            pt2 = (int(global_path[i+1][0]), MAP_SIZE - int(global_path[i+1][1]))
            cv2.line(display_img, pt1, pt2, (0, 255, 0), 2)  # Green path
    
    # Draw historical trajectory (cyan line)
    if len(trajectory) > 1:
        for i in range(len(trajectory) - 1):
            pt1 = (trajectory[i][0], MAP_SIZE - trajectory[i][1])
            pt2 = (trajectory[i+1][0], MAP_SIZE - trajectory[i+1][1])
            cv2.line(display_img, pt1, pt2, (255, 255, 0), 2)  # Cyan (BGR)
    
    # Draw target point (blue)
    target_display = (TARGET_X, MAP_SIZE - TARGET_Y)
    cv2.circle(display_img, target_display, 10, (255, 0, 0), -1)  # Blue fill
    cv2.circle(display_img, target_display, 12, (255, 255, 255), 2)  # White border
    
    # Draw robot current position
    car_x, car_y = int(x), MAP_SIZE - int(y)
    
    # Draw robot circle (red with yellow border)
    cv2.circle(display_img, (car_x, car_y), 7, (0, 255, 255), 3)  # Yellow border
    cv2.circle(display_img, (car_x, car_y), 6, (0, 0, 255), -1)   # Red fill
    
    # Draw robot heading arrow
    arrow_length = 30
    end_x = int(car_x + arrow_length * np.cos(np.radians(theta + 180)))
    end_y = int(car_y - arrow_length * np.sin(np.radians(theta + 180)))  # Y-axis inverted
    cv2.arrowedLine(display_img, (car_x, car_y), (end_x, end_y), 
                    (0, 0, 255), 2, tipLength=0.3)  # Red arrow
    
    # Display status information
    status_text = f'Target: ({TARGET_X}, {TARGET_Y}) | Dist: {dist_to_goal:.0f}px'
    cv2.putText(display_img, status_text, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    # Show image
    cv2.imshow(WINDOW_NAME, display_img)
    cv2.waitKey(1)  # Must call waitKey to display
    
    # Return current position and map (for path planning)
    return x, y, theta, mapimg

def clear_trajectory():
    """Clear trajectory history"""
    global trajectory
    trajectory = []
    print("🔄 Trajectory cleared")


# ==================== Path Planning Algorithms ====================

def inflate_obstacles(map_img, radius):
    """
    Inflate obstacles considering robot radius for safe path planning
    
    Args:
        map_img: Map image (0=unknown, 127=obstacle, 255=free)
        radius: Inflation radius (pixels)
        
    Returns:
        numpy.ndarray: Inflated obstacle map
    """
    obstacle_map = (map_img < 50).astype(np.uint8) * 255  # Obstacles and unknown areas
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (radius * 2, radius * 2))
    inflated = cv2.dilate(obstacle_map, kernel, iterations=1)
    return inflated


def astar_planning(start, goal, map_img, car_radius):
    """
    A* path planning algorithm with 8-directional movement
    
    Args:
        start: Start position (x, y)
        goal: Goal position (x, y)
        map_img: Original map image (not flipped)
        car_radius: Robot radius (pixels)
        
    Returns:
        list: Path waypoints [(x1,y1), (x2,y2), ...], empty list if failed
    """
    print(f"🗺️ A* Planning: from ({start[0]:.0f},{start[1]:.0f}) to ({goal[0]:.0f},{goal[1]:.0f})")
    
    # Inflate obstacles
    inflated_map = inflate_obstacles(map_img, car_radius)
    
    start = (int(start[0]), int(start[1]))
    goal = (int(goal[0]), int(goal[1]))
    
    # Check if start and goal are valid
    if not (0 <= start[0] < MAP_SIZE and 0 <= start[1] < MAP_SIZE):
        print("❌ Start point out of map bounds")
        return []
    if not (0 <= goal[0] < MAP_SIZE and 0 <= goal[1] < MAP_SIZE):
        print("❌ Goal point out of map bounds")
        return []
    if inflated_map[start[1], start[0]] > 200:
        print("⚠️ Start point inside obstacle")
    if inflated_map[goal[1], goal[0]] > 200:
        print("❌ Goal point inside obstacle")
        return []
    
    # A* algorithm
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}
    f_score = {start: math.hypot(goal[0] - start[0], goal[1] - start[1])}
    
    # 8-directional movement
    directions = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
    
    explored_count = 0
    max_explored = 5000000  # Limit search node count
    
    while open_set and explored_count < max_explored:
        current_f, current = heapq.heappop(open_set)
        explored_count += 1
        
        # Reached goal
        if math.hypot(current[0] - goal[0], current[1] - goal[1]) < 5:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.append(start)
            path.reverse()
            print(f"✅ A* found path, length: {len(path)} points")
            return smooth_path(path, inflated_map)
        
        # Explore neighbors
        for dx, dy in directions:
            neighbor = (current[0] + dx, current[1] + dy)
            
            # Boundary check
            if not (0 <= neighbor[0] < MAP_SIZE and 0 <= neighbor[1] < MAP_SIZE):
                continue
            
            # Obstacle check
            if inflated_map[neighbor[1], neighbor[0]] > 200:
                continue
            
            # Calculate cost
            move_cost = math.sqrt(dx * dx + dy * dy)
            tentative_g = g_score[current] + move_cost
            
            if neighbor not in g_score or tentative_g < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                h = math.hypot(neighbor[0] - goal[0], neighbor[1] - goal[1])
                f_score[neighbor] = tentative_g + h
                heapq.heappush(open_set, (f_score[neighbor], neighbor))
    
    print(f"❌ A* failed to find path (explored {explored_count} nodes)")
    return []


def smooth_path(path, inflated_map):
    """
    Smooth path by removing unnecessary intermediate waypoints
    
    Args:
        path: Original path waypoints
        inflated_map: Inflated obstacle map
        
    Returns:
        list: Smoothed path with fewer waypoints
    """
    if len(path) < 3:
        return path
    
    smooth = [path[0]]
    i = 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1:
            # Check if line from path[i] to path[j] is collision-free
            if is_collision_free(path[i], path[j], inflated_map):
                smooth.append(path[j])
                i = j
                break
            j -= 1
        else:
            smooth.append(path[i + 1])
            i += 1
    
    return smooth


def is_collision_free(p1, p2, inflated_map):
    """
    Check if straight line path between two points is collision-free
    
    Args:
        p1: First point (x, y)
        p2: Second point (x, y)
        inflated_map: Inflated obstacle map
        
    Returns:
        bool: True if path is collision-free, False otherwise
    """
    x1, y1 = p1
    x2, y2 = p2
    
    # Bresenham line algorithm
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    x, y = x1, y1
    x_inc = 1 if x2 > x1 else -1
    y_inc = 1 if y2 > y1 else -1
    
    if dx > dy:
        error = dx / 2
        while x != x2:
            if inflated_map[y, x] > 200:
                return False
            error -= dy
            if error < 0:
                y += y_inc
                error += dx
            x += x_inc
    else:
        error = dy / 2
        while y != y2:
            if inflated_map[y, x] > 200:
                return False
            error -= dx
            if error < 0:
                x += x_inc
                error += dy
            y += y_inc
    
    return True


def dwa_control(x, y, theta, vx, vw, goal_x, goal_y, local_map, range_data):
    """
    Dynamic Window Approach (DWA) for local trajectory planning
    
    Args:
        x, y: Current position (pixel coordinates)
        theta: Current heading (degrees, 0° points to negative x-axis)
        vx: Current linear velocity (cm/s)
        vw: Current angular velocity (degrees/s)
        goal_x, goal_y: Local goal point
        local_map: Local map
        range_data: Lidar range data
        
    Returns:
        tuple: (best_v, best_w) optimal velocities
    """
    # Dynamic window considering acceleration limits
    v_min = max(MIN_LINEAR_VEL, vx - 5.0)
    v_max = min(MAX_LINEAR_VEL, vx + 5.0)
    w_min = max(-MAX_ANGULAR_VEL, vw - 30.0)
    w_max = min(MAX_ANGULAR_VEL, vw + 30.0)
    
    best_v, best_w = MIN_LINEAR_VEL, 0.0
    min_cost = float('inf')
    
    # Search velocity space
    for v in np.arange(v_min, v_max + 0.1, DWA_V_RESOLUTION):
        for w in np.arange(w_min, w_max + 0.1, DWA_W_RESOLUTION):
            # Evaluate trajectory
            trajectory_cost = evaluate_trajectory(x, y, theta, v, w, goal_x, goal_y, range_data)
            
            if trajectory_cost < min_cost:
                min_cost = trajectory_cost
                best_v = v
                best_w = w
    
    return best_v, best_w


def evaluate_trajectory(x, y, theta, v, w, goal_x, goal_y, range_data):
    """
    Evaluate trajectory cost considering obstacles, heading, and speed
    
    Args:
        x, y: Current position (pixels)
        theta: Current angle (degrees, 0° points to negative x-axis)
        v: Linear velocity (cm/s)
        w: Angular velocity (degrees/s)
        goal_x, goal_y: Goal position
        range_data: Lidar range data
        
    Returns:
        float: Cost value (lower is better)
    """
    # Predicted endpoint
    sim_x, sim_y, sim_theta = x, y, theta
    
    min_obstacle_dist = float('inf')
    
    # Simulate trajectory
    for t in np.arange(0, DWA_PREDICT_TIME, DWA_DT):
        # Update position (note: theta=0 points to negative x-axis)
        # Convert to standard coordinate system (0° points to positive x-axis)
        theta_std = sim_theta + 180
        # v is cm/s, convert to pixels/s: 1cm = 10mm, map 10000mm corresponds to 1000 pixels
        # so 1cm = 0.1 pixels
        sim_x += v * 0.1 * np.cos(np.radians(theta_std)) * DWA_DT  # cm/s -> pixels/s
        sim_y += v * 0.1 * np.sin(np.radians(theta_std)) * DWA_DT
        sim_theta += w * DWA_DT
        
        # Check obstacle distance (using lidar data)
        if 0 <= int(sim_x) < MAP_SIZE and 0 <= int(sim_y) < MAP_SIZE:
            # Check obstacles at multiple angles
            for angle_offset in range(-30, 31, 10):  # Check 60° range ahead
                check_angle = int(sim_theta + angle_offset) % 360
                if range_data[check_angle] > 0:
                    # range_data unit is mm, convert to pixels (10mm = 1 pixel)
                    obstacle_dist = range_data[check_angle] / 10.0
                    min_obstacle_dist = min(min_obstacle_dist, obstacle_dist)
    
    # Obstacle cost (higher cost when closer)
    if min_obstacle_dist < CAR_RADIUS * 3:  # Safety distance
        obstacle_cost = 1000.0 - min_obstacle_dist * 10  # Too close, high cost
    else:
        obstacle_cost = DWA_OBSTACLE_COST_GAIN * (50.0 / (min_obstacle_dist + 0.1))
    
    # Heading cost
    # Note: in our coordinate system theta=0 points to negative x-axis
    angle_to_goal = math.atan2(goal_y - sim_y, goal_x - sim_x)
    angle_to_goal_deg = math.degrees(angle_to_goal)
    # Convert to our angle system (theta=0 points to negative x-axis)
    angle_to_goal_deg -= 180
    heading_error = abs(normalize_angle(sim_theta - angle_to_goal_deg))
    heading_cost = DWA_HEADING_COST_GAIN * heading_error / 180.0  # Normalize to [0,1]
    
    # Speed cost (encourage faster speeds)
    speed_cost = DWA_SPEED_COST_GAIN * (MAX_LINEAR_VEL - v)
    
    total_cost = obstacle_cost + heading_cost + speed_cost
    
    return total_cost


def normalize_angle(angle):
    """
    Normalize angle to [-180, 180] range
    
    Args:
        angle: Input angle in degrees
        
    Returns:
        float: Normalized angle
    """
    while angle > 180:
        angle -= 360
    while angle < -180:
        angle += 360
    return angle


def get_local_goal(path, current_x, current_y, lookahead_dist=50):
    """
    Get local goal point from global path
    
    Args:
        path: Global path waypoints
        current_x, current_y: Current position
        lookahead_dist: Lookahead distance (pixels)
        
    Returns:
        tuple: (goal_x, goal_y) local goal coordinates
    """
    if not path:
        return current_x, current_y
    
    # Find point on path at lookahead_dist from current position
    for i, (px, py) in enumerate(path):
        dist = math.hypot(px - current_x, py - current_y)
        if dist >= lookahead_dist:
            return px, py
    
    # If all points are within lookahead_dist, return last point
    return path[-1]


def send_velocity_command(sock, linear_velocity, angular_velocity):
    """
    Send velocity control command (0xA2 protocol)
    
    Args:
        sock: Bluetooth socket object
        linear_velocity: Linear velocity (cm/s), positive=forward, negative=backward
        angular_velocity: Angular velocity (degrees/s), positive=left, negative=right
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Pack data: 0xA2 + linear_velocity(float) + angular_velocity(float)
        # '<Bff' = little endian, 1 unsigned char + 2 floats
        angular_velocity = -angular_velocity
        data = struct.pack('<Bff', 0xA2, linear_velocity, angular_velocity)
        sock.send(data)
        print(f"🚗 Command sent: linear={linear_velocity:.1f} cm/s, angular={angular_velocity:.1f} °/s")
        return True
    except Exception as e:
        print(f"❌ Failed to send command: {e}")
        return False


# ==================== Data Parsing ====================
FRAME_LEN = 84


def LS_DataHandle(uart4_rx_buf):
    """
    Parse one frame of lidar data
    
    Args:
        uart4_rx_buf: UART receive buffer
        
    Returns:
        list: List of (angle*100, distance) tuples
    """
    points = []
    angle_new = (((uart4_rx_buf[3] & 0x7F) << 8) + uart4_rx_buf[2]) / 64.0
    angle_area = 360.0 / 500
    for i in range(40):
        temp = angle_new + angle_area * i
        if temp >= 360:
            temp -= 360
        distance = (uart4_rx_buf[5 + i * 2] << 8) + uart4_rx_buf[4 + i * 2]
        if distance > 15000:
            print("⚠️ Distance anomaly")
            return []
        else:
            points.append((int(temp * 100), distance))
    return points


# ==================== Main Program ====================
if __name__ == "__main__":
    target_address = "00:00:00:00:00:00"
    uart4_rx_buf = [0] * 84
    uart4_rx_con = 0
    uart4_rx_chksum = 0

    range_data = [0] * 360   # Minimum distance for each angle
    vis = [False] * 360      # Whether each angle has been scanned
    all_points = []          # Store all points for real-time visualization
    
    # Navigation control variables
    current_v = 0.0      # Current linear velocity
    current_w = 0.0      # Current angular velocity
    current_map = None   # Current map

    try:
        print("🔍 Connecting to Bluetooth device:", target_address)
        sock = bluetooth.BluetoothSocket(bluetooth.RFCOMM)
        sock.connect((target_address, 1))
        print("✅ Connected successfully")
        sock.settimeout(5.0)
        print(f"🎯 Target position: ({TARGET_X}, {TARGET_Y})")
        print(f"📏 Goal threshold: {GOAL_THRESHOLD}px (approx {GOAL_THRESHOLD}cm)")
        # sock.send(bytes([0x02]))

        print("📥 Receiving lidar data (Ctrl+C to exit)")
        while True:
            try:
                data = sock.recv(2048)
                if not data:
                    print("🔌 Bluetooth connection closed")
                    break

                for b in data:
                    if uart4_rx_con < 3:
                        if uart4_rx_con == 0:
                            if (b & 0xF0) == 0xA0:
                                uart4_rx_buf[uart4_rx_con] = b
                                uart4_rx_con = 1
                        elif uart4_rx_con == 1:
                            if (b & 0xF0) == 0x50:
                                uart4_rx_buf[uart4_rx_con] = b
                                uart4_rx_con = 2
                            else:
                                uart4_rx_con = 0
                        else:
                            uart4_rx_buf[uart4_rx_con] = b
                            uart4_rx_con = 3
                            uart4_rx_chksum = b
                    else:
                        if uart4_rx_con < 83:
                            uart4_rx_buf[uart4_rx_con] = b
                            uart4_rx_con += 1
                            uart4_rx_chksum ^= b
                        else:
                            uart4_rx_buf[uart4_rx_con] = b
                            uart4_rx_chksum ^= b
                            check = ((uart4_rx_buf[1] << 4) + (uart4_rx_buf[0] & 0x0F)) & 0xFF

                            if uart4_rx_chksum == check:
                                points = LS_DataHandle(uart4_rx_buf)
                                for angle100, dist in points:
                                    angle = (angle100 / 100.0) % 360.0
                                    angle_floor = int(math.floor(angle)) % 360
                                    angle_ceil = int(math.ceil(angle)) % 360

                                    # Update both floor and ceiling angles
                                    for a in (angle_floor, angle_ceil):
                                        vis[a] = True
                                        if dist > 0:  # Valid distance
                                            if range_data[a] == 0 or dist < range_data[a]:
                                                range_data[a] = max(dist - 270, 0)

                                # Check if one full scan is complete
                                if all(vis):
                                    # Frame statistics
                                    frame_count += 1
                                    draw_counter += 1
                                    current_time = time.time()
                                    
                                    # Statistics every second
                                    if current_time - last_time >= 1.0:
                                        fps = frame_count / (current_time - last_time)
                                        fps_history.append(fps)
                                        if len(fps_history) > 60:  # Keep last 60 seconds of data
                                            fps_history.pop(0)
                                        print(f"📊 Scan rate: {fps:.2f} scans/s | Draw interval: every {DRAW_INTERVAL} frame(s)")
                                        frame_count = 0
                                        last_time = current_time
                                    
                                    # Update SLAM (draw at intervals for performance)
                                    if draw_counter >= DRAW_INTERVAL:
                                        car_x, car_y, car_theta, current_map = update_slam(range_data, vis)
                                        draw_counter = 0
                                        
                                        # ========== Navigation Control ==========
                                        if navigation_active and current_map is not None:
                                            # Calculate distance to goal
                                            dist_to_goal = math.hypot(TARGET_X - car_x, TARGET_Y - car_y)
                                            
                                            # Check if goal reached
                                            if dist_to_goal < GOAL_THRESHOLD:
                                                print("🎉 Goal reached!")
                                                send_velocity_command(sock, 0, 0)
                                                navigation_active = False
                                            else:
                                                # Periodically replan global path
                                                if current_time - last_replan_time > REPLAN_INTERVAL or not global_path:
                                                    print("🔄 Replanning global path...")
                                                    global_path = astar_planning(
                                                        (car_x, car_y), 
                                                        (TARGET_X, TARGET_Y), 
                                                        current_map, 
                                                        CAR_RADIUS
                                                    )
                                                    last_replan_time = current_time
                                                
                                                # If global path exists, use DWA for local planning
                                                if global_path:
                                                    # Get local goal point
                                                    local_goal = get_local_goal(global_path, car_x, car_y, lookahead_dist=50)
                                                    
                                                    # DWA calculates optimal velocity
                                                    best_v, best_w = dwa_control(
                                                        car_x, car_y, car_theta,
                                                        current_v, current_w,
                                                        local_goal[0], local_goal[1],
                                                        current_map, range_data
                                                    )
                                                    
                                                    # Send control command
                                                    send_velocity_command(sock, best_v, best_w)
                                                    current_v = best_v
                                                    current_w = best_w
                                                else:
                                                    # No path found, stop
                                                    print("⚠️ No path found, stopping")
                                                    send_velocity_command(sock, 0, 0)
                                    else:
                                        # Don't draw but still update SLAM data
                                        slam.update(range_data)
                                    
                                    range_data = [0] * 360
                                    vis = [False] * 360

                            uart4_rx_con = 0
                            uart4_rx_chksum = 0

            except bluetooth.btcommon.BluetoothError as e:
                if "timed out" in str(e).lower():
                    continue
                print("⚠️ Bluetooth error:", e)
                break

            except KeyboardInterrupt:
                print("\n🛑 User interrupted")
                break

    except bluetooth.btcommon.BluetoothError as e:
        print("❌ Bluetooth connection failed:", e)

    finally:
        try:
            send_velocity_command(sock, 0, 0)
            sock.close()
        except:
            pass
        cv2.destroyAllWindows()  # Close OpenCV windows
        print("🔌 Disconnected")
