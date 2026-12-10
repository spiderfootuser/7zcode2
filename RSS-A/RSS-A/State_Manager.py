import pyglet


class StateManager:
    # State Constants
    STATE_MENU = "MENU"
    STATE_GAME = "GAME"

    def __init__(self, window, menu_instance, game_instance):
        self.window = window
        self.menu = menu_instance
        self.game = game_instance
        self.current_state = self.STATE_MENU

    def set_state(self, new_state):
        # Switches the currently active screen.
        self.current_state = new_state

    def update(self, dt):

        # Runs physics/logic ticks only when inside the simulation.
        if self.current_state == self.STATE_GAME:
            self.game.update(dt)

    def draw(self):
        # renders the active screen's batch.
        if self.current_state == self.STATE_MENU:
            self.menu.draw()
        elif self.current_state == self.STATE_GAME:
            self.game.draw()

    def on_mouse_motion(self, x, y, dx, dy):

        # Routes mouse movement (hovers) to the active screen
        if self.current_state == self.STATE_MENU:
            self.menu.on_mouse_motion(x, y, dx, dy)

    def on_mouse_press(self, x, y, button, modifiers):

        # Routes clicks and handles screen state transitions
        if self.current_state == self.STATE_MENU:
            action = self.menu.on_mouse_press(x, y, button)
            if action == "Play":
                self.set_state(self.STATE_GAME)
            elif action == "Exit":
                pyglet.app.exit()
        elif self.current_state == self.STATE_GAME:
            self.game.on_mouse_press(x, y, button, modifiers)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        # Routes mouse wheel zooming to the active screen
        if self.current_state == self.STATE_GAME:
            self.game.on_mouse_scroll(x, y, scroll_x, scroll_y)

    def on_key_press(self, symbol, modifiers):

        # Handles key input (like ESC returning to menu)
        if symbol == pyglet.window.key.ESCAPE:
            if self.current_state == self.STATE_GAME:
                self.set_state(self.STATE_MENU)
                return True

        if self.current_state == self.STATE_GAME:
            self.game.on_key_press(symbol, modifiers)

    def on_key_release(self, symbol, modifiers):
        # frorwards key releases so Game knows when a control is no longer held.
        if self.current_state == self.STATE_GAME:
            self.game.on_key_release(symbol, modifiers)
