import pyray as pr
import logging
from game.game import Game

logger = logging.getLogger()

pr.init_window(1280, 720, "Last 20")
pr.set_target_fps(60)

game = Game()
if not game.load_level("case01"):
    logger.error("Failed to load level")
    exit(-1)

while not pr.window_should_close():
    game.update_logic(pr.get_frame_time())
    pr.begin_drawing()
    pr.clear_background(pr.BLACK)
    game.render(pr.get_frame_time())
    pr.end_drawing()

pr.close_window()
