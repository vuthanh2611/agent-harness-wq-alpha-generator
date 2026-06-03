# constants.py

BASE_URL = "https://api.worldquantbrain.com"
DEFAULT_CREDENTIAL_PATH = "/.brain_credentials"
DEFAULT_TIMEOUT = 60

AUTH_ENDPOINT = "/authentication"
SIMULATIONS_ENDPOINT = "/simulations"
ALPHAS_ENDPOINT = "/alphas"

DEFAULT_SIMULATION_SETTINGS = {
    "instrumentType": "EQUITY",
    "region": "USA",
    "universe": "TOP3000",
    "delay": 1,
    "decay": 15,
    "neutralization": "SUBINDUSTRY",
    "truncation": 0.08,
    "maxTrade": "ON",
    "pasteurization": "ON",
    "testPeriod": "P1Y6M",
    "unitHandling": "VERIFY",
    "nanHandling": "OFF",
    "language": "FASTEXPR",
    "visualization": False,
}