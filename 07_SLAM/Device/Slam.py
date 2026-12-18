"""

SLAM Module - Custom Lidar and SLAM Implementation

Uses BreezySLAM library for real-time mapping and localization

"""



from breezyslam.algorithms import RMHC_SLAM

from breezyslam.sensors import Laser, URG04LX





class MyLidar(Laser):

    """

    Custom Lidar sensor class

    

    Configures a 360-degree lidar with specified detection parameters

    """

    

    def __init__(self, distance_no_detection_mm=15000, detectionMargin=0, offsetMillimeters=0):

        """

        Initialize custom lidar sensor

        

        Args:

            distance_no_detection_mm: Maximum detection distance in millimeters

            detectionMargin: Detection margin for error tolerance

            offsetMillimeters: Physical offset of the sensor

        """

        Laser.__init__(self, 360, 5, 360, distance_no_detection_mm, 

                      detectionMargin, offsetMillimeters)





class MySlam(RMHC_SLAM):

    """

    Custom SLAM implementation using RMHC (Random Mutation Hill Climbing) algorithm

    

    Provides real-time simultaneous localization and mapping

    """

    

    def __init__(self, lidar, map_size, map_cell_size):

        """

        Initialize SLAM system

        

        Args:

            lidar: Lidar sensor instance

            map_size: Size of the map in pixels

            map_cell_size: Resolution of each cell in the map

        """

        RMHC_SLAM.__init__(self, lidar, map_size, map_cell_size, 

                          hole_width_mm=150, map_quality=10, max_search_iter=2000)

    

    def set_pose(self, x, y, theta):

        """

        Manually set the robot pose

        

        Args:

            x: X position in millimeters

            y: Y position in millimeters

            theta: Orientation in degrees

        """

        self.position.x_mm = x

        self.position.y_mm = y

        self.position.theta_degrees = theta

    