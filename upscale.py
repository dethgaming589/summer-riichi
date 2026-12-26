"""Enlarges the picture on the graphics card with AMD FSR 1 or NVIDIA Image Scaling.

Both are open source and work on AMD, Intel and NVIDIA graphics alike.  The game
paints itself 960 lines high; these make a bigger window sharp instead of soft.
"""
import json
import os
import struct

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shaders")
NAMES = {"off": "OFF", "fsr": "AMD FSR 1", "nis": "NVIDIA NIS"}
VERTEX = "#version 330\nvoid main(){ gl_Position = vec4(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0, 0.0, 1.0); }"


def source(name):
    with open(os.path.join(HERE, name + ".glsl"), encoding="utf-8") as f:
        return "#version 330\n" + f.read()


class Upscaler:
    """Draws the finished picture in a window opened with pygame.OPENGL.  Raises an error if
    the graphics can't do it.  The kind and the size can change without a new window."""

    def __init__(self, kind, size):
        import moderngl
        self.gl = gl = moderngl.create_context(require=330)
        self.linear, self.nearest = (moderngl.LINEAR,) * 2, (moderngl.NEAREST,) * 2
        self.screen = gl.detect_framebuffer(0)
        self.programs = {}
        self.filters = self.picture = self.middle = self.target = None
        self.plain = self.program("show")
        self.card = gl.info["GL_RENDERER"]
        self.resize(size)
        self.choose(kind)

    def resize(self, size):
        """The game's own picture has changed size."""
        if self.picture:
            self.picture.release()
        self.size = tuple(size)
        self.picture = self.gl.texture(self.size, 4)
        self.picture.swizzle = "BGRA"   # how pygame keeps its colours
        self.picture.filter = self.linear
        self.picture.repeat_x = self.picture.repeat_y = False
        self.forget_middle()

    def forget_middle(self):
        if self.middle:
            self.target.release()
            self.middle.release()
        self.middle = self.target = None

    def choose(self, kind):
        """off, fsr or nis"""
        if kind != "off":
            first, last = ("fsr_easu", "fsr_rcas") if kind == "fsr" else ("nis", "show")
            self.first, self.last = self.program(first), self.program(last)
        if kind == "nis" and self.filters is None:
            with open(os.path.join(HERE, "nis_filters.json"), encoding="utf-8") as f:
                table = json.load(f)
            self.filters = self.gl.texture((6, 128), 1, struct.pack(f"{len(table)}f", *table), dtype="f4")
            self.filters.filter = self.nearest
        self.kind = kind
        self.forget_middle()

    def program(self, name):
        if name not in self.programs:
            p = self.gl.program(vertex_shader=VERTEX, fragment_shader=source(name))
            self.programs[name] = p, self.gl.vertex_array(p, [])
        return self.programs[name]

    def pass_(self, program, texture, **sizes):
        p, shape = program
        texture.use(0)
        for name, value in {"src": 0, **sizes}.items():
            if name in p:
                p[name] = value
        shape.render(vertices=3)

    def show(self, screen, window, view, tick=-1):
        """view is the part of the window the picture fills.  tick >= 0 adds the old TV look."""
        gl, size = self.gl, tuple(view.size)
        self.picture.write(screen.get_view("0"))
        origin = view.x, window[1] - view.y - view.h
        big = min(1, size[0] / self.size[0] / 2)        # NVIDIA's works up to 2x
        middle = size if self.kind == "fsr" or big < 1 else (self.size[0] * 2, self.size[1] * 2)
        grow = size[0] > self.size[0] and self.kind != "off"
        if grow:
            if self.middle is None or self.middle.size != middle:
                self.forget_middle()
                self.middle = gl.texture(middle, 4)
                self.middle.filter = self.linear
                self.middle.repeat_x = self.middle.repeat_y = False
                self.target = gl.framebuffer([self.middle])
            self.target.use()
            gl.viewport = 0, 0, *middle
            if self.kind == "nis":
                self.filters.use(1)
                self.first[0]["coef"] = 1
            self.pass_(self.first, self.picture, inSize=self.size, outSize=middle)
        self.screen.use()
        gl.viewport = 0, 0, *window
        gl.clear(viewport=(0, 0, *window))
        gl.viewport = (*origin, *size)
        if grow:
            self.pass_(self.last, self.middle, outSize=size, origin=origin, tick=tick, lines=self.size[1])
        else:
            self.pass_(self.plain, self.picture, outSize=size, origin=origin, tick=tick, lines=self.size[1])
