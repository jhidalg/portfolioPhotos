import tkinter as tk

import assets
import detection
import config
import sqlite3
import serial


class PokedexApp:

    def __init__(self):

        self.loadWindow()
        self.loadBackgrounds()
        self.setupDetection()

        # Open communication with the arduino
        self.arduino = serial.Serial(
            '/dev/cu.usbmodem1201',
            9600
        )

        self.mode = "home"
        self.current = None
        self.current_pokemon = None
        self.count = 0
        self.frame_skip = 0
        self.gif_index = 0
        self.loading_frame = 0
        self.gif_frames = []

        self.root.bind("q", lambda e: self.quit())
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        self.update()
        self.root.mainloop()

    #################################################

    def loadWindow(self):

        self.root = tk.Tk()

        self.root.title("Pokédex Prototype")

        self.root.geometry(
            f"{config.WINDOW_W}x{config.WINDOW_H}"
        )

        self.root.configure(bg="black")

        self.canvas = tk.Canvas(
            self.root,
            width=config.WINDOW_W,
            height=config.WINDOW_H,
            highlightthickness=0
        )

        self.canvas.pack()

    #################################################

    def loadBackgrounds(self):

        self.home_image = assets.load_image(
            config.HOME_SCREEN_PATH
        )

        self.pokedex_bg = assets.load_image(
            config.POKEDEX_UI_PATH
        )

    #################################################

    def setupDetection(self):

        self.cap = assets.init_camera()

        # Templates include their own thresholds
        self.templates = detection.load_templates()

    #################################################

    def update(self):

        self.frame_skip = (
            self.frame_skip + 1
        ) % config.DETECTION_INTERVAL

        # Only run detection at the configured interval
        if self.mode == "camera" and self.frame_skip == 0:

            self.processCameraFrame()

        self.canvas.delete("all")

        if self.mode == "home":

            self.drawHome()

        elif self.mode == "camera":

            self.drawScanning()

        elif self.mode == "pokedex":

            self.drawPokedex()

        self.root.after(30, self.update)

    #################################################

    def processCameraFrame(self):

        ret, frame = self.cap.read()

        if not ret:

            self.quit()

            return

        detected, confidence = detection.detect(
            frame,
            self.templates
        )

        if config.DEBUG_CONFIDENCE:

            print(
                f"Detected: {detected}, "
                f"Confidence: {confidence}"
            )

        if detected == self.current:

            self.count += 1

        else:

            self.current = detected
            self.count = 1
            self.gif_index = 0

        if (
            self.count >= config.STABLE_FRAMES
            and self.current
        ):

            self.current_pokemon = (
                self.getPokemonInfo(self.current)
            )

            if self.current_pokemon:

                # Send Pokémon name to Arduino
                self.arduino.write(
                    f"{self.current}\n".encode()
                )

                self.gif_frames = assets.load_gif(
                    self.current_pokemon["gif_path"],
                    0.50
                )

                self.mode = "pokedex"

    #################################################

    def drawHome(self):

        if self.home_image:

            self.canvas.create_image(
                0,
                0,
                anchor=tk.NW,
                image=self.home_image
            )

        self.canvas.create_text(
            config.WINDOW_W // 2,
            config.WINDOW_H - 50,
            text="Tap anywhere to scan",
            fill="white",
            font=("Arial", 28, "bold")
        )

    #################################################

    def drawScanning(self):

        self.canvas.create_rectangle(
            0,
            0,
            config.WINDOW_W,
            config.WINDOW_H,
            fill="black"
        )

        dots = "." * (self.loading_frame + 1)

        if self.frame_skip == 0:

            self.loading_frame = (
                self.loading_frame + 1
            ) % 3

        self.canvas.create_text(
            config.WINDOW_W // 2,
            config.WINDOW_H // 2,
            text="Scanning and analyzing" + dots,
            fill="white",
            font=("Courier", 40)
        )

    #################################################

    def drawPokedex(self):

        pokemon = self.current_pokemon

        if not pokemon:

            return

        if self.pokedex_bg:

            self.canvas.create_image(
                0,
                0,
                anchor=tk.NW,
                image=self.pokedex_bg
            )

        #################################################
        # GIF
        #################################################

        if self.gif_frames:

            frame = self.gif_frames[
                self.gif_index
            ]

            self.canvas.create_image(
                230,
                210,
                image=frame
            )

            self.gif_index = (
                self.gif_index + 1
            ) % len(self.gif_frames)

        #################################################
        # TEXT
        #################################################

        self.canvas.create_text(
            80,
            465,
            text=pokemon["name"],
            anchor="w",
            fill="white",
            font=("Courier", 24, "bold")
        )

        self.canvas.create_text(
            80,
            495,
            text=pokemon["jp_name"],
            anchor="w",
            fill="white",
            font=("Courier", 16)
        )

        self.canvas.create_text(
            80,
            530,
            text=pokemon["description"],
            anchor="nw",
            fill="white",
            width=320,
            font=("Courier", 20)
        )

        self.canvas.create_text(
            475,
            100,
            text=f"Type: {pokemon['type']}",
            anchor="w",
            fill="white",
            font=("Courier", 20)
        )

        self.canvas.create_text(
            475,
            150,
            text=f"Height: {pokemon['height']}",
            anchor="w",
            fill="white",
            font=("Courier", 20)
        )

        self.canvas.create_text(
            475,
            200,
            text=f"Weight: {pokemon['weight']}",
            anchor="w",
            fill="white",
            font=("Courier", 20)
        )

        self.canvas.create_text(
            475,
            250,
            text=f"Abilities: {pokemon['abilities']}",
            anchor="w",
            fill="white",
            font=("Courier", 20)
        )

        #################################################

        self.draw_stat_bars(pokemon)

        #################################################
        # TAP TO EXIT
        #################################################

        self.canvas.create_text(
            config.WINDOW_W - 20,
            config.WINDOW_H - 20,
            text="Tap anywhere to exit",
            anchor="se",
            fill="white",
            font=("Courier", 16)
        )

    #################################################

    def getPokemonInfo(self, pokemonDetected):

        conn = sqlite3.connect(
            "pokedexData.db"
        )

        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM pokemon WHERE name=?",
            (pokemonDetected,)
        )

        row = cursor.fetchone()

        conn.close()

        if not row:

            return None

        return {
            "name": row[0],
            "jp_name": row[1],
            "description": row[2],
            "type": row[3],
            "height": row[4],
            "weight": row[5],
            "abilities": row[6],
            "hp": row[7],
            "attack": row[8],
            "defense": row[9],
            "gif_path": row[10]
        }

    #################################################

    def draw_stat_bars(self, pokemon):

        stats = {
            "HP": pokemon["hp"],
            "ATTACK": pokemon["attack"],
            "DEFENSE": pokemon["defense"]
        }

        x, y = 480, 420

        bar_width = 320
        bar_height = 25
        spacing = 75

        max_value = 150

        for i, (stat, value) in enumerate(
            stats.items()
        ):

            bar_y = y + i * spacing

            self.canvas.create_text(
                x,
                bar_y - 5,
                text=f"{stat} {value}",
                fill="white",
                anchor="sw",
                font=("Courier", 16)
            )

            self.canvas.create_rectangle(
                x,
                bar_y,
                x + bar_width,
                bar_y + bar_height,
                outline="white",
                width=2
            )

            fill = int(
                (value / max_value)
                * bar_width
            )

            self.canvas.create_rectangle(
                x,
                bar_y,
                x + fill,
                bar_y + bar_height,
                fill="lime green",
                width=0
            )

    #################################################

    def on_canvas_click(self, event):

        if self.mode == "home":

            self.reset_and_scan()

        elif self.mode == "pokedex":

            self.reset_to_home()

    #################################################

    def reset_and_scan(self):

        self.mode = "camera"

        self.current = None
        self.current_pokemon = None

        self.count = 0
        self.frame_skip = 0
        self.gif_index = 0
        self.loading_frame = 0
        self.gif_frames = []

    #################################################

    def reset_to_home(self):

        self.mode = "home"

        self.current = None
        self.current_pokemon = None

        self.count = 0
        self.frame_skip = 0
        self.gif_index = 0
        self.loading_frame = 0
        self.gif_frames = []

    #################################################

    def quit(self):

        if self.cap:
            self.cap.release()

        if self.arduino:
            self.arduino.close()

        self.root.destroy()
