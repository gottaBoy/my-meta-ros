SUMMARY = "L2 data acquisition packages"
LICENSE = "MIT"

inherit packagegroup

MY_AUTODRIVE_L2_ROS_PACKAGES ?= "ros-core"
MY_AUTODRIVE_L2_EXTRA_PACKAGES ?= ""

RDEPENDS:${PN} = " \
    packagegroup-my-autodrive-base \
    ${MY_AUTODRIVE_L2_ROS_PACKAGES} \
    ${MY_AUTODRIVE_L2_EXTRA_PACKAGES} \
"
