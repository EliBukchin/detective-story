import pyray as pr
import logging
from game.game import Game

logger = logging.getLogger()


pr.init_window(1280, 720, "Last 20")
pr.set_target_fps(60)

render_texture = pr.load_render_texture(640, 360)

game = Game()
if not game.load_level("case01"):
    logger.error("Failed to load level")
    exit(-1)

while not pr.window_should_close():
    game.update(pr.get_frame_time())
    pr.begin_texture_mode(render_texture)
    pr.clear_background(pr.BLACK)
    game.render(pr.get_frame_time())
    pr.end_texture_mode()

    pr.begin_drawing()
    pr.draw_texture_pro(
        render_texture.texture,
        [0, 0, 640, -360],
        [0, 0, 1280, 720],
        [0, 0],
        0,
        pr.WHITE,
    )
    pr.end_drawing()

pr.unload_render_texture(render_texture)
pr.close_window()
