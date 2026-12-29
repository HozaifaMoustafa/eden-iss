"""Constants shared by the whole benchmark. Changing any of these changes the results."""

SEED = 42
FREQ = "5min"
PER_HOUR = 12
PER_DAY = 24 * PER_HOUR
CONTEXT = 2 * PER_DAY  # clean history before the scored part
SCORED = 2 * PER_DAY
WINDOW = CONTEXT + SCORED

TRAIN_SHARE = 0.60
MAX_TRAIN_WINDOWS = 60
MAX_TEST_WINDOWS = 40
CALIBRATION_EVERY = 5  # every fifth training window is kept for the threshold
MIN_COVERAGE = 0.97
NOMINAL_FPR = 0.01

FACILITIES = ["eden", "agc4", "alava", "navarra", "cartagena"]
CHANNELS = ["temp", "rh"]
PARTNER = {"temp": "rh", "rh": "temp"}

# Possible indoor range. Values on or outside the limits are treated as error codes.
LIMITS = {"temp": (-5.0, 55.0), "rh": (0.0, 100.0)}

FAULTS = ["bias", "drift", "stuck", "quasi_stuck", "spike", "noise"]
SEVERITIES = ["low", "medium", "high"]
# Amplitudes in native units (deg C, % RH).
AMPLITUDE = {
    "bias": {"temp": (1.0, 2.0, 4.0), "rh": (5.0, 10.0, 20.0)},
    "drift": {"temp": (1.0, 2.0, 4.0), "rh": (5.0, 10.0, 20.0)},
    "spike": {"temp": (3.0, 6.0, 12.0), "rh": (10.0, 20.0, 40.0)},
    "noise": {"temp": (0.5, 1.0, 2.0), "rh": (2.0, 4.0, 8.0)},
}
STUCK_HOURS = (3, 8, 24)
SPIKE_SHARE = (0.01, 0.02, 0.04)
# Every value, clean or faulty, is rounded to this grid. Without it, injected drift and noise break the
# repeated readings of a real quantized sensor, and a trained model detects the injection, not the fault.
RESOLUTION = {"temp": 0.1, "rh": 0.5}

URLS = {
    "eden.zip": (
        "https://zenodo.org/api/records/11485183/files/edeniss2020.zip/content",
        "a16658d87da5f3d99cbd1c8e60f743e3",
    ),
    "agc4.zip": (
        "https://data.4tu.nl/file/fa102772-32db-4b30-bace-12f2016722ce/14a4a8cd-e081-4dbd-94e3-cd7b332ce120",
        "c4da1b2696c4a1e5ea5744f2482b0f93",
    ),
    "spain.zip": (
        "https://zenodo.org/api/records/21037154/files/SmartGreenHouses/NUTRICONTROL_datasets-V1.0.0.zip/content",
        "51c063341484cfcbe815fb03a0d17acb",
    ),
}
