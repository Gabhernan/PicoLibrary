"""
# main.py
# IoT CRM Kiosk main application entry point for Raspberry Pi Pico 2W
# Author: Gabriella Hernandez
"""

from Log import *
from CRMController import CRMController

SSID = "YOUR_HOTSPOT_NAME"
PASSWORD = "YOUR_HOTSPOT_PASSWORD"


def main():
    """
    Initialize and run the IoT CRM Kiosk controller (Option B by default).
    """
    Log.i("==================================================")
    Log.i("Starting IoT CRM Kiosk on Raspberry Pi Pico 2W")
    Log.i("==================================================")

    controller = None
    try:
        controller = CRMController(SSID, PASSWORD, loadAllAtStart=False)
        controller.run()
    except KeyboardInterrupt:
        Log.i("Execution interrupted by user")
    except Exception as e:
        Log.e(f"Fatal error during CRM kiosk execution: {e}")
    finally:
        if controller is not None:
            controller.stop()
        Log.i("CRM Kiosk application terminated")


if __name__ == "__main__":
    main()
