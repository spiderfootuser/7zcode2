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
