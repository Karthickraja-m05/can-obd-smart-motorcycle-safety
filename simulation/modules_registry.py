"""
Registry of simulation modules across Stages 2–9.
Stage 9 activates `demo_scenarios` alongside Stages 2–8.
"""

PLANNED_MODULES = {
    "sensors": {"stage": 2, "status": "active", "description": "Virtual motorcycle 12-bit ADC & secondary sensors (SIMULATED)"},
    "ecu": {"stage": 2, "status": "active", "description": "ESP32 1 Virtual Motorcycle ECU state machine (SIMULATED)"},
    "can_obd": {"stage": 3, "status": "active", "description": "python-can VirtualBus 0x101-0x106 encoder & educational Mode 01 OBD-II demo"},
    "telematics": {"stage": 4, "status": "active", "description": "ESP32 2 Virtual Telematics Box CAN receiver, validator & rolling history"},
    "fault_detection": {"stage": 5, "status": "active", "description": "CAN-decoded fault classification, deduplicated alerts & recovery log"},
    "predictive_analytics": {"stage": 6, "status": "active", "description": "Moving-average & linear-regression trend analysis and early warnings"},
    "virtual_hardware": {"stage": 7, "status": "active", "description": "OLED 128x64, GPIO 25/26/27 LEDs, and GPIO 33 Buzzer software emulators"},
    "demo_scenarios": {"stage": 9, "status": "active", "description": "Automated fault scenarios & 70-second live presentation demonstration"},
}
