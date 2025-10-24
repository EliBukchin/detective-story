import pyray as pr

from game.game import Game


pr.init_window(1280, 720, "Last 20")
pr.set_target_fps(60)

game = Game()

while not pr.window_should_close():
    game.update_logic(pr.get_frame_time())
    pr.begin_drawing()
    pr.clear_background(pr.BLACK)
    game.render(pr.get_frame_time())
    pr.end_drawing()

pr.close_window()
