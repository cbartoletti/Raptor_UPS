# Raptor-UPS

Integrazione Home Assistant per il gateway **Raptor-UPS** (modalità nDNS / zeroconf).
Espone tutte le entità della discovery MQTT del firmware: stato UPS, tensioni, carico, carica batteria,
tempo rimanente, tempi in batteria, commutazioni, rete presente, WiFi e informazioni dell'UPS.

[![Apri Home Assistant e aggiungi il repository al Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=cbartoletti&repository=Raptor_UPS&category=integration)

## Requisiti
- Gateway con firmware che espone `/api/entities` (ENT_CFG_REV 7 o successivo), in modalità nDNS.
- Home Assistant raggiungibile in rete locale dal gateway.

## Installazione
1. Aggiungi questo repository dal Marketplace (repository personalizzato, categoria *Integrazione*) e installa.
2. Riavvia Home Assistant.
3. In *Impostazioni → Dispositivi e servizi* il gateway compare da solo (zeroconf), oppure aggiungi
   **Raptor-UPS** a mano inserendo IP o hostname.
