import pyray as pr

from game.game import init_level


pr.init_window(1280,720,"Last 20")
pr.set_target_fps(60)

state = init_level()
print(state)

while not pr.window_should_close():
    move = pr.Vector2()
    if pr.is_key_down(pr.KeyboardKey.KEY_W):
        move.y -= 1
    elif pr.is_key_down(pr.KeyboardKey.KEY_S):
        move.y += 1
    if pr.is_key_down(pr.KeyboardKey.KEY_A):
        move.x -= 1
    elif pr.is_key_down(pr.KeyboardKey.KEY_D):
        move.x += 1
    state.player.move(move, pr.get_frame_time())
    pr.begin_drawing()
    pr.clear_background(pr.BLACK)
    state.player.draw()
    pr.end_drawing()

pr.close_window()