import math
from Physics import Vector2D


class CelestialBody:
    def __init__(self, name, pos, radius, mu, soi_radius=0.0, atmosphere_height=0.0, sea_level_density=0.0, scale_height=0.0, vel=None):
        self.name = name
        self.pos = pos
        self.vel = vel if vel is not None else Vector2D(0.0, 0.0)
        self.radius = radius
        self.mu = mu
        self.soi_radius = soi_radius
        self.atmosphere_height = atmosphere_height
        self.sea_level_density = sea_level_density
        self.scale_height = scale_height


class Environment:
    def __init__(self, SCALE_RATIO=1000.0):
        # SCALE_RATIO = how many real metres 1 world unit represents
        # e.g SCALE_RATIO = 1000 means 1 world unit = 1000 real metres
        # determines constannts via chosen ratio

        self.SCALE_RATIO = float(SCALE_RATIO)

        # Real world constants - earth:
        REAL_EARTH_RADIUS = 6_371_000.0      # m
        REAL_ATMOSPHERE_HEIGHT = 100_000.0   # m
        REAL_SURFACE_GRAVITY = 9.81          # m/s
        REAL_SEA_LEVEL_DENSITY = 1.225       # kg/m
        REAL_SCALE_HEIGHT = 8_500.0          # m

        # Real world constants - Moon
        REAL_MOON_RADIUS = 1_737_400.0      # m
        REAL_MOON_SURFACE_GRAVITY = 1.62    # m/s
        REAL_EARTH_MOON_DISTANCE = 384_400_000.0  # m

        # Scaled values determined by (chosen ratio(WIP)):
        earth_radius = REAL_EARTH_RADIUS / self.SCALE_RATIO
        atmosphere_height = (REAL_ATMOSPHERE_HEIGHT / self.SCALE_RATIO)
        scale_height = (REAL_SCALE_HEIGHT / self.SCALE_RATIO)
        surface_gravity_world = (REAL_SURFACE_GRAVITY / self.SCALE_RATIO)
        mu = (surface_gravity_world * (earth_radius ** 2))
        moon_radius = REAL_MOON_RADIUS / self.SCALE_RATIO

        moon_gravity_world = (REAL_MOON_SURFACE_GRAVITY / self.SCALE_RATIO)
        moon_mu = (moon_gravity_world * (moon_radius ** 2))
        moon_distance = (REAL_EARTH_MOON_DISTANCE / self.SCALE_RATIO)
        moon_soi = 66_100_000 / self.SCALE_RATIO
        moon_orbital_speed = math.sqrt(mu / moon_distance)

        self.earth = CelestialBody(
            name="Earth",
            pos=Vector2D(0.0, 0.0),
            radius=earth_radius,
            mu=mu,
            atmosphere_height=atmosphere_height,
            sea_level_density=REAL_SEA_LEVEL_DENSITY,
            scale_height=scale_height,
        )
        self.moon = CelestialBody(
            name="Moon",
            pos=Vector2D(moon_distance, 0.0),
            vel=Vector2D(0.0, moon_orbital_speed),
            radius=moon_radius,
            mu=moon_mu,
            atmosphere_height=0.0,
            sea_level_density=0.0,
            scale_height=0.0,
            soi_radius=moon_soi,
        )

    def world_to_real_distance(self, distance):
        return distance * self.SCALE_RATIO

    def real_to_world_distance(self, distance):
        return distance / self.SCALE_RATIO

    def world_to_real_speed(self, speed):
        return speed * self.SCALE_RATIO

    def real_to_world_speed(self, speed):
        return speed / self.SCALE_RATIO
