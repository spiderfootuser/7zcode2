import pyglet
from Environment import Environment
from Game import Game
from Menu import Menu
from State_Manager import StateManager

# Window initialization
win = pyglet.window.Window(
    width=1920,
    height=1080,
    caption="Simulation Engine",
    resizable=False,
)
win.set_location(0, 0)

# Environment Instance (Scaled so Earth fits on screen when zooming out)
env = Environment(SCALE_RATIO=10000.0)

# Components
menu_screen = Menu(win)
game_screen = Game(win, env)
manager = StateManager(win, menu_screen, game_screen)

@win.event
def on_draw():
    win.clear()
    manager.draw()


@win.event
def on_mouse_motion(x, y, dx, dy):
    manager.on_mouse_motion(x, y, dx, dy)


@win.event
def on_mouse_press(x, y, button, modifiers):
    manager.on_mouse_press(x, y, button, modifiers)


@win.event
def on_mouse_scroll(x, y, scroll_x, scroll_y):
    manager.on_mouse_scroll(x, y, scroll_x, scroll_y)


@win.event
def on_key_press(symbol, modifiers):
    return manager.on_key_press(symbol, modifiers)

@win.event
def on_key_release(symbol, modifiers):
    manager.on_key_release(symbol, modifiers)


if __name__ == "__main__":
    pyglet.clock.schedule_interval(manager.update, 1 / 60.0)
    pyglet.app.run()