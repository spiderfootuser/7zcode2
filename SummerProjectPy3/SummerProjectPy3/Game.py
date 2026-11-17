
import math
import pyglet
from pyglet import shapes, text
from pyglet.window import key


class Vector2D:

    def __init__(self, x=0.0, y=0.0):
        self.x = float(x)
        self.y = float(y)
        # x and y are initliased as floating point values

    def __add__(self, other):
        # combines two vectors together (like adding two forces)
        return Vector2D(self.x + other.x, self.y + other.y)

    def __sub__(self, other):
        # subtracts one vector from another (finds distance between points)
        return Vector2D(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar):
        # scales length up or down
        return Vector2D(self.x * scalar, self.y * scalar)

    def __rmul__(self, scalar):
        # makes multiplication work when the number comes before the vector
        return self.__mul__(scalar)

    def __truediv__(self, scalar):
        # divides vector components e.g f to d a
        return Vector2D(self.x / scalar, self.y / scalar)

    def magnitude(self):
        # calculates actual line length or total speed
        return math.hypot(self.x, self.y)

    def magnitude_squared(self):
        # gets squared length (faster math shortcut for gravty)
        return self.x**2 + self.y**2

    def normalize(self):
        # extracts pure direction without length (a unit vector)
        mag = self.magnitude()
        if mag == 0:
            return Vector2D(0.0, 0.0)
        return self / mag

    def dot(self, other):
        # measures how much two vectors point in same direction
        return self.x * other.x + self.y * other.y

    def __tester__(self):
        return "Vector2D(" + str(self.x) + ", " + str(self.y) + ")"


class Environment:

    def __init__(self, SCALE_RATIO=1000.0):
                    # SCALE_RATIO = how many real metres 1 world unit represents
                    # e.g SCALE_RATIO = 1000 means 1 world unit = 1000 real metres
                    # determines constannts via chosen ratio

        self.SCALE_RATIO = float(SCALE_RATIO)

        # Real world constants - earth: 

        REAL_EARTH_RADIUS = 6_371_000.0      # m
        REAL_ATMOSPHERE_HEIGHT = 100_000.0   # m
        REAL_SURFACE_GRAVITY = 9.81          # m/s�debug 
        REAL_SEA_LEVEL_DENSITY = 1.225       # kg/m�
        REAL_SCALE_HEIGHT = 8_500.0          # m

        # Real world constants - Moon

        REAL_MOON_RADIUS = 1_737_400.0      # m
        REAL_MOON_SURFACE_GRAVITY = 1.62    # m/s�
        REAL_EARTH_MOON_DISTANCE = 384_400_000.0  # m

        # Scaled values determined by (chosen ratio(WIP)):

        earth_radius = REAL_EARTH_RADIUS / self.SCALE_RATIO
        atmosphere_height = (REAL_ATMOSPHERE_HEIGHT / self.SCALE_RATIO)
        scale_height = (REAL_SCALE_HEIGHT / self.SCALE_RATIO)
        surface_gravity_world = (REAL_SURFACE_GRAVITY / self.SCALE_RATIO)
        mu = (surface_gravity_world* (earth_radius ** 2))
        moon_radius = REAL_MOON_RADIUS / self.SCALE_RATIO

        moon_gravity_world = (REAL_MOON_SURFACE_GRAVITY / self.SCALE_RATIO)
        moon_mu = (moon_gravity_world * (moon_radius ** 2))
        moon_distance = (REAL_EARTH_MOON_DISTANCE/ self.SCALE_RATIO)
        moon_soi = 66_100_000 / self.SCALE_RATIO

        self.earth = CelestialBody(
            name = "Earth",
            pos=Vector2D(0.0, 0.0),
            radius=earth_radius,
            mu=mu,
            atmosphere_height=atmosphere_height,
            sea_level_density=REAL_SEA_LEVEL_DENSITY,
            scale_height=scale_height,
        )
        self.moon = CelestialBody(
            name="Moon",
            pos = Vector2D(moon_distance, 0.0),
            radius= moon_radius,
            mu= moon_mu,

            atmosphere_height=0.0,
            sea_level_density=0.0,
            scale_height=0.0,
            soi_radius=moon_soi,
            colour=(180, 180, 180),
        )

    def world_to_real_distance(self, distance):
        return distance * self.SCALE_RATIO

    def real_to_world_distance(self, distance):
        return distance / self.SCALE_RATIO

    def world_to_real_speed(self, speed):
        return speed * self.SCALE_RATIO

    def real_to_world_speed(self, speed):
        return speed / self.SCALE_RATIO

    def __tester__(self):
        return (
            "Environment(scale_ratio="
            + str(self.SCALE_RATIO)
            + ", earth_radius="
            + str(self.earth.radius)
            + ", mu="
            + str(self.earth.mu)
            + ")"
        )


class Vessel:

    def __init__(
        self,
        x=0.0,
        y=0.0,
        mass=1000.0, #kg
        area=5.0, #m^2
        cd=0.5,
        thrust_force=1500000.0, #N (old comment said kN but value was actually N -> only gave 3.5 m/s^2, not enough to beat gravity)
        height=20.0, #m, rough length of the rocket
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
        # instead of a screen-space guess
        self.height = float(height)  # m
        self.radius = float(height) / 4.0  # rough body radius for collision
        # orientation & propulsion
        self.heading = (
            math.pi / 2.0
        )  # THIS USES RADIANS (0 = STRAIGHT-RIGHT) (pi / 2 STRAIGHT-UP)
        self.thrust_force = float(thrust_force)  # thrust magnitude in N (real world)
        # basic flags
        self.is_grounded = True  # true if sitting on the surface
        self.engine_on = False  # true if main engine is actively burning

    def get_heading_vector(self):
        return Vector2D(
            math.cos(self.heading), math.sin(self.heading)
        )  # converts heading angle (RADIANS) into 2d direction

    def __tester__(self):
        return (
            "Vpos ="
            + self.pos.__tester__()
            + " Vel = "
            + self.vel.__tester__()
            + " mass="
            + str(self.mass)
        )


class PhysicsEngine:

    def __init__(self, environment):
        # initializes engine w/ scale dependant environment constraints
        self.env = environment
        self.bodies = []

    def add_body(self, body):
        # registers every vessel / object to be simulated. LAG SCALES WITH BODIES. Only to be used for decoupling in the future
        # fornow
        self.bodies.append(body)

    def tick(self, dt):
        for body in self.bodies:
            distance_to_moon = (
                body.pos - self.env.moon.pos
            ).magnitude()

            if distance_to_moon < self.env.moon.soi_radius:
                primary_body = self.env.moon
            else:
                primary_body = self.env.earth

            # acceleration is cleared at every tick to be calculated
            body.acc = Vector2D(0.0, 0.0)

            # GRAVITY#

            # Determines the vector from VESSEL to earth's core. 'r' represents the spatial displacement from 0,0 to vessel (x,y)
            # to determine this, r = SQRT(x^2 + y^2)
            # mu is grav_consant 6.674 x 10^-11 * planet_mass but can be calculated in code by doing SURFACE_GRAVITY / earth.radius
            # initial designs had a 1D gravity, only pointing down, however to implement  a '2D gravity' we need 2 variables magnitude and direction

            r_vec = body.pos - primary_body.pos
            r_mag = r_vec.magnitude()
            r_vec_new = body.pos - primary_body.pos
            r_mag_new = r_vec_new.magnitude()
            # failsafe to avoid eventially dividing by zero (inverse square)
            if r_mag == 0.0:
                continue

            # mathematical equation ag = -(mu / r^2)('r' vector pointed to 0,0)

            # a get vector from 0,0 pointed at ship  (r_hat)
            r_hat = r_vec.normalize()
            # b flip it to point inwards, this gives 'r' vector
            r_inward = r_hat * -1.0

            # c calculate scalar grav_magnitude (ag = mu / r^2) with r being radius
            a_gravity_mag = primary_body.mu / (r_mag**2)
            # d calculate scalar grav_magnitude with inwards pointed vecotr determined at step b, this provides gravitational acceleration atlast
            a_gravity = r_inward * a_gravity_mag
            # feeds into net accel
            body.acc = body.acc + a_gravity

            # Thrust acceleration: a_t = F_thrust / mass (along heading )
            # should only be calculated if thrust=true
            if body.engine_on and body.thrust_force > 0:
                thrust_dir = body.get_heading_vector()
                # this is a REAL m/s^2 value (force in N / mass in kg)
                a_thrust_real = body.thrust_force / body.mass
                #same issue as gravity, has to be brought down into world
                # units before it gets added to acc (otherwise it's SCALE_RATIO
                #times too strong)
                a_thrust_world = self.env.real_to_world_speed(a_thrust_real)
                a_thrust = thrust_dir * a_thrust_world
                body.acc = body.acc + a_thrust

            # atmospheric drag acceleration
            # this is determined by a very complicated equation
            # drag_acceleration_factor (drag_acceleration = drag_direction * (drag_force_magnitude / vessel.mass)) = -(1/(2*mass)) * environment.earth.sea_level_density ^ -(altitude = distance_from_center - environment.earth.radius / environment.earth.scale_height)) * (speed = vessel.vel.magnitude()^2) * vessel.cd * vessel.area * (vessel.vel / speed = vessel.vel.magnitude())
            # symbols: ad = -(1/(2*mass)) * (p0 ^ (altitude / scale_heigt)) * vel_magnitude^2 * Cd * A * (vel / vel_magnitude)
            # vel = vessel velocity vectorh
            # ad = drag_accel vector
            # p0 = Sea level denity (earth.sea_level_density)
            # vel_magnitude = speed = (vessel.vel.magnitude())
            altitude = r_mag - primary_body.radius
            if 0 <= altitude < self.env.earth.atmosphere_height:
                # barometric exponential density decay -> higher you go, exp less air
                # (scale_height is already a world-unit distance so this bit is fine as-is)
                density = self.env.earth.sea_level_density * math.exp(
                    -altitude / self.env.earth.scale_height
                )
                if density > 0.0001:
                    v_mag_world = body.vel.magnitude()
                    if v_mag_world > 0:
                        v_dir = body.vel.normalize()
                        # drag force needs REAL speed (m/s), not world speed, or the
                        # earth.sea_level_density/cd/area numbers (which are real-world) don't mean anything
                        v_mag_real = self.env.world_to_real_speed(v_mag_world)
                        f_drag_mag = (
                            0.5 * density * (v_mag_real**2) * body.cd * body.area
                        )
                        a_drag_real = f_drag_mag / body.mass
                        a_drag_world = self.env.real_to_world_speed(a_drag_real)
                        a_drag = (v_dir * -1.0) * a_drag_world
                        # opposes motion
                        body.acc = body.acc + a_drag


            # integrate
            # vel updated first using accel
            body.vel = body.vel + body.acc * dt
            # then position upd using velocity
            body.pos = body.pos + body.vel * dt

            # surface collision, ground restraint
            # ground level used to just be earth.radius, which puts the whole
            # rocket's centre inside the planet. bump it out by the rocket's
            # own (world-unit) radius so the rocket actually sits ON the surface.
            ground_radius = primary_body.radius + self.env.real_to_world_distance(
                body.radius
            )
            r_mag_new = body.pos.magnitude()

            if r_mag_new <= ground_radius:
                radial_unit = r_vec_new.normalize()

                # A rocket with the engine running is allowed to leave the surface.
                # Do not snap it back onto the ground while thrust is active.
                if body.engine_on:
                    body.is_grounded = False
                else:
                    # With the engine off, the surface acts as a simple solid ground.
                    body.pos = radial_unit * ground_radius

                    # Remove any velocity that points into the planet.
                    radial_vel = body.vel.dot(radial_unit)
                    if radial_vel < 0.0:
                        body.vel = body.vel - (radial_unit * radial_vel)

                    # No engine + on surface = grounded.
                    body.is_grounded = True
                    body.vel = Vector2D(0.0, 0.0)
            else:
                # Once above the surface, the vessel is airborne.
                body.is_grounded = False


class CelestialBody:
    def __init__(
    self,
    name,
    pos,
    radius,
    mu,
    atmosphere_height=0.0,
    sea_level_density=0.0,
    scale_height=0.0,
    colour=(255, 255, 255),
    soi_radius = 0.0
    ):
        self.name = name
        self.pos = pos

        self.radius = radius
        self.mu = mu

        self.atmosphere_height = atmosphere_height
        self.sea_level_density = sea_level_density
        self.scale_height = scale_height
        self.soi_radius = soi_radius

        self.colour = colour
        pass


class Camera:

    def __init__(self, window, zoom=0.005):
        self.window = window
        self.x = 0.0
        self.y = 0.0
        self.zoom = zoom

        # Keep the camera in a useful range for the scaled Earth.
        self.min_zoom = 0.0000001
        self.max_zoom = 10000.0

    def follow(self, target_x, target_y):
        self.x = target_x
        self.y = target_y

    def world_to_screen(self, world_x, world_y):
        screen_x = (world_x - self.x) * self.zoom + (self.window.width / 2.0)
        screen_y = (world_y - self.y) * self.zoom + (self.window.height / 2.0)
        return screen_x, screen_y

    def adjust_zoom(self, scroll_y):
        # Mouse wheel changes the camera zoom multiplicatively.
        # max_zoom = 10000 means the HUD can reach 0.0001 m/pixel.
        if scroll_y > 0:
            self.zoom *= 1.25
        elif scroll_y < 0:
            self.zoom /= 1.25

        self.zoom = max(self.min_zoom, min(self.max_zoom, self.zoom))


class Game:

    def __init__(self, window, env):
        self.window = window
        self.env = env
        self.batch = pyglet.graphics.Batch()
        self.DELTA_STEPS = 20
        self.TRAJECTORY_STEPS = 500
        self.time_warp = 1.0
        self.active_predictor = self._predict_trajectory

        #wire Physics Engine and Vessel
        self.physics = PhysicsEngine(self.env)
        self.vessel = Vessel(x=0.0, y=0.0)
        #used to just spawn at earth.radius which buries the rocket's centre
        # in the ground. lift it up by its own (world-unit) radius so it
        #starts standing on the surface instead of half-clipped into it
        spawn_y = self.env.earth.radius + self.env.real_to_world_distance(
            self.vessel.radius
        )
        self.vessel.pos = Vector2D(0.0, spawn_y)
        self.physics.add_body(self.vessel)

        # Controls input state.
        # The StateManager forwards key events to Game, so we track held keys here
        # instead of relying on a separate KeyStateHandler.
        self.keys = {
            key.UP: False,
            key.LEFT: False,
            key.RIGHT: False,
            key.P: False,
            key.L: False,
            key.Z: False,
            key.X: False,
            key._1: False,
            key._2: False,
            key._3: False,
        }

        # Start zoomed in enough to see the launch area and Earth's curvature.
        # old zoom (0.0005) was tuned for the old SCALE_RATIO=1 world, where
        # earth.radius was ~6.3 million world units. now that distances are
        # actually scaled (earth.radius ~6371 world units by default) that
        # zoom would put the whole planet inside a few pixels, so it needs to
        # be much higher to land on roughly the same on-screen size.
        self.camera = Camera(self.window, zoom=0.5)
        # atmosphere circle
        self.atmosphere_shape = shapes.Circle(
            x=0,
            y=0,
            radius=1,
            segments=256,
            color=(41, 128, 185),
            batch=self.batch,
        )
        self.atmosphere_shape.opacity = 100  # glow

        # terrain circle
        self.earth_shape = shapes.Circle(
            x=0,
            y=0,
            radius=1,
            segments=256,
            color=(39, 174, 96),
            batch=self.batch,
        )
        self.moon_shape = shapes.Circle(

            x=0,
            y=0,
            radius=1,
            segments=128,
            color=(180, 180, 180),
            batch=self.batch,
        )

        # Rocket placeholder: a triangle pointing in the vessel's heading direction.
        self.rocket_visual = shapes.Triangle(
            0, 0, 0, 16, 4, 0, color=(231, 76, 60), batch=self.batch
        )


        self.moon_soi_shape = shapes.Circle(
            x=0,
            y=0,
            radius=1,
            segments=256,
            color=(120, 120, 255),
            batch=self.batch,
        )
        self.moon_soi_shape.opacity = 40


        ##TRAJECTORY

        # how many points to project forward, and how many real seconds pass
        #between each one. steps * dt = how far into the future the line
        # reaches (tuned roughly to cover one low orbit so you can see the
        # full ellipse close up on itself)

        # pre-build the line segments once and just move their endpoints
        #each frame, since creating/destroying shapes every tick would be way
        # more wasteful than reusing a fixed pool
        self.trajectory_lines = []
        for _ in range(self.TRAJECTORY_STEPS - 1):
            line = shapes.Line(
                0, 0, 0, 0, thickness=1.5, color=(255, 255, 255), batch=self.batch
            )
            line.opacity = 0  # hidden until the first update() fills it in
            self.trajectory_lines.append(line)

        # HUD label
        self.telemetry_label = text.Label(
            "",
            font_name="Arial",
            font_size=14,
            x=20,
            y=self.window.height - 30,
            batch=self.batch,
        )

    def _predict_trajectory(self):
        #Projects where the vessel WOULD go if the engine cut out right now.
        # gravity only, no thrust, no drag. that's enough to draw a clean
        #orbit/escape path. ignoring drag means the line through the
        # atmosphere is a bit optimistic, but it's a fine approximation for
        #"basic" purposes, and above the atmosphere it's exact two-body motion
        points = [self.vessel.pos]

        pos = self.vessel.pos
        vel = self.vessel.vel

        # same ground boundary the real physics engine uses, so the
        # predicted line stops at the surface instead of drawing through it
        ground_radius = self.env.earth.radius + self.env.real_to_world_distance(
            self.vessel.radius
        )

        for _ in range(self.TRAJECTORY_STEPS - 1):
            r_mag = pos.magnitude()
            if r_mag <= ground_radius:
                #would've hit the ground, so stop predicting past that
                break

            # plain gravity, straight out of PhysicsEngine.tick minus everything else
            r_inward = pos.normalize() * -1.0
            a_gravity = r_inward * (self.env.earth.mu / (r_mag**2))

            # simple euler step is good enough for a preview line
            vel = vel + a_gravity * self.DELTA_STEPS
            pos = pos + vel * self.DELTA_STEPS

            points.append(pos)

        return points

    def _predict_keplerian(self):
        distance_to_moon = (
            self.vessel.pos - self.env.moon.pos
        ).magnitude()

        if distance_to_moon < self.env.moon.soi_radius:
            primary_body = self.env.moon
        else:
            primary_body = self.env.earth
            #Intial states and vectors
            # Test = True

        pos = self.vessel.pos - primary_body.pos
        vel = self.vessel.vel
        mu = primary_body.mu
 
        r_vec = pos
        r_mag = r_vec.magnitude()
        v_mag = vel.magnitude()

        orbit_energy = (v_mag ** 2) / 2 - (mu / r_mag)

        semi_major_axis = -mu / (2 * orbit_energy)

        eccentricity_vector = (
            ((v_mag ** 2- mu / r_mag) * r_vec)
            - ((r_vec.dot(vel)) * vel)
            ) / mu

        eccentricity = eccentricity_vector.magnitude()

        apoapsis = semi_major_axis * (1 + eccentricity)
        periapsis = semi_major_axis * (1 - eccentricity)

        periapsis_angle = math.atan2(
            eccentricity_vector.y,
            eccentricity_vector.x
        )

        # while Test == True:
        #     if eccentricity == 0:
        #         shape = "Circular"        
        #     if 0 < eccentricity < 1:
        #       shape = "Elliptical"
        #     if eccentricity == 1:
        #         shape = "Parabolic"
        #     if eccentricity > 1:
        #         shape = "Hyperbolic"

        points = []

        for angle in range(360):
            theta = math.radians(angle)
            radius = (semi_major_axis * (1 - eccentricity ** 2) / (1 + eccentricity * math.cos(theta)))
            x = radius * math.cos(theta)
            y = radius * math.sin(theta)
            rotated_x = ( x * math.cos(periapsis_angle) - y * math.sin(periapsis_angle))
            rotated_y = ( x * math.sin(periapsis_angle) + y * math.cos(periapsis_angle))
            points.append(
                Vector2D(
                    rotated_x + primary_body.pos.x,
                    rotated_y + primary_body.pos.y
                )
            )
            
        return points

    def update(self, dt):
        distance_to_moon = (
            self.vessel.pos - self.env.moon.pos
        ).magnitude()
        if distance_to_moon < self.env.moon.soi_radius:
            primary_body = self.env.moon
            primary_name = "Moon"
        else:
            primary_body = self.env.earth
            primary_name = "Earth"
        sim_dt = dt * self.time_warp
        if self.time_warp < 10:
            substep = 1 / 60
        elif self.time_warp < 100:
            substep = 1 / 10
        elif self.time_warp < 1000:
            substep = 1
        else:
            substep = 10
        while sim_dt > 0:
            step = min(substep, sim_dt)
            self.physics.tick(step)
            sim_dt -= step


        # controls
        turn_rate = 2.0  # rad/s

        # LEFT and RIGHT rotate the vessel while held.
        if self.keys[key.LEFT]:
            self.vessel.heading += turn_rate * dt
        if self.keys[key.RIGHT]:
            self.vessel.heading -= turn_rate * dt

        # UP controls the engine.
        self.vessel.engine_on = self.keys[key.UP]

        # Starting the engine immediately releases the vessel from the ground.
        if self.vessel.engine_on:
            self.vessel.is_grounded = False

        # runs physics tick
        # self.physics.tick(dt)

        # camera follow live vessel position
        self.camera.follow(self.vessel.pos.x, self.vessel.pos.y)

        earth_sx, earth_sy = self.camera.world_to_screen(
            self.env.earth.pos.x,
            self.env.earth.pos.y
        )

        moon_sx, moon_sy = self.camera.world_to_screen(
            self.env.moon.pos.x,
            self.env.moon.pos.y
        )

        screen_earth_radius = max(0.1, float(self.env.earth.radius * self.camera.zoom))
        screen_moon_radius = max(
            0.1,
            float(self.env.moon.radius * self.camera.zoom)
        )
        screen_atm_radius = max(0.1, float(
            (self.env.earth.radius + self.env.earth.atmosphere_height) * self.camera.zoom
        ))


        self.atmosphere_shape.x = earth_sx
        self.atmosphere_shape.y = earth_sy
        self.atmosphere_shape.radius = screen_atm_radius


        self.earth_shape.x = earth_sx
        self.earth_shape.y = earth_sy
        self.earth_shape.radius = screen_earth_radius


        self.moon_shape.x = moon_sx
        self.moon_shape.y = moon_sy
        self.moon_shape.radius = screen_moon_radius

        #soi
        screen_soi_radius = max(
            0.1,
            float(self.env.moon.soi_radius * self.camera.zoom)
        )
        moon_sx, moon_sy = self.camera.world_to_screen(
            self.env.moon.pos.x,
            self.env.moon.pos.y
        )
        self.moon_soi_shape.x = moon_sx
        self.moon_soi_shape.y = moon_sy
        self.moon_soi_shape.radius = screen_soi_radius


        # Update the triangular rocket geometry. Its base is anchored at the
        # vessel position and its tip points along the vessel heading.
        rocket_sx, rocket_sy = self.camera.world_to_screen(
            self.vessel.pos.x, self.vessel.pos.y
        )

        # rocket used to be sized off zoom alone (150 * zoom, clamped) which
        #looked fine but had nothing to do with the vessel's actual height.
        # a 2m rocket and a 200m rocket would've drawn identically. work out
        #its real height/width in world units first, then convert to pixels
        # with the camera zoom like everything else on screen
        rocket_height_world = self.env.real_to_world_distance(self.vessel.height)
        rocket_width_world = self.env.real_to_world_distance(self.vessel.radius * 2.0)

        scaled_height = rocket_height_world * self.camera.zoom
        scaled_width = rocket_width_world * self.camera.zoom

        # still keep a floor so it doesn't vanish when zoomed way out
        scaled_height = max(8.0, scaled_height)
        scaled_width = max(4.0, scaled_width)
        half_width = scaled_width / 2.0

        forward_x = math.cos(self.vessel.heading)
        forward_y = math.sin(self.vessel.heading)
        side_x = -forward_y
        side_y = forward_x
        # Two base corners and one forward tip.

        base_left_x = rocket_sx - side_x * half_width
        base_left_y = rocket_sy - side_y * half_width
        base_right_x = rocket_sx + side_x * half_width
        base_right_y = rocket_sy + side_y * half_width
        tip_x = rocket_sx + forward_x * scaled_height
        tip_y = rocket_sy + forward_y * scaled_height

        self.rocket_visual.x = base_left_x
        self.rocket_visual.y = base_left_y
        self.rocket_visual.x2 = base_right_x
        self.rocket_visual.y2 = base_right_y
        self.rocket_visual.x3 = tip_x
        self.rocket_visual.y3 = tip_y

        #Trajectory line, recomputed every frame from the vessel's CURRENT
        # velocity, so if you burn and speed up mid-flight the predicted
        #orbit visibly stretches/reshapes in real time, not just on release
        trajectory_points = self.active_predictor()
        segment_count = len(trajectory_points) - 1

        for i, line in enumerate(self.trajectory_lines):
            if i < segment_count:
                p1 = trajectory_points[i]
                p2 = trajectory_points[i + 1]
                sx1, sy1 = self.camera.world_to_screen(p1.x, p1.y)
                sx2, sy2 = self.camera.world_to_screen(p2.x, p2.y)
                line.x = sx1
                line.y = sy1
                line.x2 = sx2
                line.y2 = sy2
                #fade the line out further into the future, makes it read
                # as a prediction rather than something solid/certain
                line.opacity = max(40, 220 - i)
            else:
                # ran out of predicted points (hit the ground, or under the
                #step cap), hide the rest of the pool rather than leaving
                # stale segments on screen
                line.opacity = 0

        # HUD update using live vessel position, speed, and real-world scale ratio
        r_vec = self.vessel.pos
        v_vec = self.vessel.vel
        r_mag = r_vec.magnitude()
        v_mag = v_vec.magnitude()
        r_mag = self.vessel.pos.magnitude()
        altitude_m = max(0.0, (r_mag - self.env.earth.radius) * self.env.SCALE_RATIO)
        speed_mps = self.vessel.vel.magnitude() * self.env.SCALE_RATIO
        m_per_px = (1.0 / self.camera.zoom) * self.env.SCALE_RATIO
        density_m = self.env.earth.sea_level_density * math.exp(
                    -(r_mag - self.env.earth.radius) / self.env.earth.scale_height)
        orbit_energy = (v_mag ** 2) / 2 - (self.env.earth.mu / r_mag)
        semi_major_axis = -self.env.earth.mu / (2 * orbit_energy)
        eccentricity_vector = (
            ((v_mag ** 2- self.env.earth.mu / r_mag) * r_vec)
            - ((r_vec.dot(self.vessel.vel)) * self.vessel.vel)
            ) / self.env.earth.mu

        eccentricity = eccentricity_vector.magnitude()

        self.telemetry_label.text = (
        f"Primary: {primary_name} | "
        #f"Zoom: {m_per_px:.0f} m/px | "
        f"Alt: {altitude_m:.0f} m | "
        f"Speed: {speed_mps:.0f} m/s | "
        f"Grounded: {self.vessel.is_grounded} | "
        f"Trajectory DT: {self.DELTA_STEPS} | "
        f"Time Warp: {self.time_warp} | "
        f"Atmospheric Density: {density_m:.3f} | "
        #f"R: {r_mag:.0f} | "
        #f"V: {v_mag:.0f} | "
        #f"Rx: {r_vec.x:.0f} | "
        #f"Ry: {r_vec.y:.0f} | "
        #f"E: {orbit_energy:.2f} | "
        #f"SMA: {semi_major_axis:.1f} | "
        #f"ECC: {eccentricity:.3f} "
        f"MoonDist: {distance_to_moon:.0f} | "
        f"MoonSOI: {self.env.moon.soi_radius:.0f} | "
        f"Primary: {primary_body.name} | "
        f"RelR: {r_mag:.0f} | "
        )

    def draw(self):
        self.batch.draw()

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        self.camera.adjust_zoom(scroll_y)

    def on_mouse_press(self, x, y, button, modifiers):
        pass

    def on_key_press(self, symbol, modifiers):
        # Record controls when a key is pressed.
        if symbol == key._1:
            self.active_predictor = self._predict_trajectory
        if symbol == key._2:
            self.active_predictor = self._predict_keplerian
        if symbol == key.L:
            self.DELTA_STEPS *= 1.5
        if symbol == key.Z:
            self.time_warp *= 2
        if symbol == key.X:
            self.time_warp /= 2
        elif symbol == key.P:
            self.DELTA_STEPS /= 1.5
        if symbol in self.keys:
            self.keys[symbol] = True

    def on_key_release(self, symbol, modifiers):
        # Release controls when a key is released.
        if symbol in self.keys:
            self.keys[symbol] = False
