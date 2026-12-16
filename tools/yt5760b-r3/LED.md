Read-only diagnostic. Brightness was already zero during visible illumination.
Compare these requested levels with physical key illumination and an independently
verified read of MT6357 ISINK_EN_CTRL 0x1e96 bit 1. Check with and without the
MCU standby response. Never treat a zero cache entry as a hardware measurement.
No writes to PMIC or GPIO. Keep bezel Power screen blanking separate from ACC OFF.