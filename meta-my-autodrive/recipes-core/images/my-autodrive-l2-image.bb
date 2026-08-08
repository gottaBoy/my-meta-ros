require my-autodrive-image.inc

SUMMARY = "L2 sensor data acquisition image"

IMAGE_INSTALL:append = " \
    packagegroup-my-autodrive-l2 \
"
