import math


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


class PhysicsEngine:

    def __init__(self, environment):
        # initializes engine w/ scale dependant environment constraints
        self.env = environment
        self.bodies = []
        self.sim_time = 0.0
        self.moon_orbit_radius = (self.env.moon.pos - self.env.earth.pos).magnitude()
        self.moon_orbital_speed = math.sqrt(self.env.earth.mu / self.moon_orbit_radius)
        self.moon_angular_vel = self.moon_orbital_speed / self.moon_orbit_radius

    def add_body(self, body):
        # registers every vessel / object to be simulated. LAG SCALES WITH BODIES. Only to be used for decoupling in the future
        # fornow
        self.bodies.append(body)

    def tick(self, dt):
        self.sim_time += dt
        old_moon_pos = self.env.moon.pos
        old_moon_vel = self.env.moon.vel

        angle = self.moon_angular_vel * self.sim_time
        self.env.moon.pos = Vector2D(
            self.env.earth.pos.x + self.moon_orbit_radius * math.cos(angle),
            self.env.earth.pos.y + self.moon_orbit_radius * math.sin(angle),
        )
        self.env.moon.vel = Vector2D(
            -self.moon_orbital_speed * math.sin(angle),
            self.moon_orbital_speed * math.cos(angle),
        )
        moon_delta = self.env.moon.pos - old_moon_pos

        for body in self.bodies:
            # fastpath for landed vessels so high warp stays glued to the surface
            if body.is_grounded and not body.engine_on:
                if (body.pos - old_moon_pos).magnitude() < self.env.moon.soi_radius:
                    body.pos = body.pos + moon_delta
                    body.vel = Vector2D(self.env.moon.vel.x, self.env.moon.vel.y)
                else:
                    body.vel = Vector2D(0.0, 0.0)
                continue

            distance_to_moon = (body.pos - old_moon_pos).magnitude()
            if distance_to_moon < self.env.moon.soi_radius:
                primary_body = self.env.moon
                primary_old_pos = old_moon_pos
                primary_old_vel = old_moon_vel
            else:
                primary_body = self.env.earth
                primary_old_pos = self.env.earth.pos
                primary_old_vel = self.env.earth.vel

            # Integrate in primary_body's reference frame so orbital motion of the
            # Moon around Earth does not introduce fictitious drift inside its SOI.
            rel_pos = body.pos - primary_old_pos
            rel_vel = body.vel - primary_old_vel

            # acceleration is cleared at every tick to be calculated
            body.acc = Vector2D(0.0, 0.0)

            # GRAVITY#

            # Determines the vector from VESSEL to earth's core. 'r' represents the spatial displacement from 0,0 to vessel (x,y)
            # to determine this, r = SQRT(x^2 + y^2)
            # mu is grav_consant 6.674 x 10^-11 * planet_mass but can be calculated in code by doing SURFACE_GRAVITY / earth.radius
            # initial designs had a 1D gravity, only pointing down, however to implement  a '2D gravity' we need 2 variables magnitude and direction

            r_mag = rel_pos.magnitude()

            # failsafe to avoid eventially dividing by zero (inverse square)
            if r_mag == 0.0:
                continue

            # mathematical equation ag = -(mu / r^2)('r' vector pointed to 0,0)

            # a get vector from 0,0 pointed at ship  (r_hat)
            r_hat = rel_pos.normalize()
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
            if body.engine_on and body.thrust_force > 0 and body.throttle > 0.0:
                thrust_dir = body.get_heading_vector()
                # this is a REAL m/s^2 value (force in N / mass in kg)
                a_thrust_real = (body.thrust_force / body.mass) * body.throttle
                # same issue as gravity, has to be brought down into world
                # units before it gets added to acc (otherwise it's SCALE_RATIO
                # times too strong)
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
            if primary_body.scale_height > 0 and 0 <= altitude < primary_body.atmosphere_height:
                density = primary_body.sea_level_density * math.exp(-altitude / primary_body.scale_height)
                if density > 0.0001:
                    v_mag_world = rel_vel.magnitude()
                    if v_mag_world > 0:
                        v_dir = rel_vel.normalize()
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
            rel_vel = rel_vel + body.acc * dt
            # then position upd using velocity
            rel_pos = rel_pos + rel_vel * dt
            r_mag_new = rel_pos.magnitude()

            # surface collision, ground restraint
            # ground level used to just be earth.radius, which puts the whole
            # rocket's centre inside the planet. bump it out by the rocket's
            # own (world-unit) radius so the rocket actually sits ON the surface.
            ground_radius = primary_body.radius + self.env.real_to_world_distance(
                body.radius
            )

            if r_mag_new <= ground_radius:
                radial_unit = rel_pos.normalize()
                rel_pos = radial_unit * ground_radius
                radial_vel = rel_vel.dot(radial_unit)
                if radial_vel < 0.0:
                    rel_vel = rel_vel - (radial_unit * radial_vel)
                body.is_grounded = not body.engine_on
                if body.is_grounded:
                    rel_vel = Vector2D(0.0, 0.0)

            body.pos = primary_body.pos + rel_pos
            body.vel = primary_body.vel + rel_vel
