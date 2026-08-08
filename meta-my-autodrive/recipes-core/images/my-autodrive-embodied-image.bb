require my-autodrive-image.inc

SUMMARY = "Embodied-intelligence ready platform image"

IMAGE_INSTALL:append = " \
    packagegroup-my-autodrive-embodied \
"
