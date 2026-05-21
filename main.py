from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scatter import Scatter  # Imported for scaling
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.config import Config
from kivy.properties import NumericProperty

from pygments.styles.paraiso_dark import YELLOW

# Window Config removed to allow mobile devices to set their own screen size
# Config.set('graphics', 'width', '700')
# Config.set('graphics', 'height', '700')
# Config.set('graphics', 'resizable', 'False')

# --- Constants ---
WIDTH, HEIGHT = 750, 700
WHITE = [1, 1, 1]
BLACK = [0, 0, 0]
GREEN = [0, 0.8, 0]  # (0, 200, 0) normalized
BLUE = [0, 0, 1]
GRAY = [200 / 255, 200 / 255, 200 / 255]

# Player settings
PLAYER_SIZE = 20
MOVE_SPEED = 5

# Game States
STATE_START = 0
STATE_PLAYING = 1
STATE_GAMEOVER = 2
STATE_TRANSITION = 3


# --- Game Object Classes ---

class Player(Widget):
    def __init__(self, **kwargs):
        self.rect = None
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (PLAYER_SIZE, PLAYER_SIZE)
        with self.canvas:
            Color(*BLUE)
            self.rect = Rectangle(pos=self.pos, size=self.size)

    def on_pos(self, *args):
        if self.rect:
            self.rect.pos = self.pos

    def on_size(self, *args):
        if self.rect:
            self.rect.size = self.size


class Wall(Widget):
    def __init__(self, x, y, w, h, **kwargs):
        self.rect = None
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (w, h)
        # Convert Pygame (Top-Left) coords to Kivy (Bottom-Left) coords
        kivy_y = HEIGHT - y - h
        self.pos = (x, kivy_y)
        with self.canvas:
            Color(*BLACK)
            self.rect = Rectangle(pos=self.pos, size=self.size)

    def on_pos(self, *args):
        if self.rect:
            self.rect.pos = self.pos

    def on_size(self, *args):
        if self.rect:
            self.rect.size = self.size


class ExitZone(Widget):
    def __init__(self, **kwargs):
        self.rect = None
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        w, h = 40, 40
        x, y = 600, 580
        self.size = (w, h)
        self.pos = (x, HEIGHT - y - h)
        with self.canvas:
            Color(*GREEN)
            self.rect = Rectangle(pos=self.pos, size=self.size)

    def on_pos(self, *args):
        if self.rect:
            self.rect.pos = self.pos

    def on_size(self, *args):
        if self.rect:
            self.rect.size = self.size


# --- Main Game Class ---

class ScapeGame(FloatLayout):
    state = NumericProperty(STATE_START)
    level_idx = NumericProperty(0)
    transition_alpha = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # IMPORTANT: Force the game to keep the original logical size regardless of screen size
        self.size_hint = (None, None)
        self.size = (WIDTH, HEIGHT)

        # Keyboard setup
        self._keyboard = Window.request_keyboard(self._keyboard_closed, self)
        self._keyboard.bind(on_key_down=self._on_keyboard_down, on_key_up=self._on_keyboard_up)
        self.pressed_keys = set()

        # Game Objects
        self.player = Player()
        self.exit_zone = ExitZone()
        self.walls = []

        # --- OVERLAY ---
        self.overlay = Widget(size=(WIDTH, HEIGHT))
        self.overlay.opacity = 0
        self.overlay_rect = None
        with self.overlay.canvas:
            Color(0, 0, 0, 0)
            self.overlay_rect = Rectangle(pos=(0, 0), size=(WIDTH, HEIGHT))

        # UI Elements
        self.start_btn = Button(text='Start', size_hint=(None, None), size=(100, 50),
                                pos_hint={'center_x': 0.5, 'center_y': 0.5})
        self.start_btn.bind(on_press=self.start_game)

        self.restart_btn = Button(text='Restart', size_hint=(None, None), size=(120, 50),
                                  pos_hint={'center_x': 0.5, 'center_y': 0.4})
        self.restart_btn.bind(on_press=self.restart_game)

        self.hud_label = Label(text='Level: 1', font_size=20, size_hint=(None, None),
                               pos=(10, HEIGHT - 30), color=BLACK)

        self.instr_label = Label(text='Use arrow keys to move.', font_size=20,
                                 pos_hint={'center_x': 0.5, 'center_y': 0.4}, color=BLACK)

        self.msg_label = Label(text='Congratulations!\nYou completed all levels!', font_size=30,
                               pos_hint={'center_x': 0.5, 'center_y': 0.6}, color=YELLOW)

        self.trans_label = Label(text='Level Complete!', font_size=30, color=WHITE,
                                 pos_hint={'center_x': 0.5, 'center_y': 0.5})

        # --- ADD WIDGETS ---
        # Initial Order (will be enforced again in load_level)
        self.add_widget(self.player)
        self.add_widget(self.exit_zone)
        self.add_widget(self.overlay)
        self.add_widget(self.start_btn)
        self.add_widget(self.restart_btn)
        self.add_widget(self.hud_label)
        self.add_widget(self.instr_label)
        self.add_widget(self.msg_label)
        self.add_widget(self.trans_label)

        self.update_ui_visibility()
        Clock.schedule_interval(self.update, 1 / 30.0)

    def _keyboard_closed(self):
        self._keyboard.unbind(on_key_down=self._on_keyboard_down, on_key_up=self._on_keyboard_up)
        self._keyboard = None

    def _on_keyboard_down(self, keyboard, keycode, text, modifiers):
        self.pressed_keys.add(keycode[1])

    def _on_keyboard_up(self, keyboard, keycode):
        if keycode[1] in self.pressed_keys:
            self.pressed_keys.remove(keycode[1])

    def start_game(self, instance):
        self.level_idx = 0
        self.load_level(self.level_idx)
        self.state = STATE_PLAYING
        self.update_ui_visibility()

    def restart_game(self, instance):
        self.level_idx = 0
        self.state = STATE_START
        self.update_ui_visibility()
        for w in self.walls:
            self.remove_widget(w)
        self.walls = []

    def load_level(self, level):
        # 1. Clear old walls
        for w in self.walls:
            self.remove_widget(w)
        self.walls = []

        # 2. Add walls based on level
        wall_defs = []
        if level == 0:
            wall_defs = self.get_walls_easy()
        elif level == 1:
            wall_defs = self.get_walls_medium()
        elif level == 2:
            wall_defs = self.get_walls_hard()

        for (x, y, w, h) in wall_defs:
            wall = Wall(x, y, w, h)
            self.walls.append(wall)
            self.add_widget(wall)

        # 3. Add Player and Exit (on top of walls)
        if self.player.parent: self.remove_widget(self.player)
        if self.exit_zone.parent: self.remove_widget(self.exit_zone)
        self.add_widget(self.player)
        self.add_widget(self.exit_zone)

        ui_elements = [
            self.overlay,
            self.hud_label,
            self.start_btn,
            self.restart_btn,
            self.instr_label,
            self.msg_label,
            self.trans_label
        ]
        for widget in ui_elements:
            if widget.parent:
                self.remove_widget(widget)
                self.add_widget(widget)

        # Set Player Spawn
        spawn_pos = [(150, 150), (150, 150), (130, 150)]
        sx, sy = spawn_pos[level]
        self.player.pos = (sx, HEIGHT - sy - PLAYER_SIZE)

        self.hud_label.text = f'Level: {level + 1}'

    def update_ui_visibility(self):
        s = self.state
        if s == STATE_START:
            self.overlay.opacity = 0
            self.msg_label.color = BLACK
            self.start_btn.disabled = False
            self.start_btn.opacity = 1
            self.restart_btn.opacity = 0
            self.instr_label.opacity = 1
            self.msg_label.opacity = 0
            self.trans_label.opacity = 0
        elif s == STATE_PLAYING:
            self.overlay.opacity = 0
            self.start_btn.opacity = 0
            self.restart_btn.opacity = 0
            self.instr_label.opacity = 0
            self.msg_label.opacity = 0
            self.trans_label.opacity = 0
        elif s == STATE_GAMEOVER:
            self.overlay.opacity = 0.85
            self.msg_label.color = WHITE
            self.start_btn.opacity = 0
            self.restart_btn.disabled = False
            self.restart_btn.opacity = 1
            self.instr_label.opacity = 0
            self.msg_label.opacity = 1
            self.trans_label.opacity = 0
        elif s == STATE_TRANSITION:
            self.start_btn.opacity = 0
            self.restart_btn.opacity = 0
            self.instr_label.opacity = 0
            self.msg_label.opacity = 0
            self.trans_label.opacity = 1
            self.overlay.opacity = 1

    def update(self, dt):
        if self.state == STATE_PLAYING:
            self.handle_input()
            self.check_collisions()
        elif self.state == STATE_TRANSITION:
            if not hasattr(self, 'trans_timer'):
                self.trans_timer = 0
            self.trans_timer += dt
            progress = min(self.trans_timer / 1.5, 1.0)
            with self.overlay.canvas:
                Color(0, 0, 0, progress)
            if self.trans_timer >= 1.5:
                self.finish_transition()

    def handle_input(self):
        dx, dy = 0, 0
        if 'up' in self.pressed_keys: dy = MOVE_SPEED
        if 'down' in self.pressed_keys: dy = -MOVE_SPEED
        if 'left' in self.pressed_keys: dx = -MOVE_SPEED
        if 'right' in self.pressed_keys: dx = MOVE_SPEED
        if dx != 0:
            self.player.x += dx
            if self.player.x < 0: self.player.x = 0
            if self.player.right > WIDTH: self.player.right = WIDTH
            if self.player_collides():
                self.player.x -= dx
        if dy != 0:
            self.player.y += dy
            if self.player.y < 0: self.player.y = 0
            if self.player.top > HEIGHT: self.player.top = HEIGHT
            if self.player_collides():
                self.player.y -= dy

    def player_collides(self):
        for wall in self.walls:
            if self.player.collide_widget(wall):
                return True
        return False

    def check_collisions(self):
        if self.player.collide_widget(self.exit_zone):
            self.start_transition()

    def start_transition(self):
        self.state = STATE_TRANSITION
        self.trans_timer = 0
        self.update_ui_visibility()

    def finish_transition(self):
        del self.trans_timer
        if self.level_idx < 2:
            self.level_idx += 1
            self.load_level(self.level_idx)
            self.state = STATE_PLAYING
        else:
            self.state = STATE_GAMEOVER
        self.update_ui_visibility()
        with self.overlay.canvas:
            Color(0, 0, 0, 0)

    # --- Wall Data Definitions ---
    def get_walls_easy(self):
        w = []
        XO, YO, S, T = 100, 100, 100, 12
        w.append((XO, YO, S * 6, T))
        w.append((XO, YO, T, S * 4))
        w.append((XO, YO + S * 4, S * 5, T))
        w.append((XO + S * 6 - T, YO, T, S * 3 + S // 2))
        w.append((XO, YO + S, S * 1 + S // 4, T))
        w.append((XO, YO + S * 2, S * 2, T))
        w.append((XO + S * 2 + S // 2, YO + S * 1 + S // 2, S, T))
        w.append((XO + S * 4 + S // 2, YO + S * 2, S * 1 + S // 2, T))
        w.append((XO + S * 1 + S // 4, YO + S - T, T, S + T))
        w.append((XO + S * 1, YO + S * 2, T, S * 2))
        w.append((XO + S * 2 - T, YO + S * 2, T, S * 2))
        w.append((XO + S * 2 + S // 2, YO, T, S * 1 + S // 2))
        w.append((XO + S * 3 + S // 2, YO, T, S * 1 + S // 2))
        w.append((XO + S * 3 + S // 2, YO + S * 1 + S // 2, T, S * 1 + S // 2))
        w.append((XO + S * 2 + S // 2 - T, YO + S * 2, T, S + S // 2))
        w.append((XO + S * 4 + S // 2, YO, T, S * 2))
        w.append((XO + S * 4 + S // 2, YO + S * 2 + S // 2, T, S * 1 + S // 2))
        return w

    def get_walls_medium(self):
        w = []
        XO, YO, S, T = 100, 100, 80, 10
        w.append((XO, YO, S * 6, T))
        w.append((XO, YO, T, S * 5 + S // 2))
        w.append((XO, YO + S * 6, S * 6, T))
        w.append((XO + S * 7 - T, YO, T, S * 5.5))
        w.append((XO, YO + S * 2, S // 2, T))
        w.append((XO, YO + S * 3, S * 2 + S // 2, T))
        w.append((XO + S * 2 + S // 2, YO + S, S * 5 // 4, T))
        w.append((XO + S * 3, YO + S * 1.75, S // 2, T))
        w.append((XO + S * 2.5, YO + S * 2.5, S * 5 // 4, T))
        w.append((XO + S * 1.75, YO + S * 5, S * 2 + S // 2, T))
        w.append((XO + S * 4.5, YO + S * 4.5, S, T))
        w.append((XO + S * 5.75, YO + S * 1.25, S, T))
        w.append((XO + S * 5, YO + S * 2.25, S * 2 - T, T))
        w.append((XO + S * 5.75, YO + S * 3.25, S, T))
        w.append((XO + S * 5.75, YO + S * 4.25, S, T))
        w.append((XO + S * 5.25, YO + S * 5.25, S * 1.75 - T, T))
        w.append((XO + S, YO, T, S * 2.5))
        w.append((XO + S * 0.85, YO + S * 3, T, S * 2.15))
        w.append((XO + S * 1.75, YO, T, S * 1.25))
        w.append((XO + S * 1.65, YO + S * 2, T, S * 2.75))
        w.append((XO + S * 2 + S // 2, YO, T, S * 2.15))
        w.append((XO + S * 4, YO, T, S * 4.25))
        w.append((XO + S * 5.15, YO, T, S * 1.75))
        w.append((XO + S * 2.75, YO + S * 3.75, T, S * 1.25))
        w.append((XO + S * 4.5, YO + S * 4.25, T, S * 1.75))
        w.append((XO + S * 5.4, YO + S * 3.9, T, S * 2.2))
        return w

    def get_walls_hard(self):
        w = []
        XO, YO, S, T = 100, 100, 60, 10
        w.append((XO, YO, S * 8, T))
        w.append((XO, YO, T, S * 7))
        w.append((XO, YO + S * 7, S * 1 + T, T))
        w.append((XO + S, YO + S * 7, T, S * 0.5))
        w.append((XO + S, YO + S * 7.5, S * 4, T))
        w.append((XO + S * 5, YO + S * 6.5, T, S * 1))
        w.append((XO, YO + S * 8.5, S * 8 + T, T))
        w.append((XO + S * 8, YO + S * 1.5, T, S * 7))
        w.append((XO + S * 1.5, YO + S * 1.5, S * 3.5, T))
        w.append((XO + S * 4.5, YO + S * 2.5, S * 1.5, T))
        w.append((XO + S * 7, YO + S * 2.5, S, T))
        w.append((XO + S * 7, YO + S * 4.5, S, T))
        w.append((XO + S * 3.5, YO + S * 4.5, S * 1.5, T))
        w.append((XO + S * 2.5, YO + S * 4.5, S, T))
        w.append((XO + S * 2.5, YO + S * 5.5, S * 2.5, T))
        w.append((XO + S * 5.5, YO + S * 6, S * 1.5, T))
        w.append((XO + S * 2.2, YO + S * 6.6, S * 4.8, T))
        w.append((XO + S * 0.9, YO + S * 0.3, T, S * 2.2))
        w.append((XO + S * 0.8, YO + S * 3.5, T, S * 3))
        w.append((XO + S * 1.5, YO + S * 1.5, T, S * 1.2))
        w.append((XO + S * 2.2, YO + S * 3.5, T, S * 2.5))
        w.append((XO + S * 3.2, YO + S * 1.5, T, S * 1.5))
        w.append((XO + S * 3.9, YO + S, T, S * 1.5))
        w.append((XO + S * 3.9, YO + S * 2.2, T, S * 1.5))
        w.append((XO + S * 4.5, YO + S * 4.5, T, S * 1.2))
        w.append((XO + S * 5.1, YO * 1.8, T, S * 1.5))
        w.append((XO + S * 5.8, YO + S * 4.5, T, S * 2.2))
        w.append((XO + S * 5.8, YO + S * 6.6, T, S * 1.3))
        w.append((XO + S * 6.5, YO + S * 1.2, T, S * 3.5))
        w.append((XO + S * 1.3, YO + S * 6.2, T, S * 1.1))
        return w


# --- New Wrapper Class to Handle Resizing ---
class MobileRoot(FloatLayout):
    """
    This widget wraps the game and handles the scaling logic
    to fit the game (750x700) onto any mobile screen size.
    """

    def __init__(self, game, **kwargs):
        super().__init__(**kwargs)
        self.game = game

        # We use a Scatter to scale the game.
        # do_scale=False, do_rotation=False, do_translation=False ensures
        # the user cannot pinch-zoom or move the game manually.
        self.scatter = Scatter(
            do_scale=False,
            do_rotation=False,
            do_translation=False,
            size_hint=(None, None),
            size=(WIDTH, HEIGHT)
        )

        self.scatter.add_widget(self.game)
        self.add_widget(self.scatter)

        # Bind to the Window's resize event to update scaling
        Window.bind(on_resize=self.adjust_scale)
        # Trigger once at startup
        Clock.schedule_once(lambda dt: self.adjust_scale(Window, Window.width, Window.height))

    def adjust_scale(self, instance, width, height):
        # Calculate the scale factor needed to fit the game within the window
        # while maintaining the aspect ratio.
        scale_x = width / WIDTH
        scale_y = height / HEIGHT
        scale = min(scale_x, scale_y)

        # Apply the scale
        self.scatter.scale = scale

        # Calculate centered position
        # The scaled width/height of the game
        scaled_w = WIDTH * scale
        scaled_h = HEIGHT * scale

        # Center it: (Window Width - Scaled Game Width) / 2
        x_pos = (width - scaled_w) / 2
        y_pos = (height - scaled_h) / 2

        self.scatter.pos = (x_pos, y_pos)


class ScapeApp(App):
    def build(self):
        Window.clearcolor = YELLOW
        # Create the game logic
        game = ScapeGame()
        # Wrap it in the mobile resizer
        return MobileRoot(game)


if __name__ == '__main__':
    ScapeApp().run()

