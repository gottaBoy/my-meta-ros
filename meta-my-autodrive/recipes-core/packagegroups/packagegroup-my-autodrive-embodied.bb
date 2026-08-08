SUMMARY = "Embodied-intelligence platform packages"
LICENSE = "MIT"

inherit packagegroup

MY_AUTODRIVE_EMBODIED_PACKAGES ?= ""

RDEPENDS:${PN} = " \
    packagegroup-my-autodrive-l4 \
    ${MY_AUTODRIVE_EMBODIED_PACKAGES} \
"
