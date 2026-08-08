inherit core-image

IMAGE_LINGUAS = ""

IMAGE_FEATURES += "ssh-server-openssh"

IMAGE_INSTALL:append = " \
    packagegroup-my-autodrive-base \
"
