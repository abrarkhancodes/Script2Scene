from manim import *

class ShapeTransformation(Scene):
    def construct(self):
        rectangle = Rectangle(color=RED, width=4, height=2).shift(LEFT)
        triangle = Triangle(color=RED, fill_opacity=1).shift(RIGHT)

        label1 = Text("Label 1").next_to(rectangle, UP)
        label2 = Text("Label 2").next_to(rectangle, LEFT)
        label3 = Text("Label 3").next_to(rectangle, DOWN)

        self.add(rectangle, label1, label2, label3)
        self.wait(1)
        self.play(Transform(rectangle, triangle), FadeOut(label2), FadeOut(label3), FadeOut(label1))
        self.wait(1)
        self.wait()