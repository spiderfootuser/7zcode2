import math
from Physics import Vector2D


class Vessel:

    def __init__(
        self,
        x=0.0,
        y=0.0,
        mass=1000.0,  # kg
        wet_mass=1000.0,  # kg
        dry_mass=500.0,  # kg
        area=5.0,  # m^2
        cd=0.5,
        throttle=1.0,  # 0.0 to 1.0
        thrust_force=1500000.0,
        height=20.0,  # m, rough length of the rocket
    ):
        # sets up intial pos, mass & aerodynamics
        self.pos = Vector2D(x, y)  # retrieves x y from vector
        self.vel = Vector2D(0.0, 0.0)
        self.acc = Vector2D(0.0, 0.0)
        # physical properties
        self.mass = float(mass)  # total mass in kg
        self.area = float(area)  # cross-sectional area facing wind in m^2
        self.cd = float(cd)  # drag coefficient (had to google)
        # physical size, mainly so collision + rendering can use a real dimension
        # instead of a screen-space guess. vessel.pos is the rocket's center,
        # so its base sits half_height below pos along -heading.
        self.height = float(height)  # m
        self.half_height = self.height / 2.0  # m
        self.radius = float(height) / 4.0  # rough body radius for collision
        # orientation & propulsion
        self.heading = (math.pi / 2.0)  # THIS USES RADIANS (0 = STRAIGHT-RIGHT) (pi / 2 STRAIGHT-UP)
        self.throttle = float(throttle)  # 0.0 to 1.0, percentage of thrust applied
        self.thrust_force = float(thrust_force)  # thrust magnitude in N (real world)
        # basic flags
        self.is_grounded = True  # true if sitting on the surface
        self.engine_on = False  # true if main engine is actively burning

    def get_heading_vector(self):
        return Vector2D(math.cos(self.heading), math.sin(self.heading))
        # converts heading angle (RADIANS) into 2d direction
