require my-autodrive-image.inc

SUMMARY = "L4 autonomous-driving platform image"

IMAGE_INSTALL:append = " \
    packagegroup-my-autodrive-l4 \
"
