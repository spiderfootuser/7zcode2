import pyglet
from pyglet import text, shapes

class Menu:
    def __init__(self, window):
        self.window = window
        # Dedicated graphics batch for the menu
        self.batch = pyglet.graphics.Batch()

        # Menu Title
        self.title = text.Label(
            "Rocket Ship Simulation",
            font_name="Arial",
            font_size=42,
            x=1920 // 2,
            y=900,
            anchor_x="center",
            anchor_y="center",
            batch=self.batch
        )

        # Button data
        button_configs = [
            (785, 600, 350, 65, (54, 162, 235), (39, 174, 96), "Play", "PLAY"),
            (785, 510, 350, 65, (54, 162, 235), (39, 174, 96), "Settings", "SETTINGS"),
            (785, 420, 350, 65, (54, 162, 235), (39, 174, 96), "Help", "HELP"),
            (785, 330, 350, 65, (231, 76, 60), (39, 174, 96), "Exit", "EXIT")
        ]

        self.buttons = []
        for x, y, w, h, default_col, hover_col, action, label_text in button_configs:
            rect = shapes.Rectangle(x, y, w, h, color=default_col, batch=self.batch)
            btn_label = text.Label(
                label_text,
                font_name="Arial",
                font_size=20,
                x=x + (w // 2),
                y=y + (h // 2),
                anchor_x="center",
                anchor_y="center",
                batch=self.batch
            )
            self.buttons.append({
                "rect": rect,
                "label": btn_label,
                "x": x, "y": y, "w": w, "h": h,
                "default_color": default_col,
                "hover_color": hover_col,
                "action": action
            })

    def draw(self):
        # Renders all menu graphics
        self.batch.draw()

    def on_mouse_motion(self, x, y, dx, dy):
        # Handles hover color changes for menu buttons
        for btn in self.buttons:
            if btn["x"] <= x <= btn["x"] + btn["w"] and btn["y"] <= y <= btn["y"] + btn["h"]:
                btn["rect"].color = btn["hover_color"]
            else:
                btn["rect"].color = btn["default_color"]

    def on_mouse_press(self, x, y, button):
        # Checks if a button was clicked and returns its action name
        if button == pyglet.window.mouse.LEFT:
            for btn in self.buttons:
                if btn["x"] <= x <= btn["x"] + btn["w"] and btn["y"] <= y <= btn["y"] + btn["h"]:
                    return btn["action"]
        return None