"""Costanti dell'integrazione Raptor-UPS."""

DOMAIN = "raptor_ups"

CONF_SERIAL = "serial"
CONF_CFG_REV = "cfg_rev"      # revisione entita' (ENT_CFG_REV del firmware)
CONF_ENT_SCHEMA = "ent_schema"

# Versione dello schema delle entita' create dall'integrazione: se cambia (come e' successo passando
# dalle 6 entita' fisse a tutte quelle della discovery MQTT) le vecchie vengono rimosse dal registro.
ENT_SCHEMA = 2

DEFAULT_SCAN_INTERVAL = 10    # secondi
REQUEST_TIMEOUT = 5           # secondi
