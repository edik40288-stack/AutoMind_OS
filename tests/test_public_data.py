
from app.integrations.public_vehicle_data import external_links
def test_external_links():
    x=external_links("Volkswagen","Passat",2017)
    assert "nhtsa_vehicle_search" in x
    assert x["uk_recall_checker"].startswith("https://")
