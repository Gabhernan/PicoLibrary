"""
# CRMView.py
# View class managing the 16x2 LCD display, 8-LED LightStrip, and PassiveBuzzer
# Author: Gabriella Hernandez
"""

import time
from Log import *


class CRMView:
    """
    View class for the IoT CRM kiosk (MVC).
    Owns the LCDDisplay, LightStrip, and PassiveBuzzer hardware components.

    Attributes:
    ----------
    display : LCDDisplay
        16x2 I2C character LCD display.
    lightstrip : LightStrip
        8-LED NeoPixel light strip.
    buzzer : PassiveBuzzer
        PWM passive buzzer for audio feedback.
    """

    def __init__(self, sda: int = 0, scl: int = 1, strip_pin: int = 2, num_leds: int = 8, buzzer_pin: int = 16):
        """
        Initialize the LCDDisplay, LightStrip, and PassiveBuzzer.

        Parameters:
        ----------
        sda : int, optional
            I2C SDA pin for the LCD display (default: 0)
        scl : int, optional
            I2C SCL pin for the LCD display (default: 1)
        strip_pin : int, optional
            GPIO pin for the NeoPixel LightStrip (default: 2)
        num_leds : int, optional
            Number of LEDs on the LightStrip (default: 8)
        buzzer_pin : int, optional
            GPIO pin for the PassiveBuzzer (default: 16)

        Examples:
        ---------
        1. view = CRMView()
        """
        from Displays import LCDDisplay
        from LightStrip import LightStrip
        from Buzzer import PassiveBuzzer

        self.display = LCDDisplay(sda=sda, scl=scl)
        self.lightstrip = LightStrip(pin=strip_pin, name="CRMStrip", numleds=num_leds, brightness=0.3)
        self.buzzer = PassiveBuzzer(pin=buzzer_pin, name="CRMBuzzer")
        self.lightstrip.off()
        Log.i("CRMView initialized")

    def showLines(self, lines: list):
        """
        Display up to two lines on the 16x2 LCD, truncated/padded to 16 chars.

        Parameters:
        ----------
        lines : list
            List of 1 or 2 strings to render on rows 0 and 1.

        Examples:
        ---------
        1. view.showLines(["Acme Corp", "1/25"])
        """
        line0 = str(lines[0]) if len(lines) > 0 and lines[0] is not None else ""
        line1 = str(lines[1]) if len(lines) > 1 and lines[1] is not None else ""
        row0 = (line0[:16] + " " * 16)[:16]
        row1 = (line1[:16] + " " * 16)[:16]
        self.display.showText(row0, 0, 0)
        self.display.showText(row1, 1, 0)

    def showMessage(self, text: str):
        """
        Display a status or error message across the 2x16 LCD lines.

        Parameters:
        ----------
        text : str
            Message string to display (supports newline or wraps at 16 chars).

        Examples:
        ---------
        1. view.showMessage("No WiFi")
        2. view.showMessage("Loading...")
        """
        msg = "" if text is None else str(text)
        if "\n" in msg:
            parts = msg.split("\n", 1)
            lines = [parts[0], parts[1]]
        else:
            lines = [msg[:16], msg[16:32]]
        self.showLines(lines)

    def showLoading(self, step: int, total: int):
        """
        Update the LightStrip as a loading progress bar.

        Parameters:
        ----------
        step : int
            Current completed item count (1..total).
        total : int
            Total number of items to load.

        Examples:
        ---------
        1. view.showLoading(4, 25)
        """
        num_leds = self.lightstrip._numleds
        if total <= 0:
            lit = num_leds
        else:
            lit = (step * num_leds) // total
            if step > 0 and lit == 0:
                lit = 1
            if lit > num_leds:
                lit = num_leds
        self.lightstrip.setColor((0, 0, 255), lit)

    def setLight(self, color: tuple):
        """
        Set all LEDs on the LightStrip to a solid color, or turn off if black/None.

        Parameters:
        ----------
        color : tuple
            RGB tuple (r, g, b), or (0, 0, 0) / None to turn off.

        Examples:
        ---------
        1. view.setLight((0, 255, 0))
        """
        if color is None or color == (0, 0, 0):
            self.lightstrip.off()
        else:
            self.lightstrip.setColor(color)

    def flashLight(self, color: tuple, times: int = 3):
        """
        Flash the LightStrip in the given color a specified number of times.

        Parameters:
        ----------
        color : tuple
            RGB tuple (r, g, b) to flash.
        times : int, optional
            Number of flash cycles (default: 3)

        Examples:
        ---------
        1. view.flashLight((255, 0, 0), 5)
        """
        for _ in range(times):
            self.lightstrip.setColor(color)
            time.sleep(0.25)
            self.lightstrip.off()
            time.sleep(0.25)

    def beep(self, tone: int = 800, duration: int = 60):
        """
        Play a short feedback beep on the passive buzzer.

        Parameters:
        ----------
        tone : int, optional
            Frequency in Hz (default: 800)
        duration : int, optional
            Duration in milliseconds (default: 60)

        Examples:
        ---------
        1. view.beep()
        2. view.beep(1200, 180)
        """
        self.buzzer.beep(tone=tone, duration=duration)


if __name__ == "__main__":
    import sys
    import types

    # Provide lightweight hardware stubs if running off-device (desktop Python)
    if "machine" not in sys.modules:
        machine_mod = types.ModuleType("machine")

        class _MockPin:
            IN = 0
            OUT = 1
            PULL_UP = 2
            PULL_DOWN = 3
            IRQ_FALLING = 1
            IRQ_RISING = 2

            def __init__(self, pin, mode=-1, pull=-1):
                self.pin = pin

            def value(self, v=None):
                return 0

            def irq(self, trigger=0, handler=None):
                pass

        class _MockI2C:
            def __init__(self, i2cid, sda=None, scl=None, freq=400000):
                pass

            def scan(self):
                return [0x27]

        class _MockPWM:
            def __init__(self, pin):
                pass

            def freq(self, f):
                pass

            def duty_u16(self, d):
                pass

        machine_mod.Pin = _MockPin
        machine_mod.I2C = _MockI2C
        machine_mod.SPI = object
        machine_mod.PWM = _MockPWM
        sys.modules["machine"] = machine_mod

    if "neopixel" not in sys.modules:
        np_mod = types.ModuleType("neopixel")

        class _MockNP:
            def __init__(self, pin, n):
                self.buf = [(0, 0, 0)] * n

            def __setitem__(self, idx, val):
                self.buf[idx] = val

            def __getitem__(self, idx):
                return self.buf[idx]

            def fill(self, val):
                self.buf = [val] * len(self.buf)

            def write(self):
                pass

        np_mod.NeoPixel = _MockNP
        sys.modules["neopixel"] = np_mod

    if "pico_i2c_lcd" not in sys.modules:
        lcd_mod = types.ModuleType("pico_i2c_lcd")

        class _MockLcd:
            def __init__(self, i2c, addr, rows, cols):
                self.rows = [""] * rows

            def clear(self):
                self.rows = [""] * len(self.rows)

            def move_to(self, col, row):
                self._row = row

            def putstr(self, s):
                self.rows[self._row] = s

            def custom_char(self, pos, arr):
                pass

            def putchar(self, ch):
                pass

        lcd_mod.I2cLcd = _MockLcd
        sys.modules["pico_i2c_lcd"] = lcd_mod

    view = CRMView()
    view.showMessage("No WiFi")
    assert view.display._lcd.rows[0] == "No WiFi         "
    view.showLines(["Long Customer Name Here", "3/25"])
    assert view.display._lcd.rows[0] == "Long Customer Na"
    assert view.display._lcd.rows[1] == "3/25            "
    view.showLoading(4, 8)
    view.setLight((0, 255, 0))
    view.setLight((0, 0, 0))
    view.flashLight((255, 0, 0), times=1)
    view.beep()
    Log.i("Testing complete - CRMView checks passed")
