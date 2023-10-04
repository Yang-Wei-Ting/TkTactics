import tkinter as tk
from unittest import TestCase, mock

from game.states import GameState
from play import Program


class NonBlockingTk(tk.Tk):

    def mainloop(self, n=0):
        while self.dooneevent(tk._tkinter.ALL_EVENTS | tk._tkinter.DONT_WAIT):
            pass


class BaseTest(TestCase):

    @classmethod
    def setUpClass(cls):
        with (
            mock.patch("play.tk.Tk", new=NonBlockingTk),
            mock.patch.object(Program, "_create_initial_units"),
        ):
            cls.program = Program()
            cls.program.start()

    def tearDown(self):
        self.program.restart(create_initial_units=False)

    @classmethod
    def tearDownClass(cls):
        cls.program._canvas.destroy()
        cls.program._window.destroy()

    def process_events(self):
        while self.program._window.dooneevent(tk._tkinter.ALL_EVENTS | tk._tkinter.DONT_WAIT):
            pass
