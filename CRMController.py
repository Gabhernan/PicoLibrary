"""
# CRMController.py
# Controller class for the IoT CRM kiosk (MVC) supporting Option A and Option B
# Author: Gabriella Hernandez
"""

import time
from Log import *
from Customer import Customer
from Contact import Contact
from Activity import Activity


def _ticks_ms():
    """Return monotonic millisecond counter compatible with MicroPython and CPython."""
    if hasattr(time, "ticks_ms"):
        return time.ticks_ms()
    return int(time.time() * 1000)


def _ticks_diff(end_ms, start_ms):
    """Return elapsed milliseconds compatible with MicroPython and CPython."""
    if hasattr(time, "ticks_diff"):
        return time.ticks_diff(end_ms, start_ms)
    return end_ms - start_ms


class CRMController:
    """
    Controller class coordinating Net REST calls, CRMView hardware outputs,
    Button inputs, and Customer/Contact/Activity model objects.

    Attributes:
    ----------
    customers : list
        List of Customer objects loaded from the REST API.
    currentCustomer : int
        Index of the currently selected Customer.
    currentItem : int
        Index of the currently viewed Contact or Activity.
    mode : str
        Current browsing mode: "customers", "contacts", or "activities".
    loadAllAtStart : bool
        True for Option A (preload all details), False for Option B (lazy load).
    baseUrl : str
        Base URL of the Oracle ORDS CRM REST endpoints.
    pressTime : int
        Timestamp (ms) when a button was last pressed.
    myCustomerId : str
        Customer ID to jump to when holding the yellow select button for 2+ seconds.
    view : CRMView
        The view managing LCDDisplay, LightStrip, and PassiveBuzzer.
    net : Net
        Network client for WiFi and REST JSON calls.
    buttons : list
        Three Button instances: green (next), red (previous), yellow (select).
    """

    def __init__(
        self,
        ssid: str = "YOUR_HOTSPOT_NAME",
        password: str = "YOUR_HOTSPOT_PASSWORD",
        loadAllAtStart: bool = False,
    ):
        """
        Initialize the CRMController, its view, network client, and 3 buttons.

        Parameters:
        ----------
        ssid : str, optional
            WiFi network SSID (default: "YOUR_HOTSPOT_NAME")
        password : str, optional
            WiFi network password (default: "YOUR_HOTSPOT_PASSWORD")
        loadAllAtStart : bool, optional
            True for Option A, False for Option B (default: False)

        Examples:
        ---------
        1. controller = CRMController("MyWiFi", "MyPass", loadAllAtStart=False)
        """
        from CRMView import CRMView
        from Net import Net
        from Button import Button

        self._ssid = ssid
        self._password = password
        self.customers = []
        self.currentCustomer = 0
        self.currentItem = 0
        self.mode = "customers"
        self.loadAllAtStart = loadAllAtStart
        self.baseUrl = "https://iacademy.oracle.com/ords/ism6106/customer/"
        self.pressTime = 0
        self.myCustomerId = "129432791335747547015671805918300516439"

        self.view = CRMView()
        self.net = Net()
        self.buttons = [
            Button(21, "next", handler=self, lowActive=True),
            Button(20, "previous", handler=self, lowActive=True),
            Button(19, "select", handler=self, lowActive=True),
        ]

        self._running = False
        self._events = []
        self._contactDisplayTime = 0
        self._showPhone = False
        Log.i("CRMController initialized")

    def run(self):
        """
        Start the kiosk: connect to WiFi, load data, show customer #1, and poll events.

        Examples:
        ---------
        1. controller.run()
        """
        self._running = True
        self._events = []

        Log.i("CRMController -> Net: connect()")
        try:
            self.net.connect(self._ssid, self._password)
        except Exception as e:
            Log.i(f"Net -> CRMController: connect failed ({e})")
            Log.i('CRMController -> CRMView: showMessage("No WiFi")')
            self.view.showMessage("No WiFi")
            Log.i("CRMController -> CRMView: flashLight(RED, 5)")
            self.view.flashLight((255, 0, 0), 5)
            self._running = False
            return

        Log.i("CRMController -> Net: getLocalIp()")
        ip = self.net.getLocalIp()
        Log.i(f"Net -> CRMController: ip address ({ip})")
        Log.i(f'CRMController -> CRMView: showMessage("IP: {ip}")')
        self.view.showMessage(f"IP:\n{ip}")
        time.sleep(1.5)

        Log.i('CRMController -> CRMView: showMessage("Loading")')
        self.view.showMessage("Loading...")

        load_start = _ticks_ms()
        self.loadCustomers()

        if self.loadAllAtStart:
            Log.i("CRMController -> CRMController: loadAll()")
            self.loadAll()

        total_ms = _ticks_diff(_ticks_ms(), load_start)
        Log.i(f"Total load time: {total_ms} ms")

        Log.i("CRMController -> CRMView: beep()")
        self.view.beep(1200, 180)

        self.currentCustomer = 0
        self.currentItem = 0
        self.mode = "customers"
        self.showCurrent()

        while self._running:
            self._processEvents()
            self._updateContactDisplay()
            time.sleep(0.02)

    def stop(self):
        """
        Stop the kiosk event loop, detach button IRQs, and clear view outputs.

        Examples:
        ---------
        1. controller.stop()
        """
        self._running = False
        for btn in self.buttons:
            btn.setHandler(None)
        self.view.setLight((0, 0, 0))
        self.view.display.clear()
        Log.i("CRMController stopped")

    def _fetchJsonTimed(self, endpoint: str):
        """Call net.getJson on endpoint while logging sequence messages and elapsed ms."""
        url = self.baseUrl + endpoint
        Log.i(f"CRMController -> Net: getJson({endpoint})")
        Log.i(f"Net -> RESTAPI: GET /{endpoint}")
        t0 = _ticks_ms()
        data = self.net.getJson(url)
        elapsed_ms = _ticks_diff(_ticks_ms(), t0)
        Log.i("RESTAPI -> Net: JSON")
        Log.i(f"Net -> CRMController: dict ({elapsed_ms} ms)")
        return data

    def loadCustomers(self):
        """
        Retrieve the first page of customers from get_customers and build Customer objects.

        Examples:
        ---------
        1. controller.loadCustomers()
        """
        data = self._fetchJsonTimed("get_customers")
        Log.i("CRMController -> CRMController: create Customer objects")
        items = data.get("items", []) if isinstance(data, dict) else []
        self.customers = [Customer(item) for item in items]

    def loadAll(self):
        """
        Option A: Retrieve contacts and activities for every loaded customer upfront.

        Examples:
        ---------
        1. controller.loadAll()
        """
        total = len(self.customers)
        for step, customer in enumerate(self.customers, 1):
            self.loadDetails(customer)
            Log.i(f"CRMController -> CRMView: showLoading({step}, {total})")
            self.view.showLoading(step, total)

    def loadDetails(self, customer: Customer):
        """
        Retrieve contacts and activities for a single customer if not already loaded.

        Parameters:
        ----------
        customer : Customer
            Customer instance whose contacts and activities should be fetched.

        Examples:
        ---------
        1. controller.loadDetails(customer)
        """
        if customer.detailsLoaded:
            return

        Log.i("CRMController -> CRMController: loadDetails(customer)")
        details_start = _ticks_ms()

        c_data = self._fetchJsonTimed(f"get_contacts/{customer.id}")
        c_items = c_data.get("items", []) if isinstance(c_data, dict) else []
        for item in c_items:
            customer.addContact(Contact(item))

        a_data = self._fetchJsonTimed(f"get_activities/{customer.id}")
        a_items = a_data.get("items", []) if isinstance(a_data, dict) else []
        for item in a_items:
            customer.addActivity(Activity(item))

        customer.detailsLoaded = True

        if not self.loadAllAtStart:
            details_ms = _ticks_diff(_ticks_ms(), details_start)
            Log.i(f"Total load time (loadDetails): {details_ms} ms")
            Log.i("CRMController -> CRMView: beep()")
            self.view.beep(1200, 180)

    def buttonPressed(self, name: str):
        """
        Handle a button press event: record pressTime and dispatch/queue action.

        Parameters:
        ----------
        name : str
            Button name ("next", "previous", or "select").

        Examples:
        ---------
        1. controller.buttonPressed("next")
        """
        self.pressTime = _ticks_ms()
        if self._running:
            self._events.append(("press", name, 0))
        else:
            self._handleEvent("press", name, 0)

    def buttonReleased(self, name: str):
        """
        Handle a button release event: check hold duration for 2s+ jumpToMyCustomer.

        Parameters:
        ----------
        name : str
            Button name ("next", "previous", or "select").

        Examples:
        ---------
        1. controller.buttonReleased("select")
        """
        held_ms = _ticks_diff(_ticks_ms(), self.pressTime)
        if self._running:
            self._events.append(("release", name, held_ms))
        else:
            self._handleEvent("release", name, held_ms)

    def _processEvents(self):
        """Drain queued button events in the main loop (safe for network/I2C calls)."""
        while self._events:
            kind, name, held_ms = self._events.pop(0)
            self._handleEvent(kind, name, held_ms)

    def _handleEvent(self, kind: str, name: str, held_ms: int):
        """Dispatch a button press or release event."""
        if kind == "press":
            self.view.beep()
            if name == "next":
                Log.i('Actor -> CRMController: buttonPressed("next")')
                self.next()
            elif name == "previous":
                Log.i('Actor -> CRMController: buttonPressed("previous")')
                self.previous()
        elif kind == "release" and name == "select":
            if held_ms >= 2000:
                Log.i('Actor -> CRMController: buttonReleased("select") [2s+ hold]')
                self.jumpToMyCustomer()
            else:
                Log.i('Actor -> CRMController: buttonPressed("select")')
                self.select()

    def next(self):
        """
        Move forward to the next item in the active mode (customers, contacts, activities).

        Examples:
        ---------
        1. controller.next()
        """
        if not self.customers:
            return

        customer = self.customers[self.currentCustomer]
        if self.mode == "customers":
            self.currentCustomer = (self.currentCustomer + 1) % len(self.customers)
        elif self.mode == "contacts" and customer.contacts:
            self.currentItem = (self.currentItem + 1) % len(customer.contacts)
        elif self.mode == "activities" and customer.activities:
            self.currentItem = (self.currentItem + 1) % len(customer.activities)
        self.showCurrent()

    def previous(self):
        """
        Move backward to the previous item in the active mode.

        Examples:
        ---------
        1. controller.previous()
        """
        if not self.customers:
            return

        customer = self.customers[self.currentCustomer]
        if self.mode == "customers":
            self.currentCustomer = (self.currentCustomer - 1) % len(self.customers)
        elif self.mode == "contacts" and customer.contacts:
            self.currentItem = (self.currentItem - 1) % len(customer.contacts)
        elif self.mode == "activities" and customer.activities:
            self.currentItem = (self.currentItem - 1) % len(customer.activities)
        self.showCurrent()

    def select(self):
        """
        Cycle mode: customers -> contacts -> activities -> customers.
        In Option B, loads customer details on first select if detailsLoaded is False.

        Examples:
        ---------
        1. controller.select()
        """
        if not self.customers:
            return

        customer = self.customers[self.currentCustomer]
        if self.mode == "customers":
            if not customer.detailsLoaded:
                Log.i('CRMController -> CRMView: showMessage("Loading")')
                self.view.showMessage("Loading...")
                self.loadDetails(customer)
            self.mode = "contacts"
            self.currentItem = 0
        elif self.mode == "contacts":
            self.mode = "activities"
            self.currentItem = 0
        else:
            self.mode = "customers"
            self.currentItem = 0
        self.showCurrent()

    def showCurrent(self):
        """
        Update the LightStrip color and LCDDisplay lines for the current selection.

        Examples:
        ---------
        1. controller.showCurrent()
        """
        if not self.customers:
            self.view.setLight((0, 0, 0))
            self.view.showMessage("No customers")
            return

        customer = self.customers[self.currentCustomer]

        if not customer.detailsLoaded:
            color = (0, 0, 0)
            color_label = "OFF"
        else:
            count = customer.getActivityCount()
            if count == 0:
                color = (255, 0, 0)
                color_label = "RED"
            elif count <= 2:
                color = (255, 200, 0)
                color_label = "YELLOW"
            else:
                color = (0, 255, 0)
                color_label = "GREEN"

        Log.i(f"CRMController -> CRMView: setLight({color_label})")
        self.view.setLight(color)

        if self.mode == "customers":
            lines = customer.getDisplayLines()
            lines[1] = f"{self.currentCustomer + 1}/{len(self.customers)}"
        elif self.mode == "contacts":
            self._contactDisplayTime = _ticks_ms()
            self._showPhone = False
            if customer.contacts:
                lines = customer.contacts[self.currentItem].getDisplayLines()
            else:
                lines = [customer.customer_name[:16], "No contacts"]
        else:
            if customer.activities:
                lines = customer.activities[self.currentItem].getDisplayLines()
            else:
                lines = [customer.customer_name[:16], "No activities"]

        Log.i("CRMController -> CRMView: showLines(lines)")
        self.view.showLines(lines)

    def _updateContactDisplay(self):
        """Alternate contact line 2 between title and phone every 2 seconds without blocking."""
        if self.mode != "contacts" or not self.customers:
            return
        customer = self.customers[self.currentCustomer]
        if not customer.contacts:
            return
        now = _ticks_ms()
        if _ticks_diff(now, self._contactDisplayTime) >= 2000:
            self._contactDisplayTime = now
            self._showPhone = not self._showPhone
            contact = customer.contacts[self.currentItem]
            lines = contact.getDisplayLines()
            if self._showPhone:
                lines[1] = contact.phone[:16]
            self.view.showLines(lines)

    def jumpToMyCustomer(self):
        """
        Jump directly to the customer record matching self.myCustomerId.

        Examples:
        ---------
        1. controller.jumpToMyCustomer()
        """
        for idx, customer in enumerate(self.customers):
            if customer.id == self.myCustomerId:
                self.currentCustomer = idx
                self.mode = "customers"
                self.currentItem = 0
                self.showCurrent()
                return

        Log.w(f"Customer ID {self.myCustomerId} not found in loaded page")
        self.view.showMessage("My ID not found")
        time.sleep(1.0)
        self.showCurrent()


if __name__ == "__main__":
    import sys
    import types

    # Stub Pico hardware & network modules for off-device desktop verification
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
                return 1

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
        machine_mod.ADC = object
        machine_mod.I2C = _MockI2C
        machine_mod.SPI = object
        machine_mod.PWM = _MockPWM
        sys.modules["machine"] = machine_mod

    for mod_name in ("neopixel", "network", "urequests", "ubinascii", "pico_i2c_lcd"):
        if mod_name not in sys.modules:
            m = types.ModuleType(mod_name)
            if mod_name == "neopixel":
                class _NP:
                    def __init__(self, pin, n):
                        self.buf = [(0, 0, 0)] * n
                    def __setitem__(self, i, v):
                        self.buf[i] = v
                    def __getitem__(self, i):
                        return self.buf[i]
                    def fill(self, v):
                        self.buf = [v] * len(self.buf)
                    def write(self):
                        pass
                m.NeoPixel = _NP
            elif mod_name == "pico_i2c_lcd":
                class _Lcd:
                    def __init__(self, i2c, addr, rows, cols):
                        self.rows = [""] * rows
                    def clear(self):
                        self.rows = [""] * len(self.rows)
                    def move_to(self, c, r):
                        self._r = r
                    def putstr(self, s):
                        self.rows[self._r] = s
                    def custom_char(self, p, a):
                        pass
                    def putchar(self, ch):
                        pass
                m.I2cLcd = _Lcd
            elif mod_name == "ubinascii":
                m.hexlify = lambda b, sep="": "00:11:22:33:44:55"
            sys.modules[mod_name] = m

    # Test Option B flow with mocked Net
    ctrl = CRMController("TestSSID", "TestPass", loadAllAtStart=False)

    def _mock_connect(ssid, pwd=None, max_wait=10, pm_off=True):
        pass

    def _mock_ip():
        return "192.168.1.42"

    def _mock_get_json(url):
        if url.endswith("get_customers"):
            return {
                "items": [
                    {"id": "100", "customer_name": "Alpha Corp", "category": "ENT"},
                    {
                        "id": "129432791335747547015671805918300516439",
                        "customer_name": "My Test Customer",
                        "category": "VIP",
                    },
                ],
                "hasMore": False,
            }
        if "get_contacts/100" in url:
            return {
                "items": [
                    {"id": "c1", "name": "Jane Doe", "title": "Senior Vice President", "phone": "555-0101"},
                    {"id": "c2", "name": "Alex Smith", "title": None, "phone": None},
                ]
            }
        if "get_activities/100" in url:
            return {
                "items": [
                    {"id": "a1", "name": "Call", "activity_date": None},
                    {"id": "a2", "name": "Demo", "activity_date": "2026-11-28"},
                    {"id": "a3", "name": "Review", "activity_date": "2026-11-29"},
                ]
            }
        return {"items": []}

    ctrl.net.connect = _mock_connect
    ctrl.net.getLocalIp = _mock_ip
    ctrl.net.getJson = _mock_get_json

    ctrl.loadCustomers()
    assert len(ctrl.customers) == 2
    assert ctrl.customers[0].detailsLoaded is False
    ctrl.showCurrent()
    assert ctrl.view.display._lcd.rows[1].strip() == "1/2"

    # First select on Alpha Corp triggers loadDetails (3 activities -> GREEN)
    ctrl.buttonPressed("select")
    ctrl.buttonReleased("select")
    assert ctrl.customers[0].detailsLoaded is True
    assert ctrl.mode == "contacts"
    assert ctrl.view.display._lcd.rows[0].strip() == "Jane Doe"
    assert ctrl.view.display._lcd.rows[1].strip() == "Senior Vice Pres"

    # Simulate 2 seconds passing -> switches line 2 to phone, then back to title
    ctrl._contactDisplayTime = _ticks_ms() - 2000
    ctrl._updateContactDisplay()
    assert ctrl.view.display._lcd.rows[1].strip() == "555-0101"
    ctrl._contactDisplayTime = _ticks_ms() - 2000
    ctrl._updateContactDisplay()
    assert ctrl.view.display._lcd.rows[1].strip() == "Senior Vice Pres"

    # Next contact with null title and null phone -> "No title" then "No phone"
    ctrl.buttonPressed("next")
    assert ctrl.view.display._lcd.rows[0].strip() == "Alex Smith"
    assert ctrl.view.display._lcd.rows[1].strip() == "No title"
    ctrl._contactDisplayTime = _ticks_ms() - 2000
    ctrl._updateContactDisplay()
    assert ctrl.view.display._lcd.rows[1].strip() == "No phone"

    # Second select -> activities ("No date" for null activity_date)
    ctrl.buttonPressed("select")
    ctrl.buttonReleased("select")
    assert ctrl.mode == "activities"
    assert ctrl.view.display._lcd.rows[1].strip() == "No date"

    # Third select -> back to customers
    ctrl.buttonPressed("select")
    ctrl.buttonReleased("select")
    assert ctrl.mode == "customers"

    # Simulated 2s+ hold -> jumpToMyCustomer
    ctrl.pressTime = _ticks_ms() - 2100
    ctrl._handleEvent("release", "select", 2100)
    assert ctrl.currentCustomer == 1
    assert ctrl.view.display._lcd.rows[0].strip() == "My Test Customer"

    ctrl.stop()
    Log.i("Testing complete - CRMController checks passed")
