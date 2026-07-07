"""Pin map for Waveshare ESP32-S3-RLCD-4.2 (display SPI only in this demo)."""

# ST7305 display (SPI)
LCD_SPI_ID = 2
LCD_SCK = 11
LCD_MOSI = 12
LCD_CS = 40
LCD_DC = 5
LCD_RST = 41
LCD_SPI_MISO_DUMMY = 7  # not wired; do not use GPIO38 (SD CLK)

# Battery ADC (3x voltage divider)
BATTERY_ADC_PIN = 4

# I2C bus (GPIO13=SDA, GPIO14=SCL)
I2C_ID = 0
I2C_SDA = 13
I2C_SCL = 14
I2C_FREQ = 400000

# I2C device addresses
RTC_ADDR = 0x51
SHTC3_ADDR = 0x70

# microSD (SDMMC 1-bit — insert card before power-on)
SD_SLOT = 1
SD_WIDTH = 1
SD_CLK = 38
SD_CMD = 21
SD_DATA0 = 39
SD_MOUNT = "/sd"

# Buttons (active low): left=GPIO18, right=GPIO0
BTN_LEFT = 18
BTN_RIGHT = 0

# INA219 address options (expansion header only)
INA219_ADDR = 0x41
