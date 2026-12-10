###8/12/26
#git config --global user.name "spiderfootuser"
#git config --global user.email "jameshgac@gmail.com"

#TOdolist
#implement testing as outlined in document
#make UI
# 3 body orbit
# finish code & polish

#Add Pe, Ap to Game
#Begin work on fuel, staging etc

#consult roadmap
# for devices - use 'quiet light' Theme



import math
import pyglet
from pyglet import shapes, text
from pyglet.window import key

from Physics import Vector2D, PhysicsEngine
from Environment import CelestialBody, Environment
from Vessel import Vessel
from Camera import Camera
from Trajectory import predict_trajectory, predict_keplerian


class Game:
    def __init__(self, window, env):
        self.window = window
        self.env = env
        self.batch = pyglet.graphics.Batch()
        self.DELTA_STEPS = 20
        self.TRAJECTORY_STEPS = 500
        self.time_warp = 1.0
        self.active_predictor = self._predict_trajectory

        # wire Physics Engine and Vessel
        self.physics = PhysicsEngine(self.env)
        self.vessel = Vessel(x=0.0, y=0.0)
        # spawn vessel centre half_height above earth radius so base sits on the ground
        spawn_y = self.env.earth.radius + self.env.real_to_world_distance(self.vessel.half_height)
        self.vessel.pos = Vector2D(0.0, spawn_y)
        self.physics.add_body(self.vessel)

        # Controls input state.
        # The StateManager forwards key events to Game, so we track held keys here
        # instead of relying on a separate KeyStateHandler.
        self.keys = {
            key.W: False,
            key.S: False,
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
        # number of segments used to draw a curved horizon when zoomed right in
        self.horizon_segments = 48

        # atmosphere circle and close zoom horizon strip
        self.atmosphere_shape = shapes.Circle(
            x=0,
            y=0,
            radius=1,
            segments=256,
            color=(41, 128, 185),
            batch=self.batch,
        )
        self.atmosphere_shape.opacity = 100  # glow
        self.atmosphere_horizon_triangles = self._create_horizon_triangles((41, 128, 185), opacity=100)

        # terrain circle and close zoom horizon strip
        self.earth_shape = shapes.Circle(
            x=0,
            y=0,
            radius=1,
            segments=256,
            color=(39, 174, 96),
            batch=self.batch,
        )
        self.earth_horizon_triangles = self._create_horizon_triangles((39, 174, 96))

        # moon circle and close zoom horizon strip
        self.moon_shape = shapes.Circle(
            x=0,
            y=0,
            radius=1,
            segments=128,
            color=(180, 180, 180),
            batch=self.batch,
        )
        self.moon_horizon_triangles = self._create_horizon_triangles((180, 180, 180))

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

        # Moon orbital path (radius calculated once at startup)
        self.moon_orbit_radius = (self.env.moon.pos - self.env.earth.pos).magnitude()
        self.moon_orbit_shape = shapes.Arc(
            x=0,
            y=0,
            radius=1,
            segments=256,
            color=(255, 255, 255),
            batch=self.batch,
        )
        self.moon_orbit_shape.opacity = 160
        ##TRAJECTORY

        # how many points to project forward, and how many real seconds pass
        # between each one. steps * dt = how far into the future the line
        # reaches (tuned roughly to cover one low orbit so you can see the
        # full ellipse close up on itself)

        # pre-build the line segments once and just move their endpoints
        # each frame, since creating/destroying shapes every tick would be way
        # more wasteful than reusing a fixed pool
        self.trajectory_lines = []
        for _ in range(self.TRAJECTORY_STEPS - 1):
            line = shapes.Line(
                0, 0, 0, 0, thickness=1.5, color=(255, 255, 255), batch=self.batch)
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

    def _create_horizon_triangles(self, color, opacity=255):
        # pre builds triangles once so we can reuse them every frame for the close zoom horizon
        # each segment is a quad made of 2 triangles
        triangles = []
        for _ in range(self.horizon_segments * 2):
            triangle = shapes.Triangle(0, 0, 0, 0, 0, 0, color=color, batch=self.batch)
            if opacity != 255:
                triangle.opacity = opacity
            triangle.visible = False
            triangles.append(triangle)
        return triangles

    def _hide_horizon_triangles(self, horizon_triangles):
        # turns off all horizon triangles when zoomed out or off screen
        for triangle in horizon_triangles:
            if triangle.visible:
                triangle.visible = False

    def _set_triangle_points(self, triangle, x1, y1, x2, y2, x3, y3):
        # sets the 3 screen corners of a triangle and shows it
        # position must be set first because pyglet offsets x2 y2 x3 y3 from it
        triangle.position = (x1, y1)
        triangle.x2 = x2
        triangle.y2 = y2
        triangle.x3 = x3
        triangle.y3 = y3
        if not triangle.visible:
            triangle.visible = True

    def _update_planet_visual(self, circle_shape, horizon_triangles, body_pos, world_radius):
        # Picks how to draw a planet depending on zoom
        # normal circle when zoomed out and a local curved strip when zoomed in close
        screen_width = float(self.window.width)
        screen_height = float(self.window.height)
        screen_center_x = screen_width * 0.5
        screen_center_y = screen_height * 0.5
        zoom = float(self.camera.zoom)

        # find distance from camera to planet centre in world and screen pixels
        offset_x = body_pos.x - self.camera.x
        offset_y = body_pos.y - self.camera.y
        distance_to_center = math.hypot(offset_x, offset_y)
        screen_radius = world_radius * zoom
        screen_distance = distance_to_center * zoom
        screen_view_radius = math.hypot(screen_center_x, screen_center_y) + 8.0

        # off screen so hide both circle and horizon strip
        if screen_distance - screen_radius > screen_view_radius:
            if circle_shape.visible:
                circle_shape.visible = False
            self._hide_horizon_triangles(horizon_triangles)
            return

        # Zoomed out enough that the normal circle looks smooth
        if screen_radius <= 2000.0:
            circle_shape.x = screen_center_x + offset_x * zoom
            circle_shape.y = screen_center_y + offset_y * zoom
            circle_shape.radius = max(0.1, float(screen_radius))
            if not circle_shape.visible:
                circle_shape.visible = True
            self._hide_horizon_triangles(horizon_triangles)
            return

        # zoomed in so swap off the giant circle
        if circle_shape.visible:
            circle_shape.visible = False

        # Camera is fully inside the circle like inside earths atmosphere so fill whole screen with 2 triangles
        if screen_radius - screen_distance > screen_view_radius:
            self._set_triangle_points(horizon_triangles[0], 0.0, 0.0, screen_width, 0.0, screen_width, screen_height)
            self._set_triangle_points(horizon_triangles[1], 0.0, 0.0, screen_width, screen_height, 0.0, screen_height)
            for triangle in horizon_triangles[2:]:
                if triangle.visible:
                    triangle.visible = False
            return

        # build local up and right directions from planet centre toward camera
        up_x = -offset_x / distance_to_center
        up_y = -offset_y / distance_to_center
        right_x = -up_y
        right_y = up_x

        # figure out how wide an angle of the planet edge actually fits on screen
        padded_view_radius = screen_view_radius + 32.0
        visible_half_angle = math.asin(min(1.0, padded_view_radius / screen_radius))
        surface_offset_world = world_radius - distance_to_center
        ground_fill_depth = -padded_view_radius
        segment_count = self.horizon_segments

        # Calculate the first point on the left edge of the visible horizon
        angle_offset = -visible_half_angle
        half_angle_sin = math.sin(0.5 * angle_offset)
        prev_up_px = (surface_offset_world - 2.0 * world_radius * half_angle_sin * half_angle_sin) * zoom
        prev_right_px = (world_radius * math.sin(angle_offset)) * zoom
        prev_surface_x = screen_center_x + prev_up_px * up_x + prev_right_px * right_x
        prev_surface_y = screen_center_y + prev_up_px * up_y + prev_right_px * right_y
        prev_bottom_px = min(prev_up_px - 10.0, ground_fill_depth)
        prev_bottom_x = screen_center_x + prev_bottom_px * up_x + prev_right_px * right_x
        prev_bottom_y = screen_center_y + prev_bottom_px * up_y + prev_right_px * right_y

        # step across the visible arc and connect each pair of surface points down into a solid strip
        for segment_index in range(segment_count):
            angle_offset = -visible_half_angle + (2.0 * visible_half_angle) * ((segment_index + 1) / segment_count)
            half_angle_sin = math.sin(0.5 * angle_offset)
            curr_up_px = (surface_offset_world - 2.0 * world_radius * half_angle_sin * half_angle_sin) * zoom
            curr_right_px = (world_radius * math.sin(angle_offset)) * zoom
            curr_surface_x = screen_center_x + curr_up_px * up_x + curr_right_px * right_x
            curr_surface_y = screen_center_y + curr_up_px * up_y + curr_right_px * right_y
            curr_bottom_px = min(curr_up_px - 10.0, ground_fill_depth)
            curr_bottom_x = screen_center_x + curr_bottom_px * up_x + curr_right_px * right_x
            curr_bottom_y = screen_center_y + curr_bottom_px * up_y + curr_right_px * right_y

            # 2 triangles form one slice of ground under the curved surface
            self._set_triangle_points(horizon_triangles[2 * segment_index], prev_surface_x, prev_surface_y, curr_surface_x, curr_surface_y, curr_bottom_x, curr_bottom_y)
            self._set_triangle_points(horizon_triangles[2 * segment_index + 1], prev_surface_x, prev_surface_y, curr_bottom_x, curr_bottom_y, prev_bottom_x, prev_bottom_y)
            prev_surface_x, prev_surface_y = curr_surface_x, curr_surface_y
            prev_bottom_x, prev_bottom_y = curr_bottom_x, curr_bottom_y

    def _predict_trajectory(self):
        return predict_trajectory(self.vessel, self.env, self.TRAJECTORY_STEPS, self.DELTA_STEPS)

    def _predict_keplerian(self):
        return predict_keplerian(self.vessel, self.env)

    def update(self, dt):
        distance_to_moon = (self.vessel.pos - self.env.moon.pos).magnitude()
        if distance_to_moon < self.env.moon.soi_radius:
            primary_body = self.env.moon
            primary_name = "Moon"
        else:
            primary_body = self.env.earth
            primary_name = "Earth"

        dt = min(dt, 0.05)  # Stop lag spikes from snowballing into more ticks
        sim_dt = dt * self.time_warp

        if self.vessel.is_grounded and not self.vessel.engine_on:
            # gounded vessel doesn't need tiny substeps
            self.physics.tick(sim_dt)
        else:
            if self.time_warp < 10:
                substep = 1 / 60
            elif self.time_warp < 100:
                substep = 1 / 10
            elif self.time_warp < 1000:
                substep = 1
            else:
                substep = 10

            # Never run more than 100 physics ticks in a single frame
            max_ticks_per_frame = 100
            substep = max(substep, sim_dt / max_ticks_per_frame)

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
        if self.vessel.engine_on and self.vessel.throttle > 0.0:
            self.vessel.is_grounded = False

        # runs physics tick
        # self.physics.tick(dt)

        # camera follow live vessel position
        self.camera.follow(self.vessel.pos.x, self.vessel.pos.y)

        earth_sx, earth_sy = self.camera.world_to_screen(self.env.earth.pos.x, self.env.earth.pos.y)

        self._update_planet_visual(
            self.atmosphere_shape,
            self.atmosphere_horizon_triangles,
            self.env.earth.pos,
            self.env.earth.radius + self.env.earth.atmosphere_height,
        )
        self._update_planet_visual(
            self.earth_shape,
            self.earth_horizon_triangles,
            self.env.earth.pos,
            self.env.earth.radius,
        )
        self._update_planet_visual(
            self.moon_shape,
            self.moon_horizon_triangles,
            self.env.moon.pos,
            self.env.moon.radius,
        )

        # soi
        screen_soi_radius = max(0.1, float(self.env.moon.soi_radius * self.camera.zoom))
        moon_sx, moon_sy = self.camera.world_to_screen(self.env.moon.pos.x,self.env.moon.pos.y)
        self.moon_soi_shape.x = moon_sx
        self.moon_soi_shape.y = moon_sy

        self.moon_soi_shape.radius = screen_soi_radius

        # Update Moon orbit ring (hidden when inside the Moon's SOI)
        if primary_body == self.env.moon:
            self.moon_orbit_shape.opacity = 0
        else:
            self.moon_orbit_shape.x = earth_sx
            self.moon_orbit_shape.y = earth_sy
            self.moon_orbit_shape.radius = max(
                0.1, float(self.moon_orbit_radius * self.camera.zoom))
            self.moon_orbit_shape.opacity = 160

        # update rocket triangle
        # vessel pos is the rocket centre so base sits half height behind it when zoomed in
        # When zoomed out to the 8px floor clamp base_offset_px so it stands on the surface instead of clipping in
        rocket_sx, rocket_sy = self.camera.world_to_screen(self.vessel.pos.x, self.vessel.pos.y)

        rocket_height_world = self.env.real_to_world_distance(self.vessel.height)
        rocket_width_world = self.env.real_to_world_distance(self.vessel.radius * 2.0)

        actual_rocket_height_px = rocket_height_world * self.camera.zoom
        scaled_height = max(8.0, actual_rocket_height_px)
        scaled_width = max(4.0, rocket_width_world * self.camera.zoom)
        half_width = scaled_width / 2.0

        # distance from vessel centre to base and to tip
        base_offset_px = min(0.5 * scaled_height, 0.5 * actual_rocket_height_px)
        tip_offset_px = scaled_height - base_offset_px

        forward_x = math.cos(self.vessel.heading)
        forward_y = math.sin(self.vessel.heading)
        side_x = -forward_y
        side_y = forward_x

        # find the 3 triangle corners
        base_center_x = rocket_sx - forward_x * base_offset_px
        base_center_y = rocket_sy - forward_y * base_offset_px
        base_left_x = base_center_x - side_x * half_width
        base_left_y = base_center_y - side_y * half_width
        base_right_x = base_center_x + side_x * half_width
        base_right_y = base_center_y + side_y * half_width
        tip_x = rocket_sx + forward_x * tip_offset_px
        tip_y = rocket_sy + forward_y * tip_offset_px

        self.rocket_visual.position = (base_left_x, base_left_y)
        self.rocket_visual.x2 = base_right_x
        self.rocket_visual.y2 = base_right_y
        self.rocket_visual.x3 = tip_x
        self.rocket_visual.y3 = tip_y

        # Trajectory line, recomputed every frame from the vessel's CURRENT
        # velocity, so if you burn and speed up mid-flight the predicted
        # orbit visibly stretches/reshapes in real time, not just on release
        trajectory_points = self.active_predictor()
        segment_count = len(trajectory_points) - 1
        is_keplerian = self.active_predictor == self._predict_keplerian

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

                if is_keplerian:
                    line.opacity = 140
                else:
                    line.opacity = max(12, int(100 - i * 0.4))
            else:
                line.opacity = 0

        # HUD update using live vessel position, speed, and real-world scale ratio
        r_vec = self.vessel.pos - primary_body.pos
        v_vec = self.vessel.vel - primary_body.vel
        r_mag = r_vec.magnitude()
        v_mag = v_vec.magnitude()
        ground_radius = primary_body.radius + self.env.real_to_world_distance(
            self.vessel.half_height
        )
        altitude_m = max(0.0, (r_mag - ground_radius) * self.env.SCALE_RATIO)
        speed_mps = v_mag * self.env.SCALE_RATIO
        if primary_body.scale_height > 0 and (r_mag - primary_body.radius) < primary_body.atmosphere_height:
            density_m = primary_body.sea_level_density * math.exp(-(r_mag - primary_body.radius) / primary_body.scale_height)
        else:
            density_m = 0.0
        orbit_energy = (v_mag ** 2) / 2 - (primary_body.mu / r_mag)

        semi_major_axis = -primary_body.mu / (2 * orbit_energy) if abs(orbit_energy) > 1e-9 else 0.0

        eccentricity_vector = (((v_mag ** 2 - primary_body.mu / r_mag) * r_vec)- ((r_vec.dot(v_vec)) * v_vec)) / primary_body.mu
        eccentricity = eccentricity_vector.magnitude()

        self.telemetry_label.text = (
            f"Primary: {primary_name} | "
            # f"Zoom: {m_per_px:.0f} m/px | "
            f"Alt: {altitude_m:.0f} m | "
            f"Speed: {speed_mps:.0f} m/s | "
            f"Throttle: {self.vessel.throttle * 100:.0f} % | "
            f"Grounded: {self.vessel.is_grounded} | "
            f"Trajectory DT: {self.DELTA_STEPS} | "
            f"Time Warp: {self.time_warp} | "
            f"Atmospheric Density: {density_m:.2f} | "
            # f"R: {r_mag:.0f} | "
            # f"V: {v_mag:.0f} | "
            # f"E: {orbit_energy:.2f} | "
            # f"SMA: {semi_major_axis:.1f} | "
            # f"ECC: {eccentricity:.3f} "
            # f"MoonDist: {distance_to_moon:.0f} | "
            # f"MoonSOI: {self.env.moon.soi_radius:.0f} | "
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
        if symbol == key.W:
            self.vessel.throttle = round(min(1.0, self.vessel.throttle + 0.05), 2)
        if symbol == key.S:
            self.vessel.throttle = round(max(0.0, self.vessel.throttle - 0.05), 2)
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
