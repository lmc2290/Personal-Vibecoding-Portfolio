"""
Robot Module

This module defines the Robot class for maze navigation simulation.
"""

import math
import numpy as np
from Maze import Maze


class Robot:
    """
    Robot class for autonomous navigation in maze environment.
    
    Attributes:
        start_x (float): Initial X position
        start_y (float): Initial Y position
        end_x (float): Target X position
        end_y (float): Target Y position
        x (float): Current X position
        y (float): Current Y position
        theta (float): Current orientation in radians
        speed (float): Linear velocity in meters per second
        angular_speed (float): Angular velocity in radians per second
        path (list): History of robot positions
    """
    
    def __init__(self, end_x, end_y, x=0.5, y=0.5, theta=0.0, 
                 speed=0.2, angular_speed=20):
        """
        Initialize the robot.
        
        Args:
            end_x (float): Target X coordinate
            end_y (float): Target Y coordinate
            x (float): Initial X position (default: 0.5)
            y (float): Initial Y position (default: 0.5)
            theta (float): Initial orientation in radians (default: 0.0)
            speed (float): Linear velocity in m/s (default: 0.2)
            angular_speed (float): Angular velocity in rad/s (default: 20)
        """
        self.start_x = x
        self.start_y = y
        self.end_x = end_x
        self.end_y = end_y
        self.start_theta = theta
        self.x = x
        self.y = y
        self.theta = theta
        self.speed = speed
        self.angular_speed = angular_speed
        
        # Path recording
        self.path = [(self.x, self.y)]
    
    def set_pose(self, x, y, theta):
        """
        Set robot pose and update path history.
        
        Args:
            x (float): X position
            y (float): Y position
            theta (float): Orientation in radians
        """
        self.x = x
        self.y = y
        self.theta = theta
        self.path.append((self.x, self.y))
    
    def set_speed(self, speed):
        """
        Set robot linear speed.
        
        Args:
            speed (float): Linear velocity in m/s
        """
        self.speed = speed
    
    def set_angular_speed(self, angular_speed):
        """
        Set robot angular speed.
        
        Args:
            angular_speed (float): Angular velocity in rad/s
        """
        self.angular_speed = angular_speed
    
    def get_speed(self):
        """
        Get current linear speed.
        
        Returns:
            float: Current linear velocity in m/s
        """
        return self.speed
    
    def get_angular_speed(self):
        """
        Get current angular speed.
        
        Returns:
            float: Current angular velocity in rad/s
        """
        return self.angular_speed
    
    def get_pose(self):
        """
        Get current robot pose.
        
        Returns:
            tuple: (x, y, theta) current position and orientation
        """
        return self.x, self.y, self.theta
        