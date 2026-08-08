SUMMARY = "L4 autonomous-driving packages"
LICENSE = "MIT"

inherit packagegroup

MY_AUTODRIVE_L4_ROS_PACKAGES ?= ""
MY_AUTODRIVE_L4_EXTRA_PACKAGES ?= ""

RDEPENDS:${PN} = " \
    packagegroup-my-autodrive-l2 \
    ${MY_AUTODRIVE_L4_ROS_PACKAGES} \
    ${MY_AUTODRIVE_L4_EXTRA_PACKAGES} \
"
