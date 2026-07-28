from .models import DTC, LiveData, ScanResult, VehicleInfo


def simulated_scan(vehicle: VehicleInfo) -> ScanResult:
    if not vehicle.make:
        vehicle.make = "Volkswagen"
    if not vehicle.model:
        vehicle.model = "Passat"
    if not vehicle.year:
        vehicle.year = 2017
    if not vehicle.engine:
        vehicle.engine = "2.0 TSI"

    return ScanResult(
        adapter="MVP Simulator",
        protocol="ISO 15765-4 CAN",
        vehicle=vehicle,
        dtcs=[
            DTC(code="P0302", description="Пропуски зажигания в цилиндре 2"),
            DTC(code="P0171", description="Слишком бедная топливная смесь, банк 1"),
        ],
        live_data=LiveData(
            rpm=742,
            coolant_c=91,
            battery_v=13.92,
            fuel_trim_short_pct=18.7,
            fuel_trim_long_pct=12.5,
            intake_air_c=34,
            throttle_pct=3.1,
            speed_kmh=0,
            raw={"source": "simulator"},
        ),
        warnings=["Это демонстрационные данные. Они не получены из реального автомобиля."],
    )
