"""
SLAM Module

This module defines custom LiDAR and SLAM classes using BreezySLAM library.
"""

from breezyslam.algorithms import RMHC_SLAM
from breezyslam.sensors import Laser, URG04LX


class MyLidar(Laser):
    """
    Custom LiDAR sensor class.
    
    This class extends the BreezySLAM Laser class with custom parameters
    for 360-degree scanning.
    """
    
    def __init__(self, distance_no_detection_mm=4000, detection_margin=0, 
                 offset_millimeters=0):
        """
        Initialize the custom LiDAR sensor.
        
        Args:
            distance_no_detection_mm (int): Maximum detection distance in mm 
                                           (default: 4000)
            detection_margin (int): Detection margin in mm (default: 0)
            offset_millimeters (int): Sensor offset in mm (default: 0)
        """
        # 360 scan angles, 10mm scan rate, 360 degrees coverage
        Laser.__init__(self, 360, 10, 360, distance_no_detection_mm, 
                      detection_margin, offset_millimeters)


class MySlam(RMHC_SLAM):
    """
    Custom SLAM class using RMHC (Random Mutation Hill Climbing) algorithm.
    
    This class extends RMHC_SLAM with adaptive parameters based on map size.
    """
    
    def __init__(self, lidar, map_size, map_cell_size):
        """
        Initialize the SLAM system.
        
        Args:
            lidar: LiDAR sensor object
            map_size (int): Size of the map in pixels
            map_cell_size (int): Size of each cell in meters
        """
        if map_size <= 10:
            # Small map: use higher quality settings
            RMHC_SLAM.__init__(self, lidar, map_size, map_cell_size, 
                             hole_width_mm=100, map_quality=10, 
                             max_search_iter=3000)
        else:
            # Large map: use standard settings
            RMHC_SLAM.__init__(self, lidar, map_size, map_cell_size, 
                             hole_width_mm=200, map_quality=10)
    
    def set_pose(self, x, y, theta):
        """
        Set the robot's pose in the SLAM coordinate system.
        
        Args:
            x (float): X position in millimeters
            y (float): Y position in millimeters
            theta (float): Orientation in degrees
        """
        self.position.x_mm = x
        self.position.y_mm = y
        self.position.theta_degrees = theta
    