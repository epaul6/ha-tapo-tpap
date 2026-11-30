"""Constants for the Tapo TPAP integration."""

from datetime import timedelta

DOMAIN = "tapo_tpap"
CONF_MODEL = "model"
SCAN_INTERVAL = timedelta(seconds=15)

# Models whose firmware reports power and energy (the library's energy-monitoring plug handler).
ENERGY_MODEL_PREFIXES = ("P110", "P115")
