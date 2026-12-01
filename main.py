import random, math
from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, RoundedRectangle
from kivy.utils import platform

Window.clearcolor = (0, 0, 0, 0)

PHRASES = [
    "Мяу!", "Тыгдык!", "Где вискас?", "Отпусти!",
    "Домашку сделал?", "Вжух!", "Кусь!", "Дай погладить!"
]

NOTES = [
    "МИР ЗАХВАЧЕН КОТАМИ!\nОтдай всю рыбу.",
    "НАПОМИНАНИЕ:\nПора покормить кота!",
    "ЗАПИСКА ОТ КОТА:\nТвой телефон теперь мой.",
    "ОШИБКА 404:\nВискас не найден!"
]

def setup_android_overlay():
    if platform != "android":
        return
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Settings = autoclass("android.provider.Settings")
        Uri = autoclass("android.net.Uri")
        Intent = autoclass("android.content.Intent")
        LayoutParams = autoclass("android.view.WindowManager$LayoutParams")
        PixelFormat = autoclass("android.graphics.PixelFormat")

        activity = PythonActivity.mActivity
        if not Settings.canDrawOverlays(activity):
            intent = Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + activity.getPackageName())
            )
            activity.startActivity(intent)

        @run_on_ui_thread
        def make_overlay():
            win = activity.getWindow()
            win.setFormat(PixelFormat.TRANSLUCENT)
            win.addFlags(
                LayoutParams.FLAG_NOT_FOCUSABLE |
                LayoutParams.FLAG_LAYOUT_IN_SCREEN
            )
        make_overlay()
    except Exception:
        pass
class CatPet(Image):
    def __init__(self, root_layout, **kwargs):
        super().__init__(source="images.png", allow_stretch=True, **kwargs)
        self.root_layout = root_layout
        self.size_hint = (None, None)
        self.size = (160, 160)
        self.pos = (Window.width / 2 - 80, Window.height - 200)
        self.vx = 0.0
        self.vy = 0.0
        self.state = "fall"
        self.timer = 60
        self.tick = 0.0
        self.mud = 0
        self.dragging = False
        self.moved = False

        self.bubble = Label(
            text="", size_hint=(None, None), size=(260, 50),
            color=(0.1, 0.1, 0.1, 1), bold=True, opacity=0
        )
        with self.bubble.canvas.before:
            Color(1, 0.98, 0.85, 0.95)
            self.b_bg = RoundedRectangle(pos=self.bubble.pos, size=self.bubble.size, radius=[12])
        self.bubble.bind(pos=self._upd_bg, size=self._upd_bg)
        self.root_layout.add_widget(self.bubble)
        self.speech_tm = 0

    def _upd_bg(self, *args):
        self.b_bg.pos = self.bubble.pos
        self.b_bg.size = self.bubble.size

    def say(self, text, dur=90):
        self.bubble.text = text
        self.bubble.opacity = 1
        self.speech_tm = dur

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            touch.grab(self)
            self.dragging = True
            self.moved = False
            self.state = "drag"
            self.vx, self.vy = 0.0, 0.0
            self.say(random.choice(["Мяу!", "Эй, отпусти!", "Не роняй!"]), 60)
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            self.vx = touch.dx * 0.8
            self.vy = touch.dy * 0.8
            self.moved = True
            self.center = touch.pos
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self.dragging = False
            if not self.moved:
                self.vx, self.vy = 0.0, -2.0
            self.state = "fall"
            return True
        return super().on_touch_up(touch)

    def next_act(self):
        act = random.choice(["walk", "walk", "idle", "jump", "mud", "note"])
        if act == "walk":
            self.state = "walk"
            self.vx = random.choice([-4.5, 4.5])
            self.timer = random.randint(80, 180)
        elif act == "idle":
            self.state = "idle"
            self.vx = 0.0
            self.timer = random.randint(60, 130)
        elif act == "jump":
            self.state = "fall"
            self.vy = random.uniform(16.0, 22.0)
            self.vx = random.choice([-6.0, 6.0])
        elif act == "mud":
            self.mud = 140
            self.state = "walk"
            self.vx = random.choice([-5.5, 5.5])
            self.timer = 140
            self.say("Ой, вляпался!", 75)
        elif act == "note":
            self.root_layout.spawn_note()
            self.state = "walk"
            self.timer = 90
            self.say("Держи записку!", 80)

    def step(self):
        self.tick += 0.25
        if self.speech_tm > 0:
            self.speech_tm -= 1
            if self.speech_tm == 0:
                self.bubble.opacity = 0
        elif random.randint(1, 400) == 1:
            self.say(random.choice(PHRASES), 85)

        if self.mud > 0:
            self.mud -= 1
            if int(self.tick * 4) % 8 == 0 and self.state == "walk":
                self.root_layout.spawn_paw(self.center_x, self.y + 10)

        if self.state == "fall":
            self.vy -= 0.95
            self.x += self.vx
            self.y += self.vy
            self.vx *= 0.985
            if self.x <= 0:
                self.x = 0
                self.vx = -self.vx * 0.7
            elif self.right >= Window.width:
                self.right = Window.width
                self.vx = -self.vx * 0.7
            if self.y <= 0:
                self.y = 0
                if abs(self.vy) > 6:
                    self.vy = -self.vy * 0.35
                else:
                    self.vy = 0.0
                    self.next_act()

        elif self.state == "walk":
            self.x += self.vx
            self.timer -= 1
            if self.x <= 0 or self.right >= Window.width:
                self.vx = -self.vx
            if self.timer <= 0:
                self.next_act()

        elif self.state == "idle":
            self.timer -= 1
            if self.timer <= 0:
                self.next_act()

        self.bubble.center_x = min(max(self.center_x, 140), Window.width - 140)
        self.bubble.y = self.top + 8


class CatWorld(FloatLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.pets = []
        self.add_pet()

        # Небольшая полупрозрачная панель управления в углу экрана
        bar = BoxLayout(size_hint=(None, None), size=(260, 44), pos=(15, Window.height - 60), spacing=6)
        b_clone = Button(text="+ Кот", background_color=(0.2, 0.6, 1, 0.75))
        b_note = Button(text="Записка", background_color=(1, 0.8, 0.2, 0.75))
        b_exit = Button(text="Х", size_hint_x=0.4, background_color=(1, 0.3, 0.3, 0.75))
        b_clone.bind(on_release=lambda *a: self.add_pet())
        b_note.bind(on_release=lambda *a: self.spawn_note())
        b_exit.bind(on_release=lambda *a: App.get_running_app().stop())
        bar.add_widget(b_clone)
        bar.add_widget(b_note)
        bar.add_widget(b_exit)
        self.add_widget(bar)

        Clock.schedule_interval(self.update_all, 1.0 / 50.0)

    def add_pet(self):
        pet = CatPet(self)
        self.pets.append(pet)
        self.add_widget(pet)

    def spawn_paw(self, px, py):
        with self.canvas.before:
            Color(0.36, 0.25, 0.2, 0.7)
            d = Ellipse(pos=(px - 10, py - 10), size=(20, 20))
        Clock.schedule_once(lambda dt: self.canvas.before.remove(d), 4.0)

    def spawn_note(self):
        box = BoxLayout(
            orientation="vertical", size_hint=(None, None), size=(280, 150),
            pos=(random.randint(40, max(50, int(Window.width - 320))), Window.height / 2),
            padding=10, spacing=6
        )
        with box.canvas.before:
            Color(1, 0.98, 0.88, 0.96)
            bg = RoundedRectangle(pos=box.pos, size=box.size, radius=[14])
        box.bind(pos=lambda *a: setattr(bg, "pos", box.pos), size=lambda *a: setattr(bg, "size", box.size))
        lbl = Label(text=random.choice(NOTES), color=(0.1, 0.1, 0.1, 1), bold=True, halign="center")
        btn = Button(text="Ладно, понял", size_hint_y=0.4, background_color=(1, 0.8, 0.2, 1))
        btn.bind(on_release=lambda *a: self.remove_widget(box))
        box.add_widget(lbl)
        box.add_widget(btn)
        self.add_widget(box)

    def update_all(self, dt):
        for p in self.pets:
            p.step()


class CatAndroidApp(App):
    def build(self):
        setup_android_overlay()
        return CatWorld()


if __name__ == "__main__":
    CatAndroidApp().run()
