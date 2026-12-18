"""
Copyright (C) 2022-2026 Wei-Ting Yang <williamatcg@gmail.com>

SPDX-License-Identifier: Apache-2.0
"""

import sys
import tkinter as tk
from random import choices

from game.buildings import Barrack
from game.configurations import Color, Dimension
from game.controls import EndTurnControl
from game.displays import CoinDisplay, DayDisplay, ProductionDisplay, StatDisplay
from game.images import Image
from game.soldiers import Hero
from game.states import Environment, GameState
from game.style import Style
from game.utilities import get_pixels


class Program:

    def start(self) -> None:
        self._window = tk.Tk()
        self._detect_environment()
        self._check_requirements()
        self._window.title("TkTactics")
        self._window.resizable(width=False, height=False)

        self._canvas = tk.Canvas(
            self._window,
            width=Dimension.TILE_DIMENSION * Dimension.HORIZONTAL_TILE_COUNT,
            height=Dimension.TILE_DIMENSION * Dimension.VERTICAL_TILE_COUNT,
            background="Black",
            highlightthickness=0,
        )
        self._canvas.pack()

        Image.initialize()
        Style.initialize()

        self._create_side_panel()
        self._create_landscape()
        self._create_initial_units()

        self.b = tk.Button(self._canvas, command=self.restart)
        self._canvas.create_window(5, 5, window=self.b)

        self._window.mainloop()

    def restart(self, create_initial_units: bool = True, regenerate_landscape: bool = False) -> None:
        # Transient
        if GameState.highlights["attack_range"] is not None:
            raise RuntimeError
        if GameState.highlights["movement"] != set():
            raise RuntimeError

        # Outcome
        if obj := GameState.controls["display_outcome"]:
            obj.handle_click_event()
        assert GameState.controls["display_outcome"] is None

        # Selected
        for obj in GameState.selected_game_objects[::-1]:
            obj.handle_click_event()
        assert GameState.selected_game_objects == []
        assert GameState.recruitments["barrack"] == set()
        assert GameState.highlights["placement"] == set()

        # Pressed
        if GameState.selected_unit:
            GameState.selected_unit = None
        GameState.displays["stat"].refresh()

        # Soldiers and buildings
        for objs in (
            *GameState.buildings.values(),
            *GameState.soldiers.values(),
        ):
            for obj in set(objs):
                obj.destroy()
            assert objs == set()
        assert GameState.blue_unit_by_coordinate == {}
        assert GameState.red_unit_by_coordinate == {}

        # Landscape
        if regenerate_landscape:
            GameState.cost_by_coordinate.clear()
            for image_id in GameState.image_id_by_coordinate.values():
                self._canvas.delete(image_id)
            GameState.image_id_by_coordinate.clear()

            self._create_landscape()

        # Side panel
        GameState.wave = 0
        GameState.displays["day"].model.day = 1
        GameState.displays["day"].refresh()
        GameState.displays["coin"].model.coin = 10
        GameState.displays["coin"].refresh()
        GameState.controls["end_turn"].destroy()
        assert GameState.controls["end_turn"] is None
        self._create_controls()

        # Initial units
        if create_initial_units:
            self._create_initial_units()

    def _detect_environment(self) -> None:
        Environment.screen_height = self._window.winfo_screenheight()
        Environment.screen_width = self._window.winfo_screenwidth()
        Environment.tcl_tk_version = self._window.call("info", "patchlevel")
        Environment.windowing_system = self._window.call("tk", "windowingsystem")

    def _check_requirements(self) -> None:
        if sys.version_info < (3, 12):
            sys.exit("Python version >= 3.12 is required.")

        if Environment.windowing_system == "aqua":
            sys.exit("Aqua windowing system is currently not supported.")

    def _create_side_panel(self) -> None:
        self._canvas.create_image(
            *get_pixels(Dimension.HORIZONTAL_FIELD_TILE_COUNT + 1, Dimension.VERTICAL_TILE_COUNT // 2),
            image=Image.side_panel,
        )
        self._create_displays()
        self._create_controls()

    def _create_displays(self) -> None:
        x = Dimension.HORIZONTAL_FIELD_TILE_COUNT + 1
        DayDisplay.create({"x": x, "y": 0}, {"canvas": self._canvas})
        CoinDisplay.create({"x": x, "y": 1}, {"canvas": self._canvas})
        StatDisplay.create({"x": x, "y": 4.43}, {"canvas": self._canvas})
        ProductionDisplay.create({"x": x, "y": 9.43}, {"canvas": self._canvas})

    def _create_controls(self) -> None:
        x = Dimension.HORIZONTAL_FIELD_TILE_COUNT + 1
        y = Dimension.VERTICAL_TILE_COUNT - 1
        EndTurnControl.create({"x": x, "y": y}, {"canvas": self._canvas})

    def _create_landscape(self) -> None:
        FIELDS = tuple(
            [
                *(getattr(Image, f"grass_{i}") for i in range(1, 16)),
                Image.rock,
                Image.tree,
            ]
        )
        WEIGHTS = (56, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 15, 15)

        for y in range(Dimension.VERTICAL_TILE_COUNT):
            for x in range(Dimension.HORIZONTAL_FIELD_TILE_COUNT):
                [image] = choices(FIELDS, weights=WEIGHTS)
                GameState.image_id_by_coordinate[(x, y)] = self._canvas.create_image(
                    *get_pixels(x, y),
                    image=image,
                )

                if image in {Image.rock, Image.tree}:
                    GameState.cost_by_coordinate[(x, y)] = -1
                else:
                    GameState.cost_by_coordinate[(x, y)] = 1

    def _create_initial_units(self) -> None:
        self._create_initial_buildings()
        self._create_initial_blue_soldiers()

    def _create_initial_buildings(self) -> None:
        x = Dimension.HORIZONTAL_FIELD_TILE_COUNT // 2
        y = Dimension.VERTICAL_TILE_COUNT // 2

        for dx, dy in {(0, 0), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)}:
            coordinate = (x + dx, y + dy)
            self._canvas.delete(GameState.image_id_by_coordinate[coordinate])
            GameState.image_id_by_coordinate[coordinate] = self._canvas.create_image(
                *get_pixels(*coordinate),
                image=Image.grass_1,
            )
            GameState.cost_by_coordinate[coordinate] = 1

        Barrack.create({"x": x, "y": y}, {"canvas": self._canvas})

    def _create_initial_blue_soldiers(self) -> None:
        x = Dimension.HORIZONTAL_FIELD_TILE_COUNT // 2
        y = Dimension.VERTICAL_TILE_COUNT // 2 + 1
        Hero.create({"x": x, "y": y, "color": Color.BLUE}, {"canvas": self._canvas})


if __name__ == "__main__":
    program = Program()
    program.start()
