"""Game controllers: turns whatever is plugged in into a few simple button names.

On a computer SDL knows the layout of nearly every controller (Xbox, PlayStation,
Switch, Steam Deck, 8BitDo and so on).  In the Android app the page tells us."""
import pygame

WAYS = ("up", "down", "left", "right")
FIRST, AGAIN = .38, .12                 # holding a direction: the wait before it repeats, then between repeats
PUSH = .55                              # how far a stick has to lean


class Pads:
    def __init__(self):
        self.phone = getattr(pygame, "pad_state", None)
        self.list, self.count, self.names = [], 0, []
        self.held, self.next = set(), {}
        self.fresh = False              # something was just plugged in
        self.look = -1.0
        self.works = True

    def scan(self, now):
        """Opens newly connected controllers.  Checked about once a second."""
        if now < self.look:
            return
        self.look = now + 1
        from pygame._sdl2 import controller
        if not controller.get_init():
            controller.init()
            pygame.joystick.init()
        n = pygame.joystick.get_count()
        if n == self.count and all(p.attached() if known else p.get_init() for p, known in self.list):
            return
        self.fresh = n > self.count
        self.count, self.list = n, []
        for i in range(n):
            try:
                if controller.is_controller(i):
                    self.list.append((controller.Controller(i), True))
                else:                   # not one SDL knows: guess the usual layout
                    pad = pygame.joystick.Joystick(i)
                    if pad.get_numbuttons() >= 4:
                        self.list.append((pad, False))
            except pygame.error:        # unplugged that very moment
                pass
        self.fresh = self.fresh and bool(self.list)

    @staticmethod
    def read(pad, known):
        """The names of everything being held on one controller."""
        p, out = pygame, set()
        if known:
            for name, button in (("a", p.CONTROLLER_BUTTON_A), ("b", p.CONTROLLER_BUTTON_B), ("x", p.CONTROLLER_BUTTON_X),
                                 ("y", p.CONTROLLER_BUTTON_Y), ("lb", p.CONTROLLER_BUTTON_LEFTSHOULDER),
                                 ("rb", p.CONTROLLER_BUTTON_RIGHTSHOULDER), ("start", p.CONTROLLER_BUTTON_START),
                                 ("select", p.CONTROLLER_BUTTON_BACK), ("up", p.CONTROLLER_BUTTON_DPAD_UP),
                                 ("down", p.CONTROLLER_BUTTON_DPAD_DOWN), ("left", p.CONTROLLER_BUTTON_DPAD_LEFT),
                                 ("right", p.CONTROLLER_BUTTON_DPAD_RIGHT)):
                if pad.get_button(button):
                    out.add(name)
            x, y = (pad.get_axis(a) / 32768 for a in (p.CONTROLLER_AXIS_LEFTX, p.CONTROLLER_AXIS_LEFTY))
        else:
            for i, name in enumerate(("a", "b", "x", "y", "lb", "rb", "select", "start")):
                if i < pad.get_numbuttons() and pad.get_button(i):
                    out.add(name)
            x = pad.get_axis(0) if pad.get_numaxes() > 1 else 0
            y = pad.get_axis(1) if pad.get_numaxes() > 1 else 0
            if pad.get_numhats():
                hx, hy = pad.get_hat(0)
                x, y = hx or x, -hy or y
        if max(abs(x), abs(y)) > PUSH:  # one direction at a time
            out.add(("left" if x < 0 else "right") if abs(x) > abs(y) else ("up" if y < 0 else "down"))
        return out

    def held_now(self, now):
        if self.phone:
            return {n for n in self.phone().split(",") if n}
        self.scan(now)
        return set().union(*(self.read(p, known) for p, known in self.list))

    def poll(self, now):
        """What was pressed since the last look, with held directions repeating."""
        if not self.works:
            return []
        try:
            held = self.held_now(now)
        except Exception:               # controllers are a bonus; never let one stop the game
            self.works = self.phone is not None
            return []
        out = []
        for name in sorted(held):
            if name not in self.held:
                out.append(name)
                self.next[name] = now + FIRST
            elif name in WAYS and now >= self.next[name]:
                out.append(name)
                self.next[name] = now + AGAIN
        self.held = held
        return out
