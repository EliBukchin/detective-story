import pyray as pr

from game.game import init_level


pr.init_window(1280,720,"Last 20")
pr.set_target_fps(60)

state = init_level()
print(state)

while not pr.window_should_close():
    pr.begin_drawing()
    pr.clear_background(pr.BLACK)
    pr.end_drawing()

pr.close_window()