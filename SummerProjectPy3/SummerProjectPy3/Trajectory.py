import math
from Physics import Vector2D


def predict_trajectory(vessel, env, trajectory_steps, delta_steps):
    # Projects where the vessel WOULD go if the engine cut out right now.
    # gravity only, no thrust, no drag. that's enough to draw a clean
    # orbit/escape path. ignoring drag means the line through the
    # atmosphere is a bit optimistic, but it's a fine approximation for
    # "basic" purposes, and above the atmosphere it's exact two-body motion
    # same ground boundary the real physics engine uses, so the
    # predicted line stops at the surface instead of drawing through it
    primary_body = env.moon if (vessel.pos - env.moon.pos).magnitude() < env.moon.soi_radius else env.earth
    ground_radius = primary_body.radius + env.real_to_world_distance(vessel.radius)

    rel_pos = vessel.pos - primary_body.pos
    rel_vel = vessel.vel - primary_body.vel
    points = [vessel.pos]

    for _ in range(trajectory_steps - 1):
        r_mag = rel_pos.magnitude()
        if r_mag <= ground_radius:
            break
        a_gravity = (rel_pos.normalize() * -1.0) * (primary_body.mu / (r_mag**2))

        # simple euler step is good enough for a preview line
        rel_vel = rel_vel + a_gravity * delta_steps
        rel_pos = rel_pos + rel_vel * delta_steps

        points.append(primary_body.pos + rel_pos)

    return points


def predict_keplerian(vessel, env):
    distance_to_moon = (vessel.pos - env.moon.pos).magnitude()

    if distance_to_moon < env.moon.soi_radius:
        primary_body = env.moon
    else:
        primary_body = env.earth
        # Intial states and vectors
        # Test = True

    ground_radius = primary_body.radius + env.real_to_world_distance(vessel.radius)

    pos = vessel.pos - primary_body.pos
    vel = vessel.vel - primary_body.vel
    mu = primary_body.mu

    r_vec = pos
    r_mag = r_vec.magnitude()
    v_mag = vel.magnitude()
    orbit_energy = (v_mag ** 2) / 2 - (mu / r_mag)
    if v_mag < 1e-5 or abs(orbit_energy) < 1e-9:
        return [vessel.pos]

    semi_major_axis = -mu / (2 * orbit_energy)

    eccentricity_vector = (((v_mag ** 2 - mu / r_mag) * r_vec) - ((r_vec.dot(vel)) * vel)) / mu

    eccentricity = eccentricity_vector.magnitude()

    apoapsis = semi_major_axis * (1 + eccentricity)
    periapsis = semi_major_axis * (1 - eccentricity)

    periapsis_angle = math.atan2(
        eccentricity_vector.y,
        eccentricity_vector.x
    )

    points = []

    # Elipses (ecc < 1) sweep 0 -> 2*pi so periapsis (lowest altitude) sits at the start/end of the loop
    # instead of leaving a mid-array gap that would draw a line through the planet
    # Hyperbolas (ecc >= 1) sweep between their two asymptote limits (-limit -> +limit)
    start = 0.0 if eccentricity < 1.0 else -(math.acos(-1.0 / eccentricity) - 0.05)
    span = (2.0 * math.pi) if eccentricity < 1.0 else (-2.0 * start)

    limit = (math.acos(-1.0 / eccentricity) - 0.05) if eccentricity >= 1.0 else math.pi
    for i in range(360):
        theta = start + (span * i / 359.0)
        radius = (semi_major_axis * (1.0 - eccentricity ** 2)) / (1.0 + eccentricity * math.cos(theta))
        x = radius * math.cos(theta)
        y = radius * math.sin(theta)
        rotated_x = (x * math.cos(periapsis_angle) - y * math.sin(periapsis_angle))
        rotated_y = (x * math.sin(periapsis_angle) + y * math.cos(periapsis_angle))
        points.append(Vector2D(rotated_x + primary_body.pos.x, rotated_y + primary_body.pos.y))

    return points
